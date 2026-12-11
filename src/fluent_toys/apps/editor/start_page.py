"""Welcome / Start page for Shizuku Editor."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel,
    CardWidget,
    LineEdit,
    PrimaryPushButton,
    PushButton,
    TitleLabel,
    isDarkTheme,
)
from qfluentwidgets import FluentIcon as FIF

from ...common.paths import image_path


class StartPage(QWidget):
    """Illustrated welcome page for creating or opening documents."""

    create_requested = Signal(str)
    open_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.setObjectName("editorStartInterface")
        self._background = QPixmap(str(image_path("editor_background.png")))
        self._init_ui()

    def _init_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(24, 24, 36, 24)
        root.addStretch(3)

        panel = CardWidget(self)
        panel.setFixedWidth(300)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(24, 32, 24, 32)
        panel_layout.setSpacing(14)
        panel_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo_label = QLabel(panel)
        logo_label.setPixmap(QIcon(str(image_path("editor_logo.png"))).pixmap(88, 88))
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        panel_layout.addWidget(logo_label)

        title = TitleLabel("Shizuku Editor", panel)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        panel_layout.addWidget(title)

        subtitle = BodyLabel("多文档富文本编辑器 · 集成 AI 写作助手", panel)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)
        panel_layout.addWidget(subtitle)
        panel_layout.addSpacing(8)

        self.file_name_edit = LineEdit(panel)
        self.file_name_edit.setPlaceholderText("输入新文档名称（可选）")
        self.file_name_edit.setClearButtonEnabled(True)
        self.file_name_edit.returnPressed.connect(self._on_create_clicked)
        panel_layout.addWidget(self.file_name_edit)

        self.create_btn = PrimaryPushButton(FIF.ADD, "新建文档", panel)
        self.create_btn.clicked.connect(self._on_create_clicked)
        panel_layout.addWidget(self.create_btn)

        self.open_btn = PushButton(FIF.FOLDER, "打开现有文件", panel)
        self.open_btn.clicked.connect(self.open_requested.emit)
        panel_layout.addWidget(self.open_btn)

        root.addWidget(panel, 0, Qt.AlignmentFlag.AlignVCenter)

    def _on_create_clicked(self) -> None:
        name = self.file_name_edit.text().strip()
        self.file_name_edit.clear()
        self.create_requested.emit(name)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        w, h = self.width(), self.height()
        if not self._background.isNull():
            scaled = self._background.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (w - scaled.width()) // 2
            y = (h - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)

        gradient = QLinearGradient(0, 0, w, 0)
        if isDarkTheme():
            gradient.setColorAt(0.0, QColor(18, 22, 30, 120))
            gradient.setColorAt(1.0, QColor(18, 22, 30, 210))
        else:
            gradient.setColorAt(0.0, QColor(255, 255, 255, 20))
            gradient.setColorAt(1.0, QColor(245, 250, 255, 165))
        painter.fillRect(0, 0, w, h, QBrush(gradient))
