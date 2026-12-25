"""Application entry point (launches GUI by default, or CLI with --cli)."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from source.cli.main_menu import menu
from source.gui import run_gui


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    if "--cli" in args:
        menu()
    else:
        run_gui()


if __name__ == "__main__":
    main()
