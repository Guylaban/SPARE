"""Shared helpers for the SPARE command-line extractors."""
from __future__ import annotations
import csv
from pathlib import Path

VIDEO_EXT = (".mp4", ".mov", ".mkv", ".avi", ".webm")


def clips_in(directory: Path) -> dict[str, str]:
    """{clip name: filename} for every video in `directory`; name = filename up to the first dot."""
    files = sorted(p for p in directory.iterdir() if p.suffix.lower() in VIDEO_EXT)
    if not files:
        raise SystemExit(f"no video files in {directory}")
    return {p.name.split(".")[0]: p.name for p in files}


def write_rows(path: Path, rows: list[dict], key_from="expression", key_to="clip"):
    """Write dict rows, renaming the analysis key column to `clip`, rounding floats."""
    out = []
    for r in rows:
        r = {(key_to if k == key_from else k): v for k, v in r.items()}
        out.append({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
