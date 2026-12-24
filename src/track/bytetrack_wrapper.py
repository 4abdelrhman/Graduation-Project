"""Keep one YOLO/ByteTrack session per video."""

import numpy as np

from src.common.types import Detection
from src.detect.yolo_person import PersonDetector
from src.track.roles import assign_role


class Tracker(PersonDetector):
    def __init__(self, detect, track):
        super().__init__(
            detect["model"],
            conf=track.get("low_conf", 0.10),
            iou=detect["iou"],
            classes=detect["classes"],
        )
        self.mode = track["mode"]
        assign_role(0, 0, self.mode)
        self.tracker = track["tracker"]
        self.max_age = int(track["max_age"])
        if self.max_age < 0:
            raise ValueError("max_age must be nonnegative")
        self.ids = {}
        self.serial = 0

    def update(self, frame):
        i = frame.index
        self.ids = {k: v for k, v in self.ids.items() if i - v[1] <= self.max_age + 1}
        if frame.image is None:
            return []
        results = self._load().track(
            frame.image,
            tracker=self.tracker,
            persist=True,
            conf=self.conf,
            iou=self.iou,
            classes=self.classes,
            verbose=False,
        )
        boxes = results[0].boxes if results else None
        if boxes is None or boxes.id is None:
            return []
        height, width = frame.image.shape[:2]
        found = []
        for raw, rect, score in zip(
            boxes.id.tolist(), boxes.xyxy.tolist(), boxes.conf.tolist(), strict=True
        ):
            x, y, r, b = np.clip(rect, 0, [width, height, width, height]).tolist()
            if r <= x or b <= y:
                continue
            key = int(raw)
            if key not in self.ids:
                self.serial += 1
                self.ids[key] = (self.serial, i, i)
            tid, _, entry = self.ids[key]
            self.ids[key] = (tid, i, entry)
            found.append(
                Detection(
                    i,
                    frame.timestamp_s,
                    (x, y, r - x, b - y),
                    float(score),
                    tid,
                    assign_role(i - entry + 1, entry, self.mode),
                )
            )
        if self.mode == "single" and found:
            return [max(found, key=lambda d: d.bbox_conf)]
        return found
