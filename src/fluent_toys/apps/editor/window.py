"""Shizuku Text Editor main window."""

from __future__ import annotations

import sys

from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import QApplication
from qfluentwidgets import FluentIcon as FIF
from qfluentwidgets import (
    FluentWindow,
    InfoBar,
    InfoBarPosition,
    NavigationItemPosition,
    SplashScreen,
    setThemeColor,
)

from ...common.config import cfg, create_application
from ...common.paths import image_path
from ...common.settings_page import SettingsPage
from ...common.signal_bus import signal_bus
from ...components.about_page import AboutPage
from .ai_chat_page import AIChatPage
from .editor_page import MultiTextEditorPage
from .start_page import StartPage


class EditorWindow(FluentWindow):
    """Main window for Shizuku Multi-Document Text Editor."""

    def __init__(self) -> None:
        super().__init__()
        self._init_window()
        setThemeColor("#28afe9")

        self.start_page = StartPage(self)
        self.editor_page = MultiTextEditorPage(self)
        self.ai_chat_page = AIChatPage(self)
        self.settings_page = SettingsPage(self)
        self.about_page = AboutPage(title="关于 Shizuku Editor", parent=self)

        self._init_navigation()
        self._connect_signals()

    def _init_window(self) -> None:
        self.resize(1180, 800)
        self.setMinimumSize(820, 600)
        self.navigationInterface.setExpandWidth(220)
        self.setWindowIcon(QIcon(str(image_path("editor_logo.png"))))
        self.setWindowTitle("Shizuku Editor")

        self.setCustomBackgroundColor(QColor(240, 244, 249), QColor(32, 32, 32))
        self.setMicaEffectEnabled(bool(cfg.get(cfg.mica_enabled)))

        self.splash_screen = SplashScreen(QIcon(str(image_path("editor_logo.png"))), self)
        self.splash_screen.setIconSize(QSize(128, 128))
        self.splash_screen.raise_()

        screen = QApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            self.move(geo.center() - self.rect().center())

    def _init_navigation(self) -> None:
        self.addSubInterface(self.start_page, FIF.HOME, "开始")
        self.addSubInterface(self.editor_page, FIF.EDIT, "编辑器")
        self.addSubInterface(self.ai_chat_page, FIF.ROBOT, "AI 助手")

        self.addSubInterface(
            self.about_page,
            FIF.INFO,
            "关于",
            position=NavigationItemPosition.BOTTOM,
        )
        self.addSubInterface(
            self.settings_page,
            FIF.SETTING,
            "设置",
            position=NavigationItemPosition.BOTTOM,
        )
        self.splash_screen.finish()

    def _connect_signals(self) -> None:
        signal_bus.mica_enable_changed.connect(self.setMicaEffectEnabled)
        self.start_page.create_requested.connect(self._create_new_document)
        self.start_page.open_requested.connect(self._open_existing_document)
        self.ai_chat_page.insert_to_editor_requested.connect(self._insert_from_canvas)

    def _create_new_document(self, title: str) -> None:
        self.editor_page.add_new_tab(title=title or None, reuse_blank=True)
        self.switchTo(self.editor_page)

    def _open_existing_document(self) -> None:
        if self.editor_page.open_file():
            self.switchTo(self.editor_page)

    def _insert_from_canvas(self, text: str) -> None:
        self.editor_page.insert_text(text)
        self.switchTo(self.editor_page)
        InfoBar.success(
            title="已插入文档",
            content="画布内容已插入当前编辑标签页。",
            position=InfoBarPosition.TOP_RIGHT,
            duration=1800,
            parent=self.editor_page,
        )

    def closeEvent(self, event) -> None:
        if not self.editor_page.confirm_close_all():
            event.ignore()
            return
        self.editor_page.shutdown_worker()
        self.ai_chat_page.shutdown_worker()
        super().closeEvent(event)


def run() -> int:
    app = create_application(sys.argv)
    window = EditorWindow()
    window.show()
    return app.exec()
