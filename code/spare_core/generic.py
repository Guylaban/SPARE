"""Robot-agnostic tracking from a one-frame calibration.

A calibration marks, on one reference frame, a box around the robot's head
and, optionally, the base and tip of each appendage (antenna, ear, arm, tail).
The head box is then followed by tracking corner features inside it with
pyramidal Lucas-Kanade optical flow (forward-backward checked) and fitting,
by RANSAC, a similarity transform from the reference frame to each frame.
The transform gives the same four head axes as the specialised tracker:
translation of the box centre (lateral, vertical), rotation (roll) and scale
(depth). Features are re-seeded inside the current box when too few survive,
and the transform is chained, so long clips do not run out of features.

An appendage is followed the same way, with features seeded along its marked
base-tip segment; its base moves with the head, and its angle is the angle of
the tracked segment from image vertical, positive when splayed away from the
head's centre, with head roll removed in `*_rel`.

Units: translation in head-widths, where one head-width is the width of the
calibrated head box (or, if `head_width_px` is given in the calibration, that
value; for Reachy Mini the inter-ocular distance makes the units identical to
the specialised tracker's); depth as scale relative to the clip median; angles
in degrees. A per-frame `detected` flag marks frames where the fit had fewer
than MIN_INLIERS inliers; those frames are interpolated.

Calibration file (JSON), one per clip or one per robot and camera set-up:
{
  "reference_frame": 0,
  "head_box": [x, y, w, h],            # pixels in the reference frame
  "head_width_px": 180.0,              # optional unit override
  "appendages": {"L": {"base": [x, y], "tip": [x, y]},
                 "R": {"base": [x, y], "tip": [x, y]}}
}
"""
from __future__ import annotations
import math
import numpy as np
import cv2

MAX_CORNERS = 300
QUALITY = 0.005
MIN_DISTANCE = 4
LK = dict(winSize=(21, 21), maxLevel=4,
          criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
FB_MAX_ERR = 1.0          # px, forward-backward consistency
MIN_INLIERS = 8           # a frame counts as detected with at least this many inliers
RESEED_BELOW = 40         # re-seed features when fewer survive
RANSAC_PX = 2.0
APPENDAGE_BAND = 5        # px half-width of the band around the marked segment
APPENDAGE_DISTAL = 0.3    # seed appendage features only beyond this fraction of its length from the base
BOX_INSET = 0.06          # seed head features only inside the box shrunk by this fraction per side
SMOOTH_SIGMA = 1.2        # frames, as the specialised tracker


def _gray(f):
    return cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if f.ndim == 3 else f


def _seed(gray, mask):
    p = cv2.goodFeaturesToTrack(gray, MAX_CORNERS, QUALITY, MIN_DISTANCE, mask=mask)
    return np.empty((0, 1, 2), np.float32) if p is None else p.astype(np.float32)


def _box_mask(shape, corners, inset=BOX_INSET):
    c = np.asarray(corners, float)
    c = c + (c.mean(0) - c) * 2 * inset          # shrink towards the centre
    m = np.zeros(shape, np.uint8)
    cv2.fillConvexPoly(m, np.round(c).astype(np.int32), 255)
    return m


def _segment_mask(shape, a, b, band=APPENDAGE_BAND):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a = a + (b - a) * APPENDAGE_DISTAL             # distal part only: the base barely moves
    m = np.zeros(shape, np.uint8)
    cv2.line(m, tuple(int(round(v)) for v in a), tuple(int(round(v)) for v in b), 255, 2 * band + 1)
    return m


def _track(prev, cur, pts):
    """LK forward-backward; returns kept (prev_pts, cur_pts) index mask."""
    if len(pts) == 0:
        return np.zeros(0, bool), pts
    nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None, **LK)
    back, st2, _ = cv2.calcOpticalFlowPyrLK(cur, prev, nxt, None, **LK)
    fb = np.linalg.norm((pts - back).reshape(-1, 2), axis=1)
    ok = (st.ravel() == 1) & (st2.ravel() == 1) & (fb < FB_MAX_ERR)
    return ok, nxt


def _similarity(src, dst):
    """RANSAC similarity src->dst; returns (2x3 matrix or None, n_inliers)."""
    if len(src) < 3:
        return None, 0
    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC,
                                         ransacReprojThreshold=RANSAC_PX, maxIters=2000)
    return M, (0 if inl is None else int(inl.sum()))


def _compose(A, B):
    """Apply A then B (both 2x3)."""
    A3, B3 = np.vstack([A, [0, 0, 1]]), np.vstack([B, [0, 0, 1]])
    return (B3 @ A3)[:2]


def _apply(M, pts):
    pts = np.asarray(pts, float).reshape(-1, 2)
    return pts @ M[:, :2].T + M[:, 2]


class _RegionTracker:
    """Follows a region by chained RANSAC similarity fits of LK feature tracks."""

    def __init__(self, gray0, mask0):
        self.ref_pts = _seed(gray0, mask0)          # reference positions (frame 0 coordinates)
        self.cur_pts = self.ref_pts.copy()
        self.base = np.array([[1, 0, 0], [0, 1, 0]], float)  # reference -> frame at last reseed
        self.prev = gray0

    def step(self, gray, mask_fn):
        ok, nxt = _track(self.prev, gray, self.cur_pts)
        src, dst = self.ref_pts[ok], nxt[ok]
        M_local, n = _similarity(src, dst)
        self.prev = gray
        if M_local is None or n < MIN_INLIERS:
            self.cur_pts, self.ref_pts = nxt[ok], self.ref_pts[ok]
            return None, n
        M = _compose(self.base, M_local)             # original reference -> this frame
        self.cur_pts, self.ref_pts = dst, src
        if len(self.cur_pts) < RESEED_BELOW:
            fresh = _seed(gray, mask_fn(M))
            if len(fresh):
                self.base = M
                self.ref_pts = fresh.copy()           # new reference = this frame
                self.cur_pts = fresh.copy()
        return M, n


def _interp(v):
    v = np.asarray(v, float)
    ok = np.isfinite(v)
    if ok.sum() < 2:
        return np.nan_to_num(v)
    return np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok])


def track(frames, calib):
    """Run the calibrated tracker. Returns dict of per-frame arrays and metadata."""
    from scipy.ndimage import gaussian_filter1d
    r0 = int(calib.get("reference_frame", 0))
    x, y, w, h = map(float, calib["head_box"])
    box0 = np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]])
    centre0 = np.array([x + w / 2, y + h / 2])
    unit = float(calib.get("head_width_px", w))
    grays = [_gray(f) for f in frames]
    shape = grays[0].shape
    n = len(frames)

    def run(mask0, mask_fn):
        """Track forwards and backwards from the reference frame."""
        Ms, ns = [None] * n, [0] * n
        Ms[r0], ns[r0] = np.array([[1, 0, 0], [0, 1, 0]], float), 999
        for rng in (range(r0 + 1, n), range(r0 - 1, -1, -1)):
            t = _RegionTracker(grays[r0], mask0)
            for i in rng:
                Ms[i], ns[i] = t.step(grays[i], mask_fn)
        return Ms, ns

    head_M, head_n = run(_box_mask(shape, box0), lambda M: _box_mask(shape, _apply(M, box0)))
    det = np.array([M is not None for M in head_M])
    cx = np.full(n, np.nan); cy = np.full(n, np.nan); roll = np.full(n, np.nan); sc = np.full(n, np.nan)
    for i, M in enumerate(head_M):
        if M is None:
            continue
        c = _apply(M, centre0)[0]
        cx[i], cy[i] = c
        roll[i] = math.degrees(math.atan2(M[1, 0], M[0, 0]))
        sc[i] = math.hypot(M[0, 0], M[1, 0])
    out = {"detected": det.astype(int), "n_inliers": np.array(head_n),
           "tx": gaussian_filter1d(_interp(cx) / unit, SMOOTH_SIGMA),
           "ty": gaussian_filter1d(_interp(cy) / unit, SMOOTH_SIGMA),
           "roll": gaussian_filter1d(_interp(roll), SMOOTH_SIGMA)}
    s = _interp(sc)
    out["depth"] = gaussian_filter1d(s / np.median(s[det]) if det.any() else s, SMOOTH_SIGMA)
    out["unit_px"] = unit
    # tracked head box per frame (4 corners, px; NaN where not detected), for inspection plots
    out["box_corners"] = np.array([_apply(M, box0) if M is not None else np.full((4, 2), np.nan)
                                   for M in head_M])

    for side, seg in (calib.get("appendages") or {}).items():
        a0, b0 = np.array(seg["base"], float), np.array(seg["tip"], float)
        mask0 = _segment_mask(shape, a0, b0)

        def seg_mask(M, a0=a0, b0=b0):
            a, b = _apply(M, [a0, b0])
            return _segment_mask(shape, a, b)
        Ms, ns = run(mask0, seg_mask)
        ang = np.full(n, np.nan)
        away = np.sign(a0[0] - centre0[0]) or 1.0          # +1 if the appendage sits right of centre
        for i, M in enumerate(Ms):
            if M is None:
                continue
            a, b = _apply(M, [a0, b0])
            # angle from image vertical (tip above base = 0), positive away from the head centre
            ang[i] = math.degrees(math.atan2(away * (b[0] - a[0]), -(b[1] - a[1])))
        d = np.array([M is not None for M in Ms])
        a_s = gaussian_filter1d(_interp(ang), SMOOTH_SIGMA)
        out[f"{side}_detected"] = d.astype(int)
        out[f"{side}_angle_deg"] = a_s
        # remove head roll the same way as the specialised tracker: roll turns L inward, R outward
        out[f"{side}_angle_rel_deg"] = a_s + out["roll"] * (1 if away < 0 else -1)
    return out


AXES = ("tx", "ty", "roll", "depth")


def kinematics(sig, fps, detected):
    """Per-clip head descriptors from per-frame axes, with the same definitions
    as the specialised head extractor (head.analyse), so both routes fill the
    same head_kinematics.csv columns."""
    from . import head as T
    row = {"n_frames": len(detected), "detection_rate": round(float(np.mean(detected)), 3),
           "duration_s": round(len(detected) / fps, 3)}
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
        row[f"{k}_reversals_hz"] = T.reversal_rate(x, fps)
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
    return row
