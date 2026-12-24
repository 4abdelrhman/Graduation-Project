from types import SimpleNamespace

import numpy as np
import pytest

from src.pose.joint_map import mediapipe33_to_17
from src.pose.mediapipe_pose import PoseEstimator


def test_every_slot_and_visibility():
    pts = np.column_stack((np.arange(33), np.arange(33) + 40, np.ones(33)))
    pts[11, 2] = 0.29
    pts[12, 2] = 0.30
    out = mediapipe33_to_17(pts, 0.30)
    assert out.shape == (17, 3)
    assert out[:, 0].tolist() == [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
    assert out[5, 2] == 0 and out[6, 2] == 0.3
    with pytest.raises(ValueError):
        mediapipe33_to_17(pts[:-1], 0)


def test_crop_to_pixels_and_rgb():
    est = PoseEstimator.__new__(PoseEstimator)

    def process(image):
        assert image[0, 0].tolist() == [3, 2, 1]
        p = SimpleNamespace(x=0.5, y=0.5, visibility=0.8)
        return SimpleNamespace(pose_landmarks=SimpleNamespace(landmark=[p] * 33))

    est.model = SimpleNamespace(process=process)
    image = np.full((200, 200, 3), [1, 2, 3], dtype=np.uint8)
    out = est.estimate(image, (25, 50, 100, 100))
    np.testing.assert_allclose(out[0], [75, 100, 0.8])


def test_installed_mediapipe_blank():
    pytest.importorskip("mediapipe")
    from src.common.config import load_config

    est = PoseEstimator(load_config()["pose"])
    try:
        assert est.estimate(np.zeros((100, 100, 3), dtype=np.uint8), (0, 0, 100, 100)) is None
    finally:
        est.close()
