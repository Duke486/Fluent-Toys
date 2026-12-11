"""Application configuration and Qt bootstrap helpers."""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from qfluentwidgets import (
    BoolValidator,
    ConfigItem,
    FluentTranslator,
    OptionsConfigItem,
    OptionsValidator,
    QConfig,
    Theme,
    qconfig,
    setTheme,
)

from .paths import config_file_path


def is_win11() -> bool:
    """Return True when running on Windows 11 (build >= 22000)."""
    return sys.platform == "win32" and sys.getwindowsversion().build >= 22000


DEFAULT_AI_BASE_URL = "https://api.deepseek.com"
DEFAULT_AI_MODEL = "deepseek-flash"


class AppConfig(QConfig):
    """Persistent user configuration for Fluent-Toys."""

    mica_enabled = ConfigItem("MainWindow", "MicaEnabled", is_win11(), BoolValidator())
    dpi_scale = OptionsConfigItem(
        "MainWindow",
        "DpiScale",
        "Auto",
        OptionsValidator([1, 1.25, 1.5, 1.75, 2, "Auto"]),
        restart=True,
    )

    ai_api_key = ConfigItem("AI", "ApiKey", "")
    ai_base_url = ConfigItem("AI", "BaseUrl", DEFAULT_AI_BASE_URL)
    ai_model = ConfigItem("AI", "Model", DEFAULT_AI_MODEL)

    def effective_api_key(self) -> str:
        """Resolve API key from saved settings, falling back to environment variables."""
        configured = str(self.get(self.ai_api_key) or "").strip()
        if configured:
            return configured
        for env_name in ("FLUENT_TOYS_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY"):
            value = os.environ.get(env_name, "").strip()
            if value:
                return value
        return ""

    def effective_base_url(self) -> str:
        """Resolve OpenAI-compatible API base URL."""
        configured = str(self.get(self.ai_base_url) or "").strip()
        if configured:
            return configured
        return os.environ.get("OPENAI_BASE_URL", DEFAULT_AI_BASE_URL).strip()

    def effective_model(self) -> str:
        """Resolve chat completion model name."""
        configured = str(self.get(self.ai_model) or "").strip()
        if configured:
            return configured
        return os.environ.get("OPENAI_MODEL", DEFAULT_AI_MODEL).strip()


cfg = AppConfig()
cfg.themeMode.value = Theme.AUTO
qconfig.load(str(config_file_path()), cfg)


def create_application(argv: Sequence[str] | None = None) -> QApplication:
    """Create or reuse a QApplication with proper High-DPI and Fluent theme settings."""
    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing

    dpi_scale = cfg.get(cfg.dpi_scale)
    if dpi_scale != "Auto":
        os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"
        os.environ["QT_SCALE_FACTOR"] = str(dpi_scale)
    else:
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )

    app = QApplication(list(argv) if argv is not None else sys.argv)
    app.setAttribute(Qt.ApplicationAttribute.AA_DontCreateNativeWidgetSiblings)

    translator = FluentTranslator()
    app.installTranslator(translator)
    # Keep a reference on the application instance so GC doesn't collect it.
    app._fluent_translator = translator  # type: ignore[attr-defined]

    setTheme(cfg.get(cfg.themeMode))
    return app
