"""Offscreen Qt smoke tests verifying every window and page instantiates cleanly."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from fluent_toys.apps.calculator.window import CalculatorWindow
from fluent_toys.apps.editor.window import EditorWindow
from fluent_toys.apps.launcher import LauncherWindow
from fluent_toys.apps.puzzle.window import PuzzleWindow
from fluent_toys.common.config import create_application


def _ensure_app() -> QApplication:
    return create_application([])


def test_calculator_window_smoke() -> None:
    app = _ensure_app()
    win = CalculatorWindow()
    win.calculator_page.input_line.setText("12 × 3 + 4")
    win.calculator_page._evaluate()
    assert win.calculator_page.input_line.text() == "40"
    assert win.calculator_page.history_list.count() == 1
    win.close()
    app.processEvents()


def test_puzzle_window_smoke() -> None:
    app = _ensure_app()
    win = PuzzleWindow()
    assert len(win.easy_page.piece_pixmaps) == 9
    assert len(win.normal_page.piece_pixmaps) == 16
    assert len(win.hard_page.piece_pixmaps) == 25
    win.easy_page.shuffle_puzzle()
    assert not win.easy_page.engine.is_solved()
    win.close()
    app.processEvents()


def test_editor_window_smoke() -> None:
    app = _ensure_app()
    win = EditorWindow()
    win._create_new_document("测试草稿")
    assert win.editor_page.tab_bar.count() == 2
    win._insert_from_canvas("AI 写入测试")
    tab = win.editor_page._current_tab()
    assert tab is not None
    assert "AI 写入测试" in tab.editor.toPlainText()
    win.close()
    app.processEvents()


def test_launcher_window_smoke() -> None:
    app = _ensure_app()
    win = LauncherWindow()
    assert win.windowTitle() == "Fluent-Toys"

    # Simulate clicking every launch button in the hub to verify Qt clicked(bool) wiring
    from qfluentwidgets import PrimaryPushButton

    buttons = win.home_page.findChildren(PrimaryPushButton)
    assert len(buttons) == 3
    for btn in buttons:
        btn.click()
        app.processEvents()

    assert set(win._children.keys()) == {"calculator", "puzzle", "editor"}
    for child in list(win._children.values()):
        child.close()
    win.close()
    app.processEvents()
