#!/usr/bin/env python3
"""SPARE: raw survey export -> released response tables.

Reads the Qualtrics export (three header rows: column names, question labels,
import ids) and writes, with no identifiers of any kind:

  trials.csv                    1,000 rows, one per participant x expression
  participants.csv              100 rows: demographics, completion metadata,
                                page timing and the emotion-wheel attention check
  contingency.csv               10 x 22 counts, intended expression x response family
  trials_full.csv               trials.csv joined with participants.csv (one tidy table)
  COLLECTED_DATA_AUDIT.csv      every raw column -> where it is released, or why not

Participant ids are 1..N in export row order. Identifiers (IP address, GPS
coordinates, Prolific ID, Qualtrics response id, the Qualtrics random
number `pn`, recipient fields) are never read into the outputs, and neither is
free text: the closing general-comments question is not released.

Usage:
  python parse_responses.py --raw RAW_EXPORT.csv --out OUT_DIR
"""
from __future__ import annotations
import argparse, csv, re
from collections import Counter
from pathlib import Path

# wheel blocks in the export are named by the intended expression's GEW family
BLOCKS = ["Shame", "Joy", "Fear", "Amusement", "Disgust", "Anger", "Sadness", "Love",
          "Pleasure", "Interest"]
EXPRESSION = {"Shame": "Shyness"}          # the shy animation; its GEW match is Shame
SOCIAL = ["warm", "likeable", "trustworthy", "friendly", "alive", "natural", "real", "humanlike"]
ATTENTION_BLOCK = "Q382"                   # instructed wheel response
ATTENTION_TARGET = "Joy_5"
COMPLETION_CODE = None      # pass --completion-code; the code is not stored in the release
STUDY_YEAR = 2026

IDENTIFIERS = {
    "IPAddress": "identifier (IP address)",
    "LocationLatitude": "identifier (GPS)",
    "LocationLongitude": "identifier (GPS)",
    "ResponseId": "identifier (Qualtrics response id)",
    "pid": "identifier (Prolific ID)",
    "PROLIFIC_PID": "identifier (Prolific ID)",
    "pn": "identifier (Qualtrics random participant number; a linking key)",
    "RecipientLastName": "identifier field (empty)",
    "RecipientFirstName": "identifier field (empty)",
    "RecipientEmail": "identifier field (empty)",
    "ExternalReference": "identifier field (empty)",
}


def option_of(label):
    return label.split(" - ", 1)[1].strip() if " - " in label else label.strip()


def family_intensity(opt):
    m = re.fullmatch(r"(.+)_(\d)", opt)
    return (m.group(1), int(m.group(2))) if m else (opt, "")


def main(raw, out, completion_code=COMPLETION_CODE):
    out.mkdir(parents=True, exist_ok=True)
    with raw.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    h, lab = rows[0], rows[1]
    data = [r for r in rows[3:] if any(x.strip() for x in r)]
    col = {c: i for i, c in enumerate(h)}
    audit = {c: None for c in h}

    # ------------------------------------------------------------ trials
    trials, cont = [], {b: Counter() for b in BLOCKS}
    families = []
    for b in BLOCKS:
        idx = [i for i, c in enumerate(h) if re.fullmatch(re.escape(b) + r"_\d+", c)]
        assert len(idx) == 102, (b, len(idx))
        last = max(idx)
        va = [last + 1, last + 2]
        soc = list(range(last + 3, last + 11))
        assert "Valance" in lab[va[0]] and "Arousal" in lab[va[1]], b
        assert all("associated with the robot" in lab[i] for i in soc), b
        soc_names = [option_of(lab[i]).lower().replace("-", "") for i in soc]
        assert soc_names == SOCIAL, (b, soc_names)
        for i in idx:
            audit[h[i]] = f"trials.csv: gew_option (expression block {b})"
        audit[h[va[0]]] = f"trials.csv: valence ({b})"
        audit[h[va[1]]] = f"trials.csv: arousal ({b})"
        for i, nm in zip(soc, SOCIAL):
            audit[h[i]] = f"trials.csv: {nm} ({b})"
        for pid, r in enumerate(data, 1):
            chosen = [option_of(lab[i]) for i in idx if r[i].strip() == "On"]
            opt = chosen[0] if len(chosen) == 1 else ""
            fam, inten = family_intensity(opt) if opt else ("", "")
            if not families:
                pass
            trials.append({
                "participant_id": pid,
                "expression": EXPRESSION.get(b, b),
                "intended_family": b,
                "gew_option": opt,
                "gew_family": fam,
                "gew_intensity": inten,
                "gew_n_selected": len(chosen),
                "matches_intended": int(fam == b) if fam not in ("", "None", "Other") else "",
                "valence": r[va[0]].strip(),
                "arousal": r[va[1]].strip(),
                **{nm: r[i].strip() for nm, i in zip(SOCIAL, soc)},
            })
            if fam:
                cont[b][fam] += 1
    fam_order = []
    for i in [i for i, c in enumerate(h) if re.fullmatch(r"Joy_\d+", c)]:
        f_, _ = family_intensity(option_of(lab[i]))
        if f_ not in fam_order:
            fam_order.append(f_)

    # ------------------------------------------------------- participants
    att_idx = [i for i, c in enumerate(h) if re.fullmatch(ATTENTION_BLOCK + r"_\d+", c)]
    for i in att_idx:
        audit[h[i]] = "participants.csv: attention_check_* (instructed wheel response)"
    parts = []
    for pid, r in enumerate(data, 1):
        g = lambda c: r[col[c]].strip() if c in col else ""
        att = [option_of(lab[i]) for i in att_idx if r[i].strip() == "On"]
        yob = g("year")
        gender = g("gender")
        if gender == "Other" and g("gender_3_TEXT"):
            gender = g("gender_3_TEXT")
        sd = g("StartDate")
        m = re.match(r"(\d+)/(\d+)/(\d+)", sd)
        date = f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""
        parts.append({
            "participant_id": pid,
            "country": g("location"),
            "year_of_birth": yob,
            "age_at_study": STUDY_YEAR - int(yob) if yob.isdigit() else "",
            "gender": gender,
            "session_date": date,
            "survey_duration_s": g("Duration (in seconds)"),
            "progress_pct": g("Progress"),
            "finished": g("Finished"),
            "response_type": g("Status"),
            "distribution_channel": g("DistributionChannel"),
            "user_language": g("UserLanguage"),
            "instructions_first_click_s": g("Q384_First Click"),
            "instructions_last_click_s": g("Q384_Last Click"),
            "instructions_page_submit_s": g("Q384_Page Submit"),
            "instructions_click_count": g("Q384_Click Count"),
            "attention_check_response": ";".join(att),
            "attention_check_n_selected": len(att),
            "attention_check_passed": int(att == [ATTENTION_TARGET]),
            "completion_code_ok": (int(g("Q374").replace(" ", "").upper() == completion_code.upper())
                                   if completion_code else ""),
        })
    for c, where in {
        "location": "participants.csv: country", "year": "participants.csv: year_of_birth, age_at_study",
        "gender": "participants.csv: gender", "gender_3_TEXT": "participants.csv: gender (self-described)",
        "StartDate": "participants.csv: session_date (date only; clock time dropped)",
        "EndDate": "not released: clock time (session_date and survey_duration_s carry the information)",
        "RecordedDate": "not released: clock time (session_date and survey_duration_s carry the information)",
        "Duration (in seconds)": "participants.csv: survey_duration_s", "Progress": "participants.csv: progress_pct",
        "Finished": "participants.csv: finished", "Status": "participants.csv: response_type",
        "DistributionChannel": "participants.csv: distribution_channel",
        "UserLanguage": "participants.csv: user_language",
        "Q384_First Click": "participants.csv: instructions_first_click_s",
        "Q384_Last Click": "participants.csv: instructions_last_click_s",
        "Q384_Page Submit": "participants.csv: instructions_page_submit_s",
        "Q384_Click Count": "participants.csv: instructions_click_count",
        "Q374": "participants.csv: completion_code_ok (the code itself is not a response)",
        "comments": "not released: free text (closing general-comments question)",
    }.items():
        if c in audit:
            audit[c] = where
    for c, why in IDENTIFIERS.items():
        if c in audit:
            audit[c] = "not released: " + why

    # ------------------------------------------------------------ write
    def write(name, rows_, fields=None):
        fields = fields or list(rows_[0].keys())
        with (out / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows_)

    write("trials.csv", trials)
    write("participants.csv", parts)
    crow = []
    for b in BLOCKS:
        crow.append({"expression": EXPRESSION.get(b, b), **{f_: cont[b][f_] for f_ in fam_order}})
    write("contingency.csv", crow, ["expression"] + fam_order)
    pmap = {p["participant_id"]: p for p in parts}
    full = [{**t, **{k: v for k, v in pmap[t["participant_id"]].items() if k != "participant_id"}}
            for t in trials]
    write("trials_full.csv", full)
    redact = (lambda t: t.replace(completion_code, "<code>")) if completion_code else (lambda t: t)
    arows = [{"raw_column": c, "question_label": redact(lab[i][:200]),
              "released_as": audit[c] or "UNMAPPED"} for i, c in enumerate(h)]
    write("COLLECTED_DATA_AUDIT.csv", arows)
    unmapped = [a for a in arows if a["released_as"] == "UNMAPPED"]
    print(f"trials {len(trials)}, participants {len(parts)}, "
          f"audit {len(arows)} columns, unmapped {len(unmapped)}")
    for a in unmapped[:20]:
        print("  UNMAPPED:", a["raw_column"], "|", a["question_label"][:80])
    return trials, parts


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Raw survey export -> SPARE response tables")
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--completion-code", default=None,
                    help="study completion code: scores completion_code_ok and is redacted from the audit")
    a = ap.parse_args()
    main(a.raw, a.out, a.completion_code)
