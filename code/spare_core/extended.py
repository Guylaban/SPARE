"""Extended SPARE descriptors for the Reachy Mini clips.

Computes, per clip, in addition to the head (head.py) and antenna
(antennae.py) kinematics:

  1. out-of-plane head turns from ocular-disk foreshortening. The disks are
     circular, so a yaw shortens them along the eye line and a pitch across
     it. yaw = arccos(width / major), pitch = arccos(height / major), reported
     as change from the robot's neutral pose at the clip start (the camera's
     own elevation gives the disks a baseline foreshortening). Magnitudes are
     unsigned for yaw (left and right turns foreshorten alike); pitch is
     positive when more foreshortened than neutral. When yaw and pitch
     co-occur the smaller is under-estimated;
  2. posture: offsets of every DoF from the neutral pose;
  3. sound-motion coupling;
  4. a loudness contour (dBFS) and level descriptors;
  5. Laban Effort proxies for three channels (head translation, head
     rotation, antennae) and Space as within-phrase path directness;
  6. path shape of the head midpoint, rhythm of every DoF, and phrasing.

Base (body) rotation is not measured: the body is a featureless surface of
revolution, so its rotation leaves no reliable trace in the video.

analyse() writes extended_frames/<clip>.csv (per-frame yaw, pitch, loudness and
composite speed) and returns the clip's descriptor row. Run it through
code/extract_extended.py.
"""
from __future__ import annotations
import csv, math, subprocess
from pathlib import Path
import numpy as np
import cv2
import librosa
from scipy.ndimage import gaussian_filter1d

from . import head as T
from . import antennae as A
from . import featlib as F

# set by the command-line wrapper
OUT = FR = AUD = HEAD_TR = ANT_TR = None
SR = 22050


# ------------------------------------------------------------ disk shape ---
def disk_axes(frame, disk, roll_deg):
    """Extent of one ocular disk along (w) and across (h) the eye line, px."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    H, W = gray.shape
    x, y, r = disk[0], disk[1], disk[2]
    R = int(2.2 * r)
    x0, x1, y0, y1 = max(0, int(x - R)), min(W, int(x + R)), max(0, int(y - R)), min(H, int(y + R))
    sub = cv2.GaussianBlur(gray[y0:y1, x0:x1], (5, 5), 0)
    b = (sub < T.DARK_THRESHOLD).astype(np.uint8)
    k = max(3, int(T.OPEN_KERNEL_FRAC * W) | 1)
    b = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab = cv2.connectedComponents(b)
    cx, cy = int(round(x - x0)), int(round(y - y0))
    if not (0 <= cy < lab.shape[0] and 0 <= cx < lab.shape[1]) or lab[cy, cx] == 0:
        return np.nan, np.nan
    ys, xs = np.nonzero(lab == lab[cy, cx])
    P = np.stack([xs - xs.mean(), ys - ys.mean()], 1)
    th = math.radians(roll_deg)
    u = np.array([math.cos(th), math.sin(th)])        # along the eye line
    v = np.array([-math.sin(th), math.cos(th)])       # across it
    return 4 * np.std(P @ u), 4 * np.std(P @ v)


# ------------------------------------------------------------ per clip ---
def audio(name):
    wav = AUD / f"{name}.wav"
    if not wav.exists():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(T.VID / T.CLIPS[name]),
                        "-ac", "1", "-ar", str(SR), str(wav)], check=True)
    y, _ = librosa.load(str(wav), sr=SR, mono=True)
    return y


def read_trace(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def analyse(name):
    frames, fps = T.read_frames(T.VID / T.CLIPS[name])
    n = len(frames)
    pairs, _ = T.track_clip(frames)
    MID, IOD, ROLL = A.head_reference(pairs)
    head = read_trace(HEAD_TR / f"{name}.csv")
    ant = read_trace(ANT_TR / f"{name}.csv")
    col = lambda rows, c: np.array([float(r[c]) for r in rows])
    sig = {"tx": col(head, "tx_headwidths"), "ty": col(head, "ty_headwidths"),
           "roll": col(head, "roll_deg"), "depth": col(head, "depth_rel"),
           "antL": col(ant, "L_angle_rel_deg_smooth"), "antR": col(ant, "R_angle_rel_deg_smooth")}

    # --- 1. out-of-plane turns
    wr, hr, maj = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i, (f, p) in enumerate(zip(frames, pairs)):
        if p is None:
            continue
        ws, hs = zip(*(disk_axes(f, d, ROLL[i]) for d in p))
        if np.all(np.isnan(ws)):
            continue
        w, h = np.nanmean(ws), np.nanmean(hs)
        m = max(w, h)
        wr[i], hr[i], maj[i] = w / m, h / m, m
    wr, hr = T.interp_nan(wr), T.interp_nan(hr)
    yaw_abs = np.degrees(np.arccos(np.clip(gaussian_filter1d(wr, 1.5), 0, 1)))
    pit_abs = np.degrees(np.arccos(np.clip(gaussian_filter1d(hr, 1.5), 0, 1)))

    # neutral pose = frames before motion starts
    vel = {k: F.derivatives(sig[k], fps)[0] for k in sig}
    comp_raw = sum(np.abs(v) / (np.sqrt(np.mean(v ** 2)) + 1e-9) for v in vel.values())
    n0 = F.neutral_index(comp_raw, fps)
    sig["yaw"] = np.maximum(0.0, yaw_abs - np.median(yaw_abs[:n0]))
    sig["pitch"] = pit_abs - np.median(pit_abs[:n0])
    vel = {k: F.derivatives(sig[k], fps)[0] for k in sig}

    row = {"expression": name, "n_frames": n, "fps": round(fps, 3),
           "neutral_frames": n0}

    # --- kinematics for yaw and pitch
    for k in ("yaw", "pitch"):
        for kk, vv in F.kinematics(sig[k], fps).items():
            row[f"{k}_{kk}"] = vv

    # --- 2. posture for every DoF
    for k in ("tx", "ty", "roll", "depth", "yaw", "pitch", "antL", "antR"):
        p = F.posture(sig[k], n0)
        for kk in ("offset_mean", "offset_peak", "offset_abs_mean", "time_displaced_frac"):
            row[f"{k}_posture_{kk}"] = p[kk]

    # --- 6. rhythm per DoF, path shape, phrasing
    for k in ("tx", "ty", "roll", "depth", "yaw", "pitch", "antL", "antR"):
        r = F.rhythm(sig[k], fps)
        row[f"{k}_dominant_hz"] = r["dominant_hz"]
        row[f"{k}_periodicity"] = r["periodicity"]
    xy = np.stack([sig["tx"], sig["ty"]], 1)
    for kk, vv in F.path_shape(xy).items():
        row[f"head_{kk}"] = vv
    motion = sum(np.abs(vel[k]) / (np.sqrt(np.mean(vel[k] ** 2)) + 1e-9)
                 for k in ("tx", "ty", "roll", "depth", "yaw", "pitch", "antL", "antR"))
    ph = F.phrasing(motion, fps)
    for kk in ("n_phrases", "stillness_frac", "phrase_mean_s", "onset_latency_s"):
        row[f"motion_{kk}"] = ph[kk]

    # --- 5. Laban Effort proxies per channel
    channels = {"head_translation": ("tx", "ty"), "head_rotation": ("roll", "yaw", "pitch"),
                "antennae": ("antL", "antR")}
    for ch, ks in channels.items():
        for kk, vv in F.effort(np.array([vel[k] for k in ks]), fps).items():
            row[f"effort_{ch}_{kk}"] = vv
    row["effort_space_directness"] = F.phrase_directness(xy, ph["runs"])

    # --- 4. loudness, 3. coupling
    y = audio(name)
    db = F.loudness_contour(y, SR, fps, n)
    for kk, vv in F.loudness_features(db, fps).items():
        row[f"loud_{kk}"] = vv
    env = gaussian_filter1d(10 ** (db / 20), 1.0)
    cp = F.coupling(env, motion, fps, F.audio_onsets(y, SR), F.motion_onsets(motion, fps))
    for kk, vv in cp.items():
        row[f"couple_{kk}"] = vv

    # dimensionality over all eight DoFs
    act = [k for k in ("tx", "ty", "roll", "depth", "yaw", "pitch", "antL", "antR")]
    row["effective_dof_8"] = F.effective_dof([vel[k] for k in act])

    with (FR / f"{name}.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "time_s", "yaw_deg", "pitch_deg",
                    "disk_width_ratio", "disk_height_ratio", "loudness_dbfs", "motion_composite"])
        for i in range(n):
            w.writerow([i, round(i / fps, 4), f"{sig['yaw'][i]:.3f}", f"{sig['pitch'][i]:.3f}",
                        f"{wr[i]:.4f}", f"{hr[i]:.4f}",
                        f"{db[i]:.2f}", f"{motion[i]:.4f}"])
    return row
