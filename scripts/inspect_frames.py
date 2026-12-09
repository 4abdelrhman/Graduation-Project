"""Inspect frame JSONL output.

Prints the first N records and a per-frame detection count summary.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from src.common.jsonl import read_records


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inspect Phase 1 frame JSONL output")
    parser.add_argument("path", help="Path to frames.jsonl")
    parser.add_argument("--limit", type=int, default=20, help="Max records to print (default: 20)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.path)
    if not path.is_file():
        raise SystemExit(f"file not found: {path}")

    per_frame: Counter[int] = Counter()
    total = 0
    for record in read_records(path):
        total += 1
        frame_index = int(record.get("frame_index", -1))
        # Count person detections; frame_ok false / zero bbox records are still frame rows.
        bbox = record.get("bbox", [0, 0, 0, 0])
        has_person = bool(record.get("frame_ok")) and any(float(v) != 0.0 for v in bbox)
        if has_person:
            per_frame[frame_index] += 1
        else:
            per_frame.setdefault(frame_index, 0)

        if total <= args.limit:
            print(json.dumps(record, ensure_ascii=False))

    print("---")
    print(f"records={total} frames={len(per_frame)}")
    for frame_index in sorted(per_frame):
        print(f"frame={frame_index} detections={per_frame[frame_index]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
