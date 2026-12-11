"""Standard arithmetic calculator page with safe AST evaluation and history."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QListWidgetItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import FluentIcon as FIF
from qfluentwidgets import (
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

from .evaluator import ExpressionError, evaluate_expression, format_number

_OPERATORS = {"+", "-", "×", "÷", "^", "%"}


class CalculatorPage(QWidget):
    """Standard Fluent calculator interface with clickable history."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.setObjectName("calculatorInterface")
        self._just_evaluated = False
        self._init_ui()

    def _init_ui(self) -> None:
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(20)

        # Left panel: expression input + keypad
        calc_layout = QVBoxLayout()
        calc_layout.setSpacing(12)

        title = TitleLabel("标准计算器", self)
        calc_layout.addWidget(title)

        self.input_line = LineEdit(self)
        self.input_line.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.input_line.setPlaceholderText("0")
        self.input_line.setFixedHeight(76)
        setFont(self.input_line, 28)
        self.input_line.returnPressed.connect(self._evaluate)
        self.input_line.textEdited.connect(self._on_manual_edit)
        calc_layout.addWidget(self.input_line)

        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self._clear_input)

        grid = QGridLayout()
        grid.setSpacing(8)

        buttons: list[tuple[str, int, int, int, int]] = [
            ("(", 0, 0, 1, 1),
            (")", 0, 1, 1, 1),
            ("%", 0, 2, 1, 1),
            ("÷", 0, 3, 1, 1),
            ("7", 1, 0, 1, 1),
            ("8", 1, 1, 1, 1),
            ("9", 1, 2, 1, 1),
            ("×", 1, 3, 1, 1),
            ("4", 2, 0, 1, 1),
            ("5", 2, 1, 1, 1),
            ("6", 2, 2, 1, 1),
            ("-", 2, 3, 1, 1),
            ("1", 3, 0, 1, 1),
            ("2", 3, 1, 1, 1),
            ("3", 3, 2, 1, 1),
            ("+", 3, 3, 1, 1),
            ("0", 4, 0, 1, 1),
            (".", 4, 1, 1, 1),
            ("^", 4, 2, 1, 1),
            ("=", 4, 3, 2, 1),
            ("清空", 5, 0, 1, 1),
            ("退格", 5, 1, 1, 1),
            ("清历史", 5, 2, 1, 1),
        ]

        for text, row, col, row_span, col_span in buttons:
            if text == "=":
                btn: PushButton = PrimaryPushButton(text, self)
            elif text == "清空":
                btn = TransparentPushButton(FIF.DELETE, text, self)
            elif text == "退格":
                btn = TransparentPushButton(FIF.LEFT_ARROW, text, self)
            elif text == "清历史":
                btn = TransparentPushButton(FIF.HISTORY, text, self)
            else:
                btn = PushButton(text, self)

            btn.setMinimumHeight(44)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            btn.clicked.connect(lambda _checked=False, token=text: self._on_button(token))
            grid.addWidget(btn, row, col, row_span, col_span)

        calc_layout.addLayout(grid, 1)
        main_layout.addLayout(calc_layout, 4)

        # Right panel: calculation history
        history_layout = QVBoxLayout()
        history_layout.setSpacing(12)

        history_title = TitleLabel("历史记录", self)
        history_layout.addWidget(history_title)

        self.history_list = ListWidget(self)
        self.history_list.setToolTip("点击任意历史记录可将结果填入输入框")
        self.history_list.itemClicked.connect(self._on_history_clicked)
        history_layout.addWidget(self.history_list, 1)

        main_layout.addLayout(history_layout, 3)

    def _on_manual_edit(self) -> None:
        self._just_evaluated = False

    def _clear_input(self) -> None:
        self._just_evaluated = False
        self.input_line.clear()

    def _on_button(self, token: str) -> None:
        if token == "清空":
            self._clear_input()
        elif token == "退格":
            self._just_evaluated = False
            self.input_line.backspace()
        elif token == "清历史":
            self.history_list.clear()
        elif token == "=":
            self._evaluate()
        else:
            if self._just_evaluated and token not in _OPERATORS:
                self.input_line.clear()
            self._just_evaluated = False
            self.input_line.insert(token)

    def _evaluate(self) -> None:
        expression = self.input_line.text().strip()
        if not expression:
            return
        try:
            value = evaluate_expression(expression)
        except ZeroDivisionError:
            self._show_error("除数不能为零")
            return
        except ExpressionError as exc:
            self._show_error(str(exc))
            return

        formatted = format_number(value)
        self.input_line.setText(formatted)
        self._just_evaluated = True

        item = QListWidgetItem(f"{expression} = {formatted}")
        item.setData(Qt.ItemDataRole.UserRole, formatted)
        self.history_list.insertItem(0, item)

    def _on_history_clicked(self, item: QListWidgetItem) -> None:
        value = item.data(Qt.ItemDataRole.UserRole)
        if value:
            self.input_line.setText(str(value))
            self._just_evaluated = True

    def _show_error(self, message: str) -> None:
        InfoBar.warning(
            title="计算失败",
            content=message,
            position=InfoBarPosition.TOP_RIGHT,
            duration=2200,
            parent=self,
        )
