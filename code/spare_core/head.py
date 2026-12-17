"""Ocular-landmark tracker and head kinematics for SPARE.

The two ocular disks are dark (interior grey about 7-17), compact and round; the
rest of the head is white. Per frame:
  1. the disks are found as dark blobs: threshold, a morphological opening that
     removes the antennae and the bar joining the disks, then compact round
     components, whose centroids are the landmarks;
  2. the midpoint gives lateral and vertical translation, and the line joining
     the disks gives roll. Depth is the disks' major-axis length, not the
     inter-ocular distance, which also shrinks when the head yaws (foreshortening);
  3. when several valid pairs exist, the one closest to the previous accepted
     pair wins; a pair whose midpoint jumps more than MAX_JUMP head-widths from
     the last accepted frame is rejected and the frame is marked undetected
     (then interpolated, and flagged).

analyse() writes head_traces/<clip>.csv and returns the clip's descriptor row and
its detection summary. Run it through code/extract_head.py.
"""
from __future__ import annotations
import csv, math
from pathlib import Path
import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

# set by the command-line wrapper
OUT = TR = VID = None

CLIPS: dict[str, str] = {}   # name -> filename, set by the CLI
AXES = ["tx", "ty", "roll", "depth"]

# detector parameters (documented in the README)
ROI_FRACTION = 0.62        # search the top fraction of the frame
DARK_THRESHOLD = 70        # grey level (0-255) below which a pixel is "dark"
OPEN_KERNEL_FRAC = 0.02    # opening kernel, fraction of frame width; removes
                           # antennae and the bar joining the two disks
MIN_RADIUS_FRAC, MAX_RADIUS_FRAC = 0.03, 0.13
MIN_FILL = 0.55            # blob area / bounding-box area
MAX_ELONGATION = 2.2       # bounding-box aspect ratio
MIN_SEPARATION_FRAC = 0.06
MAX_TILT_RATIO = 1.0       # vertical offset / horizontal offset (45 deg roll)
MIN_SIZE_RATIO = 0.55      # smaller / larger disk
MAX_JUMP = 0.5             # head-widths per frame
SMOOTH_SIGMA = 1.2         # frames


def candidates(frame):
    """Dark, compact, roughly round blobs: (x, y, r_eq, fill, major_axis)."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    roi = cv2.GaussianBlur(gray[:int(ROI_FRACTION * h)], (5, 5), 0)
    b = (roi < DARK_THRESHOLD).astype(np.uint8)
    k = max(3, int(OPEN_KERNEL_FRAC * w) | 1)
    b = cv2.morphologyEx(b, cv2.MORPH_OPEN,
                         cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab, st, cen = cv2.connectedComponentsWithStats(b)
    out = []
    for i in range(1, n):
        x, y, bw, bh, a = st[i]
        r = math.sqrt(a / math.pi)
        if r < MIN_RADIUS_FRAC * w or r > MAX_RADIUS_FRAC * w:
            continue
        fill = a / float(bw * bh)
        if fill < MIN_FILL or max(bw, bh) / max(1, min(bw, bh)) > MAX_ELONGATION:
            continue
        m = cv2.moments((lab[y:y + bh, x:x + bw] == i).astype(np.uint8), True)
        mu20, mu02, mu11 = m["mu20"] / a, m["mu02"] / a, m["mu11"] / a
        lam1 = (mu20 + mu02) / 2 + math.sqrt(((mu20 - mu02) / 2) ** 2 + mu11 ** 2)
        major = 4 * math.sqrt(max(lam1, 1e-9))      # full major-axis length, px
        out.append((float(cen[i][0]), float(cen[i][1]), r, fill, major))
    return out, w


def valid_pairs(cands, w):
    pairs = []
    for i in range(len(cands)):
        for j in range(i + 1, len(cands)):
            a, b = cands[i], cands[j]
            dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
            if dx < w * MIN_SEPARATION_FRAC or dy > MAX_TILT_RATIO * dx:
                continue
            if min(a[2], b[2]) / max(a[2], b[2]) < MIN_SIZE_RATIO:
                continue
            a, b = (a, b) if a[0] <= b[0] else (b, a)
            score = a[2] + b[2] + 40 * (a[3] + b[3])
            pairs.append((score, a, b))
    pairs.sort(key=lambda p: -p[0])
    return pairs


def geometry(a, b):
    """midpoint x, midpoint y, roll (deg), inter-ocular distance, disk size.

    Disk size is the mean major-axis length of the two disks. Unlike the
    inter-ocular distance it is not shortened when the head yaws, so it is
    the depth proxy; the inter-ocular distance is kept as the length unit.
    """
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2,
            math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
            math.hypot(b[0] - a[0], b[1] - a[1]),
            (a[4] + b[4]) / 2)


def track_clip(frames):
    """Per-frame (a, b) or None, with continuity against the last accepted pair."""
    per = [valid_pairs(*candidates(f)) for f in frames]
    firsts = [geometry(p[0][1], p[0][2])[3] for p in per if p]
    ref = float(np.median(firsts)) if firsts else 1.0
    out, last, jumps = [], None, 0
    for p in per:
        if not p:
            out.append(None)
            continue
        if last is None:
            best = p[0]
        else:
            def cost(q):
                g = geometry(q[1], q[2])
                return math.hypot(g[0] - last[0], g[1] - last[1]) / ref + abs(g[4] - last[4]) / ref
            best = min(p, key=cost)
            g = geometry(best[1], best[2])
            if math.hypot(g[0] - last[0], g[1] - last[1]) / ref > MAX_JUMP:
                jumps += 1
                out.append(None)
                continue
        out.append((best[1], best[2]))
        last = geometry(best[1], best[2])
    return out, jumps


def interp_nan(v):
    v = np.asarray(v, float)
    x = np.arange(len(v))
    m = ~np.isnan(v)
    if m.sum() < 2:
        return np.zeros_like(v)
    return np.interp(x, x[m], v[m])


def reversal_rate(v, fps, smooth=2.0):
    d = np.diff(gaussian_filter1d(v, smooth))
    s = np.sign(d)
    s = s[s != 0]
    if s.size < 2:
        return 0.0
    return float(np.sum(s[1:] != s[:-1]) / (len(v) / fps))


def read_frames(path):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    return frames, fps


def analyse(name, path):
    frames, fps = read_frames(path)
    pairs, rejected = track_clip(frames)
    g = np.array([geometry(*p) if p else (np.nan,) * 5 for p in pairs])
    detected = ~np.isnan(g[:, 0])
    tx, ty, roll, iod, size = (interp_nan(g[:, k]) for k in range(5))
    unit = float(np.median(iod[detected])) if detected.any() else 1.0
    size0 = float(np.median(size[detected])) if detected.any() else 1.0
    sig = {"tx": tx / unit, "ty": ty / unit, "roll": roll,
           "depth": size / size0, "iod": iod / unit}
    for k in sig:
        sig[k] = gaussian_filter1d(sig[k], SMOOTH_SIGMA)

    with (TR / f"{name}.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "time_s", "detected", "tx_headwidths",
                    "ty_headwidths", "roll_deg", "depth_rel",
                    "interocular_headwidths"])
        for i in range(len(frames)):
            w.writerow([i, round(i / fps, 4), int(detected[i]),
                        f"{sig['tx'][i]:.5f}", f"{sig['ty'][i]:.5f}",
                        f"{sig['roll'][i]:.4f}", f"{sig['depth'][i]:.5f}",
                        f"{sig['iod'][i]:.5f}"])

    row = {"expression": name, "n_frames": len(frames),
           "detection_rate": round(float(detected.mean()), 3),
           "duration_s": round(len(frames) / fps, 3),
           "head_width_px": round(unit, 1),
           "disk_major_px": round(size0, 1)}
    V = []
    for k in AXES:
        x = sig[k] - sig[k].mean()
        v = np.gradient(x) * fps
        a = np.gradient(v) * fps
        j = np.gradient(a) * fps
        V.append(v)
        row[f"{k}_excursion"] = float(np.ptp(x))
        row[f"{k}_speed_rms"] = float(np.sqrt(np.mean(v ** 2)))
        row[f"{k}_accel_rms"] = float(np.sqrt(np.mean(a ** 2)))
        row[f"{k}_jerk_rms"] = float(np.sqrt(np.mean(j ** 2)))
        row[f"{k}_reversals_hz"] = reversal_rate(x, fps)
    V = np.array(V)
    spd = np.hypot(V[0], V[1])
    acc = np.hypot(np.gradient(V[0]) * fps, np.gradient(V[1]) * fps)
    row["trans_speed_rms"] = float(np.sqrt(np.mean(spd ** 2)))
    row["trans_accel_rms"] = float(np.sqrt(np.mean(acc ** 2)))
    row["accel_speed_ratio"] = float(row["trans_accel_rms"] / max(1e-9, row["trans_speed_rms"]))
    row["total_reversals_hz"] = float(np.mean([row[f"{k}_reversals_hz"] for k in AXES]))
    Vz = V / (V.std(axis=1, keepdims=True) + 1e-9)
    lam = np.clip(np.linalg.eigvalsh(np.cov(Vz)), 0, None)
    row["effective_dof"] = float(lam.sum() ** 2 / max(1e-12, (lam ** 2).sum()))
    frac = np.sort(lam)[::-1] / max(1e-12, lam.sum())
    row["dof_pc1_frac"] = float(frac[0])
    row["n_axes_above_10pct"] = int(np.sum(frac > 0.10))
    qc = {"expression": name, "n_frames": len(frames),
          "detection_rate": row["detection_rate"], "continuity_rejects": rejected,
          "max_step_headwidths": float(np.max(np.hypot(np.diff(sig["tx"]), np.diff(sig["ty"]))))}
    return row, qc
