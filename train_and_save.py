# -*- coding: utf-8 -*-
"""
Huấn luyện đầy đủ trên dataset mặc định và lưu mô hình vào thư mục models/.

Chạy: python train_and_save.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data_loader import (
    TARGET_COLUMN,
    discover_dataset_path,
    eda_basic_report,
    get_project_root,
    load_raw_dataframe,
)
from model_training import (
    print_metrics_report,
    run_full_training_pipeline,
    save_training_bundle,
)


def save_bao_cao_hinh_anh_va_txt(
    result: dict,
    df: pd.DataFrame,
    report_dir: Path,
) -> list[Path]:
    """
    Luu hinh anh bao cao (PNG) + file text sau khi train.

    - confusion_matrix_random_forest.png
    - confusion_matrix_xgboost.png
    - so_sanh_chi_so_mo_hinh.png  (cot Accuracy/Precision/Recall/F1)
    - phan_bo_nhan_dataset.png    (pie Human/Bot)
    - bao_cao_ket_qua_train.txt
    """
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # Confusion matrix (tu pipeline da ve san)
    fig_rf = result["fig_confusion_rf"]
    p1 = report_dir / "confusion_matrix_random_forest.png"
    fig_rf.savefig(p1, dpi=150, bbox_inches="tight")
    plt.close(fig_rf)
    saved.append(p1)

    fig_xgb = result["fig_confusion_xgb"]
    p2 = report_dir / "confusion_matrix_xgboost.png"
    fig_xgb.savefig(p2, dpi=150, bbox_inches="tight")
    plt.close(fig_xgb)
    saved.append(p2)

    # Bieu do cot: so sanh RF vs XGBoost
    mrf = result["metrics_rf"]
    mxgb = result["metrics_xgb"]
    ten_chi_so = ["Accuracy", "Precision", "Recall", "F1"]
    rf_vals = [mrf.accuracy, mrf.precision, mrf.recall, mrf.f1]
    xgb_vals = [mxgb.accuracy, mxgb.precision, mxgb.recall, mxgb.f1]
    x = np.arange(len(ten_chi_so))
    w = 0.35
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(x - w / 2, rf_vals, w, label="Random Forest", color="#273c75")
    ax.bar(x + w / 2, xgb_vals, w, label="XGBoost", color="#44bd32")
    ax.set_xticks(x)
    ax.set_xticklabels(ten_chi_so)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Gia tri")
    ax.set_title("So sanh chi so danh gia (tap test 20%)")
    ax.legend()
    fig.tight_layout()
    p3 = report_dir / "so_sanh_chi_so_mo_hinh.png"
    fig.savefig(p3, dpi=150, bbox_inches="tight")
    plt.close(fig)
    saved.append(p3)

    # Pie: phan bo nhan trong toan bo dataset
    if TARGET_COLUMN in df.columns:
        vc = df[TARGET_COLUMN].value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(5.5, 5))
        ax.pie(
            [float(vc.get(0, 0)), float(vc.get(1, 0))],
            labels=["Human (0)", "Bot (1)"],
            autopct="%1.1f%%",
            startangle=90,
            colors=["#44bd32", "#e84118"],
        )
        ax.axis("equal")
        ax.set_title("Ty le Human / Bot trong dataset")
        fig.tight_layout()
        p4 = report_dir / "phan_bo_nhan_dataset.png"
        fig.savefig(p4, dpi=150, bbox_inches="tight")
        plt.close(fig)
        saved.append(p4)

    # File text tom tat
    txt_lines = [
        "BAO CAO KET QUA TRAIN — Human vs Bot",
        "",
        f"Random Forest: Accuracy={mrf.accuracy:.4f}, Precision={mrf.precision:.4f}, Recall={mrf.recall:.4f}, F1={mrf.f1:.4f}",
        f"XGBoost      : Accuracy={mxgb.accuracy:.4f}, Precision={mxgb.precision:.4f}, Recall={mxgb.recall:.4f}, F1={mxgb.f1:.4f}",
        "",
        "Confusion matrix RF:",
        str(mrf.confusion_matrix),
        "",
        "Confusion matrix XGB:",
        str(mxgb.confusion_matrix),
        "",
        "Cac file hinh (.png) nam cung thu muc voi file nay.",
    ]
    p5 = report_dir / "bao_cao_ket_qua_train.txt"
    p5.write_text("\n".join(txt_lines), encoding="utf-8")
    saved.append(p5)

    return saved


def main() -> None:
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    root = get_project_root()
    out_dir = root / "models"
    bundle_file = out_dir / "human_bot_bundle.joblib"

    # --- Bang du lieu & EDA ---
    data_path = discover_dataset_path()
    df = load_raw_dataframe(data_path)
    print("=" * 72)
    print("DUONG DAN DATASET:", data_path.resolve())
    print("KICH THUOC:", df.shape[0], "dong x", df.shape[1], "cot")
    print("=" * 72)
    eda = eda_basic_report(df)
    print("\n[EDA] Phan bo nhan target:", eda.get("phan_bo_nhan", {}))
    print("[EDA] Ty le nhan:", {k: round(v, 4) for k, v in eda.get("ty_le_nhan", {}).items()})
    print("[EDA] Tong o thieu:", eda.get("tong_gia_tri_thieu", 0))

    print("\n" + "=" * 72)
    print("5 DONG DAU (20 cot dau + cot target neu co)")
    print("=" * 72)
    cols_show = list(df.columns[:20])
    if TARGET_COLUMN in df.columns and TARGET_COLUMN not in cols_show:
        cols_show = list(dict.fromkeys(cols_show + [TARGET_COLUMN]))
    sub = df.loc[:, [c for c in cols_show if c in df.columns]].head(5)
    with pd.option_context("display.max_columns", None, "display.width", 200, "display.max_colwidth", 12):
        print(sub.to_string())

    print("\n" + "=" * 72)
    print("Training Random Forest + XGBoost, vui long doi...")
    print("=" * 72)
    result = run_full_training_pipeline()

    path = save_training_bundle(result, bundle_file)
    print(f"\nDa luu model tai: {path.resolve()}\n")

    # --- Hinh anh + file bao cao (PNG, TXT) ---
    report_dir = out_dir / "reports"
    saved_files = save_bao_cao_hinh_anh_va_txt(result, df, report_dir)
    print("=" * 72)
    print("BAO CAO HINH ANH & TEXT (mo bang Explorer / xem anh PNG)")
    print("Thu muc:", report_dir.resolve())
    for f in saved_files:
        print("  -", f.name)
    print("=" * 72 + "\n")

    # --- Bang ket qua mo hinh (tom tat) ---
    mrf = result["metrics_rf"]
    mxgb = result["metrics_xgb"]
    bang = pd.DataFrame(
        [
            {
                "Mo hinh": mrf.name,
                "Accuracy": round(mrf.accuracy, 4),
                "Precision": round(mrf.precision, 4),
                "Recall": round(mrf.recall, 4),
                "F1": round(mrf.f1, 4),
            },
            {
                "Mo hinh": mxgb.name,
                "Accuracy": round(mxgb.accuracy, 4),
                "Precision": round(mxgb.precision, 4),
                "Recall": round(mxgb.recall, 4),
                "F1": round(mxgb.f1, 4),
            },
        ]
    )
    print("=" * 72)
    print("BANG KET QUA DANH GIA (tap test 20%)")
    print("=" * 72)
    print(bang.to_string(index=False))

    print("\n" + "=" * 72)
    print("CONFUSION MATRIX (Random Forest)")
    print("=" * 72)
    print(pd.DataFrame(mrf.confusion_matrix, index=["Thuc Human", "Thuc Bot"], columns=["Du Human", "Du Bot"]))
    print("\n" + "=" * 72)
    print("CONFUSION MATRIX (XGBoost)")
    print("=" * 72)
    print(pd.DataFrame(mxgb.confusion_matrix, index=["Thuc Human", "Thuc Bot"], columns=["Du Human", "Du Bot"]))

    print("\n" + "=" * 72)
    print("CHI TIET (text)")
    print("=" * 72)
    print_metrics_report(result["metrics_rf"])
    print_metrics_report(result["metrics_xgb"])


if __name__ == "__main__":
    main()
