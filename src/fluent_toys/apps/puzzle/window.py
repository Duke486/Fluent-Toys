"""Fluent Puzzle Game main window."""

from __future__ import annotations

import sys

from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import QApplication
from qfluentwidgets import FluentIcon as FIF
from qfluentwidgets import (
    MSFluentWindow,
    NavigationItemPosition,
    SplashScreen,
    setThemeColor,
)

from ...common.config import cfg, create_application
from ...common.paths import image_path
from ...common.settings_page import SettingsPage
from ...common.signal_bus import signal_bus
from ...components.about_page import AboutPage
from .puzzle_page import PuzzlePage


class PuzzleWindow(MSFluentWindow):
    """Main window hosting 3x3, 4x4, and 5x5 sliding puzzles."""

    def __init__(self) -> None:
        super().__init__()
        self._init_window()
        setThemeColor("#1e88e5")

        self.easy_page = PuzzlePage(3, "简单", "puzzleEasyInterface", self)
        self.normal_page = PuzzlePage(4, "普通", "puzzleNormalInterface", self)
        self.hard_page = PuzzlePage(5, "困难", "puzzleHardInterface", self)
        self.settings_page = SettingsPage(self, show_ai_settings=False)
        self.about_page = AboutPage(title="关于 Fluent 拼图游戏", parent=self)

        signal_bus.mica_enable_changed.connect(self.setMicaEffectEnabled)
        self._init_navigation()

    def _init_window(self) -> None:
        self.resize(840, 580)
        self.setMinimumSize(820, 560)
        self.setWindowIcon(QIcon(str(image_path("logo.ico"))))
        self.setWindowTitle("Fluent 拼图游戏")

        self.setCustomBackgroundColor(QColor(240, 244, 249), QColor(32, 32, 32))
        self.setMicaEffectEnabled(bool(cfg.get(cfg.mica_enabled)))

        self.splash_screen = SplashScreen(QIcon(str(image_path("logo.png"))), self)
        self.splash_screen.setIconSize(QSize(128, 128))
        self.splash_screen.raise_()

        screen = QApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            self.move(geo.center() - self.rect().center())

    def _init_navigation(self) -> None:
        self.addSubInterface(self.easy_page, FIF.APPLICATION, "简单")
        self.addSubInterface(self.normal_page, FIF.LAYOUT, "普通")
        self.addSubInterface(self.hard_page, FIF.CALORIES, "困难")

        self.addSubInterface(
            self.settings_page,
            FIF.SETTING,
            "设置",
            position=NavigationItemPosition.BOTTOM,
        )
        self.addSubInterface(
            self.about_page,
            FIF.INFO,
            "关于",
            position=NavigationItemPosition.BOTTOM,
        )
        self.splash_screen.finish()


def run() -> int:
    app = create_application(sys.argv)
    window = PuzzleWindow()
    window.show()
    return app.exec()
