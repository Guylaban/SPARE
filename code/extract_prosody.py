#!/usr/bin/env python3
"""SPARE prosody extractor: audio -> prosody.csv, f0_contours/<clip>.csv, f0_overlays/.

F0 is tracked as the dominant spectral peak per frame (parabolic interpolation),
resolved by a Viterbi path through the top four candidates under a semitone-jump
penalty; onsets, tempo and interval statistics come from librosa.

Quality checks:
  * per-frame F0 contours, so the tracker can be inspected;
  * a per-clip spectrogram overlay (f0_overlays/<clip>.png);
  * `octave_jump_frac`: share of consecutive voiced-frame steps larger than
    7 semitones, counted across unvoiced gaps of up to 0.2 s (the tracker
    switching between unrelated partials);
  * `n_voiced_runs`, `voiced_run_mean_s`: how fragmented the voicing is;
  * `contour_reliable` = 1 when voiced_fraction >= 0.10 and octave_jump_frac < 0.02.

Input: a directory of .mp4 (audio demuxed with ffmpeg) or .wav files.
Usage:
  python extract_prosody.py --in data/stimuli/ --out data/descriptors/
"""
from __future__ import annotations
import argparse, csv, subprocess, tempfile, warnings
from pathlib import Path

import numpy as np
import pandas as pd
import librosa
import scipy.signal as sig
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

SR, NFFT, HOP = 22050, 2048, 256
FMIN, FMAX = 150., 2000.
GATE, MEDFILT, MIN_RUN = 0.08, 5, 4


def track_f0(y, sr, n_cand=4, jump_penalty=0.55):
    """Viterbi path through the top-n_cand spectral peaks per frame.

    Picking the loudest peak in each frame separately is unreliable on these sounds:
    harmonically rich clips flip between partials, and single frames slip an octave.
    A dynamic-programming path with a semitone-jump penalty prefers a continuous
    contour over an isolated peak that is only slightly louder.
    """
    S = np.abs(librosa.stft(y, n_fft=NFFT, hop_length=HOP))
    fr = librosa.fft_frequencies(sr=sr, n_fft=NFFT)
    lo, hi = np.searchsorted(fr, FMIN), np.searchsorted(fr, FMAX)
    band = S[lo:hi]; nfr = band.shape[1]; bin_hz = fr[1]-fr[0]

    # candidate peaks per frame, with parabolic refinement
    cf = np.full((nfr, n_cand), np.nan); cm = np.zeros((nfr, n_cand))
    for j in range(nfr):
        col = band[:, j]
        pk, _ = sig.find_peaks(col)
        if len(pk) == 0:
            pk = np.array([col.argmax()])
        pk = pk[np.argsort(col[pk])[::-1][:n_cand]]
        for i, k in enumerate(pk):
            k = int(np.clip(k, 1, len(col)-2))
            a_, b_, c_ = (np.log(col[k-1]+1e-12), np.log(col[k]+1e-12), np.log(col[k+1]+1e-12))
            d = np.clip(.5*(a_-c_)/(a_-2*b_+c_+1e-12), -.5, .5)
            cf[j, i] = fr[lo+k] + d*bin_hz; cm[j, i] = col[k]

    gate = GATE * cm[:, 0].max()
    active = cm[:, 0] > gate

    # DP over active frames only; emission = log magnitude, transition = semitone jump
    emis = np.log(cm + 1e-12)
    cost = np.full((nfr, n_cand), -np.inf); back = np.zeros((nfr, n_cand), int)
    prev_idx = None
    for j in range(nfr):
        if not active[j]:
            prev_idx = None; continue
        if prev_idx is None:
            cost[j] = emis[j]
        else:
            for i in range(n_cand):
                if not np.isfinite(cf[j, i]):
                    continue
                jump = np.abs(12*np.log2(cf[j, i]/cf[prev_idx]))
                tot = cost[prev_idx] - jump_penalty*np.nan_to_num(jump, nan=99.)
                back[j, i] = int(np.nanargmax(tot)); cost[j, i] = np.nanmax(tot) + emis[j, i]
        prev_idx = j

    # backtrace each contiguous active run
    f0 = np.full(nfr, np.nan)
    runs = np.flatnonzero(np.diff(np.r_[0, active.astype(int), 0]))
    for s_, e_ in zip(runs[::2], runs[1::2]):
        if e_ - s_ < MIN_RUN:
            active[s_:e_] = False; continue
        i = int(np.nanargmax(cost[e_-1])); f0[e_-1] = cf[e_-1, i]
        for j in range(e_-1, s_, -1):
            i = back[j, i]; f0[j-1] = cf[j-1, i]

    # light median smoothing in log-frequency
    lf = np.log2(f0)
    lf = pd.Series(lf).rolling(3, center=True, min_periods=1).median().values
    f0 = np.where(np.isfinite(f0), 2**lf, np.nan)
    return f0, active, S, fr


def contour_features(f0, voiced, dur):
    v = np.isfinite(f0)
    if v.sum() < MIN_RUN:
        return {k: np.nan for k in ["f0_median_hz", "f0_range_st", "f0_iqr_st", "f0_slope_st_s",
                                    "f0_velocity_st_s", "f0_dir_changes_s", "f0_final_initial_st",
                                    "f0_curvature"]} | {"voiced_fraction": v.mean()}
    fv = f0[v]; med = np.median(fv)
    st = 12*np.log2(fv/med)                             # semitones re. clip median
    t = np.flatnonzero(v)*HOP/SR
    slope = np.polyfit(t, st, 1)[0] if len(t) > 2 else np.nan
    curv = np.polyfit(t, st, 2)[0] if len(t) > 3 else np.nan
    dst = np.diff(st); dt = np.diff(t); ok = dt > 0
    vel = np.sum(np.abs(dst[ok]))/np.sum(dt[ok]) if ok.any() else np.nan
    sgn = np.sign(dst[np.abs(dst) > .25])               # ignore micro-jitter
    changes = np.sum(np.diff(sgn) != 0) if len(sgn) > 1 else 0
    return {"voiced_fraction": v.mean(),
            "f0_median_hz": med,
            "f0_range_st": np.percentile(st, 95) - np.percentile(st, 5),
            "f0_iqr_st": np.percentile(st, 75) - np.percentile(st, 25),
            "f0_slope_st_s": slope,
            "f0_curvature": curv,
            "f0_velocity_st_s": vel,
            "f0_dir_changes_s": changes/max(dur, 1e-9),
            "f0_final_initial_st": st[-1] - st[0]}


def onset_features(y, sr, dur):
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=HOP)
    on = librosa.onset.onset_detect(onset_envelope=env, sr=sr, hop_length=HOP, units="time")
    tempo = float(np.atleast_1d(librosa.feature.tempo(
        onset_envelope=env, sr=sr, hop_length=HOP))[0])
    f = {"onset_rate_hz": len(on)/dur, "n_onsets": len(on),
         "onset_strength_mean": env.mean(), "onset_strength_std": env.std(),
         "onset_strength_max": env.max(), "tempo_bpm": tempo}
    if len(on) > 2:
        ioi = np.diff(on)
        f["ioi_mean_s"] = ioi.mean()
        f["ioi_cv"] = ioi.std()/ioi.mean() if ioi.mean() > 0 else np.nan
        # nPVI: normalised pairwise variability, standard rhythm-irregularity measure
        f["npvi"] = 100*np.mean(np.abs(np.diff(ioi))/((ioi[:-1]+ioi[1:])/2)) if len(ioi) > 1 else np.nan
    else:
        f |= {"ioi_mean_s": np.nan, "ioi_cv": np.nan, "npvi": np.nan}
    return f


JUMP_ST = 7.0          # semitones; larger steps are partial switches, not glissandi
MAX_GAP_S = 0.2
MIN_VOICED, MAX_JUMP_FRAC = 0.10, 0.02


def load_audio(path: Path):
    if path.suffix.lower() == ".wav":
        return librosa.load(str(path), sr=SR)[0]
    with tempfile.TemporaryDirectory() as d:
        w = Path(d) / "a.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-vn", "-ac", "1",
                        "-ar", "44100", "-c:a", "pcm_s16le", str(w)], check=True)
        return librosa.load(str(w), sr=SR)[0]


def analyse(path: Path, out: Path):
    name = path.name.split(".")[0]
    y = load_audio(path)
    b, a = sig.butter(4, FMIN / (SR / 2), "highpass")
    y = sig.filtfilt(b, a, y)
    dur = len(y) / SR
    f0, voiced, S, fr = track_f0(y, SR)
    row = {"clip": name, **contour_features(f0, voiced, dur), **onset_features(y, SR, dur)}
    v = np.isfinite(f0)
    idx = np.flatnonzero(v)
    st = 12 * np.log2(f0[idx])
    # successive voiced frames, including across unvoiced gaps of up to MAX_GAP_S
    near = np.diff(idx) <= round(MAX_GAP_S * SR / HOP)
    steps = np.abs(np.diff(st))[near]
    row["octave_jump_frac"] = float(np.mean(steps > JUMP_ST)) if steps.size else float("nan")
    runs = np.flatnonzero(np.diff(np.r_[0, v.astype(int), 0]))
    lens = (runs[1::2] - runs[::2]) * HOP / SR
    row["n_voiced_runs"] = int(lens.size)
    row["voiced_run_mean_s"] = float(lens.mean()) if lens.size else float("nan")
    row["contour_reliable"] = int(row["voiced_fraction"] >= MIN_VOICED
                                  and np.nan_to_num(row["octave_jump_frac"], nan=1.0) < MAX_JUMP_FRAC)
    row["duration_s"] = dur

    t = librosa.frames_to_time(np.arange(S.shape[1]), sr=SR, hop_length=HOP)
    band = S[np.searchsorted(fr, FMIN):np.searchsorted(fr, FMAX)]
    strength = band.max(0) / max(1e-12, band.max())
    (out / "f0_contours").mkdir(parents=True, exist_ok=True)
    with (out / "f0_contours" / f"{name}.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "time_s", "f0_hz", "voiced", "strength"])
        for i in range(len(t)):
            w.writerow([i, f"{t[i]:.4f}", f"{f0[i]:.2f}" if np.isfinite(f0[i]) else "",
                        int(np.isfinite(f0[i])), f"{strength[i]:.4f}"])

    (out / "f0_overlays").mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.imshow(librosa.amplitude_to_db(S, ref=np.max), origin="lower", aspect="auto",
              cmap="magma", extent=[t[0], t[-1], fr[0], fr[-1]], vmin=-60, vmax=0)
    ax.plot(t, f0, color="#39FF14", lw=1.6)
    for o in librosa.onset.onset_detect(y=y, sr=SR, hop_length=HOP, units="time"):
        ax.axvline(o, color="#00CFFF", lw=.6, alpha=.7)
    ax.set_ylim(0, 2200); ax.set_xlabel("s"); ax.set_ylabel("Hz")
    ax.set_title(f"{name}: voiced {100 * row['voiced_fraction']:.0f}%, octave jumps "
                 f"{100 * np.nan_to_num(row['octave_jump_frac']):.0f}%, "
                 f"{'reliable' if row['contour_reliable'] else 'UNRELIABLE contour'}", fontsize=9)
    fig.tight_layout(); fig.savefig(out / "f0_overlays" / f"{name}.png", dpi=90); plt.close(fig)
    return row


def main(inp: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in inp.iterdir() if p.suffix.lower() in (".mp4", ".wav"))
    rows = [analyse(p, out) for p in files]
    cols = ["clip", "duration_s", "voiced_fraction", "f0_median_hz", "f0_range_st", "f0_iqr_st",
            "f0_slope_st_s", "f0_curvature", "f0_velocity_st_s", "f0_dir_changes_s",
            "f0_final_initial_st", "onset_rate_hz", "n_onsets", "onset_strength_mean",
            "onset_strength_std", "onset_strength_max", "tempo_bpm", "ioi_mean_s", "ioi_cv",
            "npvi", "n_voiced_runs", "voiced_run_mean_s", "octave_jump_frac", "contour_reliable"]
    with (out / "prosody.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: (round(float(r[c]), 4) if c not in ("clip", "n_onsets", "n_voiced_runs", "contour_reliable")
                            else r[c]) for c in cols})
    for r in rows:
        print(f"{r['clip']:14s} voiced={r['voiced_fraction']:.2f} jumps={np.nan_to_num(r['octave_jump_frac']):.2f} "
              f"IQR={r['f0_iqr_st']:.2f} st tempo={r['tempo_bpm']:.0f} reliable={r['contour_reliable']}")
    print("wrote", out / "prosody.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE prosody extractor")
    ap.add_argument("--in", dest="inp", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    main(a.inp, a.out)
