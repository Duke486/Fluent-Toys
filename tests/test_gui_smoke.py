"""Offscreen Qt smoke tests verifying every window and key UX flows."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from qfluentwidgets import PrimaryPushButton, Theme

from fluent_toys.apps.calculator.window import CalculatorWindow
from fluent_toys.apps.editor.window import EditorWindow
from fluent_toys.apps.launcher import LauncherWindow
from fluent_toys.apps.puzzle.window import PuzzleWindow
from fluent_toys.common.config import cfg, create_application
from fluent_toys.common.signal_bus import signal_bus


def _ensure_app() -> QApplication:
    return create_application([])


def test_calculator_window_smoke() -> None:
    app = _ensure_app()
    win = CalculatorWindow()
    page = win.calculator_page

    page.input_line.setText("12 × 3 + 4")
    page._evaluate()
    assert page.input_line.text() == "40"
    assert page.history_list.count() == 1

    # Pressing a digit right after '=' starts a fresh expression
    page._on_button("5")
    assert page.input_line.text() == "5"

    # Pressing an operator right after '=' continues from the previous result
    page._evaluate()
    page._on_button("+")
    page._on_button("3")
    page._evaluate()
    assert page.input_line.text() == "8"

    win.close()
    app.processEvents()


def test_puzzle_window_smoke() -> None:
    app = _ensure_app()
    win = PuzzleWindow()
    assert len(win.easy_page.piece_pixmaps) == 9
    assert len(win.normal_page.piece_pixmaps) == 16
    assert len(win.hard_page.piece_pixmaps) == 25
    assert not win.easy_page.undo_btn.isEnabled()

    win.easy_page.shuffle_puzzle()
    assert not win.easy_page.engine.is_solved()
    win.close()
    app.processEvents()


def test_editor_window_smoke() -> None:
    app = _ensure_app()
    win = EditorWindow()

    # Creating a named document from StartPage reuses the untouched initial blank tab
    win._create_new_document("测试草稿")
    assert win.editor_page.tab_bar.count() == 1
    tab = win.editor_page._current_tab()
    assert tab is not None
    assert tab.base_title == "测试草稿"

    win._insert_from_canvas("AI 写入测试")
    assert "AI 写入测试" in tab.editor.toPlainText()
    assert tab.dirty

    # Mark clean so closeEvent does not block on modal unsaved-changes dialog
    tab.dirty = False
    win.close()
    app.processEvents()


def test_launcher_window_and_global_signals_after_child_close() -> None:
    app = _ensure_app()
    win = LauncherWindow()
    assert win.windowTitle() == "Fluent-Toys"

    buttons = win.home_page.findChildren(PrimaryPushButton)
    assert len(buttons) == 3
    for btn in buttons:
        btn.click()
        app.processEvents()

    assert set(win._children.keys()) == {"calculator", "puzzle", "editor"}

    for child in list(win._children.values()):
        child.close()
    app.processEvents()
    app.processEvents()

    # Toggling global theme & mica after child windows are deleted must not crash
    cfg.themeChanged.emit(Theme.DARK)
    cfg.themeChanged.emit(Theme.LIGHT)
    signal_bus.mica_enable_changed.emit(False)
    app.processEvents()

    win.close()
    app.processEvents()
