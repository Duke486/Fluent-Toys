"""Unit conversion page backed by the complete base-unit conversion engine."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel,
    CardWidget,
    ComboBox,
    InfoBar,
    InfoBarPosition,
    LineEdit,
    PrimaryPushButton,
    SubtitleLabel,
    SwitchButton,
    TitleLabel,
    TransparentToolButton,
)
from qfluentwidgets import FluentIcon as FIF

from .units import UNIT_CATEGORIES, convert_unit, format_converted_value


class UnitConversionPage(QWidget):
    """Fluent unit conversion interface supporting all unit pairs."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.setObjectName("unitConversionInterface")
        self._realtime = True
        self._init_ui()
        self._on_category_changed(0)

    def _init_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(32, 24, 32, 24)
        outer.setSpacing(18)

        outer.addWidget(TitleLabel("单位换算", self))

        card = CardWidget(self)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(18)

        # Category selector + real-time mode switch
        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        self.category_combo = ComboBox(card)
        self.category_combo.addItems([cat.name for cat in UNIT_CATEGORIES])
        self.category_combo.setMinimumWidth(180)
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        top_row.addWidget(self.category_combo)

        self.realtime_switch = SwitchButton(card)
        self.realtime_switch.setOnText("实时换算")
        self.realtime_switch.setOffText("手动换算")
        self.realtime_switch.setChecked(True)
        self.realtime_switch.checkedChanged.connect(self._on_mode_toggled)
        top_row.addWidget(self.realtime_switch)
        top_row.addStretch(1)
        card_layout.addLayout(top_row)

        # Source row
        source_row = QHBoxLayout()
        source_row.setSpacing(12)
        self.input_edit = LineEdit(card)
        self.input_edit.setPlaceholderText("请输入数值")
        self.input_edit.setClearButtonEnabled(True)
        self.input_edit.setText("1")
        self.input_edit.textChanged.connect(self._on_input_changed)
        self.input_edit.returnPressed.connect(self._perform_conversion)
        self.unit_from_combo = ComboBox(card)
        self.unit_from_combo.setMinimumWidth(160)
        self.unit_from_combo.currentIndexChanged.connect(self._perform_conversion)
        source_row.addWidget(self.input_edit, 2)
        source_row.addWidget(self.unit_from_combo, 1)
        card_layout.addLayout(source_row)

        # Equals & swap bar
        mid_row = QHBoxLayout()
        mid_row.addStretch(1)
        mid_row.addWidget(SubtitleLabel("=", card))
        self.swap_button = TransparentToolButton(FIF.SYNC, card)
        self.swap_button.setToolTip("互换源单位与目标单位")
        self.swap_button.clicked.connect(self._swap_units)
        mid_row.addWidget(self.swap_button)
        mid_row.addStretch(1)
        card_layout.addLayout(mid_row)

        # Target row
        target_row = QHBoxLayout()
        target_row.setSpacing(12)
        self.output_edit = LineEdit(card)
        self.output_edit.setReadOnly(True)
        self.output_edit.setPlaceholderText("换算结果")
        self.unit_to_combo = ComboBox(card)
        self.unit_to_combo.setMinimumWidth(160)
        self.unit_to_combo.currentIndexChanged.connect(self._perform_conversion)
        self.copy_result_button = TransparentToolButton(FIF.COPY, card)
        self.copy_result_button.setToolTip("复制换算结果")
        self.copy_result_button.clicked.connect(self._copy_result)
        target_row.addWidget(self.output_edit, 2)
        target_row.addWidget(self.copy_result_button)
        target_row.addWidget(self.unit_to_combo, 1)
        card_layout.addLayout(target_row)

        # Manual compute button + status hint
        action_row = QHBoxLayout()
        self.status_label = BodyLabel("", card)
        self.calculate_button = PrimaryPushButton(FIF.ACCEPT, "立即换算", card)
        self.calculate_button.clicked.connect(self._perform_conversion)
        self.calculate_button.hide()
        action_row.addWidget(self.status_label)
        action_row.addStretch(1)
        action_row.addWidget(self.calculate_button)
        card_layout.addLayout(action_row)

        outer.addWidget(card)
        outer.addStretch(1)

    def _on_category_changed(self, index: int) -> None:
        if not (0 <= index < len(UNIT_CATEGORIES)):
            return
        units = UNIT_CATEGORIES[index].units

        self.unit_from_combo.blockSignals(True)
        self.unit_to_combo.blockSignals(True)
        self.unit_from_combo.clear()
        self.unit_to_combo.clear()
        self.unit_from_combo.addItems(list(units))
        self.unit_to_combo.addItems(list(units))
        self.unit_from_combo.setCurrentIndex(0)
        self.unit_to_combo.setCurrentIndex(1 if len(units) > 1 else 0)
        self.unit_from_combo.blockSignals(False)
        self.unit_to_combo.blockSignals(False)

        self._perform_conversion()

    def _on_mode_toggled(self, checked: bool) -> None:
        self._realtime = checked
        self.calculate_button.setVisible(not checked)
        if checked:
            self._perform_conversion()

    def _on_input_changed(self) -> None:
        if self._realtime:
            self._perform_conversion()

    def _swap_units(self) -> None:
        from_idx = self.unit_from_combo.currentIndex()
        to_idx = self.unit_to_combo.currentIndex()
        self.unit_from_combo.blockSignals(True)
        self.unit_to_combo.blockSignals(True)
        self.unit_from_combo.setCurrentIndex(to_idx)
        self.unit_to_combo.setCurrentIndex(from_idx)
        self.unit_from_combo.blockSignals(False)
        self.unit_to_combo.blockSignals(False)
        self._perform_conversion()

    def _perform_conversion(self) -> None:
        raw = self.input_edit.text().strip()
        if not raw:
            self.output_edit.clear()
            self.status_label.setText("")
            return
        try:
            value = float(raw)
        except ValueError:
            self.output_edit.clear()
            self.status_label.setText("请输入有效数字")
            return

        category = self.category_combo.currentText()
        unit_from = self.unit_from_combo.currentText()
        unit_to = self.unit_to_combo.currentText()
        if not category or not unit_from or not unit_to:
            return

        result = convert_unit(category, value, unit_from, unit_to)
        formatted = format_converted_value(result)
        self.output_edit.setText(formatted)
        self.status_label.setText(f"{raw} {unit_from} = {formatted} {unit_to}")

    def _copy_result(self) -> None:
        text = self.output_edit.text().strip()
        if not text:
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)
            InfoBar.success(
                title="已复制",
                content="换算结果已复制到剪贴板。",
                position=InfoBarPosition.TOP_RIGHT,
                duration=1500,
                parent=self,
            )
