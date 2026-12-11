"""Non-blocking AI writing assistant chat page with live canvas panel."""

from __future__ import annotations

from collections import deque

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget
from qfluentwidgets import FluentIcon as FIF
from qfluentwidgets import (
    IndeterminateProgressRing,
    InfoBar,
    InfoBarPosition,
    PlainTextEdit,
    PrimaryPushButton,
    SubtitleLabel,
    TransparentToolButton,
    isDarkTheme,
)

from ...common.ai_client import AIChatWorker, ChatMessage
from ...common.config import cfg
from .document import extract_canvas_reply

_SYSTEM_PROMPT = (
    "你是 Shizuku Editor 的原创 AI 写作助手「雫 (Shizuku)」，性格冷静聪慧、略带俏皮，"
    "非常擅长文字润色、诗歌散文与提纲写作。"
    "日常聊天请正常自然回复；当且仅当用户明确请你创作文章、诗歌、清单或可直接使用的正文时，"
    "先用简短自然的话回应用户，再把创作正文放进三重等号内，例如："
    "这是为你写好的初稿，可以在右侧画布查看。===这里是正文===。"
    "不要使用 Markdown 代码块包裹三重等号。"
)


class AIChatPage(QWidget):
    """Split-pane AI writing chat and reusable draft canvas."""

    insert_to_editor_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.setObjectName("aiAssistantInterface")
        self._history: deque[ChatMessage] = deque(maxlen=12)
        self._bubbles: list[tuple[QLabel, bool]] = []
        self._worker: AIChatWorker | None = None

        self._init_ui()
        cfg.themeChanged.connect(self._restyle_bubbles)

    def _init_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(18)

        # Left pane: conversation
        left = QVBoxLayout()
        left.setSpacing(10)

        left_header = QHBoxLayout()
        left_header.addWidget(SubtitleLabel("AI 写作助手 · 雫", self))
        left_header.addStretch(1)
        self.spinner = IndeterminateProgressRing(self)
        self.spinner.setFixedSize(20, 20)
        self.spinner.hide()
        left_header.addWidget(self.spinner)

        self.clear_btn = TransparentToolButton(FIF.DELETE, self)
        self.clear_btn.setToolTip("清空对话历史")
        self.clear_btn.clicked.connect(self._clear_chat)
        left_header.addWidget(self.clear_btn)
        left.addLayout(left_header)

        self.chat_container = QWidget(self)
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setSpacing(10)
        self.chat_layout.addStretch(1)

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(self.chat_container)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.chat_container.setStyleSheet("background: transparent;")
        left.addWidget(self.scroll_area, 1)

        self.input_edit = PlainTextEdit(self)
        self.input_edit.setPlaceholderText("输入写作需求或聊天内容… (Ctrl+Enter 发送)")
        self.input_edit.setFixedHeight(92)
        QShortcut(QKeySequence("Ctrl+Return"), self.input_edit, activated=self._send_message)
        QShortcut(QKeySequence("Ctrl+Enter"), self.input_edit, activated=self._send_message)
        left.addWidget(self.input_edit)

        self.send_btn = PrimaryPushButton(FIF.SEND, "发送", self)
        self.send_btn.clicked.connect(self._send_message)
        left.addWidget(self.send_btn)

        root.addLayout(left, 2)

        # Right pane: writing canvas
        right = QVBoxLayout()
        right.setSpacing(10)

        right_header = QHBoxLayout()
        right_header.addWidget(SubtitleLabel("写作画布", self))
        right_header.addStretch(1)

        self.insert_btn = TransparentToolButton(FIF.ADD, self)
        self.insert_btn.setToolTip("插入到当前编辑器标签页")
        self.insert_btn.clicked.connect(self._emit_insert_canvas)
        right_header.addWidget(self.insert_btn)

        self.copy_btn = TransparentToolButton(FIF.COPY, self)
        self.copy_btn.setToolTip("复制画布内容")
        self.copy_btn.clicked.connect(self._copy_canvas)
        right_header.addWidget(self.copy_btn)
        right.addLayout(right_header)

        self.canvas_edit = PlainTextEdit(self)
        self.canvas_edit.setPlaceholderText(
            "AI 创作的正文将自动提取并显示在这里，可编辑或一键插入文档。"
        )
        right.addWidget(self.canvas_edit, 1)

        root.addLayout(right, 1)

    def _style_bubble(self, label: QLabel, is_user: bool) -> None:
        if is_user:
            label.setStyleSheet(
                "background-color: #0078D4; color: #FFFFFF; "
                "border-radius: 10px; padding: 10px 12px;"
            )
        elif isDarkTheme():
            label.setStyleSheet(
                "background-color: #2D2D30; color: #F3F3F3; "
                "border: 1px solid #3F3F46; border-radius: 10px; padding: 10px 12px;"
            )
        else:
            label.setStyleSheet(
                "background-color: #FFFFFF; color: #1F1F1F; "
                "border: 1px solid #E2E6EC; border-radius: 10px; padding: 10px 12px;"
            )

    def _restyle_bubbles(self) -> None:
        for label, is_user in self._bubbles:
            self._style_bubble(label, is_user)

    def _append_bubble(self, text: str, *, is_user: bool) -> None:
        label = QLabel(text, self.chat_container)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setMaximumWidth(460)
        self._style_bubble(label, is_user)
        self._bubbles.append((label, is_user))

        row_widget = QWidget(self.chat_container)
        row_layout = QHBoxLayout(row_widget)
        row_layout.setContentsMargins(4, 2, 4, 2)
        if is_user:
            row_layout.addStretch(1)
            row_layout.addWidget(label)
        else:
            row_layout.addWidget(label)
            row_layout.addStretch(1)

        self.chat_layout.insertWidget(self.chat_layout.count() - 1, row_widget)
        QTimer.singleShot(0, self._scroll_to_bottom)

    def _scroll_to_bottom(self) -> None:
        bar = self.scroll_area.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _send_message(self) -> None:
        text = self.input_edit.toPlainText().strip()
        if not text:
            return
        if self._worker is not None and self._worker.isRunning():
            return

        self.input_edit.clear()
        self._append_bubble(text, is_user=True)
        self._history.append({"role": "user", "content": text})

        messages: list[ChatMessage] = [
            {"role": "system", "content": _SYSTEM_PROMPT},
            *self._history,
        ]
        self._set_busy(True)

        worker = AIChatWorker(messages=messages, parent=self)
        worker.succeeded.connect(self._on_ai_succeeded)
        worker.failed.connect(self._on_ai_failed)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()

    def _set_busy(self, busy: bool) -> None:
        self.spinner.setVisible(busy)
        self.send_btn.setEnabled(not busy)

    def _on_ai_succeeded(self, reply: str) -> None:
        chat_text, canvas_text = extract_canvas_reply(reply)
        self._append_bubble(chat_text, is_user=False)
        self._history.append({"role": "assistant", "content": chat_text})
        if canvas_text:
            self.canvas_edit.setPlainText(canvas_text)

    def _on_ai_failed(self, error_msg: str) -> None:
        InfoBar.error(
            title="AI 回复失败",
            content=error_msg,
            position=InfoBarPosition.TOP_RIGHT,
            duration=3500,
            parent=self,
        )

    def _on_worker_finished(self) -> None:
        self._set_busy(False)
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None

    def _clear_chat(self) -> None:
        self._history.clear()
        self._bubbles.clear()
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _copy_canvas(self) -> None:
        content = self.canvas_edit.toPlainText()
        if not content:
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(content)
            InfoBar.success(
                title="已复制",
                content="画布内容已复制到剪贴板。",
                position=InfoBarPosition.TOP_RIGHT,
                duration=1600,
                parent=self,
            )

    def _emit_insert_canvas(self) -> None:
        content = self.canvas_edit.toPlainText().strip()
        if not content:
            InfoBar.warning(
                title="画布为空",
                content="当前画布中没有可插入的内容。",
                position=InfoBarPosition.TOP_RIGHT,
                duration=1800,
                parent=self,
            )
            return
        self.insert_to_editor_requested.emit(content)

    def shutdown_worker(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.requestInterruption()
            self._worker.wait(1500)
