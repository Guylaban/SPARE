#!/usr/bin/env python3
"""SPARE one-frame calibration for a new robot: write the JSON that
extract_generic.py uses, and a preview image to check it.

Interactive (a window opens on the reference frame):
  python calibrate.py --video my_clips/happy.mp4 --out calib.json --appendages L,R
    1. drag a box tightly around the robot's head, press ENTER;
    2. for each appendage, click its base, then its tip.

Without a display (coordinates in pixels of the reference frame):
  python calibrate.py --video my_clips/happy.mp4 --out calib.json \
      --head-box 400,500,420,260 --appendage L=430,520,300,200 --appendage R=790,520,900,200

Options:
  --frame N          reference frame (default 0); choose one where the head is
                     unoccluded and roughly in its rest pose
  --head-width-px W  unit for translation (default: the head-box width). Use a
                     fixed, rigid distance on the head, e.g. between the eyes,
                     so values compare across robots of different sizes

One calibration can serve every clip filmed with the same set-up; otherwise
write one file per clip, named <clip>.json, into a directory.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

import cv2


def read_frame(video, idx):
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, f = cap.read()
    cap.release()
    if not ok:
        raise SystemExit(f"cannot read frame {idx} of {video}")
    return f


def interactive(frame, names):
    scale = min(1.0, 900 / max(frame.shape[:2]))
    view = cv2.resize(frame, None, fx=scale, fy=scale)
    x, y, w, h = cv2.selectROI("SPARE calibration: draw the head box, ENTER", view, showCrosshair=False)
    cv2.destroyAllWindows()
    box = [v / scale for v in (x, y, w, h)]
    apps = {}
    for name in names:
        pts = []

        def click(ev, cx, cy, flags, param):
            if ev == cv2.EVENT_LBUTTONDOWN:
                pts.append([cx / scale, cy / scale])
        title = f"SPARE calibration: appendage {name}: click base, then tip"
        cv2.namedWindow(title)
        cv2.setMouseCallback(title, click)
        while len(pts) < 2:
            cv2.imshow(title, view)
            if cv2.waitKey(20) == 27:
                raise SystemExit("cancelled")
        cv2.destroyWindow(title)
        apps[name] = {"base": pts[0], "tip": pts[1]}
    return box, apps


def preview(frame, calib, path):
    img = frame.copy()
    x, y, w, h = map(int, calib["head_box"])
    cv2.rectangle(img, (x, y), (x + w, y + h), (0, 200, 255), 4)
    for name, seg in calib.get("appendages", {}).items():
        a, b = tuple(map(int, seg["base"])), tuple(map(int, seg["tip"]))
        cv2.line(img, a, b, (60, 220, 60), 4)
        cv2.circle(img, a, 10, (60, 220, 60), -1)
        cv2.putText(img, name, b, cv2.FONT_HERSHEY_SIMPLEX, 2, (60, 220, 60), 4)
    cv2.imwrite(str(path), img)


def main():
    ap = argparse.ArgumentParser(description="SPARE one-frame calibration")
    ap.add_argument("--video", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--appendages", default="", help="names for interactive marking, e.g. L,R")
    ap.add_argument("--head-box", help="x,y,w,h in pixels (non-interactive)")
    ap.add_argument("--appendage", action="append", default=[],
                    help="NAME=base_x,base_y,tip_x,tip_y (non-interactive; repeatable)")
    ap.add_argument("--head-width-px", type=float)
    a = ap.parse_args()

    frame = read_frame(a.video, a.frame)
    if a.head_box:
        box = [float(v) for v in a.head_box.split(",")]
        apps = {}
        for spec in a.appendage:
            name, vals = spec.split("=")
            bx, by, tx, ty = (float(v) for v in vals.split(","))
            apps[name] = {"base": [bx, by], "tip": [tx, ty]}
    else:
        box, apps = interactive(frame, [n for n in a.appendages.split(",") if n])
    calib = {"reference_frame": a.frame, "head_box": box, "appendages": apps}
    if a.head_width_px:
        calib["head_width_px"] = a.head_width_px
    a.out.write_text(json.dumps(calib, indent=2))
    prev = a.out.with_suffix(".png")
    preview(frame, calib, prev)
    print("wrote", a.out, "and", prev)


if __name__ == "__main__":
    main()
