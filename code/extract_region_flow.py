#!/usr/bin/env python3
"""SPARE region optical flow: video + head/antenna traces -> region_flow.csv.

Dense Farneback optical flow between consecutive frames (computed on a copy
downscaled to FLOW_WIDTH px wide), summarised over three regions:

  whole    the full frame
  head     a box centred on the ocular-disk midpoint, HEAD_BOX head-widths on a side
  antenna  the bounding box of both tracked antenna segments on that frame,
           padded by ANT_PAD head-widths, minus the head box

Per region: mean flow magnitude in native px per frame (`*_flow_px`) and in
head-widths per second (`*_flow_hw_s`, divided by the clip's median
inter-ocular distance), the 95th percentile of the per-frame mean
(`*_flow_p95_hw_s`), and the share of frames in motion (`*_moving_frac`, mean
magnitude above MOVING_HW_S). The head-width unit makes values comparable
across recordings framed differently; the px unit is kept for reference.

Per-frame series are written to region_flow_frames/<clip>.csv.

Usage:
  python extract_region_flow.py --in data/stimuli/ --traces data/descriptors/ --out data/descriptors/
(`--traces` must contain head_traces/ and head_kinematics.csv, written by
extract_head.py or extract_generic.py, and may contain antenna_traces/ from
extract_antennae.py; without antenna traces the antenna region is left empty.)
"""
from __future__ import annotations
import argparse, csv
from pathlib import Path

import numpy as np
import cv2

FLOW_WIDTH = 360          # px; flow is computed on a downscaled copy
HEAD_BOX = 2.2            # head-widths, side of the head region
ANT_PAD = 0.15            # head-widths, padding of the antenna bounding box
MOVING_HW_S = 0.05        # head-widths per second


def read_csv(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def fnum(x):
    return float(x) if x not in ("", None) else np.nan


def analyse(video: Path, traces: Path, out: Path):
    name = video.name.split(".")[0]
    head = read_csv(traces / "head_traces" / f"{name}.csv")
    ant_path = traces / "antenna_traces" / f"{name}.csv"
    ant = read_csv(ant_path) if ant_path.exists() else [{} for _ in head]   # robots without antennae
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    H, W = frames[0].shape[:2]
    s = FLOW_WIDTH / W
    small = [cv2.cvtColor(cv2.resize(f, (FLOW_WIDTH, int(round(H * s)))), cv2.COLOR_BGR2GRAY)
             for f in frames]

    # head midpoint in px: the head traces give it in head-widths (not centred),
    # and head_kinematics.csv gives the clip's head-width in px
    unit = float(next(r["head_width_px"] for r in read_csv(traces / "head_kinematics.csv")
                      if r["clip"] == name))
    mid = np.array([[fnum(r["tx_headwidths"]) * unit, fnum(r["ty_headwidths"]) * unit]
                    for r in head])

    rows = []
    for i in range(1, len(frames)):
        flow = cv2.calcOpticalFlowFarneback(small[i - 1], small[i], None,
                                            0.5, 3, 15, 3, 5, 1.2, 0)
        mag = np.hypot(flow[..., 0], flow[..., 1]) / s          # native px per frame
        hh, ww = mag.shape
        cx, cy = mid[i] * s
        half = HEAD_BOX * unit * s / 2
        hx0, hx1 = int(max(0, cx - half)), int(min(ww, cx + half))
        hy0, hy1 = int(max(0, cy - half)), int(min(hh, cy + half))
        head_mask = np.zeros_like(mag, bool)
        head_mask[hy0:hy1, hx0:hx1] = True
        pts = []
        for side in ("L", "R"):
            r = ant[i]
            if r.get(f"{side}_detected") == "1":
                pts += [(fnum(r[f"{side}_base_x"]), fnum(r[f"{side}_base_y"])),
                        (fnum(r[f"{side}_tip_x"]), fnum(r[f"{side}_tip_y"]))]
        ant_mask = np.zeros_like(mag, bool)
        if pts:
            P = np.array(pts) * s
            pad = ANT_PAD * unit * s
            ax0, ax1 = int(max(0, P[:, 0].min() - pad)), int(min(ww, P[:, 0].max() + pad))
            ay0, ay1 = int(max(0, P[:, 1].min() - pad)), int(min(hh, P[:, 1].max() + pad))
            ant_mask[ay0:ay1, ax0:ax1] = True
            ant_mask &= ~head_mask
        rows.append({"frame": i, "time_s": round(i / fps, 4),
                     "whole_px": float(mag.mean()),
                     "head_px": float(mag[head_mask].mean()) if head_mask.any() else np.nan,
                     "antenna_px": float(mag[ant_mask].mean()) if ant_mask.any() else np.nan})

    (out / "region_flow_frames").mkdir(parents=True, exist_ok=True)
    with (out / "region_flow_frames" / f"{name}.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "time_s", "whole_flow_hw_s", "head_flow_hw_s", "antenna_flow_hw_s"])
        for r in rows:
            w.writerow([r["frame"], r["time_s"]] + [
                f"{r[k] * fps / unit:.5f}" if np.isfinite(r[k]) else ""
                for k in ("whole_px", "head_px", "antenna_px")])

    summ = {"clip": name, "flow_width_px": FLOW_WIDTH, "head_width_px": round(unit, 1)}
    for reg in ("whole", "head", "antenna"):
        v = np.array([r[f"{reg}_px"] for r in rows], float)
        v = v[np.isfinite(v)]
        hw = v * fps / unit
        summ[f"{reg}_flow_px"] = float(v.mean()) if v.size else np.nan
        summ[f"{reg}_flow_hw_s"] = float(hw.mean()) if v.size else np.nan
        summ[f"{reg}_flow_p95_hw_s"] = float(np.percentile(hw, 95)) if v.size else np.nan
        summ[f"{reg}_moving_frac"] = float(np.mean(hw > MOVING_HW_S)) if v.size else np.nan
    summ["antenna_region_frac"] = float(np.mean([np.isfinite(r["antenna_px"]) for r in rows]))
    return summ


def main(inp: Path, traces: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for v in sorted(p for p in inp.iterdir() if p.suffix.lower() == ".mp4"):
        r = analyse(v, traces, out)
        rows.append(r)
        print(f"{r['clip']:13s} whole={r['whole_flow_hw_s']:.3f} head={r['head_flow_hw_s']:.3f} "
              f"antenna={r['antenna_flow_hw_s']:.3f} hw/s", flush=True)
    with (out / "region_flow.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    print("wrote", out / "region_flow.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE region optical flow")
    ap.add_argument("--in", dest="inp", required=True, type=Path)
    ap.add_argument("--traces", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    main(a.inp, a.traces, a.out)
