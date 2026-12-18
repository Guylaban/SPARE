# SPARE: A Dataset of Signals and Perceptions of Affect in Robot Expression

SPARE is a dataset for studying how people read emotion in a robot's movements
and sounds. It contains 20 short videos of Reachy Mini, a small desktop robot,
with measurements of its movement and sound in each one. For ten of the videos,
it also has the ratings of 100 people, who said which emotion they thought the
robot was trying to show and how they saw the robot.

SPARE also includes the code that makes these measurements. The code needs only
a video with sound. It doesn't need access to the robot's software, its sensor
data or a model of its body, and the robot doesn't have to wear markers. That
makes it suitable for other robots with few moving parts. To use it with a new
robot, you mark the robot's head, and any appendages, on one frame of the video.
For robots with two dark, round features on the head, like Reachy Mini's eyes,
there is also a specialised tracker.

Reachy Mini is the first robot in SPARE, and we hope others will be added. When
everyone uses the same code and the same survey, different robots can be
compared in the same units. To add yours, see
[Adding a robot to SPARE](#adding-a-robot-to-spare).

**Authors.** Guy Laban and Amit Rogel (Ben-Gurion University of the Negev),
Elmira Yadollahi (Lancaster University). Contact: laban@bgu.ac.il

---

## What is here

**Data**

- Twenty videos with sound of the robot showing an intended emotion. Ten of them
  were rated by participants and ten were not.
- 1,000 ratings from 100 participants, who each rated ten videos. For each video
  they chose an emotion, rated how positive and how intense it was (valence and
  arousal), and rated the robot on eight words such as *warm* and *alive*.
- Participants' demographics, how they completed the survey, and their answer to
  an attention check.
- Ready-made summaries: how often each emotion was recognised, how much
  participants agreed, how the robot was seen, how each participant responded, and
  how reliable the ratings are.
- A list of every column in the raw survey file, saying where it was released or
  why it was not.
- A second robot, Microduck: 14 videos with their measurements. Nobody has rated
  these yet.

**Measurements (descriptors)**, for each of the twenty videos

- Head movement along four axes and the angles of the two antennae, with speed,
  acceleration and related measures.
- Head turns away from the camera, posture, rhythm, phrasing, and approximate
  measures of Laban Effort.
- Optical flow (how much the image moves) for the head, the antennae and the whole
  frame.
- Loudness over time, and how closely sound and movement go together.
- A 136-number summary of the sound's spectrum.
- Pitch and rhythm of the sound, with a flag for videos where the pitch could not
  be tracked reliably.

There is one summary row per video, and also the values for every frame, so you can
compute other statistics without running the tracker again. Two merged tables bring
everything together: one has a row per video, the other a row per rating.

**Code**

- The scripts that compute every measurement from the videos.
- The scripts that read the survey responses, summarise them and merge the tables.
- A tracker for other robots. You mark the robot's head, and any appendages, on one
  frame of a video. The tracker then follows them in every video filmed with the same
  set-up. See [Applying the toolkit to another robot](#applying-the-toolkit-to-another-robot).
- A demo that runs the measurements on one video.

**For adding a robot**

- The survey our participants answered, ready to import into Qualtrics.
- A template with empty tables and a checklist.

---

## Requirements

- **Python** 3.10 or newer (tested on 3.13.2)
- **ffmpeg** on the `PATH` (tested with 8.1.1); used only to demux audio

Python packages, with the versions the release was tested against:

| Package | Tested | Used by |
|---|---|---|
| `numpy` | 2.1.0 | all |
| `scipy` | 1.17.1 | smoothing, statistics |
| `opencv-python` | 4.13.0 | head tracking, optical flow |
| `librosa` | 0.11.0 | F0, onsets, rhythm |
| `soundfile` | 0.13.1 | audio I/O |
| `pandas` | 3.0.1 | table I/O |
| `matplotlib` | 3.10.8 | figures only |
| `pyAudioAnalysis` | 0.3.14 | 136-D spectral vector only |

All are freely available; nothing proprietary or otherwise unobtainable is
required.

### A note on `pyAudioAnalysis`

Only `extract_spectral.py` needs it, and that script is the only part of the
toolkit with an awkward dependency. On Python 3.13 the library imports standard
modules that were removed from the standard library, so it needs shims:

```bash
pip install pyAudioAnalysis audioop-lts standard-aifc standard-sunau standard-chunk
```

If you do not need the 136-D spectral vector, skip that install; every other
extractor runs without it. The released `spectral_136.csv` lets you use those
features without reproducing them.

---

## Installation

```bash
git clone https://github.com/Guylaban/SPARE spare
cd spare
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r code/requirements.txt
```

Verify that ffmpeg is visible:

```bash
ffmpeg -version
```

---

## Quick start

The demo runs the full visual and prosodic pipeline on a single bundled clip
and prints the resulting descriptor row. It takes about a minute and needs no
arguments (`--clip <name>` runs another bundled clip):

```bash
python code/demo.py
```

Expected output (abridged):

```
clip: Anger  (217 frames, 7.23 s, detection 1.00)
  head axes        lateral  vertical  roll(deg)  depth
    RMS speed            0.69     0.23    19.06     0.08
    RMS acceleration      5.5      2.0    157.7      1.0
    reversals (Hz)        1.9      2.1      2.2      2.5
  effective DoF engaged: 2.71 of 4
  antennae         left     right
    excursion (deg)    104      134
    RMS speed (deg/s) 105 pooled, symmetry +0.11
  prosody: F0 median 499 Hz, IQR 2.85 st, tempo 115 BPM, 28 onsets, contour reliable
  wrote demo_out/head_traces/Anger.csv
```

To run an extractor over a directory of your own clips:

```bash
python code/extract_head.py        --in my_clips/ --out my_out/
python code/extract_antennae.py    --in my_clips/ --out my_out/
python code/extract_extended.py    --in my_clips/ --traces my_out/ --out my_out/
python code/extract_region_flow.py --in my_clips/ --traces my_out/ --out my_out/
python code/extract_prosody.py     --in my_clips/ --out my_out/
python code/extract_spectral.py    --in my_clips/ --out my_out/
```

Each clip is named by its filename up to the first dot, and that name is the
`clip` key in every output table.

---

## Layout

```
data/
  clip_descriptors.csv      20 rows: manifest + every per-clip descriptor
  analysis_table.csv        1,000 rows: trials + participant + descriptors of the clip shown
  stimuli/                  20 clips <clip>.mp4 (VP9 + AAC) and manifest.csv
  responses/
    trials.csv              1,000 rows, one per participant x expression
    participants.csv        100 rows: demographics, completion, attention check
    trials_full.csv         trials.csv joined with participants.csv
    contingency.csv         10 x 22, intended expression x response family
    clip_perception.csv     10 rows: recognition (with CI), agreement, ratings, composites
    participant_profiles.csv 100 rows: each observer's responses across the ten clips
    rating_reliability.csv  ICC and split-half reliability of every rated measure
    COLLECTED_DATA_AUDIT.csv every raw survey column -> where it is released, or why not
  descriptors/
    head_kinematics.csv     per clip: 4 axes x 5 kinematics + pooled summaries
    head_qc.csv             per clip: detection, continuity rejects, largest step
    head_traces/*.csv       per frame
    antenna_kinematics.csv  per clip, both antennae + symmetry
    antenna_traces/*.csv    per frame
    extended.csv            per clip: yaw/pitch, posture, rhythm, phrasing, Effort,
                            loudness, sound-motion coupling
    extended_frames/*.csv   per frame
    region_flow.csv         per clip: whole-frame, head and antenna optical flow
    region_flow_frames/*.csv per frame
    spectral_136.csv        per clip, 136 columns
    spectral_midterm.csv    one row per 1 s mid-term window
    spectral_shortterm/*.csv per 50 ms frame, 34 features
    prosody.csv             per clip: F0 contour, onsets, rhythm, reliability flag
    f0_contours/*.csv       per audio frame
    f0_overlays/*.png       spectrogram with the tracked F0, for inspection
  validation/               agreement with commanded motion; generic-route checks
  microduck/                supplementary entry: a second robot through the same toolkit
                            (stimuli/, manifest, calibrations, descriptors/, commanded/, merged tables)
code/
  extract_head.py           video  -> head_kinematics.csv, head_qc.csv, head_traces/
  extract_antennae.py       video  -> antenna_kinematics.csv, antenna_traces/
  calibrate.py              one frame -> calibration JSON for a new robot (route 1)
  extract_generic.py        video + calibration -> head tables for any robot (route 1)
  extract_extended.py       video + traces -> extended.csv, extended_frames/
  extract_region_flow.py    video + traces -> region_flow.csv, region_flow_frames/
  extract_spectral.py       audio  -> spectral_136.csv, spectral_midterm.csv, spectral_shortterm/
  extract_prosody.py        audio  -> prosody.csv, f0_contours/, f0_overlays/
  parse_responses.py        raw survey export -> responses/ tables and the audit
  summarise_responses.py    trials + participants -> the three derived summaries
  merge_tables.py           everything -> clip_descriptors.csv, analysis_table.csv
  validate_ground_truth.py  clips + commanded trajectories -> data/validation/
  validate_microduck.py     second-robot check on Microduck (11 same-angle clips)
  build_microduck_entry.py  Microduck renders -> data/microduck/ (supplementary entry)
  demo.py                   single-clip demonstration
  spare_core/               the tracking algorithms used by the extractors
  requirements.txt
instrument/                 the perception survey, importable into Qualtrics, with its wheel
                            graphic, item list and protocol, for collecting responses on a new robot
template/                   empty entry for a new robot: the folder layout, the tables with
                            their column names, and a checklist
CODEBOOK.md                 column-by-column definitions and units
LICENSE-DATA                CC BY 4.0
LICENSE-CODE                MIT
```

`CODEBOOK.md` is the authoritative description of every column, its unit and
its range. Read it before reusing any table.

---

## Reproducing the release

The measurements depend only on the videos, so you can compute all of them again.
Run these commands from the repository root, in this order, because
`extract_extended.py` and `extract_region_flow.py` use the output of the first two:

```bash
python code/extract_head.py        --in data/stimuli/ --out data/descriptors/
python code/extract_antennae.py    --in data/stimuli/ --out data/descriptors/
python code/extract_extended.py    --in data/stimuli/ --traces data/descriptors/ --out data/descriptors/
python code/extract_region_flow.py --in data/stimuli/ --traces data/descriptors/ --out data/descriptors/
python code/extract_prosody.py     --in data/stimuli/ --out data/descriptors/
python code/extract_spectral.py    --in data/stimuli/ --out data/descriptors/
python code/summarise_responses.py --responses data/responses/
python code/merge_tables.py        --data data/
```

The response tables come from the raw survey export with
`code/parse_responses.py --raw <export.csv> --out data/responses/`. The raw
export is not released because it contains identifiers;
`COLLECTED_DATA_AUDIT.csv` documents every one of its columns.

Values are deterministic given the same library versions. Optical flow and the
F0 tracker can differ in the last decimal place across OpenCV and librosa
releases; the shipped tables are the reference.

---

## Validation against the robot's commanded motion

The detection rate says how often the tracker found the robot's head. It does not
say whether the measurements are accurate. We could check their accuracy because the
clips show moves from the Reachy Mini Emotions Library. For each move, the library
publishes the head pose, antenna angles and base rotation that the robot was
commanded to perform. This script compares our measurements with those commands:

```bash
python code/validate_ground_truth.py --data data/ --out my_validation/
```

The script downloads the version of the library that was current when the clips were
recorded (`152e84b`, Apache-2.0, about 30 MB). It finds each clip's move by comparing
the sound, lines the commanded movement up with the video frames, and scores the
released measurements against it. Results are in `data/validation/`:

| Descriptor | Agreement with the commanded motion (median over clips) |
|---|---|
| vertical head translation | multiple R = .93 (19 clips) |
| lateral head translation | multiple R = .84 |
| depth | multiple R = .70 |
| roll (12 clips with at least 10 deg commanded) | abs(r) = .90; scale 1.25x; RMS error 3.8 deg; speed ratio 0.99 |
| antennae (17 clips) | abs(r) = .90 / .94; scale 0.82 / 0.87; RMS error 8.7 / 8.9 deg; speed ratio 0.87 / 0.93 |

19 of the 20 clips were matched (Pleasure's move, `thankful`, is not in the
library). Lateral translation is scored against lateral position, yaw and base
yaw together, because each moves the eyes sideways in the image. Base
rotation of 10 degrees or more occurs in six clips and is not measured by the
toolkit. You can rely on the measurements for how a movement changes over
time and for the order of the clips, for example which has more movement. The absolute
values are less exact, so compare them across recordings with caution.

We also tested the generic tracker against the specialised one, and tested how much
it matters exactly where the head box is drawn. For the second test we moved and
resized the box by up to 10%, five times per clip. Lateral and vertical movement
barely changed (median r = .99 and .97 per frame), and the order of the clips by head
speed was largely kept (rho = .77 to .89). Roll is less robust (10th percentile
r = .09). The results are in `data/validation/generic_route_*`.

### A second robot: Microduck

We also tested the generic tracker on a robot with a different body: Microduck, a
two-legged duck robot by Pollen Robotics. Its head sits on neck joints above a body
that tilts and bobs. Pollen Robotics has released a set of its emotional animations
(Apache-2.0), rendered with the robot's MuJoCo physics model and trained policies,
together with the neck, head and body movement commanded in each one. We used the 11
clips filmed from the same camera angle (set-up A) and drew one head box on one frame
for all of them. The box is in `data/validation/microduck_calibrations.json`, with
the boxes for the two other set-ups:

```bash
python code/validate_microduck.py --data data/ --out my_microduck/
```

| Check (11 clips, set-up A) | Result |
|---|---|
| within a clip: multiple R of a linear fit of each tracked axis on the six commanded DoFs (median over clips) | lateral .74, vertical .61, roll .53, depth .58 |
| across clips: Spearman rho between measured and commanded head speed | .89 |

Head tracking is lost for part of `angry` (41% of frames detected); those
frames carry `detected = 0`. `--setup B` or `--setup C` runs the same check on
the other camera set-ups. Results: `data/validation/microduck_*`.

#### Supplementary entry: `data/microduck/`

This folder holds the measurements for all 14 Microduck animations, as a second entry
next to Reachy Mini. It contains:

- head movement from the generic tracker, per frame and per clip;
- optical flow, and the spectrum, pitch and rhythm of the robot's sound;
- the commanded neck, head and body movement, matched to the video frames;
- two merged tables, `microduck_frames.csv` (one row per clip and frame) and
  `microduck_clips.csv` (one row per clip);
- `manifest.csv`, with each clip's camera set-up (`evaluated_setup = 1` for the 11
  clips used in the check above) and the sha256 of the original video;
- the 14 videos themselves, unmodified, in `stimuli/` (Apache-2.0, see
  `LICENSE-APACHE-2.0`).

Nobody has rated this robot yet. To rebuild the folder:

```bash
python code/build_microduck_entry.py --data data/     # fetches the pinned revision
```

Do not rely on Microduck's pitch (F0) columns, which are marked `f0_validated = 0`.
The pitch tracker follows the strongest frequency in the sound. For Reachy Mini's
simple tones that is the pitch. Microduck's voice is richer, and the strongest
frequency can be an overtone for a whole call, for example after 1.2 s in `sad` and in
the last call of `devastated`. The flag `contour_reliable` does not catch this error.
Onset, tempo and spectral measures do not use the pitch track, so they are not
affected. Source and licence: `data/microduck/NOTICE.md`.

---

## Applying the toolkit to another robot

The toolkit is meant to be used with other robots too. There are two ways to track the
head and any appendages. All later steps are the same for both.

### Route 1, any robot: one-frame calibration

Mark, on one frame, a box around the robot's head and, optionally, the base
and tip of each appendage:

```bash
python code/calibrate.py --video my_clips/happy.mp4 --out my_calib.json --appendages L,R
python code/extract_generic.py --in my_clips/ --calib my_calib.json --out my_out/
```

`calibrate.py` opens the frame: drag the head box and press ENTER, then click
each appendage's base and tip. Without a display, pass the coordinates
instead (`--head-box x,y,w,h --appendage L=bx,by,tx,ty`); a preview image is
written next to the JSON so the marks can be checked. Choose a reference
frame (`--frame`) where the head is unoccluded; draw the box tightly around the
head so that it holds as little background or body as possible. Set
`--head-width-px` to a fixed distance on the head (for example between two
eyes) to make translation units comparable across robots; by default the unit
is the box width. One calibration serves every clip filmed with the same set-up.

`extract_generic.py` tracks corner features inside the box with Lucas-Kanade
optical flow (forward-backward checked), fits a similarity transform to them
by RANSAC in every frame, and reads lateral and vertical translation, roll and
depth (scale) from it. It writes the same `head_traces/`, `head_kinematics.csv`
and `head_qc.csv` as the specialised route, with identical descriptor
definitions, so region flow and the merged tables run unchanged. Parameters
are at the top of `code/spare_core/generic.py`.

Validation on the 20 bundled clips, calibrated only by a head box drawn on one
frame, against the specialised ocular-disk tracker (`head_qc.csv` per clip):

| Quantity | Agreement |
|---|---|
| lateral translation, per frame | median r = .99 (lowest .62) |
| vertical translation, per frame | median r = .97 |
| roll, per frame | median r = .83 |
| depth, per frame | median r = .31: whole-head scale is a different measure from disk size |
| RMS head speed, per clip | median ratio 1.09; Spearman rho = .87 across clips |

Appendages can be tracked in the same way (`--appendages`), but only if their surface
has visible texture. Thin wire antennae like Reachy Mini's do not have enough (median
r of about .1 against the line-fitting antenna extractor). For thin, dark appendages,
use `extract_antennae.py` (route 2). The extended descriptors
(`extract_extended.py`) also work on route 2 only, because they need the two eye
disks and the antenna traces.

### Route 2, robots with two dark round landmarks (as Reachy Mini)

**The visual extractor** segments two dark, roughly round landmarks on the
head (threshold, then a morphological opening that removes thin structures
such as antennae and the bar joining the two disks, then compact round
components), pairs them under size, separation and tilt constraints, and
rejects any pair whose midpoint jumps implausibly from the previous frame. It
derives four axes from the pair: the midpoint gives lateral and vertical
translation, the angle of the line joining them gives roll, and the disks'
apparent size (mean major-axis length) gives depth. The distance between the
disks is *not* used for depth, because it also shrinks when the head yaws.
Translation is divided by the clip's median inter-ocular distance (head-widths)
and depth by the clip's median disk size, so values do not depend on camera
distance or framing.

> Why dark regions and not circle fitting: on a white robot like this one, Hough
> circle fitting can lock onto the bright outline of the head and body shell when
> the head tilts back. The tracked position then jumps between frames, and the
> speed comes out several times too high.

The detector parameters encode the landmark assumption, at the top of
`code/spare_core/head.py`:

| Parameter | Default | Meaning |
|---|---|---|
| `ROI_FRACTION` | 0.62 | search the top fraction of the frame |
| `DARK_THRESHOLD` | 70 | grey level (0-255) below which a pixel counts as dark |
| `OPEN_KERNEL_FRAC` | 0.02 | opening kernel, fraction of frame width |
| `MIN_RADIUS_FRAC`, `MAX_RADIUS_FRAC` | 0.03, 0.13 | equivalent landmark radius, fraction of frame width |
| `MIN_FILL`, `MAX_ELONGATION` | 0.55, 2.2 | landmark compactness |
| `MIN_SEPARATION_FRAC` | 0.06 | minimum horizontal separation of the pair |
| `MAX_TILT_RATIO` | 1.0 | maximum vertical offset relative to horizontal (45 deg roll) |
| `MIN_SIZE_RATIO` | 0.55 | smaller / larger landmark |
| `MAX_JUMP` | 0.5 | maximum midpoint step between frames, head-widths |

Adjust these settings first for a new robot. Then look at the `detected` column in
`head_traces/*.csv`, which shows the frames where the tracker did not find the head,
before you use the numbers. In nine of the ten study clips the two disks are found on
every frame. In Sadness they are found on 65% of frames, because the head bows until
the body partly hides them. Among the unevaluated clips, the lowest is Sleepy at 29%,
where the head droops out of view. `head_qc.csv` lists every clip.

**The antenna extractor** keeps the thin dark structures that the head
extractor's opening removes, masks the eye region, the region below the head
and the wall/table edge, and fits line segments by probabilistic Hough
transform. Each antenna is assigned to a side by where it meets the head (so
an antenna swung inward across the head keeps its identity); base is the end
nearest the head, tip the farthest. Its angle is measured from image vertical,
positive when splayed outward, and a head-relative version subtracts head
roll. On the ten study clips both antennae are found on 97% of frames overall,
and at least 75% for any antenna in any clip (lower where an antenna droops
behind the body or blurs during fast motion; 74% for one antenna of the
unevaluated Sad_alt). Parameters, in `code/spare_core/antennae.py`:

| Parameter | Default | Meaning |
|---|---|---|
| `DARK_MARGIN` | 30 | grey levels below the background median that count as dark |
| `EYE_EXCLUDE` | 0.85 | masked radius around the eye midpoint, head-widths |
| `NECK_HALF_WIDTH`, `NECK_BELOW` | 1.05, 0.35 | masked region below the head, head-widths |
| `TABLE_BAND` | 0.08 | masked half-height around the wall/table edge, head-widths |
| `MIN_SEG`, `MAX_GAP` | 0.35, 0.20 | Hough segment length and gap, head-widths |
| `NEAR_HEAD`, `BASE_MAX` | 1.6, 2.6 | the antenna line must pass, and start, this close to the head |
| `COLLINEAR_DEG`, `COLLINEAR_DIST` | 12, 0.12 | tolerance for joining segments of one antenna |

For a platform with a different appendage (ears, a tail, a single stalk),
the same approach applies; adjust the side assignment and the masks.

**If your robot has no such landmarks**, use route 1 (one-frame calibration),
or substitute any tracker that writes the `head_traces` schema; everything
downstream is unchanged.

**The acoustic extractors** need only a mono audio track and are already
platform-independent.

---

## Adding a robot to SPARE

Copy the folder `template/` to start. It has the folder layout, empty tables with the
right columns, and a checklist. The survey is in `instrument/`: a file you can import
into Qualtrics, the emotion wheel, every question with its scale and settings, and a
description of how we ran the study and scored the answers.

A new entry has the same three parts as this one:

1. **Clips**, one per intended expression, filmed front-on against a plain
   background with the head fully in frame and the robot's own sound recorded
   with it.
2. **Extractor output** for those clips, in the released schema
   (`head_kinematics.csv`, `head_traces/`, `prosody.csv`, `f0_contours/`,
   `spectral_136.csv`, `region_flow.csv`).
3. **Responses**, where a study is possible, gathered with the same
   instrument: the wheel-based categorical judgement (20 families x 5
   intensities, plus None and Other), continuous valence and arousal (0-100),
   and the eight social items (1-7). See `CODEBOOK.md` for coding.

Please also give a summary table like Table 2 in the paper, with one row per expression
(recognition, valence, arousal, sociability, animacy, head speed, effective DoF,
antenna speed, onset rate, tempo), and share the per-trial and per-frame tables it was
computed from.

---

## Known limitations

- **Each emotion is shown by only one animation.** A result could therefore be about
  that particular animation and not about the emotion. Some of the ten unrated clips
  show a second animation of a similar emotion, such as `Sad_alt` for Sadness and
  `Scared` for Fear, and could be rated in a later study.
- The recovered axes are **image-space proxies**, not measured joint angles.
  Lateral translation also absorbs yaw; depth is taken from landmark size so
  that yaw does not contaminate it.
- **Pitch (F0) is not reliable for every clip.** Five clips are flagged in
  `prosody.csv` (`contour_reliable = 0`). Two are study clips: Fear, where a pitch was
  found on only 9% of frames, and Pleasure, a broadband sound where the tracker jumps
  between two frequencies about two octaves apart. Three are unevaluated clips:
  Surprised, Enthusiastic and Dying. Leave these five out of pitch analyses. Onset and
  tempo measures do not use the pitch track. The pitch track of every clip is included,
  also drawn on its spectrogram, so you can check it yourself.
- Posture offsets are relative to the frames before the robot starts moving,
  taken as its neutral pose; `extended.csv` reports how many frames that is
  (`neutral_frames`).
- `energy` in the 136-D vector is **not loudness**. The underlying library
  normalises each signal by its own peak, so that representation is invariant
  to recording gain and describes spectral shape only.
- The perceptual data describe judgements of short clips viewed online, not
  behaviour in live interaction.

---

## Licence

- **Data**: Creative Commons Attribution 4.0 International (CC BY 4.0). See
  `LICENSE-DATA`. The supplementary Microduck renders are Pollen Robotics'
  Microduck Emotions, redistributed unmodified under Apache-2.0, and its tables are
  computed from them; see `data/microduck/NOTICE.md`.
- **Code**: MIT. See `LICENSE-CODE`.

Both permit redistribution and modification with attribution.

**Stimulus provenance.** The clips are video recordings of Reachy Mini playing
moves from the Reachy Mini Emotions Library published by Pollen Robotics
(<https://huggingface.co/datasets/pollen-robotics/reachy-mini-emotions-library>,
Apache-2.0). The name of each clip's move is in the `source_label` column
of `data/stimuli/manifest.csv`. For nineteen of the twenty clips we also identified
the exact version of the move by its sound. It is in the `library_move` column of
`data/validation/ground_truth_validation.csv`. *Pleasure* matches no move in the
library.
The Apache-2.0 text and a notice are in
`data/stimuli/LICENSE-APACHE-2.0` and `data/stimuli/NOTICE.md`. Credit the
library as well as this release when you reuse the clips.

---

## Maintenance and sharing new entries

The code is maintained at <https://github.com/Guylaban/SPARE> and the dataset is
deposited on Hugging Face: <https://doi.org/10.57967/hf/12563>.
Please report problems and ask questions in the repository's issue tracker. We release
fixes as new tagged versions.

Anyone can add a robot. Run the code on clips of your robot and, if you can, collect ratings with the same survey (`instrument/`; the
questions and scoring are in `CODEBOOK.md`, section 2). Then share the result on
Hugging Face or GitHub, in the same file format as this release. Because every entry
uses the same code and the same units, entries can be compared directly.

---

## Ethics and privacy

The data collection and the public release of the de-identified data were
approved by the ethics committee of the Department of Industrial Engineering and
Management, Ben-Gurion University of the Negev. Participants consented
to their de-identified data being stored and shared with other researchers, and
were paid GBP 1.50 for an expected 10 minutes (GBP 9 per hour).

No personally identifying information is included. The released response tables
carry a study-internal participant index only; panel identifiers, IP addresses,
geolocation, clock times and all free-text answers were removed before release
(the day of participation is kept). Demographics are limited to country of
residence, year of birth (and age) and self-reported gender. The stimuli
contain no people, only the robot.

---

## Citation

Guy Laban, Amit Rogel, and Elmira Yadollahi. 2027. SPARE: A Dataset of Signals
and Perceptions of Affect in Robot Expression. In *Proceedings of the 22nd
ACM/IEEE International Conference on Human-Robot Interaction (HRI '27)*.

The dataset: Guy Laban, Amit Rogel, and Elmira Yadollahi. 2026. SPARE. Hugging Face.
<https://doi.org/10.57967/hf/12563>

Please also credit Pollen Robotics' Reachy Mini Emotions Library, whose moves and
sounds the clips show. Machine-readable citation details are in `CITATION.cff`.
