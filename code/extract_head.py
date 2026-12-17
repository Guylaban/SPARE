#!/usr/bin/env python3
"""SPARE head extractor: video -> head_kinematics.csv, head_qc.csv, head_traces/<clip>.csv.

Segments the two ocular disks per frame, pairs them under size, separation and
tilt constraints with a continuity check, and derives four image-space axes
(lateral, vertical, roll, depth) with per-axis kinematics. Detector parameters
are at the top of spare_core/head.py; see the README before retuning them.

Usage:
  python extract_head.py --in data/stimuli/ --out data/descriptors/
"""
from __future__ import annotations
import argparse
from pathlib import Path

from spare_core import head as T
from _common import clips_in, write_rows


def main(inp: Path, out: Path):
    T.CLIPS.clear(); T.CLIPS.update(clips_in(inp))
    T.VID, T.OUT, T.TR = inp, out, out / "head_traces"
    T.TR.mkdir(parents=True, exist_ok=True)
    rows, qcs = [], []
    for name, fn in T.CLIPS.items():
        r, q = T.analyse(name, inp / fn)
        rows.append(r); qcs.append(q)
        print(f"{name:14s} detection={r['detection_rate']:.2f} rejects={q['continuity_rejects']:3d} "
              f"max step={q['max_step_headwidths']:.3f} hw  speed={r['trans_speed_rms']:.2f} hw/s "
              f"effective DoF={r['effective_dof']:.2f}", flush=True)
    write_rows(out / "head_kinematics.csv", rows)
    write_rows(out / "head_qc.csv", qcs)
    print("wrote", out / "head_kinematics.csv", "and", T.TR)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE head extractor")
    ap.add_argument("--in", dest="inp", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    main(a.inp, a.out)
