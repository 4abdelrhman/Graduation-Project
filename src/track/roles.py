"""A temporary track number is never proof of identity."""


def assign_role(track_age: int, entry_frame: int, mode: str) -> str:
    # Entry behaviour and enrolment belong to Phase 8.
    if mode not in ("single", "multi"):
        raise ValueError("track.mode must be single or multi")
    return "resident" if mode == "single" else "unknown"
