# -*- coding: utf-8 -*-
"""
Module huấn luyện và đánh giá mô hình phân loại Human vs Bot.

Hỗ trợ Random Forest, XGBoost, báo cáo Accuracy / Precision / Recall
và vẽ Confusion Matrix (Ma trận nhầm lẫn).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from xgboost import XGBClassifier

from data_loader import (
    FeaturePreprocessor,
    TARGET_COLUMN,
    discover_dataset_path,
    load_raw_dataframe,
    train_val_split_scaled,
)

# Nhãn hiển thị trên ma trận nhầm lẫn (hàng/cột: Human, Bot)
CM_LABELS = ["Human (0)", "Bot (1)"]


@dataclass
class ModelMetrics:
    """Các chỉ số đánh giá cho một mô hình."""

    name: str
    accuracy: float
    precision: float
    recall: float
    f1: float
    confusion_matrix: np.ndarray
    report_dict: Dict[str, Any] = field(default_factory=dict)


def train_random_forest(
    X_train: np.ndarray,
    y_train: np.ndarray,
    random_state: int = 42,
    n_estimators: int = 200,
    max_depth: Optional[int] = None,
    n_jobs: int = -1,
) -> RandomForestClassifier:
    """
    Huấn luyện Random Forest.

    Tham số mặc định có thể chỉnh trong đồ án (số cây, độ sâu tối đa).
    """
    model = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        n_jobs=n_jobs,
        class_weight="balanced_subsample",
    )
    model.fit(X_train, y_train)
    return model


def train_xgboost(
    X_train: np.ndarray,
    y_train: np.ndarray,
    random_state: int = 42,
    n_estimators: int = 300,
    max_depth: int = 6,
    learning_rate: float = 0.05,
) -> XGBClassifier:
    """
    Huấn luyện XGBoost.

    `eval_metric='logloss'` phù hợp bài toán nhị phân; có thể đổi sang `auc`.
    """
    model = XGBClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        random_state=random_state,
        n_jobs=-1,
        eval_metric="logloss",
        subsample=0.9,
        colsample_bytree=0.9,
    )
    model.fit(X_train, y_train)
    return model


def evaluate_binary_classifier(
    model: Any,
    X_test: np.ndarray,
    y_test: np.ndarray,
    name: str = "model",
) -> ModelMetrics:
    """
    Tính Accuracy, Precision, Recall (macro trung bình nhị phân),
    F1 và ma trận nhầm lẫn trên tập kiểm tra.
    """
    y_pred = model.predict(X_test)
    acc = float(accuracy_score(y_test, y_pred))
    p, r, f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average="binary", zero_division=0
    )
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    report = classification_report(
        y_test, y_pred, labels=[0, 1], target_names=["Human", "Bot"], output_dict=True, zero_division=0
    )

    return ModelMetrics(
        name=name,
        accuracy=acc,
        precision=float(p),
        recall=float(r),
        f1=float(f1),
        confusion_matrix=cm,
        report_dict=report,
    )


def plot_confusion_matrix(
    cm: np.ndarray,
    title: str = "Confusion Matrix",
    labels: Optional[list] = None,
    figsize: Tuple[float, float] = (5.0, 4.0),
) -> plt.Figure:
    """
    Vẽ ma trận nhầm lẫn bằng Matplotlib (trả về Figure để nhúng vào PyQt5 sau).

    Parameters
    ----------
    cm : ma trận 2x2 từ sklearn.metrics.confusion_matrix
    title : tiêu đề biểu đồ
    labels : nhãn trục (mặc định Human/Bot)
    """
    if labels is None:
        labels = CM_LABELS

    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax)
    ax.set(
        xticks=np.arange(cm.shape[1]),
        yticks=np.arange(cm.shape[0]),
        xticklabels=labels,
        yticklabels=labels,
        ylabel="Nhãn thực tế",
        xlabel="Nhãn dự đoán",
        title=title,
    )

    # Hiển thị số trong từng ô
    thresh = cm.max() / 2.0 if cm.size else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j,
                i,
                format(cm[i, j], "d"),
                ha="center",
                va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontsize=11,
            )
    fig.tight_layout()
    return fig


def run_full_training_pipeline(
    data_path: Optional[Path] = None,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Pipeline đầy đủ: đọc dữ liệu -> chia 80/20 -> scale -> huấn luyện RF & XGB -> đánh giá.

    Trả về dict gồm: preprocessor, models, metrics_rf, metrics_xgb, figures (optional).
    """
    path = Path(data_path) if data_path is not None else discover_dataset_path()
    df = load_raw_dataframe(path)

    if TARGET_COLUMN not in df.columns:
        raise KeyError(f"Dataset thiếu cột nhãn: {TARGET_COLUMN}")

    X_train, X_test, y_train, y_test, pre = train_val_split_scaled(
        df,
        target_col=TARGET_COLUMN,
        test_size=test_size,
        random_state=random_state,
    )

    rf = train_random_forest(X_train, y_train, random_state=random_state)
    xgb_model = train_xgboost(X_train, y_train, random_state=random_state)

    m_rf = evaluate_binary_classifier(rf, X_test, y_test, name="Random Forest")
    m_xgb = evaluate_binary_classifier(xgb_model, X_test, y_test, name="XGBoost")

    fig_rf = plot_confusion_matrix(
        m_rf.confusion_matrix, title="Random Forest — Confusion Matrix"
    )
    fig_xgb = plot_confusion_matrix(
        m_xgb.confusion_matrix, title="XGBoost — Confusion Matrix"
    )

    return {
        "data_path": str(path),
        "preprocessor": pre,
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "model_rf": rf,
        "model_xgb": xgb_model,
        "metrics_rf": m_rf,
        "metrics_xgb": m_xgb,
        "fig_confusion_rf": fig_rf,
        "fig_confusion_xgb": fig_xgb,
    }


def run_training_from_dataframe(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Giống run_full_training_pipeline nhưng nhận DataFrame đã load (sau khi người dùng chọn file trong UI).
    """
    if TARGET_COLUMN not in df.columns:
        raise KeyError(f"Dataset thiếu cột nhãn: {TARGET_COLUMN}")

    X_train, X_test, y_train, y_test, pre = train_val_split_scaled(
        df,
        target_col=TARGET_COLUMN,
        test_size=test_size,
        random_state=random_state,
    )

    rf = train_random_forest(X_train, y_train, random_state=random_state)
    xgb_model = train_xgboost(X_train, y_train, random_state=random_state)

    m_rf = evaluate_binary_classifier(rf, X_test, y_test, name="Random Forest")
    m_xgb = evaluate_binary_classifier(xgb_model, X_test, y_test, name="XGBoost")

    fig_rf = plot_confusion_matrix(
        m_rf.confusion_matrix, title="Random Forest — Confusion Matrix"
    )
    fig_xgb = plot_confusion_matrix(
        m_xgb.confusion_matrix, title="XGBoost — Confusion Matrix"
    )

    return {
        "data_path": None,
        "dataframe": df,
        "preprocessor": pre,
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "model_rf": rf,
        "model_xgb": xgb_model,
        "metrics_rf": m_rf,
        "metrics_xgb": m_xgb,
        "fig_confusion_rf": fig_rf,
        "fig_confusion_xgb": fig_xgb,
    }


def save_training_bundle(
    pipeline_result: Dict[str, Any],
    output_path: Union[str, Path],
) -> Path:
    """
    Lưu preprocessor + hai mô hình + metrics ra file .joblib (không lưu figure Matplotlib).

    Dùng joblib để tương thích tốt với sklearn / numpy.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    bundle = {
        "preprocessor": pipeline_result["preprocessor"],
        "model_rf": pipeline_result["model_rf"],
        "model_xgb": pipeline_result["model_xgb"],
        "metrics_rf": pipeline_result["metrics_rf"],
        "metrics_xgb": pipeline_result["metrics_xgb"],
        "data_path": pipeline_result.get("data_path"),
    }
    joblib.dump(bundle, output_path)
    return output_path


def load_training_bundle(bundle_path: Union[str, Path]) -> Dict[str, Any]:
    """Đọc bundle đã lưu bằng save_training_bundle."""
    return joblib.load(bundle_path)


def predict_human_bot(
    preprocessor: FeaturePreprocessor,
    model: Any,
    feature_row: pd.DataFrame,
) -> Tuple[int, Optional[np.ndarray]]:
    """
    Dự đoán một mẫu: trả về nhãn 0/1 và xác suất lớp (nếu mô hình có predict_proba).
    """
    X = preprocessor.transform(feature_row)
    pred = int(model.predict(X)[0])
    proba: Optional[np.ndarray] = None
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(X)[0]
    return pred, proba


def print_metrics_report(m: ModelMetrics) -> None:
    """In báo cáo dạng text ra console (hữu ích khi chạy từ terminal)."""
    print(f"\n=== {m.name} ===")
    print(f"Accuracy  : {m.accuracy:.4f}")
    print(f"Precision : {m.precision:.4f}")
    print(f"Recall    : {m.recall:.4f}")
    print(f"F1-score  : {m.f1:.4f}")
    print("Confusion matrix:\n", m.confusion_matrix)


if __name__ == "__main__":
    # Chạy thử nhanh: python model_training.py
    out = run_full_training_pipeline()
    print_metrics_report(out["metrics_rf"])
    print_metrics_report(out["metrics_xgb"])
    # Giữ figure mở khi chạy script (tùy chọn)
    # plt.show()
