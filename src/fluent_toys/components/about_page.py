"""Shared Fluent About page with edge-to-edge soft-fading banner and link cards."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget
from qfluentwidgets import BodyLabel, FluentIcon, ScrollArea, isDarkTheme

from .. import __profile_url__, __repo_url__, __version__
from ..common.config import cfg
from ..common.paths import image_path
from ..common.style_sheet import StyleSheet
from .link_card import LinkCardView


class BannerWidget(QWidget):
    """Edge-to-edge hero banner that fades seamlessly into the Mica window background."""

    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.setFixedHeight(370)

        self.v_layout = QVBoxLayout(self)
        self.gallery_label = QLabel(title, self)
        self.gallery_label.setObjectName("galleryLabel")

        self.subtitle_label = BodyLabel(subtitle, self)
        self.subtitle_label.setContentsMargins(36, 2, 36, 0)

        self.banner = QPixmap(str(image_path("banner.png")))
        self.link_card_view = LinkCardView(self)

        self.v_layout.setSpacing(6)
        self.v_layout.setContentsMargins(0, 28, 0, 12)
        self.v_layout.addWidget(self.gallery_label)
        if subtitle:
            self.v_layout.addWidget(self.subtitle_label)
        else:
            self.subtitle_label.hide()
        self.v_layout.addSpacing(12)
        self.v_layout.addWidget(self.link_card_view, 1, Qt.AlignmentFlag.AlignBottom)

        self.link_card_view.add_card(
            FluentIcon.PEOPLE,
            "作者主页",
            "Duke486 的 GitHub 主页，欢迎访问。",
            __profile_url__,
        )
        self.link_card_view.add_card(
            FluentIcon.GITHUB,
            "GitHub 仓库",
            "Fluent-Toys 开源项目，欢迎 Star 和反馈。",
            __repo_url__,
        )

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            return

        # Render banner artwork into an offscreen buffer with true bottom alpha fade
        # so it blends seamlessly into any Light/Dark Mica backdrop without harsh borders.
        layer = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        layer.fill(Qt.GlobalColor.transparent)
        lp = QPainter(layer)
        lp.setRenderHints(
            QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.Antialiasing
        )
        lp.setPen(Qt.PenStyle.NoPen)

        # Round only top-left corner to match MSFluentWindow's content panel corner
        clip_path = QPainterPath()
        clip_path.addRoundedRect(QRectF(0, 0, w + 16, h + 16), 10, 10)
        lp.setClipPath(clip_path)

        if not self.banner.isNull():
            scaled = self.banner.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (w - scaled.width()) // 2
            y = (h - scaled.height()) // 2
            lp.drawPixmap(x, y, scaled)

        # Subtle theme-aware tint so banner stays harmonious in both light & dark modes
        if isDarkTheme():
            lp.fillRect(0, 0, w, h, QColor(18, 24, 38, 135))
        else:
            lp.fillRect(0, 0, w, h, QColor(240, 247, 255, 65))

        # True alpha-mask fade along the bottom edge into full transparency
        lp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        alpha_mask = QLinearGradient(0, 0, 0, h)
        alpha_mask.setColorAt(0.0, QColor(0, 0, 0, 230))
        alpha_mask.setColorAt(0.55, QColor(0, 0, 0, 195))
        alpha_mask.setColorAt(0.85, QColor(0, 0, 0, 65))
        alpha_mask.setColorAt(1.0, QColor(0, 0, 0, 0))
        lp.fillRect(0, 0, w, h, QBrush(alpha_mask))
        lp.end()

        painter = QPainter(self)
        painter.drawImage(0, 0, layer)


class AboutPage(ScrollArea):
    """Reusable About page for Fluent-Toys and its sub-applications."""

    def __init__(
        self,
        title: str = "关于 Fluent-Toys",
        subtitle: str = f"版本 v{__version__} · 基于 PySide6 与 PySide6-Fluent-Widgets 构建",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent=parent)
        self.view = QWidget(self)
        self.v_layout = QVBoxLayout(self.view)
        self.banner = BannerWidget(title, subtitle, self.view)

        self.view.setObjectName("view")
        self.setObjectName("homeInterface")
        StyleSheet.HOME_INTERFACE.apply(self)
        cfg.themeChanged.connect(self._on_theme_changed)

        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setWidget(self.view)
        self.setWidgetResizable(True)

        self.v_layout.setContentsMargins(0, 0, 0, 28)
        self.v_layout.setSpacing(20)
        self.v_layout.addWidget(self.banner)
        self.v_layout.addStretch(1)

    def _on_theme_changed(self, _theme=None) -> None:
        StyleSheet.HOME_INTERFACE.apply(self)
        self.banner.update()
