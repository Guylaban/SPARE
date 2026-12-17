#!/usr/bin/env python3
"""SPARE demo: run the head, antenna and prosody extractors on one bundled clip.

  python code/demo.py                    # Anger
  python code/demo.py --clip Interest

Writes demo_out/ next to the current directory and prints the clip's
descriptor summary. Compare with the Anger row of data/descriptors/*.csv.
"""
from __future__ import annotations
import argparse, csv, shutil, tempfile
from pathlib import Path

import extract_head, extract_antennae, extract_prosody

ROOT = Path(__file__).resolve().parents[1]


def main(clip: str, out: Path):
    src = ROOT / "data" / "stimuli" / f"{clip}.mp4"
    if not src.exists():
        raise SystemExit(f"no bundled clip {src}")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        one = Path(d)
        shutil.copy2(src, one / src.name)
        extract_head.main(one, out)
        extract_antennae.main(one, out)
        extract_prosody.main(one, out)

    def row(fn):
        with (out / fn).open(newline="") as f:
            return next(r for r in csv.DictReader(f) if r["clip"] == clip)
    h, a, p = row("head_kinematics.csv"), row("antenna_kinematics.csv"), row("prosody.csv")
    g = lambda r, k: float(r[k])
    print()
    print(f"clip: {clip}  ({h['n_frames']} frames, {g(h, 'duration_s'):.2f} s, "
          f"detection {g(h, 'detection_rate'):.2f})")
    print("  head axes        lateral  vertical  roll(deg)  depth")
    for lbl, suf, fmt in (("RMS speed", "speed_rms", "{:9.2f}"), ("RMS acceleration", "accel_rms", "{:9.1f}"),
                          ("reversals (Hz)", "reversals_hz", "{:9.1f}")):
        print(f"    {lbl:16s}" + "".join(fmt.format(g(h, f"{ax}_{suf}")) for ax in ("tx", "ty", "roll", "depth")))
    print(f"  effective DoF engaged: {g(h, 'effective_dof'):.2f} of 4")
    print("  antennae         left     right")
    print(f"    excursion (deg) {g(a, 'L_excursion_deg'):6.0f}   {g(a, 'R_excursion_deg'):6.0f}")
    print(f"    RMS speed (deg/s) {g(a, 'antenna_speed_rms'):.0f} pooled, symmetry {g(a, 'antenna_symmetry'):+.2f}")
    print(f"  prosody: F0 median {g(p, 'f0_median_hz'):.0f} Hz, IQR {g(p, 'f0_iqr_st'):.2f} st, "
          f"tempo {g(p, 'tempo_bpm'):.0f} BPM, {p['n_onsets']} onsets, "
          f"contour {'reliable' if p['contour_reliable'] == '1' else 'UNRELIABLE'}")
    print(f"  wrote {out / 'head_traces' / (clip + '.csv')}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SPARE single-clip demo")
    ap.add_argument("--clip", default="Anger")
    ap.add_argument("--out", default=Path("demo_out"), type=Path)
    a = ap.parse_args()
    main(a.clip, a.out)
