#!/usr/bin/env python3
"""SPARE second-robot check: the calibrated generic route on Microduck.

Pollen Robotics' Microduck Emotions dataset (Apache-2.0) gives, for 14
emotional animations of a 25 cm biped duck robot, a MuJoCo render (640x480,
30 fps, three-quarter view) and its keyframes (10 Hz: neck and head pitch /
yaw / roll deltas, body pitch, body z). The renders come from the robot's
MuJoCo physics model with its trained policies. The clips were filmed from
three camera set-ups; the check uses the 11 filmed from the same camera angle
(set-up A), calibrated by one head box drawn by hand on one frame
(data/validation/microduck_calibrations.json, as calibrate.py would).

This script downloads the dataset revision used in the paper (about 8 MB),
tracks the head of each clip in the set-up, and reports:
  - the within-clip check: per clip and image axis, the multiple R of a linear
    fit of the tracked axis on the six commanded DoFs (neck, head pitch / yaw /
    roll, body pitch, body z), on frames where the head was detected;
  - the ordering check: Spearman rho, across the clips, between the measured
    RMS head translation speed and the commanded RMS head angular speed.

Usage:
  python validate_microduck.py --data data/ --out my_microduck/
  python validate_microduck.py --data data/ --out my_microduck/ --setup B
"""
from __future__ import annotations
import argparse, csv, json, os
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from spare_core import generic as G
from spare_core import head as T

REPO = "pollen-robotics/microduck-emotions"
REVISION = "b9b49d9fa06c73b7a1948f2bf7a31f5ad0e42e67"
FPS = 30.0
HEAD_DOFS = ["neck", "head_pitch", "head_yaw", "head_roll"]
BODY_DOFS = ["body_pitch", "body_z"]
SETUP = "A"                                  # the 11 clips filmed from the same camera angle


def fetch(dst: Path):
    for k in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "HUGGINGFACE_TOKEN", "HF_HUB_TOKEN"):
        os.environ.pop(k, None)
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    from huggingface_hub import snapshot_download
    snapshot_download(REPO, repo_type="dataset", revision=REVISION, local_dir=str(dst), token=False,
                      allow_patterns=["emotions/*.json", "videos/*.mp4"])
    return dst


def commanded(src, name, n):
    k = json.loads((src / "emotions" / f"{name}.json").read_text())["keyframes"]
    t = np.array([x["t"] for x in k])
    ft = np.arange(n) / FPS
    return {d: np.interp(ft, t, [float(x.get(d) or 0.0) for x in k]) for d in HEAD_DOFS + BODY_DOFS}


def multiple_R(y, X, m):
    """Multiple R of a linear fit (with intercept) of y on the columns of X, frames m only."""
    ok = m & np.isfinite(y)
    if ok.sum() < 10 or not y[ok].std():
        return np.nan
    A = np.column_stack([X, np.ones(len(X))])[ok]
    return float(np.corrcoef(A @ np.linalg.lstsq(A, y[ok], rcond=None)[0], y[ok])[0, 1])


def main(data: Path, out: Path, src: Path | None, setup: str):
    out.mkdir(parents=True, exist_ok=True)
    src = src or fetch(out / "_library")
    spec = json.loads((data / "validation" / "microduck_calibrations.json").read_text())[setup]
    rows = []
    for name in spec["clips"]:
        frames, fps = T.read_frames(src / "videos" / f"{name}.mp4")
        g = G.track(frames, {"reference_frame": 0, "head_box": spec["head_box"]})
        det = g["detected"].astype(bool)
        cmd = commanded(src, name, len(frames))
        X = np.column_stack([cmd[d] for d in HEAD_DOFS + BODY_DOFS])
        kin = G.kinematics({k: g[k] for k in G.AXES}, fps, det)
        ang = np.column_stack([cmd[d] for d in HEAD_DOFS])
        cs = float(np.sqrt(np.mean(np.sum((np.gradient(ang, axis=0) * FPS) ** 2, axis=1))))
        rows.append({"clip": name, "setup": setup, "detection": round(float(det.mean()), 3),
                     "measured_speed_boxwidths_s": round(kin["trans_speed_rms"], 4),
                     "commanded_head_speed_rad_s": round(cs, 4),
                     **{f"R_within_{ax}": round(multiple_R(np.asarray(g[ax], float), X, det), 4) for ax in G.AXES}})
        print(f"{name:11s} detection={det.mean():.2f} speed={kin['trans_speed_rms']:.3f} box-widths/s "
              + " ".join(f"R_{ax}={rows[-1][f'R_within_{ax}']:.2f}" for ax in G.AXES), flush=True)
    with (out / "microduck_validation.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summ = {"source": f"{REPO}@{REVISION[:7]} (Apache-2.0), MuJoCo renders",
            "setup": setup, "n_clips": len(rows), "head_box": spec["head_box"],
            "speed_rank_rho": float(spearmanr([r["measured_speed_boxwidths_s"] for r in rows],
                                              [r["commanded_head_speed_rad_s"] for r in rows]).statistic)}
    for ax in G.AXES:
        v = np.array([r[f"R_within_{ax}"] for r in rows], float)
        summ[f"R_within_{ax}"] = {"median": float(np.nanmedian(v)), "min": float(np.nanmin(v)),
                                  "max": float(np.nanmax(v)), "n": int(np.isfinite(v).sum())}
    (out / "microduck_summary.json").write_text(json.dumps(summ, indent=2))
    print(json.dumps(summ, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE second-robot check on Microduck")
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--source", type=Path, help="local copy of the Microduck Emotions dataset (skips the download)")
    ap.add_argument("--setup", default=SETUP, help="camera set-up to evaluate (default A: the 11 same-angle clips)")
    a = ap.parse_args()
    main(a.data, a.out, a.source, a.setup)
