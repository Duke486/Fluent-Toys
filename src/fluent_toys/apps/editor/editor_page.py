"""Multi-tab rich text editor with async AI writing tools and reliable tab management."""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QColorDialog,
    QFileDialog,
    QHBoxLayout,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    Action,
    BodyLabel,
    ComboBox,
    CommandBar,
    EditableComboBox,
    IndeterminateProgressRing,
    InfoBar,
    InfoBarPosition,
    MessageBox,
    PrimaryDropDownPushButton,
    RoundMenu,
    SearchLineEdit,
    TabBar,
    TextEdit,
    TransparentPushButton,
    TransparentToolButton,
)
from qfluentwidgets import FluentIcon as FIF

from ...common.ai_client import AIChatWorker
from .document import load_document, save_document

_AI_PROMPTS: dict[str, tuple[str, str]] = {
    "extend": (
        "续写",
        "根据给定文本自然续写下文。不要重复原文，直接输出续写正文，控制在 200 字以内。",
    ),
    "summarize": (
        "总结",
        "用简洁清晰的语言总结给定文本的核心要点，直接输出总结正文，控制在 180 字以内。",
    ),
    "brainstorm": (
        "头脑风暴",
        "围绕给定文本展开头脑风暴，分条给出 3 到 5 个具体创意方向，直接输出正文。",
    ),
    "grammar_check": (
        "润色与文法检查",
        "检查给定文本的语法、错别字与表达流畅度，直接给出简明的修改建议与优化版本。",
    ),
}


@dataclass
class EditorTab:
    """State associated with a single editor tab."""

    route_key: str
    base_title: str
    editor: TextEdit
    file_path: Path | None = None
    dirty: bool = False


class MultiTextEditorPage(QWidget):
    """Multi-tab Fluent rich text editor with formatting, search, and async AI tools."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.setObjectName("multiTextEditorInterface")

        self._tab_seq = itertools.count(1)
        self._tabs: dict[str, EditorTab] = {}
        self._search_matches: list[QTextCursor] = []
        self._search_index: int = -1
        self._worker: AIChatWorker | None = None
        self._ai_target_key: str | None = None

        self._init_ui()
        self._init_shortcuts()
        self.add_new_tab()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        # Command bar
        cmd_row = QHBoxLayout()
        self.command_bar = CommandBar(self)
        self.command_bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        self.command_bar.addAction(Action(FIF.ADD, "新建", triggered=lambda: self.add_new_tab()))
        self.command_bar.addAction(Action(FIF.FOLDER, "打开", triggered=self.open_file))
        self.command_bar.addAction(Action(FIF.SAVE, "保存", triggered=self.save_current_file))
        self.command_bar.addAction(
            Action(FIF.SAVE_AS, "另存为", triggered=self.save_current_file_as)
        )
        self.command_bar.addSeparator()

        self.ai_button = PrimaryDropDownPushButton(FIF.ROBOT, "AI 写作", self)
        self.ai_menu = RoundMenu(parent=self.ai_button)
        for task_key, (label, _) in _AI_PROMPTS.items():
            icon = {
                "extend": FIF.SEND,
                "summarize": FIF.PENCIL_INK,
                "brainstorm": FIF.ASTERISK,
                "grammar_check": FIF.ACCEPT_MEDIUM,
            }[task_key]
            self.ai_menu.addAction(
                Action(icon, label, triggered=lambda _c=False, k=task_key: self._run_ai_task(k))
            )
        self.ai_button.setMenu(self.ai_menu)
        self.command_bar.addWidget(self.ai_button)

        cmd_row.addWidget(self.command_bar, 1)

        self.ai_status = BodyLabel("", self)
        self.ai_spinner = IndeterminateProgressRing(self)
        self.ai_spinner.setFixedSize(22, 22)
        self.ai_spinner.hide()
        cmd_row.addWidget(self.ai_status)
        cmd_row.addWidget(self.ai_spinner)
        layout.addLayout(cmd_row)

        # Formatting & search toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(4)

        def add_tool(icon: FIF, tooltip: str, slot) -> TransparentToolButton:
            btn = TransparentToolButton(icon, self)
            btn.setToolTip(tooltip)
            btn.clicked.connect(lambda _checked=False, fn=slot: fn())
            toolbar.addWidget(btn)
            return btn

        def add_text_tool(text: str, tooltip: str, slot, *, bold=False, italic=False, ul=False):
            btn = TransparentPushButton(text, self)
            btn.setFixedWidth(30)
            btn.setToolTip(tooltip)
            font = btn.font()
            font.setBold(bold)
            font.setItalic(italic)
            font.setUnderline(ul)
            btn.setFont(font)
            btn.clicked.connect(lambda _checked=False, fn=slot: fn())
            toolbar.addWidget(btn)
            return btn

        add_tool(FIF.COPY, "复制 (Ctrl+C)", lambda: self._with_editor(lambda e: e.copy()))
        add_tool(FIF.PASTE, "粘贴 (Ctrl+V)", lambda: self._with_editor(lambda e: e.paste()))
        add_tool(FIF.CUT, "剪切 (Ctrl+X)", lambda: self._with_editor(lambda e: e.cut()))
        add_tool(FIF.RETURN, "撤销 (Ctrl+Z)", lambda: self._with_editor(lambda e: e.undo()))
        add_tool(FIF.SYNC, "重做 (Ctrl+Y)", lambda: self._with_editor(lambda e: e.redo()))
        add_tool(FIF.DELETE, "清空当前文档", self._clear_current_editor)
        add_tool(FIF.ZOOM_IN, "放大视图", lambda: self._with_editor(lambda e: e.zoomIn(1)))
        add_tool(FIF.ZOOM_OUT, "缩小视图", lambda: self._with_editor(lambda e: e.zoomOut(1)))

        add_text_tool("B", "加粗", self._toggle_bold, bold=True)
        add_text_tool("I", "斜体", self._toggle_italic, italic=True)
        add_text_tool("U", "下划线", self._toggle_underline, ul=True)
        add_tool(FIF.PALETTE, "文字颜色", self._choose_font_color)
        add_tool(FIF.ALIGNMENT, "左对齐", lambda: self._set_alignment(Qt.AlignmentFlag.AlignLeft))
        add_tool(FIF.MENU, "居中对齐", lambda: self._set_alignment(Qt.AlignmentFlag.AlignCenter))
        add_tool(
            FIF.RIGHT_ARROW,
            "右对齐",
            lambda: self._set_alignment(Qt.AlignmentFlag.AlignRight),
        )

        self.font_combo = ComboBox(self)
        self.font_combo.setFixedWidth(124)
        families = QFontDatabase.families()
        self.font_combo.addItems(families)
        if "Microsoft YaHei" in families:
            self.font_combo.setCurrentText("Microsoft YaHei")
        self.font_combo.currentTextChanged.connect(self._change_font_family)
        toolbar.addWidget(self.font_combo)

        self.font_size_combo = EditableComboBox(self)
        self.font_size_combo.setFixedWidth(68)
        self.font_size_combo.addItems(["10", "12", "13", "14", "16", "18", "22", "28", "36", "48"])
        self.font_size_combo.setCurrentText("13")
        self.font_size_combo.currentTextChanged.connect(self._change_font_size)
        toolbar.addWidget(self.font_size_combo)

        toolbar.addStretch(1)

        self.search_edit = SearchLineEdit(self)
        self.search_edit.setFixedWidth(150)
        self.search_edit.setPlaceholderText("搜索文本…")
        self.search_edit.searchSignal.connect(self._search_text)
        self.search_edit.textChanged.connect(self._on_search_text_changed)
        self.search_edit.returnPressed.connect(lambda: self._search_text(self.search_edit.text()))
        toolbar.addWidget(self.search_edit)

        self.search_prev_btn = add_tool(FIF.UP, "上一处匹配", lambda: self._step_search(-1))
        self.search_next_btn = add_tool(FIF.DOWN, "下一处匹配", lambda: self._step_search(1))
        self.search_count_label = BodyLabel("", self)
        toolbar.addWidget(self.search_count_label)

        layout.addLayout(toolbar)

        # Tab bar + stacked editors
        self.tab_bar = TabBar(self)
        self.tab_bar.setMovable(True)
        self.tab_bar.setTabMaximumWidth(220)
        self.tab_bar.tabAddRequested.connect(lambda: self.add_new_tab())
        self.tab_bar.tabCloseRequested.connect(self._request_close_tab)
        self.tab_bar.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self.tab_bar)

        self.stack = QStackedWidget(self)
        layout.addWidget(self.stack, 1)

    def _init_shortcuts(self) -> None:
        QShortcut(QKeySequence.StandardKey.Save, self, activated=self.save_current_file)
        QShortcut(QKeySequence.StandardKey.Open, self, activated=self.open_file)
        QShortcut(QKeySequence.StandardKey.New, self, activated=lambda: self.add_new_tab())

    def _current_route_key(self) -> str | None:
        item = self.tab_bar.currentTab()
        return item.routeKey() if item is not None else None

    def _current_tab(self) -> EditorTab | None:
        key = self._current_route_key()
        return self._tabs.get(key) if key is not None else None

    def _with_editor(self, fn) -> None:
        tab = self._current_tab()
        if tab is not None:
            fn(tab.editor)

    def _reusable_blank_tab(self) -> EditorTab | None:
        if len(self._tabs) != 1:
            return None
        only_tab = next(iter(self._tabs.values()))
        if (
            only_tab.file_path is None
            and not only_tab.dirty
            and not only_tab.editor.toPlainText()
        ):
            return only_tab
        return None

    def add_new_tab(
        self,
        title: str | None = None,
        *,
        content: str = "",
        is_html: bool = False,
        file_path: Path | None = None,
        reuse_blank: bool = False,
    ) -> EditorTab:
        """Create and activate a new document tab (optionally reusing an untouched blank tab)."""
        clean_title = (title or "").strip()
        if reuse_blank:
            blank = self._reusable_blank_tab()
            if blank is not None:
                if clean_title:
                    blank.base_title = clean_title
                blank.file_path = file_path
                blank.editor.blockSignals(True)
                if content:
                    if is_html:
                        blank.editor.setHtml(content)
                    else:
                        blank.editor.setPlainText(content)
                blank.editor.blockSignals(False)
                blank.dirty = False
                self._refresh_tab_title(blank.route_key)
                self.tab_bar.setCurrentTab(blank.route_key)
                self.stack.setCurrentWidget(blank.editor)
                return blank

        num = next(self._tab_seq)
        route_key = f"doc-{num}"
        base_title = clean_title or f"文档 {num}"

        editor = TextEdit(self.stack)
        editor.setAcceptRichText(True)
        editor.setFont(QFont("Microsoft YaHei", 13))
        if content:
            if is_html:
                editor.setHtml(content)
            else:
                editor.setPlainText(content)

        tab = EditorTab(
            route_key=route_key,
            base_title=base_title,
            editor=editor,
            file_path=file_path,
            dirty=False,
        )
        self._tabs[route_key] = tab
        self.stack.addWidget(editor)
        editor.textChanged.connect(lambda key=route_key: self._mark_dirty(key))
        editor.cursorPositionChanged.connect(self._sync_format_controls)

        self.tab_bar.addTab(routeKey=route_key, text=base_title)
        self.tab_bar.setCurrentTab(route_key)
        self.stack.setCurrentWidget(editor)
        self._sync_format_controls()
        return tab

    def insert_text(self, text: str) -> None:
        """Insert text into the active editor tab (creating one if needed)."""
        tab = self._current_tab() or self.add_new_tab()
        tab.editor.insertPlainText(text)

    def _mark_dirty(self, route_key: str) -> None:
        tab = self._tabs.get(route_key)
        if tab is None or tab.dirty:
            return
        tab.dirty = True
        self._refresh_tab_title(route_key)

    def _refresh_tab_title(self, route_key: str) -> None:
        tab = self._tabs.get(route_key)
        if tab is None:
            return
        item = self.tab_bar.tab(route_key)
        if item is not None:
            suffix = " *" if tab.dirty else ""
            item.setText(f"{tab.base_title}{suffix}")

    def _sync_format_controls(self) -> None:
        tab = self._current_tab()
        if tab is None:
            return
        font = tab.editor.currentFont()
        family = font.family()
        if family:
            self.font_combo.blockSignals(True)
            if self.font_combo.findText(family) != -1:
                self.font_combo.setCurrentText(family)
            self.font_combo.blockSignals(False)

        pt = round(tab.editor.fontPointSize() or font.pointSize() or 13)
        if pt > 0:
            self.font_size_combo.blockSignals(True)
            self.font_size_combo.setCurrentText(str(pt))
            self.font_size_combo.blockSignals(False)

    def _on_tab_changed(self, _index: int) -> None:
        tab = self._current_tab()
        if tab is not None:
            self.stack.setCurrentWidget(tab.editor)
            self._sync_format_controls()
        self._search_matches.clear()
        self._search_index = -1
        self.search_count_label.setText("")

    def open_file(self) -> bool:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "打开文档",
            "",
            "文档文件 (*.txt *.md *.html *.htm);;所有文件 (*)",
        )
        if not file_path:
            return False

        path = Path(file_path)
        try:
            doc = load_document(path)
        except OSError as exc:
            InfoBar.error(
                title="打开失败",
                content=str(exc),
                position=InfoBarPosition.TOP_RIGHT,
                duration=3000,
                parent=self,
            )
            return False

        self.add_new_tab(
            title=path.name,
            content=doc.content,
            is_html=doc.is_html,
            file_path=path,
            reuse_blank=True,
        )
        return True

    def save_current_file(self) -> bool:
        tab = self._current_tab()
        if tab is None:
            return False
        return self._save_tab(tab, force_dialog=tab.file_path is None)

    def save_current_file_as(self) -> bool:
        tab = self._current_tab()
        if tab is None:
            return False
        return self._save_tab(tab, force_dialog=True)

    def _save_tab(self, tab: EditorTab, *, force_dialog: bool) -> bool:
        target = tab.file_path
        if force_dialog or target is None:
            default_name = str(target) if target is not None else f"{tab.base_title}.txt"
            chosen, _ = QFileDialog.getSaveFileName(
                self,
                "保存文档",
                default_name,
                "纯文本 (*.txt);;Markdown (*.md);;富文本 HTML (*.html);;所有文件 (*)",
            )
            if not chosen:
                return False
            target = Path(chosen)

        try:
            save_document(
                target,
                plain_text=tab.editor.toPlainText(),
                html_text=tab.editor.toHtml(),
            )
        except OSError as exc:
            InfoBar.error(
                title="保存失败",
                content=str(exc),
                position=InfoBarPosition.TOP_RIGHT,
                duration=3000,
                parent=self,
            )
            return False

        tab.file_path = target
        tab.base_title = target.name
        tab.dirty = False
        self._refresh_tab_title(tab.route_key)
        InfoBar.success(
            title="已保存",
            content=f"已保存到 {target.name}",
            position=InfoBarPosition.TOP_RIGHT,
            duration=1800,
            parent=self,
        )
        return True

    def has_unsaved_changes(self) -> bool:
        return any(tab.dirty for tab in self._tabs.values())

    def confirm_close_all(self) -> bool:
        """Prompt before closing window if any tab has unsaved edits."""
        dirty_tabs = [tab for tab in self._tabs.values() if tab.dirty]
        if not dirty_tabs:
            return True
        names = "、".join(tab.base_title for tab in dirty_tabs[:3])
        if len(dirty_tabs) > 3:
            names += f" 等 {len(dirty_tabs)} 个文档"
        dialog = MessageBox(
            "存在未保存的文档",
            f"「{names}」尚未保存，确定直接放弃更改并关闭窗口吗？",
            self,
        )
        dialog.yesButton.setText("放弃并关闭")
        dialog.cancelButton.setText("返回编辑")
        return bool(dialog.exec())

    def _request_close_tab(self, index: int) -> None:
        if self.tab_bar.count() <= 1:
            InfoBar.warning(
                title="提示",
                content="至少保留一个标签页。",
                position=InfoBarPosition.TOP_RIGHT,
                duration=1800,
                parent=self,
            )
            return

        tab_item = self.tab_bar.tabItem(index)
        if tab_item is None:
            return
        route_key = tab_item.routeKey()
        tab = self._tabs.get(route_key)
        if tab is None:
            return

        if tab.dirty:
            dialog = MessageBox(
                "未保存的更改",
                f"文档「{tab.base_title}」有尚未保存的内容，是否在关闭前保存？",
                self,
            )
            dialog.yesButton.setText("保存并关闭")
            dialog.cancelButton.setText("放弃更改")
            if dialog.exec() and not self._save_tab(tab, force_dialog=tab.file_path is None):
                return

        self.tab_bar.removeTab(index)
        self._tabs.pop(route_key, None)
        self.stack.removeWidget(tab.editor)
        tab.editor.deleteLater()
        self._on_tab_changed(self.tab_bar.currentIndex())

    def _clear_current_editor(self) -> None:
        tab = self._current_tab()
        if tab is None or not tab.editor.toPlainText():
            return
        dialog = MessageBox("清空文档", f"确定清空「{tab.base_title}」的全部内容吗？", self)
        if dialog.exec():
            tab.editor.clear()

    def _toggle_bold(self) -> None:
        tab = self._current_tab()
        if tab is None:
            return
        current_weight = tab.editor.fontWeight()
        new_weight = (
            QFont.Weight.Normal
            if current_weight >= QFont.Weight.Bold
            else QFont.Weight.Bold
        )
        tab.editor.setFontWeight(new_weight)

    def _toggle_italic(self) -> None:
        tab = self._current_tab()
        if tab is not None:
            tab.editor.setFontItalic(not tab.editor.fontItalic())

    def _toggle_underline(self) -> None:
        tab = self._current_tab()
        if tab is not None:
            tab.editor.setFontUnderline(not tab.editor.fontUnderline())

    def _choose_font_color(self) -> None:
        tab = self._current_tab()
        initial = tab.editor.textColor() if tab is not None else QColor("#1f1f1f")
        color = QColorDialog.getColor(initial, self, "选择文字颜色")
        if color.isValid() and tab is not None:
            tab.editor.setTextColor(color)

    def _set_alignment(self, align: Qt.AlignmentFlag) -> None:
        self._with_editor(lambda e: e.setAlignment(align))

    def _change_font_family(self, family: str) -> None:
        if family:
            self._with_editor(lambda e: e.setFontFamily(family))

    def _change_font_size(self, size_text: str) -> None:
        try:
            size = float(size_text)
        except ValueError:
            return
        if 6 <= size <= 144:
            self._with_editor(lambda e: e.setFontPointSize(size))

    def _on_search_text_changed(self, text: str) -> None:
        if not text.strip():
            self._search_matches.clear()
            self._search_index = -1
            self.search_count_label.setText("")

    def _search_text(self, query: str) -> None:
        tab = self._current_tab()
        if tab is None:
            return
        pattern = query.strip()
        self._search_matches.clear()
        self._search_index = -1
        if not pattern:
            self.search_count_label.setText("")
            return

        doc = tab.editor.document()
        cursor = QTextCursor(doc)
        while not cursor.isNull() and not cursor.atEnd():
            cursor = doc.find(pattern, cursor)
            if not cursor.isNull():
                self._search_matches.append(QTextCursor(cursor))

        if not self._search_matches:
            self.search_count_label.setText("0/0")
            return

        self._search_index = 0
        self._focus_search_match()

    def _step_search(self, delta: int) -> None:
        if not self._search_matches:
            return
        self._search_index = (self._search_index + delta) % len(self._search_matches)
        self._focus_search_match()

    def _focus_search_match(self) -> None:
        tab = self._current_tab()
        if tab is None or not self._search_matches:
            return
        tab.editor.setTextCursor(self._search_matches[self._search_index])
        tab.editor.setFocus()
        self.search_count_label.setText(f"{self._search_index + 1}/{len(self._search_matches)}")

    def _run_ai_task(self, task_key: str) -> None:
        tab = self._current_tab()
        if tab is None:
            return
        if self._worker is not None and self._worker.isRunning():
            return

        content = tab.editor.toPlainText().strip()
        if not content:
            InfoBar.warning(
                title="内容为空",
                content="请先在编辑器中输入一些文本再调用 AI 助手。",
                position=InfoBarPosition.TOP_RIGHT,
                duration=2200,
                parent=self,
            )
            return

        label, prompt = _AI_PROMPTS[task_key]
        snippet = content[-1500:]
        self._ai_target_key = tab.route_key
        self._set_ai_busy(True, f"正在{label}…")

        worker = AIChatWorker(
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": snippet},
            ],
            parent=self,
        )
        worker.succeeded.connect(self._on_ai_succeeded)
        worker.failed.connect(self._on_ai_failed)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()

    def _set_ai_busy(self, busy: bool, text: str = "") -> None:
        self.ai_spinner.setVisible(busy)
        self.ai_status.setText(text)
        self.ai_button.setEnabled(not busy)

    def _on_ai_succeeded(self, reply: str) -> None:
        tab = self._tabs.get(self._ai_target_key or "") or self._current_tab()
        if tab is not None:
            tab.editor.append(reply)

    def _on_ai_failed(self, message: str) -> None:
        InfoBar.error(
            title="AI 调用失败",
            content=message,
            position=InfoBarPosition.TOP_RIGHT,
            duration=3500,
            parent=self,
        )

    def _on_worker_finished(self) -> None:
        self._set_ai_busy(False, "")
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None

    def shutdown_worker(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.requestInterruption()
            self._worker.wait(1500)
