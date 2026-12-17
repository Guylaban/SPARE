"""Shared descriptor functions for SPARE.

The extended descriptors (extended.py) are computed through these functions, so a
value means the same thing for every channel.

All functions take per-frame series at the video frame rate `fps`.
Units follow the input (head-widths, degrees, relative size, dB).
"""
from __future__ import annotations
import math
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks, welch

EPS = 1e-12


# ------------------------------------------------------------ kinematics ---
def derivatives(x, fps, smooth=1.2):
    x = gaussian_filter1d(np.asarray(x, float), smooth) if smooth else np.asarray(x, float)
    v = np.gradient(x) * fps
    a = np.gradient(v) * fps
    j = np.gradient(a) * fps
    return v, a, j


def reversal_rate(x, fps, smooth=2.0, min_step=0.0):
    d = np.diff(gaussian_filter1d(np.asarray(x, float), smooth))
    if min_step:
        d = np.where(np.abs(d) < min_step, 0, d)
    s = np.sign(d)
    s = s[s != 0]
    if s.size < 2:
        return 0.0
    return float(np.sum(s[1:] != s[:-1]) / (len(x) / fps))


def kinematics(x, fps):
    """Excursion, RMS speed/acceleration/jerk and reversal rate of one DoF."""
    x = np.asarray(x, float)
    v, a, j = derivatives(x - x.mean(), fps)
    return {"excursion": float(np.ptp(x)),
            "speed_rms": float(np.sqrt(np.mean(v ** 2))),
            "accel_rms": float(np.sqrt(np.mean(a ** 2))),
            "jerk_rms": float(np.sqrt(np.mean(j ** 2))),
            "reversals_hz": reversal_rate(x, fps)}


def effective_dof(velocities):
    """Participation ratio of the eigenvalues of the z-scored velocity covariance."""
    V = np.asarray(velocities, float)
    if V.ndim != 2 or V.shape[0] < 2:
        return float(V.shape[0]) if V.ndim == 2 else 1.0
    V = V / (V.std(axis=1, keepdims=True) + 1e-9)
    lam = np.clip(np.linalg.eigvalsh(np.cov(V)), 0, None)
    return float(lam.sum() ** 2 / max(EPS, (lam ** 2).sum()))


# --------------------------------------------------------------- posture ---
def neutral_index(speed, fps, max_s=1.0, still_frac=0.25):
    """Frames at the start of the clip before motion begins (at least 5)."""
    speed = np.asarray(speed, float)
    thr = still_frac * np.percentile(speed, 90)
    n = int(max_s * fps)
    k = 0
    while k < min(n, len(speed)) and speed[k] <= thr:
        k += 1
    return max(5, k)


def posture(x, n_neutral):
    """Offsets relative to the robot's own neutral pose at the clip start."""
    x = np.asarray(x, float)
    x0 = float(np.median(x[:n_neutral]))
    d = x - x0
    i = int(np.argmax(np.abs(d)))
    return {"neutral": x0,
            "offset_mean": float(d.mean()),
            "offset_peak": float(d[i]),
            "offset_abs_mean": float(np.abs(d).mean()),
            "time_displaced_frac": float(np.mean(np.abs(d) > 0.25 * max(np.abs(d).max(), EPS)))}


# ---------------------------------------------------------------- rhythm ---
def rhythm(x, fps, fmin=0.3, fmax=8.0):
    """Dominant oscillation frequency and how periodic the movement is.

    periodicity = height of the first autocorrelation peak of the velocity
    after lag 0 (1 = perfectly periodic, ~0 = aperiodic).
    """
    x = np.asarray(x, float)
    v = np.gradient(gaussian_filter1d(x, 1.0))
    if v.std() < EPS or len(v) < 16:
        return {"dominant_hz": float("nan"), "periodicity": 0.0}
    f, P = welch(v - v.mean(), fs=fps, nperseg=min(len(v), 64))
    sel = (f >= fmin) & (f <= min(fmax, fps / 2))
    dom = float(f[sel][np.argmax(P[sel])]) if sel.any() else float("nan")
    vz = (v - v.mean()) / v.std()
    ac = np.correlate(vz, vz, "full")[len(vz) - 1:] / len(vz)
    lo = max(2, int(fps / fmax))
    pk, _ = find_peaks(ac[lo:len(ac) // 2])
    per = float(ac[lo:][pk].max()) if pk.size else 0.0
    return {"dominant_hz": dom, "periodicity": max(0.0, per)}


# -------------------------------------------------------------- phrasing ---
def phrasing(speed, fps, thr=None, merge_s=0.17, min_s=0.10):
    """Movement phrases in a (composite) speed series.

    A frame is active when speed exceeds `thr` (default: 20% of the clip's
    95th-percentile speed). Runs shorter than `min_s` are dropped and gaps
    shorter than `merge_s` are bridged.
    """
    s = np.asarray(speed, float)
    if thr is None:
        thr = 0.2 * np.percentile(s, 95)
    act = s > thr
    gap = int(round(merge_s * fps))
    idx = np.flatnonzero(act)
    if idx.size:
        for a, b in zip(idx[:-1], idx[1:]):
            if 1 < b - a <= gap + 1:
                act[a:b] = True
    runs, i = [], 0
    while i < len(act):
        if act[i]:
            j = i
            while j < len(act) and act[j]:
                j += 1
            if (j - i) / fps >= min_s:
                runs.append((i, j))
            i = j
        else:
            i += 1
    n = len(s)
    dur = [(b - a) / fps for a, b in runs]
    return {"n_phrases": len(runs),
            "stillness_frac": float(1 - sum(b - a for a, b in runs) / n),
            "phrase_mean_s": float(np.mean(dur)) if dur else 0.0,
            "onset_latency_s": float(runs[0][0] / fps) if runs else float("nan"),
            "runs": runs}


# ------------------------------------------------------------ path shape ---
def path_shape(xy):
    """Geometry of a 2-D point path (e.g. the head midpoint in head-widths)."""
    xy = np.asarray(xy, float)
    xy = np.stack([gaussian_filter1d(xy[:, 0], 1.2), gaussian_filter1d(xy[:, 1], 1.2)], 1)
    seg = np.diff(xy, axis=0)
    step = np.linalg.norm(seg, axis=1)
    length = float(step.sum())
    net = float(np.linalg.norm(xy[-1] - xy[0]))
    try:
        from scipy.spatial import ConvexHull
        area = float(ConvexHull(xy).volume) if len(np.unique(np.round(xy, 6), axis=0)) >= 3 else 0.0
    except Exception:
        area = 0.0
    ang = np.arctan2(seg[:, 1], seg[:, 0])
    ok = step[1:] > 1e-4
    turn = np.abs(np.angle(np.exp(1j * np.diff(ang))))[ok]
    return {"path_length": length,
            "hull_area": area,
            "directness": net / length if length > EPS else float("nan"),
            "mean_turning_deg": float(np.degrees(turn.mean())) if turn.size else 0.0}


def phrase_directness(xy, runs):
    """Laban Space proxy: mean straightness of the path within each phrase."""
    xy = np.asarray(xy, float)
    vals = []
    for a, b in runs:
        p = xy[a:b]
        if len(p) < 3:
            continue
        L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
        if L > EPS:
            vals.append(np.linalg.norm(p[-1] - p[0]) / L)
    return float(np.mean(vals)) if vals else float("nan")


# ----------------------------------------------------------- Laban Effort ---
def effort(vel, fps, win_s=0.5):
    """Computable Laban Effort proxies for one channel (after Larboulette & Gibet 2015).

    vel: (k, T) velocities of the channel's DoFs in physical units.
      weight = peak windowed mean kinetic energy  (sum of squared velocities)
      time   = peak windowed mean acceleration magnitude (suddenness)
      flow   = mean jerk magnitude (higher = more bound)
    Space is path-based; see phrase_directness().
    """
    V = np.atleast_2d(np.asarray(vel, float))
    A = np.gradient(V, axis=1) * fps
    J = np.gradient(A, axis=1) * fps
    ke = (V ** 2).sum(0)
    am = np.linalg.norm(A, axis=0)
    w = max(1, int(win_s * fps))
    ker = np.ones(w) / w
    return {"weight": float(np.convolve(ke, ker, "valid").max()) if len(ke) >= w else float(ke.mean()),
            "time": float(np.convolve(am, ker, "valid").max()) if len(am) >= w else float(am.mean()),
            "flow": float(np.linalg.norm(J, axis=0).mean())}


# ------------------------------------------------------------------ audio ---
def loudness_contour(y, sr, fps, n_frames, floor_db=-80.0):
    """Per-video-frame RMS level in dBFS (relative to digital full scale)."""
    hop = sr / fps
    out = np.empty(n_frames)
    win = int(round(2 * hop))
    for i in range(n_frames):
        c = int(round((i + 0.5) * hop))
        seg = y[max(0, c - win // 2): c + win // 2]
        r = np.sqrt(np.mean(seg ** 2)) if seg.size else 0.0
        out[i] = max(floor_db, 20 * np.log10(r + 1e-10))
    return out


def loudness_features(db, fps, noise_db=None):
    db = np.asarray(db, float)
    if noise_db is None:
        noise_db = float(np.percentile(db, 5))
    active = db > noise_db + 10
    t = np.arange(len(db)) / fps
    act = db[active] if active.any() else db
    slope = float(np.polyfit(t[active], db[active], 1)[0]) if active.sum() > 3 else 0.0
    return {"level_median_db": float(np.median(act)),
            "level_p95_db": float(np.percentile(db, 95)),
            "dynamic_range_db": float(np.percentile(act, 95) - np.percentile(act, 5)),
            "noise_floor_db": noise_db,
            "sounding_frac": float(active.mean()),
            "level_slope_db_s": slope}


def coupling(env, motion, fps, audio_onsets_s, motion_onsets_s, max_lag_s=1.0,
             tol_s=0.10, n_perm=500, seed=0):
    """How sound and movement are coordinated.

    xcorr_peak / lag_s : peak normalised cross-correlation of the loudness
        envelope with composite motion speed within +/- max_lag_s; lag > 0
        means sound follows motion.
    envelope_r : zero-lag correlation.
    onset_sync / onset_sync_z : share of sound onsets with a motion onset
        within +/- tol_s, and its z-score against circularly shifted motion
        onsets (chance).
    """
    e = np.asarray(env, float)
    m = np.asarray(motion, float)
    n = min(len(e), len(m))
    e, m = e[:n], m[:n]
    out = {}
    if e.std() < EPS or m.std() < EPS:
        out.update(xcorr_peak=float("nan"), lag_s=float("nan"), envelope_r=float("nan"))
    else:
        ez, mz = (e - e.mean()) / e.std(), (m - m.mean()) / m.std()
        L = int(max_lag_s * fps)
        lags = np.arange(-L, L + 1)
        cc = np.array([np.mean(ez[max(0, -k):n - max(0, k)] * mz[max(0, k):n - max(0, -k)])
                       if k else np.mean(ez * mz) for k in lags])
        # cc[k]: e(t) vs m(t+k); we want sound following motion as positive lag
        k = int(np.argmax(np.abs(cc)))
        out.update(xcorr_peak=float(cc[k]), lag_s=float(-lags[k] / fps), envelope_r=float(np.mean(ez * mz)))
    a = np.asarray(audio_onsets_s, float)
    mo = np.asarray(motion_onsets_s, float)
    dur = n / fps
    if a.size and mo.size:
        def hit(mo_):
            return float(np.mean([np.min(np.abs(mo_ - x)) <= tol_s for x in a]))
        obs = hit(mo)
        rng = np.random.default_rng(seed)
        null = [hit((mo + rng.uniform(0, dur)) % dur) for _ in range(n_perm)]
        sd = float(np.std(null))
        out.update(onset_sync=obs, onset_sync_chance=float(np.mean(null)),
                   onset_sync_z=float((obs - np.mean(null)) / sd) if sd > 0 else float("nan"))
    else:
        out.update(onset_sync=float("nan"), onset_sync_chance=float("nan"), onset_sync_z=float("nan"))
    return out


def motion_onsets(speed, fps, rel_height=0.3, min_gap_s=0.15):
    s = gaussian_filter1d(np.asarray(speed, float), 1.0)
    pk, _ = find_peaks(s, height=rel_height * np.percentile(s, 95),
                       distance=max(1, int(min_gap_s * fps)))
    # onset = last local minimum before each peak
    ons = []
    for p in pk:
        q = p
        while q > 0 and s[q - 1] < s[q]:
            q -= 1
        ons.append(q / fps)
    return np.array(sorted(set(ons)))


def audio_onsets(y, sr):
    import librosa
    return librosa.onset.onset_detect(y=y, sr=sr, units="time", backtrack=True)
