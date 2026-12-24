from pathlib import Path

import numpy as np
import yaml


def _indices():
    spec = yaml.safe_load(
        (Path(__file__).resolve().parents[2] / "configs/joints.yaml").read_text(encoding="utf8")
    )
    return [spec["mediapipe_33_to_17"][name] for name in spec["canonical"]["order"]]


INDICES = _indices()


def mediapipe33_to_17(landmarks, vis_thr):
    points = np.asarray(landmarks, dtype=float)
    if points.shape != (33, 3) or not 0 <= vis_thr <= 1:
        raise ValueError("Expected 33 pixel landmarks and a visibility threshold in [0,1]")
    out = points[INDICES].copy()
    out[~np.isfinite(out).all(axis=1)] = 0
    out[:, 2] = np.clip(out[:, 2], 0, 1)
    out[out[:, 2] < vis_thr, 2] = 0
    return out
