"""CLI entrypoint for `python -m fluent_toys [hub|calculator|puzzle|editor]`."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .apps import launcher
from .apps.calculator import window as calculator_window
from .apps.editor import window as editor_window
from .apps.puzzle import window as puzzle_window


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="fluent-toys",
        description="Fluent-Toys: PySide6 Fluent Design desktop utilities.",
    )
    parser.add_argument(
        "app",
        nargs="?",
        default="hub",
        choices=("hub", "calculator", "puzzle", "editor"),
        help="Sub-application to launch (default: hub).",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    runners = {
        "hub": launcher.run,
        "calculator": calculator_window.run,
        "puzzle": puzzle_window.run,
        "editor": editor_window.run,
    }
    return runners[args.app]()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
