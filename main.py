# -*- coding: utf-8 -*-
"""
Điểm vào chương trình: Dashboard Human vs Bot.

Chạy: python main.py
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Qt5Agg")

import sys

from PyQt5.QtWidgets import QApplication

from app_ui import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
