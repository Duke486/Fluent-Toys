"""Clickable Fluent link cards for About and Hub pages."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget
from qfluentwidgets import FluentIcon, FluentIconBase, IconWidget, SingleDirectionScrollArea

from ..common.config import cfg
from ..common.style_sheet import StyleSheet


class LinkCard(QFrame):
    """Fluent card linking to an external URL."""

    def __init__(
        self,
        icon: FluentIconBase | QIcon | str,
        title: str,
        content: str,
        url: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent=parent)
        self.url = QUrl(url)
        self.setFixedSize(212, 220)

        self.icon_widget = IconWidget(icon, self)
        self.title_label = QLabel(title, self)
        self.content_label = QLabel(content, self)
        self.url_widget = IconWidget(FluentIcon.LINK, self)

        self._init_widget()

    def _init_widget(self) -> None:
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.icon_widget.setFixedSize(48, 48)
        self.url_widget.setFixedSize(16, 16)

        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(22, 24, 22, 20)
        layout.addWidget(self.icon_widget)
        layout.addSpacing(18)
        layout.addWidget(self.title_label)
        layout.addSpacing(8)
        layout.addWidget(self.content_label)
        layout.addStretch(1)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

        self.url_widget.move(180, 188)
        self.title_label.setObjectName("titleLabel")
        self.content_label.setObjectName("contentLabel")
        self.content_label.setWordWrap(True)
        self.content_label.setFixedWidth(168)

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            QDesktopServices.openUrl(self.url)


class LinkCardView(SingleDirectionScrollArea):
    """Horizontal scrollable strip of LinkCard items."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.Orientation.Horizontal)
        self.view = QWidget(self)
        self.h_layout = QHBoxLayout(self.view)
        self.h_layout.setContentsMargins(36, 0, 36, 0)
        self.h_layout.setSpacing(14)
        self.h_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self.setWidget(self.view)
        self.setWidgetResizable(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.view.setObjectName("view")
        StyleSheet.LINK_CARD.apply(self)
        cfg.themeChanged.connect(self._on_theme_changed)

    def _on_theme_changed(self, _theme=None) -> None:
        StyleSheet.LINK_CARD.apply(self)

    def add_card(
        self,
        icon: FluentIconBase | QIcon | str,
        title: str,
        content: str,
        url: str,
    ) -> LinkCard:
        card = LinkCard(icon, title, content, url, self.view)
        self.h_layout.addWidget(card, 0, Qt.AlignmentFlag.AlignLeft)
        return card
