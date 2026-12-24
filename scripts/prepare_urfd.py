"""Optional academic demo. Keep all URFD data outside Git. See docs/PHASE2.md."""

import argparse
import hashlib
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from zipfile import ZipFile

DIGESTS = {
    "fall-01": "e5ff96108d322d7fe5ba6871a4c50d9c26c59e74abea03d2b69b6be56521736f",
    "adl-03": "d1fb6a98ea0121c58a05563035b5f25d21774c4a755a0f5b78b86867ee098b00",
    "adl-02": "e66e837f4d685a02243798eaac7d4bd75fb1c2bf4a57cb18df8c1e4b8366550e",
}
BASE = "https://fenix.ur.edu.pl/~mkepski/ds/data/"


def prepare(folder, name, download):
    import cv2
    import numpy as np

    stem = f"{name}-cam0-rgb"
    archive = folder / (stem + ".zip")
    if not archive.exists():
        if not download:
            raise FileNotFoundError(f"Missing {archive}. See docs/PHASE2.md")
        print(f"Downloading {stem}", flush=True)
        tmp = archive.with_suffix(".part")
        with (
            urllib.request.urlopen(BASE + archive.name, timeout=90) as source,
            tmp.open("wb") as dst,
        ):
            shutil.copyfileobj(source, dst)
        tmp.replace(archive)
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGESTS[name]:
            raise ValueError(f"Unexpected archive content: {archive}. Verify the source.")
    out = folder / f"{name}.avi"
    if out.exists():
        return out
    tmp = folder / f"{name}.partial.avi"
    with ZipFile(archive) as z:
        entries = sorted(p for p in z.namelist() if p.endswith(".png"))
        writer = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"FFV1"), 30.0, (640, 480))
        if not writer.isOpened():
            raise OSError("OpenCV requires FFV1 video support")
        try:
            for entry in entries:
                image = cv2.imdecode(np.frombuffer(z.read(entry), np.uint8), cv2.IMREAD_COLOR)
                if image is None or image.shape[:2] != (480, 640):
                    raise ValueError(entry)
                writer.write(image)
        finally:
            writer.release()
    tmp.replace(out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download",
        action="store_true",
        help="Fetch three URFD archives for noncommercial academic use (CC BY-NC-SA 4.0)",
    )
    parser.add_argument(
        "--run", action="store_true", help="Run the Phase 2 check after preparation"
    )
    args = parser.parse_args()
    folder = Path("data/raw/urfd/phase2")
    folder.mkdir(parents=True, exist_ok=True)
    fall, adl, held = [str(prepare(folder, name, args.download)) for name in DIGESTS]
    if args.run:
        return subprocess.call(
            [
                sys.executable,
                str(Path(__file__).with_name("check_phase2.py")),
                "--fall",
                fall,
                "--adl",
                adl,
                "--held-out",
                held,
            ]
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
