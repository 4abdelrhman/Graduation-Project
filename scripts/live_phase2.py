"""Local Phase 2 preview. No recording by default. Press Q or Esc to stop."""

import argparse
import math
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path
from threading import Condition, Thread
from time import perf_counter

import cv2

from src.alert.console import notify
from src.app.phase2 import records
from src.capture.playback import Frame, iter_frames
from src.common.config import load_config
from src.common.jsonl import write_records
from src.pose.overlay import draw_tracks

if __package__:
    from .walking_skeleton import CandidateDetector
else:
    from walking_skeleton import CandidateDetector

TITLE = "Phase 2 | local preview | Q / Esc to exit"


class Camera:
    """Read on a dedicated thread, keeping only the latest camera sample."""

    def __init__(self, index):
        self.index = index
        self.ready = Condition()
        self.stop = False
        self.latest = None
        self.error = None

    def read(self):
        cap = None
        try:
            cap = cv2.VideoCapture(self.index)
            if not cap.isOpened():
                raise OSError(
                    f"Cannot open camera {self.index}. Close other apps or try --camera 1."
                )
            fps = cap.get(cv2.CAP_PROP_FPS)
            if not math.isfinite(fps) or fps <= 0:
                fps = 30.0
            start = perf_counter()
            while not self.stop:
                ok, img = cap.read()
                if not ok or img is None:
                    raise OSError("Camera disconnected or unavailable")
                with self.ready:
                    self.latest = (perf_counter() - start, fps, img)
                    self.ready.notify()
        except Exception as exc:
            with self.ready:
                self.error = exc
                self.ready.notify()
        finally:
            if cap is not None:
                cap.release()

    def frames(self):
        worker = Thread(target=self.read, daemon=True)
        worker.start()
        i = 0
        try:
            while True:
                with self.ready:
                    if not self.ready.wait_for(
                        lambda: self.latest is not None or self.error is not None, timeout=15
                    ):
                        raise OSError("Camera timed out")
                    if self.error is not None:
                        raise OSError(str(self.error)) from self.error
                    t, fps, image = self.latest
                    self.latest = None
                yield Frame(i, t, fps, image)
                i += 1
        finally:
            self.stop = True
            worker.join(timeout=2)


class Preview:
    def __init__(self, folder=None, show=True):
        self.folder = folder
        self.show = show
        self.detector = CandidateDetector()
        self.alert_until = -1.0
        self.alert_id = None
        self.count = 0
        self.previous = None
        self.speed = 0.0
        if folder:
            (folder / "events.jsonl").touch()

    def __call__(self, frame, rows):
        now = perf_counter()
        if self.previous is not None:
            rate = 1 / max(now - self.previous, 1e-6)
            self.speed = rate if not self.speed else 0.85 * self.speed + 0.15 * rate
        self.previous = now
        ready = []
        for row in rows:
            event = self.detector.update(row.to_dict())
            if (
                row.track_id
                and row.pose_valid
                and all(row.joints[k][2] > 0 for k in (5, 6, 11, 12))
            ):
                ready.append(row.track_id)
            if event:
                self.count += 1
                self.alert_until = now + 3
                self.alert_id = event["track_id"]
                notify(event)
                if self.folder:
                    write_records(self.folder / "events.jsonl", [event], append=True)
        if self.show:
            if frame.image is not None:
                screen = draw_tracks(frame.image, rows)
                text = (
                    "Monitoring | ID " + ", ".join(map(str, ready))
                    if ready
                    else "Show shoulders and hips"
                )
                color = (52, 94, 46) if ready else (16, 88, 154)
                if now < self.alert_until:
                    text = f"POSSIBLE FALL | ID {self.alert_id} | DEMO"
                    color = (32, 32, 187)
                width = screen.shape[1]
                scale = min(0.58, width / 900)
                screen = cv2.copyMakeBorder(screen, 42, 0, 0, 0, cv2.BORDER_CONSTANT, value=color)
                cv2.putText(
                    screen,
                    text,
                    (9, 27),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    scale,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    screen,
                    f"{self.speed:.1f} fps",
                    (int(0.8 * width), 27),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    scale,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
                cv2.imshow(TITLE, screen)
            if (
                cv2.waitKey(1) & 255 in (27, ord("q"), ord("Q"))
                or cv2.getWindowProperty(TITLE, cv2.WND_PROP_VISIBLE) < 1
            ):
                return False
        return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--camera", type=int, default=0)
    source.add_argument("--video", type=Path, help="Replay a clip using the same preview")
    parser.add_argument(
        "--save-json", action="store_true", help="Save local track and event metadata only"
    )
    parser.add_argument("--headless", action="store_true", help="Test on a clip without a window")
    args = parser.parse_args(argv)
    if args.headless and not args.video:
        parser.error("--headless requires --video")
    session = datetime.now().strftime("live-%Y%m%d-%H%M%S-%f")
    folder = Path("results") / session if args.save_json else None
    if folder:
        folder.mkdir(parents=True)
        print("Metadata folder:", folder)
    config = load_config()
    preview = Preview(folder, not args.headless)
    video_id = args.video.stem if args.video else session
    frames = iter_frames(args.video) if args.video else Camera(args.camera).frames()
    print("Loading Phase 2 | Q or Esc to stop | experimental local alerts", flush=True)
    try:
        if preview.show:
            cv2.namedWindow(TITLE, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(TITLE, 960, 780)
        with (
            closing(frames),
            closing(
                records(frames, config, video_id, "unknown", folder, overlay=False, preview=preview)
            ) as stream,
        ):
            if folder:
                write_records(folder / "frames.jsonl", stream)
            else:
                for _ in stream:
                    pass
    except KeyboardInterrupt:
        print("Stopped")
    except (cv2.error, OSError, ValueError, ImportError) as exc:
        print(f"Live preview failed: {exc}", file=sys.stderr)
        return 2
    finally:
        if preview.show:
            cv2.destroyAllWindows()
    print(f"Demo candidates: {preview.count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
