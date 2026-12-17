"""Supports both `python -m madf` and `python ~/.ai-setup/madf`."""
import sys
from pathlib import Path

if not __package__:
    sys.path[0] = str(Path(__file__).resolve().parent.parent)

from madf.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
