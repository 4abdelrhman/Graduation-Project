"""JSONL IO — one JSON object per line, UTF-8, no in-memory buffering of the whole file.

Both the frame stream and the event stream are line-delimited so they can be tailed,
replayed, diffed and validated record by record.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any


def _as_mapping(record: Any) -> dict[str, Any]:
    if isinstance(record, Mapping):
        return dict(record)
    to_dict = getattr(record, "to_dict", None)
    if to_dict is None:
        raise TypeError(
            f"record must be a mapping or expose to_dict(), got {type(record).__name__}"
        )
    result = to_dict()
    if not isinstance(result, dict):
        raise TypeError(f"{type(record).__name__}.to_dict() must return a dict")
    return result


def write_records(
    path: str | Path,
    records: Iterable[Any],
    *,
    append: bool = False,
) -> int:
    """Stream records to a JSONL file.

    Args:
        path: destination file; parent directories are created.
        records: mappings or dataclasses exposing ``to_dict()``.
        append: append instead of truncating.

    Returns:
        The number of records written.
    """
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    count = 0
    with destination.open(mode, encoding="utf-8", newline="\n") as handle:
        for record in records:
            payload = _as_mapping(record)
            handle.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")
            count += 1
    return count


def read_records(path: str | Path) -> Iterator[dict[str, Any]]:
    """Yield records from a JSONL file, skipping blank lines.

    Raises:
        ValueError: a line is not a JSON object, with the file and line number.
    """
    source = Path(path)
    with source.open(encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{source}:{lineno}: invalid JSON: {exc.msg}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"{source}:{lineno}: expected a JSON object")
            yield record


__all__ = ["read_records", "write_records"]
