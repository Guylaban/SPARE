#!/usr/bin/env python3
"""SPARE: derived response summaries from trials.csv and participants.csv.

Writes:

  clip_perception.csv       one row per expression: recognition with Wilson 95% CI,
                            None/Other rates, modal and runner-up family, response
                            entropy, observer agreement, intensity, valence, arousal,
                            each social item, sociability and animacy composites with
                            their per-clip Cronbach alpha
  participant_profiles.csv  one row per participant: recognition, response style,
                            and that participant's social perception of the robot
                            (sociability, animacy) across the ten clips
  rating_reliability.csv    one row per rated measure: ICC(2,1) and ICC(2,k) over
                            the 10 clips x 100 raters, split-half reliability of the
                            clip means, and the between-clip share of variance

Usage:
  python summarise_responses.py --responses data/responses/
"""
from __future__ import annotations
import argparse, csv, math
from collections import Counter
from pathlib import Path

import numpy as np

SOCIAL = ["warm", "likeable", "trustworthy", "friendly", "alive", "natural", "real", "humanlike"]
SOC, ANI = SOCIAL[:4], SOCIAL[4:]
ORDER = ["Shyness", "Joy", "Fear", "Amusement", "Disgust", "Anger", "Sadness", "Love",
         "Pleasure", "Interest"]


def read(p):
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(p, rows):
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def wilson(k, n, z=1.96):
    if n == 0:
        return math.nan, math.nan
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def alpha(M):
    """Cronbach alpha, rows = respondents, columns = items."""
    M = np.asarray(M, float)
    k = M.shape[1]
    tv = M.sum(1).var(ddof=1)
    return float(k / (k - 1) * (1 - M.var(0, ddof=1).sum() / tv)) if tv > 0 else math.nan


def iccs(Y):
    """Shrout & Fleiss ICCs and variance shares; Y = targets (clips) x raters.

    ICC(2,*) is absolute agreement: it counts differences in raters' overall
    level against reliability. ICC(3,*) is consistency: whether raters order
    the clips alike. For "do the clip means separate the clips", use ICC(3,k).
    """
    Y = np.asarray(Y, float)
    n, k = Y.shape
    g = Y.mean()
    ssr = k * ((Y.mean(1) - g) ** 2).sum()
    ssc = n * ((Y.mean(0) - g) ** 2).sum()
    sst = ((Y - g) ** 2).sum()
    sse = sst - ssr - ssc
    msr, msc, mse = ssr / (n - 1), ssc / (k - 1), sse / ((n - 1) * (k - 1))
    return {"icc2_1": (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n),
            "icc2_k": (msr - mse) / (msr + (msc - mse) / n),
            "icc3_1": (msr - mse) / (msr + (k - 1) * mse),
            "icc3_k": (msr - mse) / msr,
            "var_share_clip": ssr / sst, "var_share_rater": ssc / sst,
            "var_share_residual": sse / sst}


def entropy_bits(counts):
    c = np.array([v for v in counts if v > 0], float)
    p = c / c.sum()
    return float(-(p * np.log2(p)).sum())


def main(resp: Path):
    T = read(resp / "trials.csv")
    P = {r["participant_id"]: r for r in read(resp / "participants.csv")}
    for t in T:
        for k in ["valence", "arousal"] + SOCIAL:
            t[k] = float(t[k])
        t["sociability"] = float(np.mean([t[k] for k in SOC]))
        t["animacy"] = float(np.mean([t[k] for k in ANI]))

    # ------------------------------------------------------------ per clip
    clip_rows = []
    for e in ORDER:
        tt = [t for t in T if t["expression"] == e]
        n = len(tt)
        fam = Counter(t["gew_family"] for t in tt)
        valid = [t for t in tt if t["gew_family"] not in ("None", "Other")]
        k = sum(int(t["matches_intended"]) for t in valid)
        lo, hi = wilson(k, len(valid))
        lo_a, hi_a = wilson(k, n)
        ranked = fam.most_common()
        agree = sum(v * (v - 1) for v in fam.values()) / (n * (n - 1))
        inten = [int(t["gew_intensity"]) for t in valid]
        r = {"expression": e, "intended_family": tt[0]["intended_family"], "n_trials": n,
             "n_valid": len(valid), "n_recognised": k,
             "recognition_pct": 100 * k / len(valid), "recognition_ci_low": 100 * lo,
             "recognition_ci_high": 100 * hi,
             "recognition_pct_of_all": 100 * k / n, "recognition_all_ci_low": 100 * lo_a,
             "recognition_all_ci_high": 100 * hi_a,
             "none_pct": 100 * fam["None"] / n, "other_pct": 100 * fam["Other"] / n,
             "modal_family": ranked[0][0], "modal_pct": 100 * ranked[0][1] / n,
             "second_family": ranked[1][0] if len(ranked) > 1 else "",
             "second_pct": 100 * ranked[1][1] / n if len(ranked) > 1 else 0.0,
             "n_families_chosen": len(fam),
             "response_entropy_bits": entropy_bits(fam.values()),
             "pairwise_agreement": agree,
             "intensity_mean": float(np.mean(inten)), "intensity_sd": float(np.std(inten, ddof=1))}
        for m in ["valence", "arousal"] + SOCIAL + ["sociability", "animacy"]:
            v = np.array([t[m] for t in tt])
            r[f"{m}_mean"] = float(v.mean())
            r[f"{m}_sd"] = float(v.std(ddof=1))
            r[f"{m}_ci95"] = float(1.96 * v.std(ddof=1) / math.sqrt(n))
        r["sociability_alpha"] = alpha([[t[k] for k in SOC] for t in tt])
        r["animacy_alpha"] = alpha([[t[k] for k in ANI] for t in tt])
        r["valence_arousal_r"] = float(np.corrcoef([t["valence"] for t in tt],
                                                   [t["arousal"] for t in tt])[0, 1])
        clip_rows.append(r)
    write(resp / "clip_perception.csv", [{k: (round(v, 4) if isinstance(v, float) else v)
                                          for k, v in r.items()} for r in clip_rows])

    # ------------------------------------------------------ per participant
    prow = []
    for pid in sorted(P, key=int):
        tt = [t for t in T if t["participant_id"] == pid]
        valid = [t for t in tt if t["gew_family"] not in ("None", "Other")]
        allsoc = np.array([[t[k] for k in SOCIAL] for t in tt])
        r = {"participant_id": int(pid), "n_trials": len(tt),
             "n_recognised": sum(int(t["matches_intended"]) for t in valid),
             "n_none": sum(t["gew_family"] == "None" for t in tt),
             "n_other": sum(t["gew_family"] == "Other" for t in tt),
             "n_distinct_families": len({t["gew_family"] for t in tt}),
             "intensity_mean": float(np.mean([int(t["gew_intensity"]) for t in valid])) if valid else math.nan}
        for m in ["valence", "arousal", "sociability", "animacy"]:
            v = np.array([t[m] for t in tt])
            r[f"{m}_mean"] = float(v.mean())
            r[f"{m}_sd_across_clips"] = float(v.std(ddof=1))
        for m in SOCIAL:
            r[f"{m}_mean"] = float(np.mean([t[m] for t in tt]))
        r["social_items_sd"] = float(allsoc.std(ddof=1))
        r["social_distinct_values"] = int(len(np.unique(allsoc)))
        r["sociability_animacy_r"] = float(np.corrcoef([t["sociability"] for t in tt],
                                                       [t["animacy"] for t in tt])[0, 1]) \
            if np.std([t["animacy"] for t in tt]) > 0 and np.std([t["sociability"] for t in tt]) > 0 else math.nan
        r["attention_check_passed"] = int(P[pid]["attention_check_passed"])
        prow.append(r)
    write(resp / "participant_profiles.csv", [{k: (round(v, 4) if isinstance(v, float) else v)
                                               for k, v in r.items()} for r in prow])

    # ------------------------------------------------------- reliability
    pids = sorted(P, key=int)
    rel = []
    rng = np.random.default_rng(20260924)
    for m in ["valence", "arousal"] + SOCIAL + ["sociability", "animacy", "intensity_valid"]:
        if m == "intensity_valid":
            continue
        Y = np.array([[next(t[m] for t in T if t["expression"] == e and t["participant_id"] == p)
                       for p in pids] for e in ORDER])
        ic = iccs(Y)
        # split-half of the clip means, Spearman-Brown corrected, 1,000 random splits
        sh = []
        for _ in range(1000):
            perm = rng.permutation(len(pids))
            a, b = Y[:, perm[:50]].mean(1), Y[:, perm[50:]].mean(1)
            rr = np.corrcoef(a, b)[0, 1]
            sh.append(2 * rr / (1 + rr))
        rel.append({"measure": m, "n_clips": Y.shape[0], "n_raters": Y.shape[1],
                    "clip_mean_min": round(float(Y.mean(1).min()), 4),
                    "clip_mean_max": round(float(Y.mean(1).max()), 4),
                    **{k_: round(float(v), 4) for k_, v in ic.items()},
                    "split_half_sb_mean": round(float(np.mean(sh)), 4),
                    "split_half_sb_p2_5": round(float(np.percentile(sh, 2.5)), 4),
                    "split_half_sb_p97_5": round(float(np.percentile(sh, 97.5)), 4)})
    write(resp / "rating_reliability.csv", rel)

    print(f"clip_perception.csv {len(clip_rows)} x {len(clip_rows[0])}, "
          f"participant_profiles.csv {len(prow)} x {len(prow[0])}, rating_reliability.csv {len(rel)}")
    for r in rel:
        print(f"  {r['measure']:12s} ICC(3,k)={r['icc3_k']:.3f} ICC(2,k)={r['icc2_k']:.3f} "
              f"split-half={r['split_half_sb_mean']:.3f} clip share={r['var_share_clip']:.3f} "
              f"rater share={r['var_share_rater']:.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Derived SPARE response summaries")
    ap.add_argument("--responses", required=True, type=Path)
    main(ap.parse_args().responses)
