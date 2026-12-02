"""Pytest configuration: make the in-repo ``app`` package importable.

The bridge deliberately has no ``pyproject.toml``/installable package in Phase 1;
tests run straight from a checkout. This keeps the repo layout aligned with
PROJECT_SPEC §15 while remaining import-order independent.
"""

from __future__ import annotations

import sys
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parents[1]
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))
