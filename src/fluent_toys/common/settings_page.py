"""Shared Fluent Settings interface (appearance + AI configuration)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget
from qfluentwidgets import (
    BodyLabel,
    ComboBoxSettingCard,
    ExpandLayout,
    InfoBar,
    InfoBarPosition,
    LineEdit,
    PasswordLineEdit,
    PrimaryPushButton,
    ScrollArea,
    SettingCard,
    SettingCardGroup,
    SwitchSettingCard,
    qconfig,
    setTheme,
)
from qfluentwidgets import FluentIcon as FIF

from .config import DEFAULT_AI_BASE_URL, DEFAULT_AI_MODEL, cfg, is_win11
from .signal_bus import signal_bus
from .style_sheet import StyleSheet


class LineEditSettingCard(SettingCard):
    """Setting card hosting a single-line text or password input."""

    def __init__(
        self,
        icon: FIF,
        title: str,
        content: str,
        placeholder: str,
        *,
        secret: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(icon, title, content, parent)
        self.line_edit: LineEdit | PasswordLineEdit = (
            PasswordLineEdit(self) if secret else LineEdit(self)
        )
        self.line_edit.setPlaceholderText(placeholder)
        self.line_edit.setFixedWidth(280)
        self.hBoxLayout.addWidget(self.line_edit, 0, Qt.AlignmentFlag.AlignRight)
        self.hBoxLayout.addSpacing(16)

    def text(self) -> str:
        return self.line_edit.text().strip()

    def set_text(self, value: str) -> None:
        self.line_edit.setText(value)


class SettingsPage(ScrollArea):
    """Shared application settings page for appearance and OpenAI-compatible AI config."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        show_ai_settings: bool = True,
    ) -> None:
        super().__init__(parent=parent)
        self._show_ai_settings = show_ai_settings
        self.scroll_widget = QWidget()
        self.expand_layout = ExpandLayout(self.scroll_widget)

        self.setting_label = QLabel("设置", self)
        self.setting_label.setObjectName("settingLabel")

        self._init_personalization_group()
        if self._show_ai_settings:
            self._init_ai_group()
        self._init_widget()

    def _init_personalization_group(self) -> None:
        self.personal_group = SettingCardGroup("个性化", self.scroll_widget)

        self.mica_card = SwitchSettingCard(
            FIF.TRANSPARENT,
            "云母效果 (Mica)",
            "在 Windows 11 上启用窗口半透明云母背景",
            cfg.mica_enabled,
            self.personal_group,
        )
        self.mica_card.setEnabled(is_win11())

        self.theme_card = ComboBoxSettingCard(
            cfg.themeMode,
            FIF.BRUSH,
            "应用主题",
            "切换浅色、深色或跟随系统主题",
            texts=["浅色", "深色", "跟随系统"],
            parent=self.personal_group,
        )
        self.zoom_card = ComboBoxSettingCard(
            cfg.dpi_scale,
            FIF.ZOOM,
            "界面缩放",
            "调整窗口与字体的 DPI 缩放比例（重启后生效）",
            texts=["100%", "125%", "150%", "175%", "200%", "跟随系统"],
            parent=self.personal_group,
        )

        self.personal_group.addSettingCard(self.mica_card)
        self.personal_group.addSettingCard(self.theme_card)
        self.personal_group.addSettingCard(self.zoom_card)

    def _init_ai_group(self) -> None:
        self.ai_group = SettingCardGroup("AI 接口配置（OpenAI 兼容）", self.scroll_widget)

        self.api_key_card = LineEditSettingCard(
            FIF.VPN,
            "API Key",
            "留空时将自动读取环境变量 DEEPSEEK_API_KEY / OPENAI_API_KEY",
            "sk-...",
            secret=True,
            parent=self.ai_group,
        )
        self.api_key_card.set_text(str(cfg.get(cfg.ai_api_key) or ""))

        self.base_url_card = LineEditSettingCard(
            FIF.GLOBE,
            "Base URL",
            "OpenAI 兼容接口地址，默认使用 DeepSeek",
            DEFAULT_AI_BASE_URL,
            parent=self.ai_group,
        )
        self.base_url_card.set_text(str(cfg.get(cfg.ai_base_url) or DEFAULT_AI_BASE_URL))

        self.model_card = LineEditSettingCard(
            FIF.ROBOT,
            "模型名称",
            "用于经济计算与 AI 写作助手的模型 ID（默认 DeepSeek Flash）",
            DEFAULT_AI_MODEL,
            parent=self.ai_group,
        )
        self.model_card.set_text(str(cfg.get(cfg.ai_model) or DEFAULT_AI_MODEL))

        self.ai_group.addSettingCard(self.api_key_card)
        self.ai_group.addSettingCard(self.base_url_card)
        self.ai_group.addSettingCard(self.model_card)

        self.ai_action_widget = QWidget(self.scroll_widget)
        action_layout = QHBoxLayout(self.ai_action_widget)
        action_layout.setContentsMargins(0, 0, 0, 0)
        self.ai_hint_label = BodyLabel(
            "配置保存在系统用户目录（不会写入代码仓库）。",
            self.ai_action_widget,
        )
        self.save_ai_button = PrimaryPushButton(FIF.SAVE, "保存 AI 配置", self.ai_action_widget)
        self.save_ai_button.clicked.connect(self._save_ai_config)
        action_layout.addWidget(self.ai_hint_label)
        action_layout.addStretch(1)
        action_layout.addWidget(self.save_ai_button)

    def _init_widget(self) -> None:
        self.setObjectName("settingInterface")
        self.scroll_widget.setObjectName("scrollWidget")

        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setViewportMargins(0, 88, 0, 20)
        self.setWidget(self.scroll_widget)
        self.setWidgetResizable(True)

        self.setting_label.move(36, 36)

        self.expand_layout.setSpacing(24)
        self.expand_layout.setContentsMargins(36, 10, 36, 20)
        self.expand_layout.addWidget(self.personal_group)
        if self._show_ai_settings:
            self.expand_layout.addWidget(self.ai_group)
            self.expand_layout.addWidget(self.ai_action_widget)

        StyleSheet.SETTING_INTERFACE.apply(self)

        cfg.appRestartSig.connect(self._show_restart_tooltip)
        cfg.themeChanged.connect(self._on_theme_changed)
        self.mica_card.checkedChanged.connect(signal_bus.mica_enable_changed)

    def _on_theme_changed(self, theme) -> None:
        setTheme(theme)
        StyleSheet.SETTING_INTERFACE.apply(self)

    def _save_ai_config(self) -> None:
        qconfig.set(cfg.ai_api_key, self.api_key_card.text())
        qconfig.set(
            cfg.ai_base_url,
            self.base_url_card.text() or DEFAULT_AI_BASE_URL,
        )
        qconfig.set(
            cfg.ai_model,
            self.model_card.text() or DEFAULT_AI_MODEL,
        )
        signal_bus.ai_config_changed.emit()
        InfoBar.success(
            title="已保存",
            content="AI 接口配置已更新并立即生效。",
            position=InfoBarPosition.TOP_RIGHT,
            duration=2000,
            parent=self,
        )

    def _show_restart_tooltip(self) -> None:
        InfoBar.success(
            title="设置已更新",
            content="重启应用程序后生效。",
            position=InfoBarPosition.TOP_RIGHT,
            duration=2000,
            parent=self,
        )
