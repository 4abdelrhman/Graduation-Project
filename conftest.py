"""Pytest bootstrap.

Presence of this file makes pytest prepend the repository root to ``sys.path``, so
``import src`` works even when the package is not installed in editable mode.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
