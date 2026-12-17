#!/usr/bin/env python3
"""SPARE validation against the robot's commanded motion (Reachy Mini only).

The bundled clips are recordings of moves from Pollen Robotics' Reachy Mini
Emotions Library, which publishes each move's commanded head pose (4x4),
antenna angles and body yaw, with the move's sound. This script

  1. downloads the library revision that was current when the clips were
     recorded (Apache-2.0; about 30 MB for the candidate moves), unless
     --library points at a local copy;
  2. identifies the move each clip shows by cross-correlating the clip's audio
     with every candidate move's audio (8 kHz), which also gives the move's
     start time within the clip;
  3. resamples the commanded trajectory to the video frames, refines the time
     offset by up to +/-0.4 s (servo delay), and compares it with the released
     head and antenna traces (and, if given, generic-route traces).

Comparisons (frames inside the move where landmarks were detected):
  roll            |r|, |slope| (measured deg per commanded deg), RMS error after
                  removing the offset, RMS angular-speed ratio
  lateral, vertical, depth
                  multiple R on the commanded DoFs that move the eyes in the image
                  (lateral: y, yaw, body yaw; vertical: z, pitch; depth: x, pitch)
  antennae        |r|, |slope|, RMS error after the fitted linear map, speed ratio
Axes with less than 10 degrees of commanded motion in a clip are not scored for
that clip. Signs are conventions (image clockwise vs robot axes), hence |r|.

Usage:
  python validate_ground_truth.py --data data/ --out data/validation/
  python validate_ground_truth.py --data data/ --out my_val/ --generic my_generic_out/
"""
from __future__ import annotations
import argparse, csv, json, os
from pathlib import Path

import numpy as np
import librosa
from scipy.signal import fftconvolve
from scipy.spatial.transform import Rotation
from scipy.stats import pearsonr

REPO = "pollen-robotics/reachy-mini-emotions-library"
REVISION = "152e84b8f46b88c4b52dd34bbef6975637366177"      # 2025-10-16
CANDIDATES = ["amazed1", "cheerful1", "disgusted1", "dying1", "enthusiastic1", "enthusiastic2", "fear1",
              "furious1", "grateful1", "laughing1", "laughing2", "loving1", "rage1", "reprimand1",
              "reprimand2", "reprimand3", "sad1", "sad2", "scared1", "shy1", "sleep1", "surprised1",
              "surprised2", "tired1", "welcoming1", "welcoming2"]
SR, FPS, MAX_LAG_S, MIN_AUDIO_R, MIN_RANGE = 8000, 30.0, 0.4, 0.15, 10.0


def fetch_library(dst: Path):
    for k in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "HUGGINGFACE_TOKEN", "HF_HUB_TOKEN"):
        os.environ.pop(k, None)
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    from huggingface_hub import hf_hub_download
    dst.mkdir(parents=True, exist_ok=True)
    for m in CANDIDATES:
        for ext in ("json", "wav"):
            if not (dst / f"{m}.{ext}").exists():
                p = hf_hub_download(REPO, f"{m}.{ext}", repo_type="dataset", revision=REVISION,
                                    local_dir=str(dst), token=False)
    return dst


def rows(p):
    with Path(p).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fl(x):
    return float(x) if x not in ("", None) else np.nan


def audio_match(a, b):
    c = fftconvolve(a, b[::-1], "full")
    best = (0.0, 0.0)
    for k in np.argsort(-np.abs(c))[:8]:
        lag = int(k) - (len(b) - 1)
        i0, j0 = max(0, lag), max(0, -lag)
        n = min(len(a) - i0, len(b) - j0)
        if n < SR:
            continue
        x, y = a[i0:i0 + n], b[j0:j0 + n]
        if x.std() and y.std():
            r = abs(np.corrcoef(x, y)[0, 1])
            if r > best[0]:
                best = (r, lag / SR)
    return best


def load_move(lib, name):
    j = json.loads((lib / f"{name}.json").read_text(encoding="utf-8"))
    t = np.array(j["time"], float)
    H = np.array([s["head"] for s in j["set_target_data"]], float)
    ant = np.degrees(np.array([s["antennas"] for s in j["set_target_data"]], float))
    eul = Rotation.from_matrix(H[:, :3, :3]).as_euler("xyz", degrees=True)
    return {"t": t - t[0], "x": H[:, 0, 3] * 1000, "y": H[:, 1, 3] * 1000, "z": H[:, 2, 3] * 1000,
            "roll": eul[:, 0], "pitch": eul[:, 1], "yaw": eul[:, 2], "antA": ant[:, 0], "antB": ant[:, 1],
            "body_yaw": np.degrees([s["body_yaw"] for s in j["set_target_data"]])}


def resample(mv, t, start):
    tt = t - start
    inside = (tt >= 0) & (tt <= mv["t"][-1])
    return {k: np.where(inside, np.interp(tt, mv["t"], v), np.nan) for k, v in mv.items() if k != "t"}, inside


def corr(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    return float(pearsonr(a[ok], b[ok]).statistic) if ok.sum() >= 10 and a[ok].std() and b[ok].std() else np.nan


def multi_R(y, X):
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    if ok.sum() < 10 or not y[ok].std():
        return np.nan
    A = np.column_stack([X[ok], np.ones(ok.sum())])
    return float(np.corrcoef(A @ np.linalg.lstsq(A, y[ok], rcond=None)[0], y[ok])[0, 1])


def fit(meas, cmd):
    ok = np.isfinite(meas) & np.isfinite(cmd)
    if ok.sum() < 10 or not cmd[ok].std():
        return np.nan, np.nan
    s, i = np.polyfit(cmd[ok], meas[ok], 1)
    return float(abs(s)), float(np.sqrt(np.mean((meas[ok] - (s * cmd[ok] + i)) ** 2)))


def speed(v, m):
    ok = np.isfinite(v)
    v = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok]) if ok.sum() > 1 else np.nan_to_num(v)
    return float(np.sqrt(np.nanmean((np.gradient(v) * FPS)[m] ** 2)))


def head_signals(trace):
    g = lambda r, a, b: fl(r[a] if a in r else r[b])
    return {"det": np.array([r.get("detected", "1") == "1" for r in trace]),
            "tx": np.array([g(r, "tx_headwidths", "tx") for r in trace]),
            "ty": np.array([g(r, "ty_headwidths", "ty") for r in trace]),
            "roll": np.array([g(r, "roll_deg", "roll") for r in trace]),
            "depth": np.array([g(r, "depth_rel", "depth") for r in trace])}


def score(mv, start, head, ant):
    h = head_signals(head)
    t = np.arange(len(head)) / FPS
    best = (-1.0, 0.0)
    for lag in np.arange(-MAX_LAG_S, MAX_LAG_S + 1e-9, 1 / FPS):
        g, inside = resample(mv, t, start + lag)
        r = corr(np.where(h["det"] & inside, h["roll"], np.nan), g["roll"])
        if np.isfinite(r) and abs(r) > best[0]:
            best = (abs(r), lag)
    g, inside = resample(mv, t, start + best[1])
    m = h["det"] & inside
    M = {k: np.where(m, h[k], np.nan) for k in ("tx", "ty", "roll", "depth")}
    out = {"lag_extra_s": round(best[1], 3), "n_frames": int(m.sum()),
           "roll_cmd_range_deg": float(np.nanmax(g["roll"]) - np.nanmin(g["roll"])),
           "body_yaw_cmd_range_deg": float(np.nanmax(g["body_yaw"]) - np.nanmin(g["body_yaw"])),
           "R_lateral": multi_R(M["tx"], np.column_stack([g["y"], g["yaw"], g["body_yaw"]])),
           "R_vertical": multi_R(M["ty"], np.column_stack([g["z"], g["pitch"]])),
           "R_depth": multi_R(M["depth"], np.column_stack([g["x"], g["pitch"]]))}
    if out["roll_cmd_range_deg"] >= MIN_RANGE:
        out["abs_r_roll"] = abs(corr(M["roll"], g["roll"]))
        out["roll_abs_slope"], _ = fit(M["roll"], g["roll"])
        ok = np.isfinite(M["roll"]) & np.isfinite(g["roll"])
        d = M["roll"][ok] - g["roll"][ok] * np.sign(corr(M["roll"], g["roll"]))
        out["roll_rms_err_deg"] = float(np.sqrt(np.mean((d - d.mean()) ** 2)))
        out["roll_speed_ratio"] = speed(M["roll"], m) / max(1e-9, speed(g["roll"], m))
    for side in ("L", "R") if ant else ():
        a = np.array([fl(x[f"{side}_angle_rel_deg_smooth"]) for x in ant])
        ad = np.array([x[f"{side}_detected"] == "1" for x in ant]) & inside
        a = np.where(ad, a, np.nan)
        k = max(("antA", "antB"), key=lambda c: abs(np.nan_to_num(corr(a, g[c]))))
        if np.nanmax(g[k]) - np.nanmin(g[k]) >= MIN_RANGE:
            out[f"abs_r_antenna_{side}"] = abs(corr(a, g[k]))
            out[f"antenna_{side}_abs_slope"], out[f"antenna_{side}_rms_err_deg"] = fit(a, g[k])
            out[f"antenna_{side}_speed_ratio"] = speed(a, ad) / max(1e-9, speed(g[k], ad))
    return out


def main(data: Path, out: Path, library: Path | None, generic: Path | None):
    out.mkdir(parents=True, exist_ok=True)
    lib = library or fetch_library(out / "_library")
    moves = {m: librosa.load(str(lib / f"{m}.wav"), sr=SR, mono=True)[0] for m in CANDIDATES}
    res = []
    for mrow in rows(data / "stimuli" / "manifest.csv"):
        clip = mrow["clip"]
        a = librosa.load(str(data / "stimuli" / mrow["filename"]), sr=SR, mono=True)[0]
        sc = sorted(((*audio_match(a, b), m) for m, b in moves.items()), reverse=True)
        (r1, lag1, m1), (r2, _, m2) = sc[0], sc[1]
        rec = {"clip": clip, "set": mrow["set"], "library_move": m1, "audio_r": round(r1, 3),
               "runner_up": m2, "runner_up_r": round(r2, 3), "move_start_s": round(lag1, 3)}
        if r1 >= MIN_AUDIO_R:
            mv = load_move(lib, m1)
            ds = data / "descriptors"
            rec.update({f"spec_{k}": v for k, v in score(mv, lag1, rows(ds / "head_traces" / f"{clip}.csv"),
                                                          rows(ds / "antenna_traces" / f"{clip}.csv")).items()})
            if generic and (generic / "head_traces" / f"{clip}.csv").exists():
                rec.update({f"generic_{k}": v for k, v in
                            score(mv, lag1, rows(generic / "head_traces" / f"{clip}.csv"), None).items()})
        else:
            rec["library_move"] = ""
        res.append(rec)
        print(f"{clip:13s} {rec['library_move'] or '(no match)':14s} audio r={r1:.2f}", flush=True)
    keys = list(dict.fromkeys(k for r in res for k in r))
    with (out / "ground_truth_validation.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows([{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in res])
    summ = {"library": REPO, "revision": REVISION, "clips_matched": sum(bool(r["library_move"]) for r in res)}
    for k in keys:
        if k.startswith(("spec_", "generic_")) and not k.endswith(("_s", "n_frames", "range_deg")):
            v = np.array([r.get(k, np.nan) for r in res], float)
            v = v[np.isfinite(v)]
            if v.size:
                summ[k] = {"n": int(v.size), "median": float(np.median(v)), "p25": float(np.percentile(v, 25))}
    (out / "ground_truth_summary.json").write_text(json.dumps(summ, indent=2))
    for k, v in summ.items():
        if isinstance(v, dict):
            print(f"  {k:32s} n={v['n']:2d} median={v['median']:.2f} p25={v['p25']:.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE validation against commanded motion")
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--library", type=Path, help="local copy of the library revision (skips the download)")
    ap.add_argument("--generic", type=Path, help="output directory of extract_generic.py to score as well")
    a = ap.parse_args()
    main(a.data, a.out, a.library, a.generic)
