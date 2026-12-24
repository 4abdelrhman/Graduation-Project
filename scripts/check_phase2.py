"""Run a labelled three-clip check in a fresh results folder."""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from src.app.pipeline import main as pipeline
from src.common.jsonl import read_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fall", type=Path, required=True)
    parser.add_argument("--adl", type=Path, required=True)
    parser.add_argument("--held-out", type=Path, required=True)
    args = parser.parse_args()
    clips = {"fall": args.fall, "adl": args.adl, "held-out": args.held_out}
    if len({p.resolve() for p in clips.values()}) != 3 or not all(
        p.is_file() for p in clips.values()
    ):
        parser.error("Select three distinct video files")
    folder = Path("results") / datetime.now().strftime("check-%Y%m%d-%H%M%S-%f")
    summary = {}
    for label, video in clips.items():
        out = folder / label / "frames.jsonl"
        print(f"Processing {label} in {out.parent}", flush=True)
        if pipeline(["--video", str(video), "--out", str(out)]):
            return 2
        subprocess.run(
            [sys.executable, str(Path(__file__).with_name("walking_skeleton.py")), str(out)],
            check=True,
        )
        report = json.loads(out.with_name("quality.json").read_text(encoding="utf8"))
        report["candidates"] = sum(1 for _ in read_records(out.with_name("events.jsonl")))
        summary[label] = report
    gates = {
        "single_person_adl_coverage": summary["adl"]["coverage_pass"] is True,
        "held_out_jitter": summary["held-out"]["jitter_pass"] is True,
        "fall_demo": summary["fall"]["candidates"] >= 1,
        "adl_demo": summary["adl"]["candidates"] == 0 and summary["adl"]["pose_failure_rate"] < 1,
        "all_frames": all(
            q["frames"] == q["records"] and not q["decode_errors"] and q["mode"] == "single"
            for q in summary.values()
        ),
    }
    path = folder / "summary.json"
    path.write_text(json.dumps(dict(checks=gates, clips=summary), indent=2) + "\n", encoding="utf8")
    print(path, json.dumps(gates, indent=2))
    return 0 if all(gates.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
