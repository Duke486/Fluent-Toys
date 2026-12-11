"""Unified Fluent-Toys launcher hub window."""

from __future__ import annotations

import sys
from collections.abc import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import QApplication, QGridLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel,
    CardWidget,
    IconWidget,
    MSFluentWindow,
    NavigationItemPosition,
    PrimaryPushButton,
    SplashScreen,
    SubtitleLabel,
    TitleLabel,
    setThemeColor,
)
from qfluentwidgets import FluentIcon as FIF

from ..common.config import cfg, create_application
from ..common.paths import image_path
from ..common.settings_page import SettingsPage
from ..common.signal_bus import signal_bus
from ..components.about_page import AboutPage
from .calculator.window import CalculatorWindow
from .editor.window import EditorWindow
from .puzzle.window import PuzzleWindow


class AppLaunchCard(CardWidget):
    """Fluent card that launches one of the Fluent-Toys sub-applications."""

    def __init__(
        self,
        icon: FIF,
        title: str,
        description: str,
        on_launch: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setMinimumHeight(200)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        icon_widget = IconWidget(icon, self)
        icon_widget.setFixedSize(40, 40)
        layout.addWidget(icon_widget)

        layout.addWidget(SubtitleLabel(title, self))

        desc_label = BodyLabel(description, self)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)

        layout.addStretch(1)

        launch_btn = PrimaryPushButton(FIF.PLAY, "打开应用", self)
        launch_btn.clicked.connect(lambda _checked=False: on_launch())
        layout.addWidget(launch_btn, 0, Qt.AlignmentFlag.AlignLeft)


class HubHomePage(QWidget):
    """Home grid displaying all Fluent-Toys utilities."""

    def __init__(self, launcher: Callable[[str], None], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("hubHomeInterface")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        layout.addWidget(TitleLabel("Fluent-Toys 工具集", self))
        subtitle = BodyLabel(
            "基于 PySide6 与 PySide6-Fluent-Widgets 重构的现代化桌面工具合集。",
            self,
        )
        layout.addWidget(subtitle)

        grid = QGridLayout()
        grid.setSpacing(16)

        apps = [
            (
                FIF.DEVELOPER_TOOLS,
                "Fluent 计算器",
                "安全表达式求值、8 大类完整单位换算、多进制/Base64 转换与异步 AI 经济计算。",
                "calculator",
            ),
            (
                FIF.LAYOUT,
                "Fluent 拼图游戏",
                "支持 3×3 / 4×4 / 5×5 难度、内置原创无版权插画与自定义图片、计时计步与键盘操作。",
                "puzzle",
            ),
            (
                FIF.EDIT,
                "Shizuku Editor",
                "多标签富文本/纯文本编辑器，支持查找导航、自动编码识别与异步 AI 写作助手和画布。",
                "editor",
            ),
        ]

        for col, (icon, title, desc, key) in enumerate(apps):
            card = AppLaunchCard(
                icon,
                title,
                desc,
                on_launch=lambda k=key: launcher(k),
                parent=self,
            )
            grid.addWidget(card, 0, col)

        layout.addLayout(grid)
        layout.addStretch(1)


class LauncherWindow(MSFluentWindow):
    """Unified launcher managing child sub-application windows."""

    def __init__(self) -> None:
        super().__init__()
        self._children: dict[str, QWidget] = {}
        self._init_window()
        setThemeColor("#1e88e5")

        self.home_page = HubHomePage(self.open_app, self)
        self.settings_page = SettingsPage(self)
        self.about_page = AboutPage(title="关于 Fluent-Toys", parent=self)

        signal_bus.mica_enable_changed.connect(self.setMicaEffectEnabled)
        self._init_navigation()

    def _init_window(self) -> None:
        self.resize(900, 520)
        self.setMinimumSize(780, 460)
        self.setWindowIcon(QIcon(str(image_path("logo.ico"))))
        self.setWindowTitle("Fluent-Toys")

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
        self.addSubInterface(self.home_page, FIF.HOME, "应用")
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

    def open_app(self, app_key: str) -> QWidget:
        """Open or focus the requested sub-application window."""
        existing = self._children.get(app_key)
        if existing is not None and existing.isVisible():
            existing.raise_()
            existing.activateWindow()
            return existing

        factories: dict[str, Callable[[], QWidget]] = {
            "calculator": CalculatorWindow,
            "puzzle": PuzzleWindow,
            "editor": EditorWindow,
        }
        factory = factories[app_key]
        win = factory()
        win.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        win.destroyed.connect(lambda _obj=None, k=app_key: self._children.pop(k, None))
        self._children[app_key] = win
        win.show()
        return win


def run() -> int:
    app = create_application(sys.argv)
    window = LauncherWindow()
    window.show()
    return app.exec()
