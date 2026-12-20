"""Process a video: detect people, save JSONL records, save annotated video, and preview.

Same as run_video.py (kept for convenience / older name).

Usage:
    python scripts/visualize_detections.py fall-01-cam0.mp4
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow `from run_video import main` when executed as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_video import main  # noqa: E402, I001


if __name__ == "__main__":
    raise SystemExit(main())
