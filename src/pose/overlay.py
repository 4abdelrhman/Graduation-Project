"""Draw each track on a copy, never on the pose input."""

import numpy as np

EDGES = [
    (0, 1),
    (0, 2),
    (1, 3),
    (2, 4),
    (5, 6),
    (5, 7),
    (7, 9),
    (6, 8),
    (8, 10),
    (5, 11),
    (6, 12),
    (11, 12),
    (11, 13),
    (13, 15),
    (12, 14),
    (14, 16),
]


class Overlay:
    def __init__(self, path):
        self.path = path
        self.writer = None
        self.pending = 0

    def write(self, frame, rows):
        import cv2

        if frame.image is None:
            if self.writer is None:
                self.pending += 1
            else:
                self.writer.write(self.blank)
            return
        image = draw_tracks(frame.image, rows)
        h, w = image.shape[:2]
        if self.writer is None:
            self.blank = np.zeros_like(image)
            self.writer = cv2.VideoWriter(
                str(self.path), cv2.VideoWriter_fourcc(*"mp4v"), frame.fps, (w, h)
            )
            if not self.writer.isOpened():
                raise OSError(f"Cannot write {self.path}")
            for _ in range(self.pending):
                self.writer.write(self.blank)
        self.writer.write(image)

    def close(self):
        if self.writer is not None:
            self.writer.release()


def draw_tracks(source, rows):
    import cv2

    image = source.copy()
    for row in rows:
        x, y, bw, bh = map(int, row.bbox)
        color = (100, 230, 75) if row.pose_valid else (30, 145, 255)
        label = "No track"
        if row.track_id:
            label = f"ID {row.track_id} | " + ("pose OK" if row.pose_valid else "pose unavailable")
            cv2.rectangle(image, (x, y), (x + bw, y + bh), color, 2)
        cv2.putText(
            image, label, (max(4, x), max(20, y - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2
        )
        points = {i: (round(px), round(py)) for i, (px, py, c) in enumerate(row.joints) if c > 0}
        for a, b in EDGES:
            if a in points and b in points:
                cv2.line(image, points[a], points[b], (245, 210, 40), 2, cv2.LINE_AA)
        for p in points.values():
            cv2.circle(image, p, 3, (20, 60, 255), -1)
    return image
