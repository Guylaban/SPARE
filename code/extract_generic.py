#!/usr/bin/env python3
"""SPARE robot-agnostic extractor: video + one-frame calibration ->
head_kinematics.csv, head_qc.csv, head_traces/<clip>.csv (and appendage_traces/).

Use this route for robots without two dark, round ocular landmarks. It follows
the calibrated head box with Lucas-Kanade feature tracks and a RANSAC
similarity fit (see spare_core/generic.py) and writes the SAME head tables as
extract_head.py, with the same descriptor definitions, so every downstream
script (extended descriptors, region flow, merging) runs unchanged.

On the 20 Reachy Mini clips, calibrated only by a box around the head, this
route agrees with the specialised ocular-disk tracker on lateral and vertical
translation (median per-frame r = .99 and .97) and on RMS head speed
(median ratio 1.09; rho = .87 across clips); roll agrees less (median r = .83)
and depth, which it measures as whole-head scale rather than disk size, least
(.31). Thin appendages such as wire antennae give the feature tracker too
little texture (median r of about .1 with the line-fitting antenna extractor);
track them with extract_antennae.py where they are thin and dark, and use
--appendages here only for appendages with visible surface texture.

Usage:
  python calibrate.py --video my_clips/happy.mp4 --out my_calib.json      # once
  python extract_generic.py --in my_clips/ --calib my_calib.json --out my_out/
  (--calib may also be a directory holding <clip>.json per clip)
"""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path

import numpy as np

from spare_core import generic as G
from spare_core import head as T
from _common import clips_in, write_rows


def calib_for(calib: Path, clip: str):
    p = calib / f"{clip}.json" if calib.is_dir() else calib
    if not p.exists():
        raise SystemExit(f"no calibration for {clip}: {p}")
    return json.loads(p.read_text())


def main(inp: Path, calib: Path, out: Path, appendages: bool):
    (out / "head_traces").mkdir(parents=True, exist_ok=True)
    rows, qcs = [], []
    for clip, fn in clips_in(inp).items():
        c = calib_for(calib, clip)
        if not appendages:
            c = {**c, "appendages": {}}
        frames, fps = T.read_frames(inp / fn)
        g = G.track(frames, c)
        det = g["detected"].astype(bool)
        sig = {k: g[k] for k in G.AXES}
        with (out / "head_traces" / f"{clip}.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["frame", "time_s", "detected", "tx_headwidths", "ty_headwidths", "roll_deg",
                        "depth_rel", "interocular_headwidths"])
            for i in range(len(frames)):
                w.writerow([i, round(i / fps, 4), int(det[i]), f"{sig['tx'][i]:.5f}", f"{sig['ty'][i]:.5f}",
                            f"{sig['roll'][i]:.4f}", f"{sig['depth'][i]:.5f}", ""])
        row = {"clip": clip, **G.kinematics(sig, fps, det), "route": "generic",
               "head_width_px": round(g["unit_px"], 1), "disk_major_px": ""}
        rows.append(row)
        qcs.append({"clip": clip, "n_frames": len(frames), "detection_rate": row["detection_rate"],
                    "median_inliers": float(np.median(g["n_inliers"])), "route": "generic"})
        apps = [k[:-len("_angle_deg")] for k in g if k.endswith("_angle_deg")]
        if apps:
            (out / "appendage_traces").mkdir(exist_ok=True)
            with (out / "appendage_traces" / f"{clip}.csv").open("w", newline="") as fh:
                cols = [f"{s}_{k}" for s in apps for k in ("detected", "angle_deg", "angle_rel_deg")]
                w = csv.writer(fh)
                w.writerow(["frame", "time_s"] + cols)
                for i in range(len(frames)):
                    w.writerow([i, round(i / fps, 4)] + [
                        int(g[c][i]) if c.endswith("detected") else f"{g[c][i]:.4f}" for c in cols])
        print(f"{clip:14s} detection={row['detection_rate']:.2f} speed={row['trans_speed_rms']:.2f} hw/s "
              f"effective DoF={row['effective_dof']:.2f}", flush=True)
    write_rows(out / "head_kinematics.csv", rows, key_from="clip")
    write_rows(out / "head_qc.csv", qcs, key_from="clip")
    print("wrote", out / "head_kinematics.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE robot-agnostic extractor")
    ap.add_argument("--in", dest="inp", required=True, type=Path)
    ap.add_argument("--calib", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--appendages", action="store_true",
                    help="also track calibrated appendages (only those with surface texture)")
    a = ap.parse_args()
    main(a.inp, a.calib, a.out, a.appendages)
