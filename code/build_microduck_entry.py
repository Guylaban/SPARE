#!/usr/bin/env python3
"""SPARE supplementary entry: Microduck, a second robot, through the same toolkit.

Builds data/microduck/ from Pollen Robotics' Microduck Emotions dataset
(Apache-2.0; revision pinned below): 14 emotional animations of a free-standing
biped duck robot, MuJoCo renders with the robot's own sound, each with its
commanded head and body keyframes (10 Hz). The robot has no ocular landmarks,
so the head is tracked by the robot-agnostic route (extract_generic.py) from
one head box per camera set-up (data/validation/microduck_calibrations.json);
the sound goes through the same spectral and prosody extractors as Reachy Mini.

Writes (new folder; refuses to overwrite):
  data/microduck/manifest.csv            one row per clip: set-up, frames, duration, source sha256
  data/microduck/stimuli/<clip>.mp4      the 14 renders, unmodified
  data/microduck/calibrations/<clip>.json  the head box used for that clip
  data/microduck/descriptors/            head_traces/, head_kinematics.csv, head_qc.csv,
                                         region_flow.csv, region_flow_frames/,
                                         spectral_136.csv, spectral_midterm.csv, spectral_shortterm/,
                                         prosody.csv, f0_contours/, f0_overlays/
  data/microduck/commanded/<clip>.csv     commanded DoFs resampled to the video frames
  data/microduck/microduck_frames.csv     merged: one row per clip x frame (tracked axes + commanded DoFs)
  data/microduck/microduck_clips.csv      merged: one row per clip (head kinematics, region flow,
                                         prosody, within-clip R, head speeds); f0_validated = 0:
                                         on this harmonic voice the F0 track can follow an overtone

The renders are copied, unmodified, to data/microduck/stimuli/ (Apache-2.0; licence text in
data/microduck/LICENSE-APACHE-2.0); the script fetches the pinned revision (about 8 MB)
or reads a local copy (--source).

Usage:
  python build_microduck_entry.py --data data/
  python build_microduck_entry.py --data data/ --source path/to/microduck-emotions
"""
from __future__ import annotations
import argparse, csv, hashlib, json, shutil
from pathlib import Path

import numpy as np

import extract_generic, extract_prosody, extract_region_flow, extract_spectral
from validate_microduck import BODY_DOFS, FPS, HEAD_DOFS, REPO, REVISION, commanded, fetch, multiple_R


def read(p: Path):
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(p: Path, rows: list[dict]):
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan


def main(data: Path, src: Path | None):
    out = data / "microduck"
    if out.exists():
        raise SystemExit(f"{out} exists; move it away first (this script never overwrites)")
    src = src or fetch(out.parent / "_microduck_source")
    videos = src / "videos"
    setups = json.loads((data / "validation" / "microduck_calibrations.json").read_text())
    setup_of = {c: s for s, spec in setups.items() for c in spec["clips"]}

    (out / "calibrations").mkdir(parents=True)
    for s, spec in setups.items():
        for c in spec["clips"]:
            (out / "calibrations" / f"{c}.json").write_text(
                json.dumps({"reference_frame": 0, "head_box": spec["head_box"], "setup": s}, indent=1))

    desc = out / "descriptors"
    extract_generic.main(videos, out / "calibrations", desc, appendages=False)
    extract_region_flow.main(videos, desc, desc)
    extract_spectral.main(videos, desc)
    extract_prosody.main(videos, desc)

    (out / "commanded").mkdir()
    frames_rows, manifest, within, head_speed = [], [], {}, {}
    meta = {m["name"]: m for m in map(json.loads, (src / "metadata.jsonl").read_text(encoding="utf-8").splitlines()) if m}
    for c in sorted(setup_of):
        tr = read(desc / "head_traces" / f"{c}.csv")
        n = len(tr)
        cmd = commanded(src, c, n)
        crow = [{"frame": i, "time_s": round(i / FPS, 4), **{d: round(float(cmd[d][i]), 6) for d in HEAD_DOFS + BODY_DOFS}}
                for i in range(n)]
        write(out / "commanded" / f"{c}.csv", crow)
        det = np.array([r.get("detected", "1") == "1" for r in tr])
        X = np.column_stack([cmd[d] for d in HEAD_DOFS + BODY_DOFS])
        axes = {"tx": "tx_headwidths", "ty": "ty_headwidths", "roll": "roll_deg", "depth": "depth_rel"}
        ang = np.column_stack([cmd[d] for d in HEAD_DOFS])
        head_speed[c] = round(float(np.sqrt(np.mean(np.sum((np.gradient(ang, axis=0) * FPS) ** 2, axis=1)))), 4)
        within[c] = {f"R_within_{a}": round(multiple_R(np.array([fnum(r.get(col, r.get(a))) for r in tr]), X, det), 4)
                     for a, col in axes.items()}
        for r, k in zip(tr, crow):
            frames_rows.append({"clip": c, "setup": setup_of[c], **r, **{f"cmd_{d}": k[d] for d in HEAD_DOFS + BODY_DOFS}})
        mp4 = videos / f"{c}.mp4"
        manifest.append({"clip": c, "setup": setup_of[c], "evaluated_setup": int(setup_of[c] == "A"),
                         "n_frames": n, "duration_s": round(n / FPS, 3),
                         "pollen_duration_s": meta.get(c, {}).get("duration_s", ""),
                         "source": f"{REPO}@{REVISION[:7]}:videos/{c}.mp4",
                         "sha256": hashlib.sha256(mp4.read_bytes()).hexdigest()})
    write(out / "manifest.csv", manifest)
    (out / "stimuli").mkdir()
    for m in manifest:
        shutil.copy2(videos / f"{m['clip']}.mp4", out / "stimuli" / f"{m['clip']}.mp4")
    write(out / "microduck_frames.csv", frames_rows)

    tables = {t: {r["clip"]: r for r in read(desc / t)} for t in ("head_kinematics.csv", "region_flow.csv", "prosody.csv")}
    clips_rows = []
    for m in manifest:
        c = m["clip"]
        row = {**m}
        for t, rows in tables.items():
            row.update({k: v for k, v in rows.get(c, {}).items() if k != "clip"})
        row.update(within[c])
        # The F0 tracker follows the dominant spectral peak, which is the fundamental for Reachy Mini's
        # single-tone sounds; on Microduck's harmonic voice it can sit on an overtone for a whole call,
        # which contour_reliable does not detect. F0 columns are therefore marked unvalidated here.
        row["f0_validated"] = 0
        row["commanded_head_speed_rad_s"] = head_speed[c]
        clips_rows.append(row)
    write(out / "microduck_clips.csv", clips_rows)
    print("wrote", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE supplementary entry: Microduck")
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--source", type=Path, help="local copy of the Microduck Emotions dataset (skips the download)")
    a = ap.parse_args()
    main(a.data, a.source)
