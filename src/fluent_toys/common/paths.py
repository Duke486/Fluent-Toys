"""Filesystem and bundled resource path helpers."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def package_root() -> Path:
    """Return the package root directory, supporting PyInstaller bundles."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "fluent_toys"
    return Path(__file__).resolve().parent.parent


RESOURCES_DIR = package_root() / "resources"
IMAGES_DIR = RESOURCES_DIR / "images"
PUZZLE_IMAGES_DIR = IMAGES_DIR / "puzzle"
QSS_DIR = RESOURCES_DIR / "qss"


def image_path(relative: str) -> Path:
    """Resolve an image asset inside the package resources directory."""
    return IMAGES_DIR / relative


def qss_path(theme_name: str, sheet_name: str) -> Path:
    """Resolve a QSS file for the given theme ('light' or 'dark')."""
    return QSS_DIR / theme_name / f"{sheet_name}.qss"


def user_config_dir() -> Path:
    """Return a writable per-user configuration directory outside the repo."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        path = base / "FluentToys"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        path = base / "fluent-toys"
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_file_path() -> Path:
    """Return the persistent JSON config file path."""
    return user_config_dir() / "config.json"
