# Template for a new SPARE entry

Copy this folder, rename it after your robot, and fill it in. Every `.csv` here
holds only the header row of the released table with the same name, so a filled
copy can be compared with the Reachy Mini entry column by column. `CODEBOOK.md`
defines every column.

## What to fill in

| File | Rows | Needed? |
|---|---|---|
| `stimuli/*.mp4`, `stimuli/manifest.csv` | one per clip | yes |
| `descriptors/head_kinematics.csv` | one per clip | yes; written by the extractor |
| `descriptors/region_flow.csv` | one per clip | yes; antenna columns stay missing without antennae |
| `descriptors/prosody.csv`, `descriptors/spectral_136.csv` | one per clip | if the robot makes sound |
| `descriptors/antenna_kinematics.csv` | one per clip | only for thin, dark antennae like Reachy Mini's |
| `descriptors/extended.csv` | one per clip | only for robots tracked by two ocular disks and antennae |
| `responses/trials.csv`, `responses/participants.csv` | one per trial, one per participant | only if you collected ratings |

## Checklist

**Recording**
- [ ] One clip per intended expression; several per expression if you can, so
      that the expression can be told apart from one particular animation.
- [ ] Filmed from the front with a fixed camera, against a plain background,
      with the head fully in frame and the robot's own sound recorded.
- [ ] `stimuli/manifest.csv` filled in, with the source and licence of the
      movements and sounds stated in a `NOTICE.md`.

**Calibration and extraction** (run from the repository root)
- [ ] `python code/calibrate.py --video my_robot/stimuli/CLIP.mp4 --out my_robot/calib.json`
- [ ] `python code/extract_generic.py --in my_robot/stimuli/ --calib my_robot/calib.json --out my_robot/descriptors/`
- [ ] `python code/extract_region_flow.py --in my_robot/stimuli/ --traces my_robot/descriptors/ --out my_robot/descriptors/`
- [ ] `python code/extract_prosody.py --in my_robot/stimuli/ --out my_robot/descriptors/`
- [ ] `python code/extract_spectral.py --in my_robot/stimuli/ --out my_robot/descriptors/`
- [ ] Per-frame detection flags and F0 overlays looked at, and unreliable clips
      flagged rather than dropped.

`code/merge_tables.py` expects all six descriptor tables. For a robot without
antennae, `code/build_microduck_entry.py` shows how to merge the others.

**Ratings** (optional)
- [ ] Collected with the survey in `instrument/`, unchanged apart from the clips.
- [ ] Ethics approval and consent for public release obtained.
- [ ] Panel identifiers, IP addresses, locations and free text removed.

**Sharing**
- [ ] A short README names the robot, the licence, the toolkit version and any
      known problems.
- [ ] If the robot has no head, say which rigid body part the calibration box
      marks. Descriptors measured this way have not been validated yet.
