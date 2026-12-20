"""Video capture sources.

Phase 1 provides file playback. Live capture is a stub until the demo phase.
"""

from .playback import Frame, iter_frames

__all__ = ["Frame", "iter_frames"]
