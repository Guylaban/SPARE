"""Antenna tracker for SPARE.

The antennae are long, thin, dark and straight. Per frame:
  1. dark pixels: grey level more than DARK_MARGIN below the background
     (median of the top rows), minus the compact dark blobs (the ocular
     disks, removed by the same morphological opening the head tracker uses);
  2. an exclusion zone around the eyes (the bar joining them) and below the
     head (neck mechanism, body shadow), both defined from the tracked eye
     pair so they move with the head;
  3. line segments by probabilistic Hough; segments are split into left and
     right of the head midpoint; on each side the longest segment whose
     extension passes near the head seeds the antenna, and every collinear
     segment on that side joins it;
  4. base = joined endpoint nearest the head, tip = farthest.

Angles are measured from image vertical (0 = straight up), positive =
splayed outward, in degrees. `*_rel` subtracts the head's roll with the
appropriate sign, so it reflects antenna actuation rather than head tilt.
Lengths are in head-widths (inter-ocular distance).

analyse() writes antenna_traces/<clip>.csv and returns the clip's descriptor row.
Run it through code/extract_antennae.py.
"""
from __future__ import annotations
import csv, math
from pathlib import Path
import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

from . import head as T

# set by the command-line wrapper
OUT = TR = None

DARK_MARGIN = 30          # grey levels below the background
EYE_EXCLUDE = 0.85        # radius around the eye midpoint, head-widths
NECK_HALF_WIDTH = 1.05    # below the head: |x - mid| < this, head-widths ...
NECK_BELOW = 0.35         # ... and more than this below the eye line
MIN_SEG = 0.35            # minimum Hough segment length, head-widths
MAX_GAP = 0.20            # maximum gap bridged along a line, head-widths
NEAR_HEAD = 1.6           # the antenna line must pass this close to the midpoint
BASE_MAX = 2.6           # nearest point of the rod to the midpoint (the thicker base spring is
                         # removed with the eyes, so the rod starts ~2 head-widths out)
TABLE_BAND = 0.08        # half-height of the masked band at the wall/table edge, head-widths
COLLINEAR_DEG = 12.0
COLLINEAR_DIST = 0.12     # head-widths


def _line_dist(p, a, b):
    d = b - a
    n = np.linalg.norm(d) + 1e-9
    return abs(d[0] * (p[1] - a[1]) - d[1] * (p[0] - a[0])) / n


def _angle(a, b):
    """Direction of a->b in degrees from image vertical, clockwise positive."""
    return math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))


def head_reference(pairs):
    """Per-frame eye midpoint, inter-ocular distance and roll, interpolated
    through frames where the eyes were not found (e.g. the head bowed)."""
    g = np.array([T.geometry(*p) if p else (np.nan,) * 5 for p in pairs])
    return (np.stack([T.interp_nan(g[:, 0]), T.interp_nan(g[:, 1])], 1),
            T.interp_nan(g[:, 3]), T.interp_nan(g[:, 2]))


def detect(frame, mid, iod):
    """Return {'L': (base, tip), 'R': (base, tip)} for the sides found."""
    mid = np.asarray(mid, float)
    gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    h, w = gray.shape
    bg = float(np.median(gray[: int(0.04 * h)]))
    dark = (gray < bg - DARK_MARGIN).astype(np.uint8)
    k = max(3, int(T.OPEN_KERNEL_FRAC * w) | 1)
    blobs = cv2.morphologyEx(dark, cv2.MORPH_OPEN,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    thin = dark & (1 - cv2.dilate(blobs, np.ones((11, 11), np.uint8)))
    yy, xx = np.mgrid[:h, :w]
    thin[(xx - mid[0]) ** 2 + (yy - mid[1]) ** 2 < (EYE_EXCLUDE * iod) ** 2] = 0
    thin[(np.abs(xx - mid[0]) < NECK_HALF_WIDTH * iod) & (yy > mid[1] + NECK_BELOW * iod)] = 0
    # the wall/table edge is a long dark-ish horizontal line; find it from the
    # brightness step in the outer image columns and mask a band around it
    edge = table_edge(gray)
    if edge is not None:
        thin[max(0, int(edge - TABLE_BAND * iod)):int(edge + TABLE_BAND * iod) + 1] = 0
    segs = cv2.HoughLinesP(thin * 255, 1, np.pi / 360, threshold=25,
                           minLineLength=int(MIN_SEG * iod), maxLineGap=int(MAX_GAP * iod))
    if segs is None:
        return {}
    segs = [np.array(s[0], float) for s in segs]
    out = {}
    for side in ("L", "R"):
        cand = []
        for s in segs:
            p, q = s[:2], s[2:]
            near = p if np.linalg.norm(p - mid) <= np.linalg.norm(q - mid) else q
            # side is decided by where the antenna starts, not where it points:
            # an antenna swung inward across the head keeps its own side
            if (side == "L") != (near[0] < mid[0]):
                continue
            if _line_dist(mid, p, q) > NEAR_HEAD * iod:
                continue
            if np.linalg.norm(near - mid) > BASE_MAX * iod:
                continue
            cand.append((np.linalg.norm(q - p), p, q))
        if not cand:
            continue
        cand.sort(key=lambda c: -c[0])
        _, p0, q0 = cand[0]
        ang0 = math.atan2(q0[1] - p0[1], q0[0] - p0[0])
        pts = []
        for _, p, q in cand:
            ang = math.atan2(q[1] - p[1], q[0] - p[0])
            dang = abs((math.degrees(ang - ang0) + 90) % 180 - 90)
            if dang <= COLLINEAR_DEG and max(_line_dist(p, p0, q0), _line_dist(q, p0, q0)) \
                    <= COLLINEAR_DIST * iod:
                pts += [p, q]
        pts = np.array(pts)
        dist = np.linalg.norm(pts - mid, axis=1)
        base, tip = pts[np.argmin(dist)], pts[np.argmax(dist)]
        out[side] = (base, tip)
    return out


def table_edge(gray):
    """Row of the wall-to-table brightness step, from the outer 8% columns."""
    h, w = gray.shape
    cols = np.concatenate([gray[:, : int(0.08 * w)], gray[:, -int(0.08 * w):]], 1)
    prof = cols.mean(1)
    c = np.r_[0, np.cumsum(prof)]
    ks = np.arange(max(15, int(0.3 * h)), h - 15)
    step = (c[ks + 15] - c[ks]) / 15 - (c[ks] - c[ks - 15]) / 15   # below - above
    k = int(ks[np.argmax(step)])
    return k if step.max() > 15 else None


def splay(side, base, tip):
    ang = _angle(base, tip)
    return -ang if side == "L" else ang


def analyse(name):
    frames, fps = T.read_frames(T.VID / T.CLIPS[name])
    pairs, _ = T.track_clip(frames)
    MID, IOD, ROLL = head_reference(pairs)
    rows = []
    for i, f in enumerate(frames):
        d = detect(f, MID[i], IOD[i])
        roll, iod = ROLL[i], IOD[i]
        r = {"frame": i, "time_s": round(i / fps, 4)}
        for side in ("L", "R"):
            if side in d:
                base, tip = d[side]
                a = splay(side, base, tip)
                # head roll (clockwise positive) turns the left antenna inward
                # and the right one outward; remove it
                rel = a + roll if side == "L" else a - roll
                r[f"{side}_detected"] = 1
                r[f"{side}_angle_deg"] = a
                r[f"{side}_angle_rel_deg"] = rel
                r[f"{side}_length_hw"] = float(np.linalg.norm(tip - base) / iod)
                r[f"{side}_base_x"], r[f"{side}_base_y"] = map(float, base)
                r[f"{side}_tip_x"], r[f"{side}_tip_y"] = map(float, tip)
            else:
                r[f"{side}_detected"] = 0
                for k in ("angle_deg", "angle_rel_deg", "length_hw",
                          "base_x", "base_y", "tip_x", "tip_y"):
                    r[f"{side}_{k}"] = np.nan
        rows.append(r)

    # interpolate + smooth the angle series (flags keep the raw detections visible)
    for side in ("L", "R"):
        for k in ("angle_deg", "angle_rel_deg"):
            v = T.interp_nan([r[f"{side}_{k}"] for r in rows])
            v = gaussian_filter1d(v, T.SMOOTH_SIGMA)
            for r, x in zip(rows, v):
                r[f"{side}_{k}_smooth"] = float(x)

    cols = ["frame", "time_s"] + [f"{s}_{k}" for s in ("L", "R") for k in
                                 ("detected", "angle_deg", "angle_rel_deg",
                                  "angle_deg_smooth", "angle_rel_deg_smooth",
                                  "length_hw", "base_x", "base_y", "tip_x", "tip_y")]
    with (TR / f"{name}.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{r[k]:.4f}" if isinstance(r[k], float) and not np.isnan(r[k])
                            else ("" if isinstance(r[k], float) else r[k])) for k in cols})

    summ = {"expression": name}
    rel = {}
    for side in ("L", "R"):
        x = np.array([r[f"{side}_angle_rel_deg_smooth"] for r in rows])
        rel[side] = x
        v = np.gradient(x) * fps
        acc = np.gradient(v) * fps
        summ[f"{side}_detection_rate"] = round(float(np.mean([r[f"{side}_detected"] for r in rows])), 3)
        summ[f"{side}_mean_splay_deg"] = float(np.mean(x))
        summ[f"{side}_excursion_deg"] = float(np.ptp(x))
        summ[f"{side}_speed_rms"] = float(np.sqrt(np.mean(v ** 2)))
        summ[f"{side}_accel_rms"] = float(np.sqrt(np.mean(acc ** 2)))
        summ[f"{side}_reversals_hz"] = T.reversal_rate(x, fps)
    vl, vr = np.gradient(rel["L"]), np.gradient(rel["R"])
    # +1: both splay/close together (mirror-symmetric); -1: one opens as the other closes
    summ["antenna_symmetry"] = float(np.corrcoef(vl, vr)[0, 1]) if vl.std() and vr.std() else np.nan
    summ["antenna_speed_rms"] = float(np.sqrt((summ["L_speed_rms"] ** 2 + summ["R_speed_rms"] ** 2) / 2))
    summ["antenna_excursion_deg"] = float((summ["L_excursion_deg"] + summ["R_excursion_deg"]) / 2)
    return summ
