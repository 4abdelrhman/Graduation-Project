"""YOLOv8 person detection wrapper.

Imports ultralytics lazily so importing this module does not require the heavy
dependency unless detection is actually used.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from src.common.types import Detection


class PersonDetector:
    """Detect people in RGB/BGR frames using an Ultralytics YOLO model."""

    def __init__(
        self,
        model_name: str | Path = "yolov8n.pt",
        *,
        conf: float = 0.40,
        iou: float = 0.50,
        classes: list[int] | tuple[int, ...] | None = None,
    ) -> None:
        self.model_name = str(model_name)
        self.conf = float(conf)
        self.iou = float(iou)
        self.classes = [0] if classes is None else [int(c) for c in classes]
        self._model: Any | None = None

    def _load(self) -> Any:
        if self._model is not None:
            return self._model
        try:
            from ultralytics import YOLO  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - exercised in vision envs
            raise ImportError(
                "ultralytics is required for person detection. Install it with: "
                'pip install -e ".[vision]"'
            ) from exc
        self._model = YOLO(self.model_name)
        return self._model

    def detect(self, frame: np.ndarray, *, frame_index: int, timestamp_s: float) -> list[Detection]:
        """Return person detections for a single frame.

        Bounding boxes are ``[x, y, w, h]`` in original frame pixels.
        """
        if frame is None:
            return []
        if not isinstance(frame, np.ndarray) or frame.size == 0:
            return []

        model = self._load()
        results = model.predict(
            frame,
            conf=self.conf,
            iou=self.iou,
            classes=self.classes,
            verbose=False,
        )
        if not results:
            return []

        result = results[0]
        boxes = getattr(result, "boxes", None)
        if boxes is None or len(boxes) == 0:
            return []

        xyxy = boxes.xyxy
        confs = boxes.conf
        # ultralytics returns tensors; tolerate plain arrays for tests/mocks.
        xyxy_arr = xyxy.cpu().numpy() if hasattr(xyxy, "cpu") else np.asarray(xyxy)
        conf_arr = confs.cpu().numpy() if hasattr(confs, "cpu") else np.asarray(confs)

        height, width = frame.shape[:2]
        detections: list[Detection] = []
        for (x1, y1, x2, y2), score in zip(xyxy_arr, conf_arr, strict=False):
            x1f = float(max(0.0, min(float(x1), float(width))))
            y1f = float(max(0.0, min(float(y1), float(height))))
            x2f = float(max(0.0, min(float(x2), float(width))))
            y2f = float(max(0.0, min(float(y2), float(height))))
            w = max(0.0, x2f - x1f)
            h = max(0.0, y2f - y1f)
            if w <= 0.0 or h <= 0.0:
                continue
            detections.append(
                Detection(
                    frame_index=int(frame_index),
                    timestamp_s=float(timestamp_s),
                    bbox=(x1f, y1f, w, h),
                    bbox_conf=float(score),
                    track_id=0,
                    role="resident",
                )
            )
        return detections


__all__ = ["PersonDetector"]
