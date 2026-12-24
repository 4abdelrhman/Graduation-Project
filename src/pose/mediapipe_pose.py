"""Independent temporal context per track, using original-frame pixel coordinates."""

import numpy as np

SUPPORTED_MEDIAPIPE_VERSION = "0.10.21"


class PoseEstimator:
    def __init__(self, config):
        import mediapipe as mp

        version = getattr(mp, "__version__", "unknown")
        if version != SUPPORTED_MEDIAPIPE_VERSION or not hasattr(mp, "solutions"):
            raise RuntimeError(
                f"mediapipe=={SUPPORTED_MEDIAPIPE_VERSION} is required (found {version}). "
                'Reinstall with: pip install -c constraints.txt -e ".[dev,vision]"'
            )

        self.model = mp.solutions.pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=False,
            min_detection_confidence=config["min_detection_confidence"],
            min_tracking_confidence=config["min_tracking_confidence"],
        )

    def estimate(self, image, bbox):
        x, y, w, h = bbox
        height, width = image.shape[:2]
        left, top = max(0, int(x - 0.12 * w)), max(0, int(y - 0.12 * h))
        right, bottom = (
            min(width, int(np.ceil(x + 1.12 * w))),
            min(height, int(np.ceil(y + 1.12 * h))),
        )
        if right <= left or bottom <= top:
            return None
        rgb = np.ascontiguousarray(image[top:bottom, left:right, ::-1])
        result = self.model.process(rgb)
        if not result.pose_landmarks:
            return None
        return np.array(
            [
                [left + p.x * (right - left), top + p.y * (bottom - top), p.visibility]
                for p in result.pose_landmarks.landmark
            ]
        )

    def close(self):
        self.model.close()
