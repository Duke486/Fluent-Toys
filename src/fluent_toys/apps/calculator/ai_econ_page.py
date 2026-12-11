"""Non-blocking AI economic calculator page with safe AST evaluation."""

from __future__ import annotations

import re

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QListWidgetItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    IndeterminateProgressRing,
    InfoBar,
    InfoBarPosition,
    LineEdit,
    ListWidget,
    PrimaryPushButton,
    PushButton,
    TitleLabel,
    TransparentPushButton,
    setFont,
)
from qfluentwidgets import FluentIcon as FIF

from ...common.ai_client import AIChatWorker
from .evaluator import ExpressionError, evaluate_expression, format_number

_SYSTEM_PROMPT = (
    "你是一个经济计算表达式转换专家。请将用户用自然语言描述的经济/金融计算问题"
    "转换为标准 Python 算术表达式（仅允许数字、括号、+ - * / ** 及常见数学函数），"
    "并严格只输出被三重中括号包裹的表达式，例如 [[[10000*(1+0.03)**3]]]。"
    "若无法理解则只输出 [[[wrong]]]；若数值过大不适合计算则只输出 [[[cant]]]。"
)

_BRACKET_RE = re.compile(r"\[\[\[(.*?)\]\]\]", re.DOTALL)


def extract_ai_expression(response_text: str) -> str:
    """Extract the inner expression from an AI `[[[...]]]` response."""
    match = _BRACKET_RE.search(response_text.strip())
    if not match:
        raise ExpressionError("AI 返回格式异常，无法解析表达式")
    inner = match.group(1).strip()
    if inner.lower() in {"wrong", "cant", ""}:
        raise ExpressionError("表达式无法理解或超出计算范围")
    return inner


class AIEconomicPage(QWidget):
    """Natural-language financial calculator powered by an async AI worker."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.setObjectName("economicCalculatorInterface")
        self._worker: AIChatWorker | None = None
        self._pending_query: str = ""
        self._init_ui()

    def _init_ui(self) -> None:
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(20)

        left_layout = QVBoxLayout()
        left_layout.setSpacing(12)

        header = QHBoxLayout()
        header.addWidget(TitleLabel("AI 经济计算", self))
        header.addStretch(1)
        self.spinner = IndeterminateProgressRing(self)
        self.spinner.setFixedSize(24, 24)
        self.spinner.hide()
        self.status_label = BodyLabel("", self)
        header.addWidget(self.status_label)
        header.addWidget(self.spinner)
        left_layout.addLayout(header)

        self.input_line = LineEdit(self)
        self.input_line.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.input_line.setPlaceholderText("例如：10000 存定期 3 年 利息是 2.75 百分点 算本利")
        self.input_line.setClearButtonEnabled(True)
        self.input_line.setFixedHeight(68)
        setFont(self.input_line, 18)
        self.input_line.returnPressed.connect(self._submit_query)
        left_layout.addWidget(self.input_line)

        grid = QGridLayout()
        grid.setSpacing(8)

        tokens: list[tuple[str, int, int, str]] = [
            ("7", 0, 0, "normal"),
            ("8", 0, 1, "normal"),
            ("9", 0, 2, "normal"),
            ("算本利", 0, 3, "primary"),
            ("4", 1, 0, "normal"),
            ("5", 1, 1, "normal"),
            ("6", 1, 2, "normal"),
            ("算利息", 1, 3, "primary"),
            ("1", 2, 0, "normal"),
            ("2", 2, 1, "normal"),
            ("3", 2, 2, "normal"),
            ("算税额", 2, 3, "primary"),
            ("0", 3, 0, "normal"),
            (".", 3, 1, "normal"),
            ("元", 3, 2, "normal"),
            ("=", 3, 3, "submit"),
            ("利息是", 4, 0, "normal"),
            ("税前收入", 4, 1, "normal"),
            ("税率是", 4, 2, "normal"),
            ("清空", 4, 3, "clear"),
            ("存定期", 5, 0, "normal"),
            ("年", 5, 1, "normal"),
            ("百分点", 5, 2, "normal"),
            ("退格", 5, 3, "back"),
        ]

        self.submit_button: PrimaryPushButton | None = None
        for text, row, col, kind in tokens:
            if kind in {"primary", "submit"}:
                btn: PushButton = PrimaryPushButton(text, self)
                if kind == "submit":
                    self.submit_button = btn
            elif kind == "clear":
                btn = TransparentPushButton(FIF.DELETE, text, self)
            elif kind == "back":
                btn = TransparentPushButton(FIF.LEFT_ARROW, text, self)
            else:
                btn = PushButton(text, self)

            btn.setMinimumHeight(40)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            btn.clicked.connect(lambda _checked=False, token=text: self._on_button(token))
            grid.addWidget(btn, row, col)

        left_layout.addLayout(grid, 1)
        main_layout.addLayout(left_layout, 4)

        right_layout = QVBoxLayout()
        right_layout.setSpacing(12)
        right_layout.addWidget(TitleLabel("历史记录", self))
        self.history_list = ListWidget(self)
        self.history_list.setToolTip("点击可将计算结果填入输入框")
        self.history_list.itemClicked.connect(self._on_history_clicked)
        right_layout.addWidget(self.history_list, 1)
        main_layout.addLayout(right_layout, 3)

    def _on_button(self, token: str) -> None:
        if token == "清空":
            self.input_line.clear()
        elif token == "退格":
            self.input_line.backspace()
        elif token == "=":
            self._submit_query()
        else:
            self.input_line.insert(token)

    def _set_busy(self, busy: bool, message: str = "") -> None:
        self.spinner.setVisible(busy)
        self.status_label.setText(message)
        if self.submit_button is not None:
            self.submit_button.setEnabled(not busy)

    def _submit_query(self) -> None:
        query = self.input_line.text().strip()
        if not query:
            return
        if self._worker is not None and self._worker.isRunning():
            return

        self._pending_query = query
        self._set_busy(True, "AI 解析中…")

        worker = AIChatWorker(
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": query},
            ],
            parent=self,
        )
        worker.succeeded.connect(self._on_ai_succeeded)
        worker.failed.connect(self._on_ai_failed)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()

    def _on_ai_succeeded(self, reply: str) -> None:
        try:
            expression = extract_ai_expression(reply)
            value = evaluate_expression(expression)
        except (ExpressionError, ZeroDivisionError) as exc:
            self._show_error(str(exc))
            return

        formatted = format_number(value)
        self.input_line.setText(formatted)
        item = QListWidgetItem(f"{self._pending_query}\n{expression} = {formatted}")
        item.setData(Qt.ItemDataRole.UserRole, formatted)
        self.history_list.insertItem(0, item)

    def _on_history_clicked(self, item: QListWidgetItem) -> None:
        value = item.data(Qt.ItemDataRole.UserRole)
        if value:
            self.input_line.setText(str(value))

    def _on_ai_failed(self, error_msg: str) -> None:
        self._show_error(error_msg)

    def _on_worker_finished(self) -> None:
        self._set_busy(False, "")
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None

    def _show_error(self, message: str) -> None:
        InfoBar.error(
            title="AI 计算失败",
            content=message,
            position=InfoBarPosition.TOP_RIGHT,
            duration=3500,
            parent=self,
        )

    def shutdown_worker(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.requestInterruption()
            self._worker.wait(1500)
