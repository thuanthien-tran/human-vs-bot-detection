# -*- coding: utf-8 -*-
"""
Dashboard PyQt5: tải dữ liệu, huấn luyện mô hình, hiển thị metrics và dự đoán Human/Bot.
"""

from __future__ import annotations

import traceback
from pathlib import Path

# Phải đặt backend trước khi import pyplot (tránh xung đột khi nhúng vào Qt)
import matplotlib

matplotlib.use("Qt5Agg")

import numpy as np
import pandas as pd
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from data_loader import (
    CITY_COLUMN,
    TARGET_COLUMN,
    default_single_row_from_preprocessor,
    discover_dataset_path,
    eda_basic_report,
    label_int_to_name,
    load_raw_dataframe,
)
from model_training import (
    ModelMetrics,
    predict_human_bot,
    run_training_from_dataframe,
)
from ml_engine import analyze_uploaded_csv


class AnalysisResultDialog(QDialog):
    """Hiển thị kết quả phân tích CSV giống dashboard web."""

    def __init__(self, result: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._result = result
        self._rows = result.get("suspicious") or result.get("rows") or []

        self.setWindowTitle("Kết quả phân tích CSV")
        self.resize(1000, 720)

        root = QVBoxLayout(self)

        summary_box = QGroupBox("Tổng quan phân tích")
        summary_layout = QVBoxLayout(summary_box)
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setMinimumHeight(110)
        summary_layout.addWidget(self.summary_text)
        root.addWidget(summary_box)

        table_box = QGroupBox("Các dòng nghi vấn")
        table_layout = QVBoxLayout(table_box)
        self.table_rows = QTableWidget(0, 4)
        self.table_rows.setHorizontalHeaderLabels(
            ["Dòng", "Bot %", "Dự đoán", "Mức độ"]
        )
        self.table_rows.horizontalHeader().setStretchLastSection(True)
        self.table_rows.cellClicked.connect(self._on_pick_row)
        table_layout.addWidget(self.table_rows)
        root.addWidget(table_box, 1)

        detail_box = QGroupBox("Chi tiết dòng được chọn")
        detail_layout = QVBoxLayout(detail_box)
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        detail_layout.addWidget(self.detail_text)
        root.addWidget(detail_box, 1)

        self._fill_summary()
        self._fill_table()

    def _fill_summary(self) -> None:
        total_rows = self._result.get("total_rows", 0)
        bot_count = self._result.get("predicted_bot_count", 0)
        human_count = self._result.get("predicted_human_count", 0)
        model_label = self._result.get("model_label", "—")
        filename = self._result.get("filename", "—")
        threshold = self._result.get("suspicion_threshold", 0.7)

        lines = [
            f"Tệp phân tích: {filename}",
            f"Mô hình sử dụng: {model_label}",
            f"Tổng số dòng: {total_rows}",
            f"Số dòng dự đoán Bot: {bot_count}",
            f"Số dòng dự đoán Human: {human_count}",
            f"Ngưỡng kích hoạt giải thích chi tiết: {threshold:.0%}",
        ]
        self.summary_text.setPlainText("\n".join(lines))

    def _fill_table(self) -> None:
        self.table_rows.setRowCount(len(self._rows))
        for r, row in enumerate(self._rows):
            bot_prob = float(row.get("bot_probability", 0.0)) * 100.0
            self.table_rows.setItem(r, 0, QTableWidgetItem(str(row.get("row_index", r))))
            self.table_rows.setItem(r, 1, QTableWidgetItem(f"{bot_prob:.2f}%"))
            self.table_rows.setItem(
                r, 2, QTableWidgetItem(str(row.get("predicted_name", "—")))
            )
            self.table_rows.setItem(
                r, 3, QTableWidgetItem(str(row.get("danger_label", "—")))
            )

        if self._rows:
            self.table_rows.selectRow(0)
            self._show_row_detail(0)
        else:
            self.detail_text.setPlainText(
                "Không có dòng nào đạt ngưỡng nghi vấn trong tệp phân tích."
            )

    def _on_pick_row(self, row: int, _col: int) -> None:
        self._show_row_detail(row)

    def _show_row_detail(self, row_idx: int) -> None:
        if row_idx < 0 or row_idx >= len(self._rows):
            return
        row = self._rows[row_idx]

        lines = [
            f"Dòng dữ liệu: {row.get('row_index', row_idx)}",
            f"Xác suất Bot: {float(row.get('bot_probability', 0.0)):.2%}",
            f"Dự đoán: {row.get('predicted_name', '—')}",
            f"Mức độ nguy hiểm: {row.get('danger_label', '—')}",
            "",
            "Giải thích:",
            str(row.get("explanation", "Không có diễn giải.")),
        ]

        chart_pairs = row.get("chart_comparison") or []
        if chart_pairs:
            lines.extend(["", "Một số đặc trưng chênh lệch nổi bật:"])
            for item in chart_pairs[:6]:
                lines.append(
                    f"- {item.get('feature_label_vi', item.get('feature', ''))}: "
                    f"user={item.get('user', '—')} | human_mean={item.get('human_mean', '—')}"
                )

        self.detail_text.setPlainText("\n".join(lines))


class TrainWorker(QThread):
    """Chạy huấn luyện ở luồng riêng để không đơ giao diện."""

    finished_ok = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(self, df: pd.DataFrame, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._df = df.copy()

    def run(self) -> None:
        try:
            result = run_training_from_dataframe(self._df)
            self.finished_ok.emit(result)
        except Exception as e:
            self.failed.emit(f"{e}\n{traceback.format_exc()}")


class MainWindow(QWidget):
    """Cửa sổ chính Dashboard."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Human vs Bot — Phát hiện Bot Traffic")
        self.resize(1280, 900)

        self._df: pd.DataFrame | None = None
        self._data_path: str | None = None
        self._pipeline: dict | None = None
        self._predict_inputs: dict[str, QLineEdit] = {}
        self._train_worker: TrainWorker | None = None

        self._build_ui()
        self._apply_style()

    def _apply_style(self) -> None:
        """Giao diện tối giản, dễ đọc (nền sáng, accent xanh)."""
        self.setStyleSheet(
            """
            QWidget { font-size: 13px; }
            QGroupBox { font-weight: bold; border: 1px solid #c8d6e5; border-radius: 6px; margin-top: 8px; padding-top: 8px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
            QPushButton { background-color: #273c75; color: white; padding: 8px 14px; border-radius: 4px; }
            QPushButton:hover { background-color: #40739e; }
            QPushButton:disabled { background-color: #95a5a6; }
            QTextEdit { background: #f5f6fa; border: 1px solid #dcdde1; border-radius: 4px; }
            QTableWidget { gridline-color: #dcdde1; border: 1px solid #dcdde1; border-radius: 4px; }
            QLineEdit { padding: 4px 6px; border: 1px solid #bdc3c7; border-radius: 3px; }
            """
        )

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)

        splitter = QSplitter(Qt.Horizontal)
        left = QWidget()
        left_l = QVBoxLayout(left)

        # --- Nút điều khiển ---
        btn_row = QHBoxLayout()
        self.btn_load = QPushButton("Load Data")
        self.btn_train = QPushButton("Train Model")
        self.btn_train.setEnabled(False)
        self.btn_load.clicked.connect(self._on_load_data)
        self.btn_train.clicked.connect(self._on_train)
        btn_row.addWidget(self.btn_load)
        btn_row.addWidget(self.btn_train)
        left_l.addLayout(btn_row)

        # --- EDA ---
        grp_eda = QGroupBox("Phân tích dữ liệu (EDA)")
        eda_l = QVBoxLayout(grp_eda)
        self.eda_text = QTextEdit()
        self.eda_text.setReadOnly(True)
        self.eda_text.setMinimumHeight(140)
        self.eda_text.setPlaceholderText("Chưa có dữ liệu. Nhấn « Load Data »…")
        eda_l.addWidget(self.eda_text)
        left_l.addWidget(grp_eda)

        # --- Bảng metrics ---
        grp_metrics = QGroupBox("Kết quả đánh giá mô hình (tập test)")
        met_l = QVBoxLayout(grp_metrics)
        self.table_metrics = QTableWidget(0, 5)
        self.table_metrics.setHorizontalHeaderLabels(
            ["Mô hình", "Accuracy", "Precision", "Recall", "F1"]
        )
        self.table_metrics.horizontalHeader().setStretchLastSection(True)
        met_l.addWidget(self.table_metrics)
        left_l.addWidget(grp_metrics)

        # --- Dự đoán ---
        grp_pred = QGroupBox("Dự đoán User giả định")
        pred_outer = QVBoxLayout(grp_pred)

        row_model = QHBoxLayout()
        row_model.addWidget(QLabel("Chọn mô hình:"))
        self.combo_model = QComboBox()
        self.combo_model.addItems(["Random Forest", "XGBoost"])
        row_model.addWidget(self.combo_model)
        row_model.addStretch()
        pred_outer.addLayout(row_model)

        self.scroll_predict = QScrollArea()
        self.scroll_predict.setWidgetResizable(True)
        self.scroll_predict.setMinimumHeight(220)
        self._predict_container = QWidget()
        self._predict_layout = QGridLayout(self._predict_container)
        self.scroll_predict.setWidget(self._predict_container)
        pred_outer.addWidget(self.scroll_predict)

        action_row = QHBoxLayout()
        btn_pred = QPushButton("Predict — Human hay Bot?")
        btn_pred.clicked.connect(self._on_predict)
        self.btn_predict = btn_pred
        self.btn_predict.setEnabled(False)

        self.btn_analyze_csv = QPushButton("Phân tích CSV như web")
        self.btn_analyze_csv.clicked.connect(self._on_analyze_csv_file)

        action_row.addWidget(btn_pred)
        action_row.addWidget(self.btn_analyze_csv)
        pred_outer.addLayout(action_row)

        self.lbl_pred_result = QLabel("Kết quả: —")
        self.lbl_pred_result.setWordWrap(True)
        self.lbl_pred_result.setTextFormat(Qt.RichText)
        pred_outer.addWidget(self.lbl_pred_result)

        left_l.addWidget(grp_pred)

        # --- Biểu đồ bên phải ---
        right = QWidget()
        right_l = QVBoxLayout(right)

        grp_pie = QGroupBox("Tỷ lệ % Human / Bot trong dataset đã load")
        pie_l = QVBoxLayout(grp_pie)
        self.canvas_pie = FigureCanvas(Figure(figsize=(4.2, 3.2)))
        pie_l.addWidget(self.canvas_pie)
        right_l.addWidget(grp_pie)

        grp_cm = QGroupBox("Confusion Matrix (sau khi Train)")
        cm_l = QHBoxLayout(grp_cm)
        self.canvas_cm_rf = FigureCanvas(Figure(figsize=(4.0, 3.2)))
        self.canvas_cm_xgb = FigureCanvas(Figure(figsize=(4.0, 3.2)))
        cm_l.addWidget(self.canvas_cm_rf)
        cm_l.addWidget(self.canvas_cm_xgb)
        right_l.addWidget(grp_cm)

        grp_bar = QGroupBox("Xác suất dự đoán (Predict)")
        bar_l = QVBoxLayout(grp_bar)
        self.canvas_bar = FigureCanvas(Figure(figsize=(4.5, 2.4)))
        bar_l.addWidget(self.canvas_bar)
        right_l.addWidget(grp_bar)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 55)
        splitter.setStretchFactor(1, 45)
        root.addWidget(splitter)

    def _on_load_data(self) -> None:
        try:
            default_dir = str(discover_dataset_path().parent)
        except FileNotFoundError:
            default_dir = ""

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file dữ liệu",
            default_dir,
            "Data (*.csv *.xlsx *.xls);;All (*.*)",
        )
        if not path:
            return

        try:
            df = load_raw_dataframe(path)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi đọc file", str(e))
            return

        if TARGET_COLUMN not in df.columns:
            QMessageBox.warning(
                self,
                "Thiếu nhãn",
                f"File phải có cột « {TARGET_COLUMN} » (0=Human, 1=Bot).",
            )
            return

        self._df = df
        self._data_path = path
        self._pipeline = None
        self.btn_train.setEnabled(True)
        self.btn_predict.setEnabled(False)
        self._clear_predict_form()

        rep = eda_basic_report(df)
        lines = [
            f"Đường dẫn: {path}",
            f"Số dòng: {rep['so_dong']}, số cột: {rep['so_cot']}",
            f"Tổng giá trị thiếu (ô): {rep['tong_gia_tri_thieu']}",
        ]
        if "phan_bo_nhan" in rep:
            lines.append(f"Phân bố nhãn (0/1): {rep['phan_bo_nhan']}")
        if "ty_le_nhan" in rep:
            lines.append(f"Tỷ lệ nhãn: {rep['ty_le_nhan']}")
        self.eda_text.setPlainText("\n".join(lines))

        self._draw_dataset_pie(df)
        self._clear_metrics_table()
        self._clear_confusion_canvases()
        self._draw_empty_predict_bar()

    def _draw_dataset_pie(self, df: pd.DataFrame) -> None:
        """Biểu đồ tròn tỷ lệ Human/Bot trong toàn bộ file đã load."""
        fig = self.canvas_pie.figure
        fig.clear()
        ax = fig.add_subplot(111)
        if TARGET_COLUMN not in df.columns:
            ax.text(0.5, 0.5, "Không có cột target", ha="center")
            self.canvas_pie.draw()
            return
        vc = df[TARGET_COLUMN].value_counts().sort_index()
        labels = [f"Human ({vc.get(0, 0)})", f"Bot ({vc.get(1, 0)})"]
        sizes = [float(vc.get(0, 0)), float(vc.get(1, 0))]
        if sum(sizes) == 0:
            ax.text(0.5, 0.5, "Không có dữ liệu", ha="center")
        else:
            ax.pie(
                sizes,
                labels=labels,
                autopct="%1.1f%%",
                startangle=90,
                colors=["#44bd32", "#e84118"],
            )
            ax.axis("equal")
        fig.tight_layout()
        self.canvas_pie.draw()

    def _clear_metrics_table(self) -> None:
        self.table_metrics.setRowCount(0)

    def _fill_metrics_table(self, m_rf: ModelMetrics, m_xgb: ModelMetrics) -> None:
        self.table_metrics.setRowCount(2)
        for r, m in enumerate((m_rf, m_xgb)):
            self.table_metrics.setItem(r, 0, QTableWidgetItem(m.name))
            self.table_metrics.setItem(
                r, 1, QTableWidgetItem(f"{m.accuracy:.4f}")
            )
            self.table_metrics.setItem(
                r, 2, QTableWidgetItem(f"{m.precision:.4f}")
            )
            self.table_metrics.setItem(r, 3, QTableWidgetItem(f"{m.recall:.4f}"))
            self.table_metrics.setItem(r, 4, QTableWidgetItem(f"{m.f1:.4f}"))

    def _clear_confusion_canvases(self) -> None:
        for c in (self.canvas_cm_rf, self.canvas_cm_xgb):
            fig = c.figure
            fig.clear()
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, "Chưa train", ha="center", va="center")
            ax.axis("off")
            fig.tight_layout()
            c.draw()

    def _embed_figure(self, canvas: FigureCanvas, fig: Figure) -> None:
        """Gắn figure đã vẽ (confusion matrix) vào canvas Qt."""
        canvas.figure = fig
        fig.canvas = canvas
        canvas.draw()

    def _on_train(self) -> None:
        if self._df is None:
            QMessageBox.information(self, "Thông báo", "Hãy Load Data trước.")
            return

        self.btn_train.setEnabled(False)
        self.btn_load.setEnabled(False)
        self._train_worker = TrainWorker(self._df, self)
        self._train_worker.finished_ok.connect(self._on_train_done)
        self._train_worker.failed.connect(self._on_train_failed)
        self._train_worker.start()

    def _on_train_done(self, result: dict) -> None:
        self._pipeline = result
        self.btn_train.setEnabled(True)
        self.btn_load.setEnabled(True)
        self.btn_predict.setEnabled(True)

        m_rf = result["metrics_rf"]
        m_xgb = result["metrics_xgb"]
        self._fill_metrics_table(m_rf, m_xgb)

        self._embed_figure(self.canvas_cm_rf, result["fig_confusion_rf"])
        self._embed_figure(self.canvas_cm_xgb, result["fig_confusion_xgb"])

        pre = result["preprocessor"]
        self._build_predict_form(pre)

    def _on_train_failed(self, msg: str) -> None:
        self.btn_train.setEnabled(True)
        self.btn_load.setEnabled(True)
        QMessageBox.critical(self, "Huấn luyện thất bại", msg)

    def _clear_predict_form(self) -> None:
        while self._predict_layout.count():
            item = self._predict_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._predict_inputs.clear()

    def _build_predict_form(self, preprocessor) -> None:
        """Tạo ô nhập theo từng đặc trưng (mặc định = median train + Unknown)."""
        self._clear_predict_form()
        default_row = default_single_row_from_preprocessor(preprocessor).iloc[0]
        cols = preprocessor.feature_columns_
        if cols is None:
            return

        for i, col in enumerate(cols):
            lab = QLabel(col)
            lab.setMinimumWidth(180)
            edit = QLineEdit(str(default_row[col]))
            edit.setToolTip("Để trống sẽ dùng giá trị mặc định (median / Unknown).")
            self._predict_inputs[col] = edit
            self._predict_layout.addWidget(lab, i, 0)
            self._predict_layout.addWidget(edit, i, 1)
        self._predict_layout.setColumnStretch(1, 1)

    def _parse_feature_row(self) -> pd.DataFrame:
        """Đọc form -> một dòng DataFrame đúng thứ tự cột."""
        if self._pipeline is None:
            raise RuntimeError("Chưa có mô hình.")

        pre = self._pipeline["preprocessor"]
        cols = pre.feature_columns_
        if cols is None:
            raise RuntimeError("Preprocessor không có danh sách cột.")

        default_row = default_single_row_from_preprocessor(pre).iloc[0]
        data: dict = {}
        for c in cols:
            edit = self._predict_inputs.get(c)
            text = edit.text().strip() if edit else ""
            if text == "":
                data[c] = default_row[c]
            elif c == CITY_COLUMN:
                data[c] = text
            else:
                try:
                    data[c] = float(text)
                except ValueError:
                    data[c] = text
        return pd.DataFrame([data])

    def _on_predict(self) -> None:
        if self._pipeline is None:
            QMessageBox.information(self, "Thông báo", "Hãy Train Model trước.")
            return

        pre = self._pipeline["preprocessor"]
        name = self.combo_model.currentText()
        model = (
            self._pipeline["model_rf"]
            if name == "Random Forest"
            else self._pipeline["model_xgb"]
        )

        try:
            row = self._parse_feature_row()
            pred, proba = predict_human_bot(pre, model, row)
        except Exception as e:
            QMessageBox.critical(self, "Predict lỗi", str(e))
            return

        label_name = label_int_to_name(pred)
        self.lbl_pred_result.setText(
            f"<b>Kết quả: {label_name}</b> (nhãn số {pred}). Mô hình: {name}."
        )

        if proba is not None and len(proba) >= 2:
            self._draw_predict_bar(float(proba[0]), float(proba[1]))
        else:
            self._draw_empty_predict_bar()

    def _draw_predict_bar(self, p_human: float, p_bot: float) -> None:
        fig = self.canvas_bar.figure
        fig.clear()
        ax = fig.add_subplot(111)
        ax.barh(
            ["Human", "Bot"],
            [p_human, p_bot],
            color=["#44bd32", "#e84118"],
        )
        ax.set_xlim(0, 1)
        ax.set_xlabel("Xác suất")
        ax.set_title("Xác suất lớp (predict_proba)")
        for i, v in enumerate([p_human, p_bot]):
            ax.text(v + 0.02, i, f"{v:.2%}", va="center")
        fig.tight_layout()
        self.canvas_bar.draw()

    def _draw_empty_predict_bar(self) -> None:
        fig = self.canvas_bar.figure
        fig.clear()
        ax = fig.add_subplot(111)
        ax.text(0.5, 0.5, "Chưa có dự đoán", ha="center", va="center")
        ax.axis("off")
        fig.tight_layout()
        self.canvas_bar.draw()

    def _on_analyze_csv_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file CSV để phân tích",
            "",
            "CSV (*.csv)",
        )
        if not path:
            return

        model_name = self.combo_model.currentText()
        model_key = "rf" if model_name == "Random Forest" else "xgb"

        try:
            content = Path(path).read_bytes()
            result = analyze_uploaded_csv(content, Path(path).name, model_key=model_key)
        except Exception as e:
            QMessageBox.critical(self, "Phân tích thất bại", str(e))
            return

        dlg = AnalysisResultDialog(result, self)
        dlg.exec_()


def main() -> None:
    import sys

    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
