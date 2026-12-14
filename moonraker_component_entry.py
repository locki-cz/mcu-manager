"""Moonraker component entry point for an mcu-manager checkout."""

from pathlib import Path
import sys


REPO_PATH = Path.home() / "mcu-manager"
repo = str(REPO_PATH)
if repo not in sys.path:
    sys.path.insert(0, repo)

from mcu_manager.moonraker_component import load_component  # noqa: E402, F401
