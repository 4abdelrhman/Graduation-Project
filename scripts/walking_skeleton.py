"""TEMPORARY — replaced by Phase 4 rules. Never import into production."""

import argparse
from collections import defaultdict, deque
from math import atan2, degrees
from pathlib import Path
from uuid import uuid4

from src.alert.console import notify
from src.common.jsonl import read_records, write_records

WINDOW = 2.0
DROP = 0.25  # fraction of the earlier upright box height, positive down


class CandidateDetector:
    """Temporary demo state. Create one instance per source."""

    def __init__(self):
        self.windows = defaultdict(deque)
        self.cooldown = {}

    def update(self, row):
        windows = self.windows
        cooldown = self.cooldown
        now = row["timestamp_s"]
        for old in list(windows):
            if now > max(cooldown.get(old, 0), windows[old][-1][0] + WINDOW if windows[old] else 0):
                del windows[old]
                cooldown.pop(old, None)
        if not row["track_id"] or not row["frame_ok"] or not row["pose_valid"]:
            return None
        key = (row["video_id"], row["track_id"])
        pts = row["joints"]
        if any(pts[i][2] <= 0 for i in (5, 6, 11, 12)):
            return None
        sx, sy = [(pts[5][i] + pts[6][i]) / 2 for i in (0, 1)]
        hx, hy = [(pts[11][i] + pts[12][i]) / 2 for i in (0, 1)]
        angle = degrees(atan2(abs(hx - sx), hy - sy))
        t = row["timestamp_s"]
        q = windows[key]
        if q and (t <= q[-1][0] or t - q[-1][0] > 0.5):
            q.clear()
        while q and t - q[0][0] > WINDOW:
            q.popleft()
        # Normalize by the largest recent body box to limit perspective effects.
        height = max([row["bbox"][3], *(h for _, _, h in q)])
        drop = max((hy - old for when, old, _ in q if t - when <= 0.5), default=0)
        ratio = drop / height if height > 0 else 0
        q.append((t, hy, row["bbox"][3]))
        if ratio > DROP and t >= cooldown.get(key, 0):
            cooldown[key] = t + WINDOW
            q.clear()
            return dict(
                event_id=uuid4().hex,
                kind="demo_candidate",
                video_id=key[0],
                subject_id=row["subject_id"],
                track_id=key[1],
                t_candidate=t,
                hip_drop_ratio=ratio,
                torso_angle_deg=angle,
            )


def candidates(records):
    detector = CandidateDetector()
    for row in records:
        event = detector.update(row)
        if event:
            yield event


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("--events", type=Path)
    args = parser.parse_args()
    path = args.events or args.frames.with_name("events.jsonl")
    if path.resolve() == args.frames.resolve() or path.suffix.lower() != ".jsonl":
        parser.error("Choose a separate .jsonl events path")
    count = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    for event in candidates(read_records(args.frames)):
        notify(event)
        write_records(path, [event], append=True)
        count += 1
    print(f"Demo candidates this run: {count}")


if __name__ == "__main__":
    main()
