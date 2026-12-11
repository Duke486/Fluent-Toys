"""Application-wide Qt signals."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal


class SignalBus(QObject):
    """Central event bus for cross-window UI updates."""

    mica_enable_changed = Signal(bool)
    ai_config_changed = Signal()


signal_bus = SignalBus()
