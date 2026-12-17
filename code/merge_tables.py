#!/usr/bin/env python3
"""SPARE: merge every per-clip table into one wide table, and join it to the trials.

Writes
  data/clip_descriptors.csv   one row per clip (20): stimulus manifest + every per-clip
                              descriptor, columns prefixed by family
  data/analysis_table.csv     one row per trial (1,000): trials_full.csv joined to the
                              clip descriptors of the clip that was shown

In analysis_table.csv the clip's duration_s is renamed clip_duration_s, so that it cannot be
confused with the participant's survey_duration_s.

Prefixes: head_ (head_kinematics), ant_ (antenna_kinematics), ext_ (extended),
flow_ (region_flow), pros_ (prosody), spec_ (spectral_136). Bookkeeping columns
that repeat the manifest (n_frames, duration_s, fps) are dropped from the families.

Usage:
  python merge_tables.py --data data/
"""
from __future__ import annotations
import argparse, csv
from pathlib import Path

FAMILIES = [("head_kinematics.csv", "head_"), ("antenna_kinematics.csv", "ant_"),
            ("extended.csv", "ext_"), ("region_flow.csv", "flow_"),
            ("prosody.csv", "pros_"), ("spectral_136.csv", "spec_")]
DROP = {"n_frames", "duration_s", "fps"}
AT_NAME = {"duration_s": "clip_duration_s"}   # clip columns renamed in analysis_table.csv


def read(p):
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(p, rows, fields):
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main(data: Path):
    man = read(data / "stimuli" / "manifest.csv")
    clip = {r["clip"]: {k: v for k, v in r.items() if k not in ("sha256",)} for r in man}
    fields = list(next(iter(clip.values())).keys())
    for fn, pre in FAMILIES:
        rows = {r["clip"]: r for r in read(data / "descriptors" / fn)}
        missing = set(clip) - set(rows)
        assert not missing, (fn, missing)
        cols = [c for c in next(iter(rows.values())) if c != "clip" and c not in DROP]
        fields += [pre + c for c in cols]
        for name in clip:
            clip[name].update({pre + c: rows[name][c] for c in cols})
    order = [r["clip"] for r in man]
    write(data / "clip_descriptors.csv", [clip[c] for c in order], fields)

    trials = read(data / "responses" / "trials_full.csv")
    desc = [f for f in fields if f not in ("filename", "clip", "expression", "intended_family")]
    rows = []
    for t in trials:
        d = clip[t["expression"]]
        rows.append({**t, "clip": d["clip"], **{AT_NAME.get(f, f): d[f] for f in desc}})
    tf = list(trials[0].keys()) + ["clip"] + [AT_NAME.get(f, f) for f in desc]
    assert len(tf) == len(set(tf)), "duplicate column names in analysis_table.csv"
    write(data / "analysis_table.csv", rows, tf)
    print(f"clip_descriptors.csv {len(order)} x {len(fields)}; analysis_table.csv {len(rows)} x {len(tf)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Merge SPARE tables")
    ap.add_argument("--data", required=True, type=Path)
    main(ap.parse_args().data)
