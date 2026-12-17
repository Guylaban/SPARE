#!/usr/bin/env python3
"""SPARE antenna extractor: video -> antenna_kinematics.csv, antenna_traces/<clip>.csv.

Keeps the thin dark structures the head extractor's opening removes, masks the
eye region, the region below the head and the wall/table edge, fits Hough line
segments, and assigns each antenna to a side by where it meets the head.
Angles are degrees from image vertical, positive when splayed outward; `*_rel`
removes head roll. Parameters are at the top of spare_core/antennae.py.

Usage:
  python extract_antennae.py --in data/stimuli/ --out data/descriptors/
"""
from __future__ import annotations
import argparse
from pathlib import Path

from spare_core import head as T
from spare_core import antennae as A
from _common import clips_in, write_rows


def main(inp: Path, out: Path):
    T.CLIPS.clear(); T.CLIPS.update(clips_in(inp))
    T.VID = inp
    A.OUT, A.TR = out, out / "antenna_traces"
    A.TR.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in T.CLIPS:
        s = A.analyse(name)
        rows.append(s)
        print(f"{name:14s} detection L={s['L_detection_rate']:.2f} R={s['R_detection_rate']:.2f} "
              f"excursion={s['antenna_excursion_deg']:5.1f} deg speed={s['antenna_speed_rms']:6.1f} deg/s "
              f"symmetry={s['antenna_symmetry']:+.2f}", flush=True)
    write_rows(out / "antenna_kinematics.csv", rows)
    print("wrote", out / "antenna_kinematics.csv", "and", A.TR)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE antenna extractor")
    ap.add_argument("--in", dest="inp", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    main(a.inp, a.out)
