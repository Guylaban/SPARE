#!/usr/bin/env python3
"""SPARE spectral extractor: audio -> spectral_136.csv, spectral_midterm.csv, spectral_shortterm/.

34 pyAudioAnalysis short-term features over 50 ms windows (50 ms step), with
first-order deltas (68), mean and standard deviation over 1 s mid-term windows
(136), averaged over the mid-term windows to one 136-D vector per clip. The
library normalises each signal by its own peak, so `energy` is NOT loudness.

Needs pyAudioAnalysis; on Python 3.13 also
  pip install audioop-lts standard-aifc standard-sunau standard-chunk

Input: a directory of .mp4 (audio demuxed with ffmpeg to 44.1 kHz mono) or .wav.
Usage:
  python extract_spectral.py --in data/stimuli/ --out data/descriptors/
"""
from __future__ import annotations
import argparse, subprocess, tempfile
from pathlib import Path

import pandas as pd
from pyAudioAnalysis import audioBasicIO
from pyAudioAnalysis import ShortTermFeatures as ST
from pyAudioAnalysis import MidTermFeatures as MT

MID_WIN, MID_STEP = 1.00, 1.00      # seconds
SHORT_WIN, SHORT_STEP = 0.05, 0.05  # seconds


def read(path: Path):
    if path.suffix.lower() == ".wav":
        fs, x = audioBasicIO.read_audio_file(str(path))
    else:
        with tempfile.TemporaryDirectory() as d:
            w = Path(d) / "a.wav"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-vn", "-ac", "1",
                            "-ar", "44100", "-c:a", "pcm_s16le", str(w)], check=True)
            fs, x = audioBasicIO.read_audio_file(str(w))
    return fs, audioBasicIO.stereo_to_mono(x).astype(float)


def main(inp: Path, out: Path):
    (out / "spectral_shortterm").mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in inp.iterdir() if p.suffix.lower() in (".mp4", ".wav"))
    vec, mids = {}, []
    for p in files:
        name = p.name.split(".")[0]
        fs, x = read(p)
        st, short_names = ST.feature_extraction(x, fs, round(SHORT_WIN * fs), round(SHORT_STEP * fs),
                                                deltas=True)
        mid, _, mid_names = MT.mid_feature_extraction(x, fs, round(MID_WIN * fs), round(MID_STEP * fs),
                                                      round(SHORT_WIN * fs), round(SHORT_STEP * fs))
        vec[name] = mid.mean(axis=1)
        t = [round(i * SHORT_STEP, 3) for i in range(st.shape[1])]
        pd.DataFrame(st[:34].T, columns=short_names[:34]).assign(time_s=t)[["time_s"] + short_names[:34]] \
            .to_csv(out / "spectral_shortterm" / f"{name}.csv", index=False)
        for j in range(mid.shape[1]):
            mids.append({"clip": name, "window_index": j, **dict(zip(mid_names, mid[:, j]))})
        print(f"{name:14s} {len(x) / fs:5.2f} s  short {st.shape}  mid {mid.shape}", flush=True)
    pd.DataFrame(vec, index=mid_names).T.rename_axis("clip").to_csv(out / "spectral_136.csv")
    pd.DataFrame(mids).to_csv(out / "spectral_midterm.csv", index=False)
    print("wrote", out / "spectral_136.csv", "and", out / "spectral_midterm.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE spectral extractor")
    ap.add_argument("--in", dest="inp", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    main(a.inp, a.out)
