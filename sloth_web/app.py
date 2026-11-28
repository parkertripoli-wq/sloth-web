"""Application bootstrap — entry point for the refactored package."""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from sloth_web.browser import Browser


class SlothWebApplication:
    """Thin bootstrap wrapper around the Browser window."""

    def __init__(self) -> None:
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("Sloth Web")
        self.app.setOrganizationName("SlothWeb")
        self.window = Browser()

    def run(self) -> int:
        self.window.showMaximized()
        self.window.show()
        return self.app.exec()
