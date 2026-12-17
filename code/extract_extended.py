#!/usr/bin/env python3
"""SPARE extended descriptors: video + head/antenna traces -> extended.csv, extended_frames/.

Out-of-plane head turns (yaw, pitch) from ocular-disk foreshortening, posture
offsets from the neutral pose for every DoF, rhythm (dominant frequency,
periodicity), head path shape and motion phrasing, Laban Effort proxies,
a loudness contour with level descriptors, sound-motion coupling, and the
eight-DoF effective dimensionality. See CODEBOOK.md section 6.

Run extract_head.py and extract_antennae.py first; `--traces` is the
directory holding their head_traces/ and antenna_traces/.

Usage:
  python extract_extended.py --in data/stimuli/ --traces data/descriptors/ --out data/descriptors/
"""
from __future__ import annotations
import argparse
from pathlib import Path

from spare_core import head as T
from spare_core import extended as E
from _common import clips_in, write_rows


def main(inp: Path, traces: Path, out: Path):
    T.CLIPS.clear(); T.CLIPS.update(clips_in(inp))
    T.VID = inp
    E.OUT, E.FR, E.AUD = out, out / "extended_frames", out / "_audio_cache"
    E.HEAD_TR, E.ANT_TR = traces / "head_traces", traces / "antenna_traces"
    E.FR.mkdir(parents=True, exist_ok=True)
    E.AUD.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in T.CLIPS:
        r = E.analyse(name)
        rows.append(r)
        print(f"{name:14s} yaw exc={r['yaw_excursion']:5.1f} pitch exc={r['pitch_excursion']:5.1f} "
              f"phrases={r['motion_n_phrases']} coupling lag={r['couple_lag_s']:+.2f}s", flush=True)
    write_rows(out / "extended.csv", rows)
    print("wrote", out / "extended.csv", "and", E.FR)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE extended descriptors")
    ap.add_argument("--in", dest="inp", required=True, type=Path)
    ap.add_argument("--traces", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    main(a.inp, a.traces, a.out)
