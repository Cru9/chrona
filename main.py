"""Entry point for Chrona desktop study timer."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from chrona_timer import __app_name__, __version__
from chrona_timer.single_instance import SingleInstanceGuard
from chrona_timer.ui.main_window import ChronaWindow


def _configure_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "chrona.study.timer.desktop.1"
            )
        except Exception:
            pass


def main() -> int:
    guard = SingleInstanceGuard()
    if not guard.acquire():
        guard.notify_existing()
        return 0

    try:
        _configure_windows_app_id()
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )

        app = QApplication(sys.argv)
        app.setApplicationName(__app_name__)
        app.setApplicationVersion(__version__)
        app.setQuitOnLastWindowClosed(False)

        window = ChronaWindow()
        window.show()
        return app.exec()
    finally:
        guard.release()


if __name__ == "__main__":
    raise SystemExit(main())
