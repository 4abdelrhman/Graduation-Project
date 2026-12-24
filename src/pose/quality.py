"""Streaming diagnostics. Only compare joints measured in three consecutive frames."""

from collections import Counter

import numpy as np


class Quality:
    def __init__(self):
        self.frames = self.rows = self.failed = self.missing = self.errors = self.switches = 0
        self.counts = Counter()
        self.visibility = 0.0
        self.prev = {}
        self.total = 0.0
        self.n = 0
        self.last_id = None

    def add(self, record):
        a = record if isinstance(record, dict) else record.to_dict()
        self.rows += 1
        self.failed += int(not a["pose_valid"])
        pts = np.asarray(a["joints"])
        self.visibility += float(pts[:, 2].mean())
        key = (a["video_id"], a["track_id"])
        t = a["frame_index"]
        if not a["track_id"]:
            self.missing += 1
            return
        self.counts[key] += 1
        if not a["pose_valid"]:
            self.prev.pop(key, None)
            return
        last, history = self.prev.get(key, (-1, []))
        if t != last + 1:
            history = []
        if len(history) == 2:
            x, y = history
            ok = (x[:, 2] > 0) & (y[:, 2] > 0) & (pts[:, 2] > 0)
            diff = np.abs(pts[ok, :2] - 2 * y[ok, :2] + x[ok, :2])
            self.total += float(diff.sum())
            self.n += diff.size
        self.prev[key] = (t, [*history[-1:], pts])

    def summary(self):
        return dict(
            pose_failure_rate=self.failed / max(1, self.rows),
            mean_visibility=self.visibility / max(1, self.rows),
            jitter=self.total / self.n if self.n else None,
        )


def _metric(records, key):
    q = Quality()
    for row in records:
        q.add(row)
    return q.summary()[key]


def pose_failure_rate(records):
    return _metric(records, "pose_failure_rate")


def mean_visibility(records):
    return _metric(records, "mean_visibility")


def jitter(records):
    return _metric(records, "jitter")
