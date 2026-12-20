"""Live camera capture stub.

The interface matches playback so the pipeline can swap sources later.
"""

from __future__ import annotations

from collections.abc import Iterator

from .playback import Frame


def iter_frames(*args: object, **kwargs: object) -> Iterator[Frame]:
    """Placeholder for live capture (webcam/RTSP)."""
    raise NotImplementedError(
        "live capture is not implemented yet; use video playback (Phase 1) "
        "or add live capture in the demo phase"
    )


__all__ = ["Frame", "iter_frames"]
