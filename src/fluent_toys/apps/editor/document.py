"""Pure Python document file I/O helpers for Shizuku Editor."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

HTML_SUFFIXES = {".html", ".htm"}


@dataclass(frozen=True)
class LoadedDocument:
    """Content loaded from disk together with format metadata."""

    path: Path
    content: str
    is_html: bool
    encoding: str


def is_html_path(path: Path) -> bool:
    return path.suffix.lower() in HTML_SUFFIXES


def looks_like_html(text: str) -> bool:
    head = text.lstrip()[:64].lower()
    return head.startswith("<!doctype html") or head.startswith("<html")


def load_document(path: Path) -> LoadedDocument:
    """Read a text or HTML document with UTF-8 / GB18030 encoding fallback."""
    raw = path.read_bytes()
    decoded = ""
    used_encoding = "utf-8"
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            decoded = raw.decode(enc)
            used_encoding = enc
            break
        except UnicodeDecodeError:
            continue
    else:
        decoded = raw.decode("utf-8", errors="replace")
        used_encoding = "utf-8"

    html_flag = is_html_path(path) or looks_like_html(decoded)
    return LoadedDocument(path=path, content=decoded, is_html=html_flag, encoding=used_encoding)


def save_document(path: Path, *, plain_text: str, html_text: str) -> None:
    """Save rich HTML when extension is .html/.htm, otherwise save clean UTF-8 plain text."""
    content = html_text if is_html_path(path) else plain_text
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def extract_canvas_reply(response: str) -> tuple[str, str]:
    """Split an AI response into (chat_text, canvas_text) using `===...===` delimiters."""
    start = response.find("===")
    if start == -1:
        return response.strip(), ""
    end = response.find("===", start + 3)
    if end == -1:
        return response.strip(), ""

    canvas = response[start + 3 : end].strip()
    before = response[:start].strip()
    after = response[end + 3 :].strip()
    chat_parts = [part for part in (before, after) if part]
    chat_text = "\n".join(chat_parts) or "内容已生成在右侧画布中。"
    return chat_text, canvas
