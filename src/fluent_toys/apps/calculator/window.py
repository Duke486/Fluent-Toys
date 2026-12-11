"""Fluent Calculator main window."""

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
from .ai_econ_page import AIEconomicPage
from .base_page import BaseConversionPage
from .calculator_page import CalculatorPage
from .conversion_page import UnitConversionPage


class CalculatorWindow(MSFluentWindow):
    """Main window for the Fluent Calculator application."""

    def __init__(self) -> None:
        super().__init__()
        self._init_window()
        setThemeColor("#1e88e5")

        self.calculator_page = CalculatorPage(self)
        self.conversion_page = UnitConversionPage(self)
        self.base_page = BaseConversionPage(self)
        self.ai_page = AIEconomicPage(self)
        self.settings_page = SettingsPage(self)
        self.about_page = AboutPage(title="关于 Fluent 计算器", parent=self)

        signal_bus.mica_enable_changed.connect(self.setMicaEffectEnabled)
        self._init_navigation()

    def _init_window(self) -> None:
        self.resize(780, 560)
        self.setMinimumSize(680, 480)
        self.setWindowIcon(QIcon(str(image_path("logo.ico"))))
        self.setWindowTitle("Fluent 计算器")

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
        self.addSubInterface(self.calculator_page, FIF.DEVELOPER_TOOLS, "标准")
        self.addSubInterface(self.conversion_page, FIF.SPEED_HIGH, "换算")
        self.addSubInterface(self.base_page, FIF.CODE, "进制")
        self.addSubInterface(self.ai_page, FIF.IOT, "AI经济")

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

    def closeEvent(self, event) -> None:
        self.ai_page.shutdown_worker()
        super().closeEvent(event)


def run() -> int:
    app = create_application(sys.argv)
    window = CalculatorWindow()
    window.show()
    return app.exec()
