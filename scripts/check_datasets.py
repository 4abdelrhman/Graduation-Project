"""Dataset presence check.

Reports which datasets are mounted locally and prints the access URL for the rest.
Never downloads anything, never writes to ``data/``. Deliberately dependency-free so it
runs before the package is installed.

    python scripts/check_datasets.py
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Dataset:
    name: str
    relative_path: str
    required: bool
    access: str
    note: str


DATASETS: tuple[Dataset, ...] = (
    Dataset(
        name="UP-Fall",
        relative_path="raw/upfall",
        required=True,
        access="https://sites.google.com/upf.edu/upfall-dataset/",
        note="primary training + subject-independent evaluation",
    ),
    Dataset(
        name="URFD",
        relative_path="raw/urfd",
        required=True,
        access="http://fenix.ur.edu.pl/~mkepski/ds/uf.html",
        note="cross-dataset generalisation test",
    ),
    Dataset(
        name="NTU RGB+D (skeleton only)",
        relative_path="raw/ntu_skeleton",
        required=False,
        access="https://rose1.ntu.edu.sg/dataset/actionRecognition/",
        note="optional 60-class pretraining, 10-day time box",
    ),
    Dataset(
        name="Le2i",
        relative_path="raw/le2i",
        required=False,
        access="see docs/DATASETS.md (mirror varies; verify licence first)",
        note="conditional on licence; extra scenes for robustness",
    ),
    Dataset(
        name="Multi Cameras Fall",
        relative_path="raw/multicam_fall",
        required=False,
        access="see docs/DATASETS.md (request from the authors)",
        note="optional; multi-view robustness and Phase 8",
    ),
)


def data_root() -> Path:
    return Path(os.environ.get("PFD_DATA_ROOT", "data"))


def check(root: Path | None = None) -> list[tuple[Dataset, bool, Path]]:
    """Return ``(dataset, present, path)`` for every known dataset."""
    base = root or data_root()
    results: list[tuple[Dataset, bool, Path]] = []
    for dataset in DATASETS:
        path = base / dataset.relative_path
        present = path.is_dir() and any(path.iterdir())
        results.append((dataset, present, path))
    return results


def report(results: list[tuple[Dataset, bool, Path]]) -> int:
    """Print the table and return 0 when every required dataset is present."""
    width = max(len(dataset.name) for dataset, _, _ in results)
    pad = " " * width
    print(f"{'dataset'.ljust(width)}  status     path")
    print(f"{'-' * width}  ---------  ----")

    missing_required = 0
    for dataset, present, path in results:
        if present:
            status = "present"
        else:
            status = "MISSING" if dataset.required else "optional"
            missing_required += 1 if dataset.required else 0
        print(f"{dataset.name.ljust(width)}  {status.ljust(9)}  {path}")
        if not present:
            print(f"{pad}  access: {dataset.access}")
            print(f"{pad}  note:   {dataset.note}")

    print()
    if missing_required:
        print(f"{missing_required} required dataset(s) missing. See docs/DATASETS.md.")
        return 1
    print("all required datasets present. See docs/DATASETS.md for licences.")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]) if argv else None
    return report(check(root))


if __name__ == "__main__":
    raise SystemExit(main())
