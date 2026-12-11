"""Radix (base-2/8/10/16/Base64) conversion page."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel,
    CardWidget,
    ComboBox,
    InfoBar,
    InfoBarPosition,
    LineEdit,
    StrongBodyLabel,
    TitleLabel,
    TransparentToolButton,
)
from qfluentwidgets import FluentIcon as FIF

from .radix import RADIX_OPTIONS, convert_radix


class BaseConversionPage(QWidget):
    """Fluent radix and Base64 converter with one-click copy buttons."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.setObjectName("baseConversionInterface")
        self.output_fields: dict[str, LineEdit] = {}
        self._init_ui()

    def _init_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 24, 32, 24)
        outer.setSpacing(18)

        outer.addWidget(TitleLabel("进制转换器", self))

        card = CardWidget(self)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(16)

        input_row = QHBoxLayout()
        input_row.setSpacing(12)

        self.input_edit = LineEdit(card)
        self.input_edit.setPlaceholderText("输入整数（支持负号及 0x / 0b / 0o 前缀）")
        self.input_edit.setClearButtonEnabled(True)
        self.input_edit.textChanged.connect(self._perform_conversion)

        self.base_combo = ComboBox(card)
        self.base_combo.addItems(list(RADIX_OPTIONS.keys()))
        self.base_combo.setCurrentText("十进制")
        self.base_combo.setMinimumWidth(140)
        self.base_combo.currentIndexChanged.connect(self._perform_conversion)

        input_row.addWidget(self.input_edit, 3)
        input_row.addWidget(self.base_combo, 1)
        card_layout.addLayout(input_row)

        self.status_label = BodyLabel("", card)
        card_layout.addWidget(self.status_label)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)

        rows = ["二进制", "八进制", "十进制", "十六进制", "Base64"]
        for row_idx, label_text in enumerate(rows):
            label = StrongBodyLabel(label_text, card)
            field = LineEdit(card)
            field.setReadOnly(True)
            copy_btn = TransparentToolButton(FIF.COPY, card)
            copy_btn.setToolTip(f"复制{label_text}结果")
            copy_btn.clicked.connect(
                lambda _checked=False, name=label_text: self._copy_field(name)
            )

            grid.addWidget(label, row_idx, 0)
            grid.addWidget(field, row_idx, 1)
            grid.addWidget(copy_btn, row_idx, 2)
            self.output_fields[label_text] = field

        grid.setColumnStretch(1, 1)
        card_layout.addLayout(grid)

        outer.addWidget(card)
        outer.addStretch(1)

    def _perform_conversion(self) -> None:
        raw = self.input_edit.text().strip()
        if not raw:
            self._clear_outputs()
            self.status_label.setText("")
            return

        source = self.base_combo.currentText()
        try:
            result = convert_radix(raw, source)
        except ValueError:
            self._clear_outputs()
            self.status_label.setText(f"输入不是合法的{source}整数")
            return

        self.status_label.setText("")
        self.output_fields["二进制"].setText(result.binary)
        self.output_fields["八进制"].setText(result.octal)
        self.output_fields["十进制"].setText(result.decimal)
        self.output_fields["十六进制"].setText(result.hexadecimal)
        self.output_fields["Base64"].setText(result.base64_value)

    def _clear_outputs(self) -> None:
        for field in self.output_fields.values():
            field.clear()

    def _copy_field(self, name: str) -> None:
        text = self.output_fields[name].text()
        if not text:
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)
            InfoBar.success(
                title="已复制",
                content=f"{name}结果已复制到剪贴板。",
                position=InfoBarPosition.TOP_RIGHT,
                duration=1500,
                parent=self,
            )
