"""
Creatore di Parti — Symphony Orchestra Part Builder
Desktop Application Entry Point (PyQt6 + PyMuPDF)
"""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> None:
    if getattr(sys, "frozen", False):
        app_dir = Path(sys.executable).resolve().parent
        resource_dir = Path(getattr(sys, "_MEIPASS", app_dir))
    else:
        app_dir = Path(__file__).resolve().parent
        resource_dir = app_dir

    app = QApplication(sys.argv)
    app.setApplicationName("Creatore di Parti")

    window = MainWindow(app_dir=app_dir, resource_dir=resource_dir)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
