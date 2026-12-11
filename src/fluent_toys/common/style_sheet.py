"""Disk-backed Fluent style sheet loader."""

from __future__ import annotations

from enum import Enum

from qfluentwidgets import StyleSheetBase, Theme, isDarkTheme

from .paths import qss_path


class StyleSheet(StyleSheetBase, Enum):
    """Application QSS resources resolved dynamically by active theme."""

    SETTING_INTERFACE = "setting_interface"
    LINK_CARD = "link_card"
    HOME_INTERFACE = "home_interface"

    def path(self, theme: Theme = Theme.AUTO) -> str:
        if theme == Theme.AUTO:
            theme_dir = "dark" if isDarkTheme() else "light"
        else:
            theme_dir = theme.value.lower()
        return str(qss_path(theme_dir, self.value))
