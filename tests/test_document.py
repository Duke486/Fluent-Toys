"""Tests for Shizuku Editor document I/O and AI canvas extraction."""

from __future__ import annotations

from pathlib import Path

from fluent_toys.apps.editor.document import (
    extract_canvas_reply,
    load_document,
    save_document,
)


def test_save_and_load_plain_and_html(tmp_path: Path) -> None:
    txt_file = tmp_path / "note.txt"
    save_document(txt_file, plain_text="你好，世界", html_text="<html><body>你好</body></html>")
    loaded_txt = load_document(txt_file)
    assert not loaded_txt.is_html
    assert loaded_txt.content == "你好，世界"

    html_file = tmp_path / "styled.html"
    save_document(html_file, plain_text="你好", html_text="<html><body><b>你好</b></body></html>")
    loaded_html = load_document(html_file)
    assert loaded_html.is_html
    assert "<b>你好</b>" in loaded_html.content


def test_load_gb18030_fallback(tmp_path: Path) -> None:
    gb_file = tmp_path / "legacy.txt"
    gb_file.write_bytes("中文旧编码测试".encode("gb18030"))
    loaded = load_document(gb_file)
    assert loaded.content == "中文旧编码测试"
    assert loaded.encoding == "gb18030"


def test_extract_canvas_reply() -> None:
    chat, canvas = extract_canvas_reply("这是初稿：===春风吹又生===")
    assert chat == "这是初稿："
    assert canvas == "春风吹又生"

    plain_chat, empty_canvas = extract_canvas_reply("普通聊天内容")
    assert plain_chat == "普通聊天内容"
    assert empty_canvas == ""
