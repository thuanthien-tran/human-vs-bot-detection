# -*- coding: utf-8 -*-
"""
ML Engine cho Web Dashboard: load bundle .joblib, tiền xử lý giống lúc train,
dự đoán xác suất Bot, và logic giải thích (so sánh với trung bình nhóm Human).
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from data_loader import (
    CITY_COLUMN,
    TARGET_COLUMN,
    default_single_row_from_preprocessor,
    get_project_root,
    load_raw_dataframe,
    prepare_features_and_target,
)
from feature_labels_vi import FEATURE_LABELS_VI, feature_label_vi
from model_training import load_training_bundle

# Ngưỡng coi là "nghi Bot" để chạy thám tử so sánh với Human
SUSPICION_THRESHOLD = 0.70
# Ngưỡng coi là bất thường: giá trị >= RATIO * trung bình Human (với mean > 0)
ANOMALY_RATIO = 5.0

_bundle_cache: Optional[Dict[str, Any]] = None
_human_numeric_means_cache: Optional[Dict[str, float]] = None


def get_bundle_path() -> Path:
    """Ưu tiên models/human_bot_bundle.joblib (cùng pipeline train)."""
    root = get_project_root()
    p = root / "models" / "human_bot_bundle.joblib"
    if p.is_file():
        return p
    # Tương thích tên model.pkl nếu người dùng copy đổi tên
    for name in ("model.pkl", "model.joblib"):
        alt = root / "models" / name
        if alt.is_file():
            return alt
    return p


def load_ml_bundle() -> Dict[str, Any]:
    """Load mô hình + preprocessor (cache singleton)."""
    global _bundle_cache
    if _bundle_cache is None:
        path = get_bundle_path()
        if not path.is_file():
            raise FileNotFoundError(
                f"Không tìm thấy file mô hình tại: {path}. "
                "Hãy chạy python train_and_save.py trước."
            )
        _bundle_cache = load_training_bundle(path)
    return _bundle_cache


def _reference_dataset_path() -> Path:
    """Đường dẫn CSV mẫu để tính thống kê nhóm Human."""
    root = get_project_root()
    for rel in ("Dataset/bots_vs_users.csv", "bots_vs_users.csv"):
        p = root / rel
        if p.is_file():
            return p
    raise FileNotFoundError("Không tìm thấy bots_vs_users.csv (Dataset/ hoặc gốc project).")


def compute_human_numeric_means() -> Dict[str, float]:
    """
    Trung bình các cột (sau bước clean giống prepare_features) trên mẫu Human (target=0).
    Dùng cho Explainable AI / Thám tử.
    """
    global _human_numeric_means_cache
    if _human_numeric_means_cache is not None:
        return _human_numeric_means_cache

    path = _reference_dataset_path()
    df = load_raw_dataframe(path)
    X, y = prepare_features_and_target(df, target_col=TARGET_COLUMN)
    human = X[y == 0].copy()
    means: Dict[str, float] = {}
    for col in human.columns:
        if col == CITY_COLUMN:
            continue
        s = pd.to_numeric(human[col], errors="coerce")
        m = float(np.nanmean(s.to_numpy(dtype=float)))
        if np.isnan(m):
            m = 0.0
        means[col] = m
    _human_numeric_means_cache = means
    return means


def align_features_to_model(df: pd.DataFrame, preprocessor) -> pd.DataFrame:
    """
    Đảm bảo đủ cột đúng thứ tự như lúc train; cột thiếu lấy mặc định từ median đã học.
    """
    if preprocessor.feature_columns_ is None:
        raise RuntimeError("Preprocessor không có feature_columns_.")

    default_row = default_single_row_from_preprocessor(preprocessor).iloc[0]
    cols = preprocessor.feature_columns_
    out = pd.DataFrame(index=df.index, columns=cols)
    for c in cols:
        if c in df.columns:
            out[c] = df[c].values
        else:
            out[c] = default_row[c]
    return out


def _bot_probability_from_proba(proba: np.ndarray) -> float:
    """Lớp 1 = Bot theo quy ước dataset."""
    if proba is None or len(proba) < 2:
        return 0.0
    # sklearn / XGBoost: cột theo thứ tự class sắp xếp — thường [0, 1]
    return float(proba[1])


def detect_anomalies_vs_human(
    row: pd.Series,
    human_means: Dict[str, float],
    ratio: float = ANOMALY_RATIO,
) -> List[str]:
    """
    Tìm đặc trưng số bất thường so với trung bình Human (ví dụ >= ratio lần).
    """
    reasons: List[str] = []
    for col, h_mean in human_means.items():
        if col not in row.index or col == CITY_COLUMN:
            continue
        val = row[col]
        try:
            v = float(pd.to_numeric(pd.Series([val]), errors="coerce").iloc[0])
        except Exception:
            continue
        if np.isnan(v):
            continue
        label = feature_label_vi(col)
        if h_mean > 1e-9 and v >= ratio * h_mean:
            times = v / h_mean
            reasons.append(
                f"«{label}» cao gấp khoảng {times:.1f} lần trung bình nhóm Human ({h_mean:.4g})."
            )
        elif h_mean <= 1e-9 and abs(v) > 1e-6:
            reasons.append(
                f"«{label}» khác xa mẫu Human (trung bình Human ≈ 0, giá trị = {v:.4g})."
            )
    return reasons[:12]


def build_explanation_text(
    bot_probability: float,
    reasons: List[str],
) -> str:
    """Đoạn văn giải thích cho Modal."""
    if bot_probability < SUSPICION_THRESHOLD:
        return (
            f"Xác suất Bot = {bot_probability:.1%} — dưới ngưỡng nghi ngờ ({SUSPICION_THRESHOLD:.0%}). "
            "Không kích hoạt phân tích Thám tử chi tiết."
        )
    parts = [
        f"Hệ thống nghi ngờ đây là Bot vì xác suất Bot đạt {bot_probability:.1%} (>{SUSPICION_THRESHOLD:.0%})."
    ]
    if reasons:
        parts.append("Các dấu hiệu bất thường so với User Human trung bình:")
        for i, r in enumerate(reasons[:8], 1):
            parts.append(f"[{i}] {r}")
    else:
        parts.append(
            "Không có chênh lệch số học rõ rệt so với trung bình Human theo ngưỡng hiện tại; "
            "mô hình vẫn dựa trên tổ hợp nhiều đặc trưng (ensemble)."
        )
    return "\n".join(parts)


def danger_level(bot_probability: float) -> Tuple[str, str]:
    """
    Trả về (mã, nhãn hiển thị) cho cột mức độ nguy hiểm.
    """
    p = bot_probability
    if p >= 0.92:
        return "critical", "Rất cao"
    if p >= 0.85:
        return "high", "Cao"
    if p >= 0.70:
        return "medium", "Trung bình"
    if p >= 0.50:
        return "low", "Thấp"
    return "safe", "An toàn"


def _pick_model_from_bundle(
    bundle: Dict[str, Any], model_key: str
) -> Tuple[Any, str, str, str]:
    """
    Chọn Random Forest hoặc XGBoost từ bundle đã train.

    model_key: 'xgb' | 'rf' (không phân biệt hoa thường).
    Trả về: (model, tên hiển thị, tên class sklearn, mã 'rf'|'xgb').
    """
    key = (model_key or "xgb").strip().lower()
    if key in ("rf", "random_forest", "randomforest"):
        m = bundle.get("model_rf")
        if m is None:
            raise ValueError("Bundle không có model_rf.")
        return m, "Random Forest", type(m).__name__, "rf"
    if key in ("xgb", "xgboost", "xgbclassifier"):
        m = bundle.get("model_xgb")
        if m is None:
            raise ValueError("Bundle không có model_xgb.")
        return m, "XGBoost", type(m).__name__, "xgb"
    raise ValueError("Tham số model phải là 'xgb' hoặc 'rf'.")


def analyze_uploaded_csv(
    content: bytes,
    filename: str,
    model_key: str = "xgb",
) -> Dict[str, Any]:
    """
    Đọc CSV upload, áp preprocessor + mô hình đã chọn (RF hoặc XGBoost, có predict_proba).

    Raises
    ------
    ValueError với thông báo tiếng Việt nếu file không hợp lệ.
    """
    if not filename.lower().endswith(".csv"):
        raise ValueError("Chỉ chấp nhận file .csv")

    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise ValueError(f"Không đọc được CSV: {e}") from e

    if df.empty:
        raise ValueError("File CSV không có dòng dữ liệu.")

    bundle = load_ml_bundle()
    preprocessor = bundle["preprocessor"]
    model, model_label, model_class_name, model_api_key = _pick_model_from_bundle(
        bundle, model_key
    )

    human_means = compute_human_numeric_means()
    aligned = align_features_to_model(df, preprocessor)

    X = preprocessor.transform(aligned)
    if not hasattr(model, "predict_proba"):
        raise RuntimeError("Mô hình không hỗ trợ predict_proba.")
    proba_all = model.predict_proba(X)
    preds = model.predict(X)

    rows_out: List[Dict[str, Any]] = []
    for i in range(len(aligned)):
        row = aligned.iloc[i]
        proba_row = np.asarray(proba_all[i]).ravel()
        p_bot = _bot_probability_from_proba(proba_row)
        pred = int(preds[i])
        anomalies = []
        if p_bot >= SUSPICION_THRESHOLD:
            anomalies = detect_anomalies_vs_human(row, human_means)

        lvl_code, lvl_label = danger_level(p_bot)
        explanation = build_explanation_text(p_bot, anomalies)

        # Bar chart: chọn vài cột số chênh lệch lớn nhất so với human mean
        chart_pairs: List[Dict[str, float]] = []
        for col in row.index:
            if col == CITY_COLUMN:
                continue
            if col not in human_means:
                continue
            try:
                v = float(pd.to_numeric(pd.Series([row[col]]), errors="coerce").iloc[0])
            except Exception:
                continue
            if np.isnan(v):
                continue
            hm = human_means.get(col, 0.0)
            chart_pairs.append(
                {
                    "feature": col,
                    "feature_label_vi": feature_label_vi(col),
                    "user": v,
                    "human_mean": float(hm),
                }
            )
        chart_pairs.sort(
            key=lambda d: abs(d["user"] - d["human_mean"])
            / max(abs(d["human_mean"]), 1e-6),
            reverse=True,
        )
        chart_top = chart_pairs[:10]

        row_dict = {str(k): _json_safe(row[k]) for k in row.index}
        features_vi = [
            {
                "key": str(k),
                "label_vi": feature_label_vi(str(k)),
                "value": _json_safe(row[k]),
            }
            for k in row.index
        ]

        rows_out.append(
            {
                "row_index": i,
                "bot_probability": round(p_bot, 6),
                "predicted_label": pred,
                "predicted_name": "Bot" if pred == 1 else "Human",
                "danger_level": lvl_code,
                "danger_label": lvl_label,
                "anomalies": anomalies,
                "explanation": explanation,
                "features": row_dict,
                "features_display": features_vi,
                "chart_comparison": chart_top,
            }
        )

    # Thống kê tổng quan (nhị phân theo ngưỡng 0.5)
    n = len(rows_out)
    bot_n = sum(1 for r in rows_out if r["bot_probability"] >= 0.5)
    human_n = n - bot_n

    suspicious = sorted(
        [r for r in rows_out if r["bot_probability"] >= 0.5],
        key=lambda x: x["bot_probability"],
        reverse=True,
    )

    return {
        "filename": filename,
        "total_rows": n,
        "predicted_bot_count": bot_n,
        "predicted_human_count": human_n,
        "chart_summary": {
            "labels": ["Human (dự đoán)", "Bot (dự đoán)"],
            "values": [human_n, bot_n],
        },
        "rows": rows_out,
        "suspicious": suspicious[:100],
        "suspicion_threshold": SUSPICION_THRESHOLD,
        "model_used": model_class_name,
        "model_label": model_label,
        "model_key": model_api_key,
        "feature_labels_vi": FEATURE_LABELS_VI,
    }


def _json_safe(v: Any) -> Any:
    """Chuyển giá trị ô thành kiểu JSON-serialize được."""
    if v is None or (isinstance(v, float) and (np.isnan(v) or np.isinf(v))):
        return None
    if isinstance(v, (np.integer, np.floating)):
        return float(v) if isinstance(v, np.floating) else int(v)
    if isinstance(v, (int, float, str, bool)):
        return v
    return str(v)
