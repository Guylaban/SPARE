# SPARE codebook

Column-by-column definitions for every released table. Units are stated for
each variable; where a value is a proxy rather than a measurement, this is said
explicitly.

Two keys join the tables. Response tables use **`expression`**, the intended
expression of one of the ten study clips: `Shyness`, `Joy`, `Fear`,
`Amusement`, `Disgust`, `Anger`, `Sadness`, `Love`, `Pleasure`, `Interest`.
Stimulus and descriptor tables use **`clip`**, which covers all twenty clips:
for a study clip `clip` equals its `expression`; the ten unevaluated clips are
named after the emotion of their move: `Surprised`, `Sad_alt`, `Amazed`, `Raged`,
`Reprimand`, `Scared`, `Enthusiastic`, `Tired`, `Sleepy`, `Dying`. Unevaluated
clips have descriptors but no responses.

For most analyses, start from one of the two merged tables:
`data/clip_descriptors.csv` (one row per clip, every descriptor) or
`data/analysis_table.csv` (one row per trial, responses, participant data and
the descriptors of the clip shown).

> **A note on `Shyness`.** The source animation is labelled *shy*. The response
> vocabulary (Geneva Emotion Wheel) has no shyness family, so the *Shame*
> family was the predefined categorical match for that stimulus. The intended
> expression and the response family are deliberately kept distinct throughout:
> `expression = Shyness` is what the robot was asked to do, `Shame` is one of
> the 22 things a participant could answer.

---

## 1. Stimuli

`data/stimuli/<clip>.mp4` — 20 clips, VP9 video with AAC audio in an MP4
container, portrait 1080x1920 at 30 fps, 44.1 kHz two-channel audio (the
channels differ; every acoustic extractor mixes to mono first). The ten study clips run 4.8–9.6 s (2,111 frames in
total); the ten unevaluated clips run 5.5–20.7 s. The files are byte-identical
to the recordings shown to participants. Each clip is a smartphone recording,
front-on against a plain wall, of the robot playing one move from the Reachy
Mini Emotions Library (Pollen Robotics, Apache-2.0); `source_label` is the
move's name in that library, without its variant number. The exact move and
variant each clip shows was identified by matching its audio against the
library (revision `152e84b`, see section 7): 19 of the 20 clips match, for
example Sadness `sad2`, Sad_alt `sad1`, Interest `welcoming2`, Raged `rage1`,
Sleepy `sleep1`; Pleasure (`thankful`) matches no library move. The match for
each clip is `library_move` in `data/validation/ground_truth_validation.csv`.

`data/stimuli/manifest.csv`

| Column | Type | Description |
|---|---|---|
| `filename` | string | file in `stimuli/` |
| `clip` | string | join key for descriptor tables |
| `set` | string | `study` or `unevaluated` |
| `used_in_study` | 0/1 | whether the clip was shown to participants |
| `expression` | string | intended expression; empty for unevaluated clips |
| `intended_family` | string | response family counted as recognition (`Shame` for `Shyness`); empty for unevaluated clips |
| `source_label` | string | the move's name in the Reachy Mini Emotions Library, without its variant number |
| `width`, `height`, `fps` | int, int, float | video geometry and frame rate |
| `n_frames`, `duration_s` | int, float | video frames and container duration |
| `video_codec`, `audio_codec`, `audio_sample_rate`, `audio_channels` | string, string, int, int | stream properties |
| `sha256` | string | checksum of the file |

---

## 2. Perceptual responses (everything collected)

All tables are produced by `code/parse_responses.py` from the raw survey
export. `data/responses/COLLECTED_DATA_AUDIT.csv` lists **every one of the
1,252 raw columns** and says where it is released, or why it is not. Only
identifiers (IP address, GPS coordinates, panel ID, survey response ID, an
internal random participant number), clock times and free text (the answers
to an optional closing question inviting general comments) are withheld.
`participant_id` is 1–100 in export order.

### `data/responses/trials.csv` — 1,000 rows, one per participant × expression

| Column | Type | Range | Description |
|---|---|---|---|
| `participant_id` | int | 1–100 | study-internal index; not a panel identifier |
| `expression` | string | 10 levels | intended expression shown on this trial |
| `intended_family` | string | — | the wheel family that counts as recognition (`Shame` for `Shyness`) |
| `gew_option` | string | 102 levels | raw wheel option selected, e.g. `Anger_4`, `None`, `Other` |
| `gew_family` | string | 20 families + `None`, `Other` | selected emotion family |
| `gew_intensity` | int | 1–5, or empty | intensity ring: 1 = the smallest circle, nearest the centre, 5 = the largest, at the rim (the instructions: "the bigger the circle and the closer it is to the rim of the wheel, the stronger the emotion"); empty for `None`/`Other` |
| `gew_n_selected` | int | — | options selected on this trial (1 on every trial) |
| `matches_intended` | 0/1, or empty | — | recognition; empty for `None`/`Other` |
| `valence` | float | 0–100 | continuous slider, negative → positive |
| `arousal` | float | 0–100 | continuous slider, passive → intense |
| `warm`, `likeable`, `trustworthy`, `friendly` | int | 1–7 | sociability items |
| `alive`, `natural`, `real`, `humanlike` | int | 1–7 | animacy items |

Instruments. The categorical judgement uses a wheel-based interface adapted
from the Geneva Emotion Wheel (Sacharin, Schlegel & Scherer, 2012; Scherer et
al., 2013): 20 emotion families at five intensities, plus *None* and *Other*.
Valence and arousal are continuous 0–100 sliders on the two affective
dimensions of Russell & Mehrabian (1977). The eight social items are the
Sociability (`warm`, `likeable`, `trustworthy`, `friendly`) and Animacy
(`alive`, `natural`, `real`, `humanlike`) items of the Human–Robot Interaction
Evaluation Scale (HRIES; Spatola, Kühnlenz & Cheng, 2021), with the item
selection informed by the Robotic Social Attributes Scale (Carpinella et al.,
2017). They ask how closely each word is associated with the robot in the
clip just seen, from 1 (*Not at all*) to 7 (*Totally*). Composites are not
precomputed in this table; in this sample the Sociability items have α = .91
and the Animacy items α = .90. There are no missing values in this table.

Presentation order was randomised per participant (a block randomiser showing
all ten clips, evenly presented) but was not exported, so trial order is **not**
available. The survey itself is in `instrument/`.

### `data/responses/participants.csv` — 100 rows

| Column | Type | Description |
|---|---|---|
| `participant_id` | int | joins to `trials.csv` |
| `country` | string | United States of America (51) or United Kingdom (49) |
| `year_of_birth` | string | as entered. One participant entered `!((&`, the shifted characters of 1997 on a US keyboard; it is kept as entered and age is left missing |
| `age_at_study` | int | 2026 − year of birth (n = 99) |
| `gender` | string | `Female`, `Male`, or the self-description given (one `non-binary`) |
| `session_date` | date | day of participation (clock time withheld) |
| `survey_duration_s` | int | total time in the survey, in seconds |
| `progress_pct`, `finished` | int, bool | 100 / TRUE for all |
| `response_type`, `distribution_channel`, `user_language` | string | survey-platform metadata (constant) |
| `instructions_first_click_s`, `instructions_last_click_s`, `instructions_page_submit_s`, `instructions_click_count` | float, int | timing of the instructions page (the only page with a timer) |
| `attention_check_response` | string | wheel option(s) selected on the practice wheel shown before the first clip, where the instructions ask participants to "choose the most intense version of Joy to continue"; the page cannot be submitted unless `Joy_5` is among the selections (see `instrument/`) |
| `attention_check_n_selected` | int | options selected on it |
| `attention_check_passed` | 0/1 | exactly `Joy_5` selected (95 of 100). The other five selected `Joy_5` together with other options (2 to 24), three of them 20 or more |
| `completion_code_ok` | 0/1 | the completion code was entered correctly (the code itself is not released) |

All 100 participants are retained in every table; attention and completion
flags are provided so reusers can apply their own exclusion rules.

### `data/responses/contingency.csv` — 10 × 22

Counts of selected response family (columns) by intended expression (rows),
summing to 100 per row. Derived from `trials.csv`.

### `data/responses/trials_full.csv` — 1,000 rows

`trials.csv` joined with `participants.csv`: one tidy table for analyses
that need both.

### Derived response summaries (`code/summarise_responses.py`)

These are computed from `trials.csv` and `participants.csv` and add nothing
that cannot be recomputed from them; they are provided so the common summaries
are computed once, the same way, by everyone.

**`data/responses/clip_perception.csv`** — one row per expression (10).

| Column | Unit | Description |
|---|---|---|
| `n_trials`, `n_valid`, `n_recognised` | count | trials; trials not answered `None`/`Other`; valid trials matching the intended family |
| `recognition_pct`, `recognition_ci_low`, `recognition_ci_high` | % | recognition among valid trials (as in the paper's Table 2), Wilson 95% interval |
| `recognition_pct_of_all`, `recognition_all_ci_low`, `recognition_all_ci_high` | % | the same over all 100 trials |
| `none_pct`, `other_pct` | % | `None` and `Other` responses |
| `modal_family`, `modal_pct`, `second_family`, `second_pct` | —, % | most and second most frequent response family |
| `n_families_chosen` | count | distinct response families used |
| `response_entropy_bits` | bits | Shannon entropy of the response distribution over the 22 options |
| `pairwise_agreement` | 0–1 | probability that two random observers chose the same family (Fleiss' per-item agreement) |
| `intensity_mean`, `intensity_sd` | 1–5 | selected intensity ring, valid trials |
| `<m>_mean`, `<m>_sd`, `<m>_ci95` | scale unit | for `valence`, `arousal`, each of the eight social items, `sociability` (mean of warm, likeable, trustworthy, friendly) and `animacy` (mean of alive, natural, real, humanlike); `_ci95` is the half-width of the normal 95% interval |
| `sociability_alpha`, `animacy_alpha` | — | Cronbach α of each composite within the clip |
| `valence_arousal_r` | −1 to 1 | across-observer correlation of valence and arousal for the clip |

**`data/responses/participant_profiles.csv`** — one row per participant (100):
how each observer responded across the ten clips, including their overall
social perception of the robot.

| Column | Unit | Description |
|---|---|---|
| `n_recognised`, `n_none`, `n_other`, `n_distinct_families` | count | of the 10 trials |
| `intensity_mean` | 1–5 | mean selected intensity (valid trials) |
| `valence_mean`, `arousal_mean`, `sociability_mean`, `animacy_mean` | scale unit | the observer's mean over the ten clips |
| `*_sd_across_clips` | scale unit | how much the observer differentiated the clips on that measure |
| `warm_mean` … `humanlike_mean` | 1–7 | each social item, mean over the ten clips |
| `social_items_sd`, `social_distinct_values` | 1–7, count | spread and number of distinct values over the observer's 80 social ratings (low values flag straight-lining) |
| `sociability_animacy_r` | −1 to 1 | within-observer correlation of the two composites across clips; empty when either is constant |
| `attention_check_passed` | 0/1 | copied from `participants.csv` |

**`data/responses/rating_reliability.csv`** — one row per rated measure
(valence, arousal, eight social items, the two composites), treating the ten
clips as targets and the 100 observers as raters.

| Column | Description |
|---|---|
| `clip_mean_min`, `clip_mean_max` | range of the ten clip means |
| `icc3_1`, `icc3_k` | consistency ICC (Shrout & Fleiss ICC(3,1), ICC(3,k)): whether observers order the clips alike, for one observer and for the mean of 100. **Use `icc3_k` for the reliability of the clip means** |
| `icc2_1`, `icc2_k` | absolute-agreement ICC (ICC(2,1), ICC(2,k)): additionally counts differences in observers' overall rating level against reliability |
| `var_share_clip`, `var_share_rater`, `var_share_residual` | two-way decomposition of all rating variance: between clips, between observers (overall level), and the rest |
| `split_half_sb_mean`, `split_half_sb_p2_5`, `split_half_sb_p97_5` | Spearman–Brown corrected correlation of the clip means from two random halves of the observers; mean and 2.5/97.5 percentiles over 1,000 splits (seed 20260924). An independent check on `icc3_k` |

In this sample the clip means are highly reliable for valence, arousal and
sociability (ICC(3,k) = .96–.99). For animacy they are moderately reliable
(ICC(3,k) = .77; per item .66–.82), but the clips differ very little on it
(means 3.02–3.44, 1% of the variance), while differences between observers'
overall level carry 75%. Observers disagree on how animate the robot is in
general far more than on which clip looks most animate. The absolute-agreement
ICC(2,k) is much lower for animacy (.47) for that reason, and should not be
read as the reliability of the clip ordering.

## 2b. Merged tables (`code/merge_tables.py`)

**`data/clip_descriptors.csv`** — one row per clip (20): the manifest columns
(without `sha256`) followed by every per-clip descriptor table, with columns
prefixed by family: `head_` (head kinematics), `ant_` (antenna kinematics),
`ext_` (extended), `flow_` (region flow), `pros_` (prosody), `spec_`
(136-D spectral). Bookkeeping columns that repeat the manifest (`n_frames`,
`duration_s`, `fps`) are dropped from the families.

**`data/analysis_table.csv`** — one row per trial (1,000): every column of
`trials_full.csv`, then `clip` and the descriptor columns of
`clip_descriptors.csv` for the clip shown on that trial. The clip's `duration_s`
is renamed `clip_duration_s` here, to keep it apart from the participant's
`survey_duration_s`.

---

## 3. Head kinematics

Four axes are recovered per frame from the two ocular disks, which are
segmented as dark compact regions (see README). **These are image-space
proxies, not measured joint angles.**

- `tx` lateral translation — midpoint x (also absorbs yaw)
- `ty` vertical translation — midpoint y
- `roll` — angle of the line joining the two disks
- `depth` — apparent disk size (mean major-axis length); larger as the head
  nears the camera. The inter-ocular distance is not used for depth because it
  also shrinks when the head yaws.

`tx` and `ty` are divided by the clip's **median inter-ocular distance**, so
their unit is **head-widths**. `depth` is divided by the clip's **median disk
size**, so it is a **relative size** (1 = median; 1.05 = 5% larger, i.e.
nearer). `roll` is in **degrees**. None of these depend on camera distance or
framing.

### `data/descriptors/head_traces/<clip>.csv` — one row per video frame

| Column | Unit | Description |
|---|---|---|
| `frame` | int | 0-based index |
| `time_s` | s | frame time |
| `detected` | 0/1 | **1 = landmarks found this frame; 0 = interpolated.** Check before trusting a clip |
| `tx_headwidths`, `ty_headwidths` | head-widths | translation |
| `roll_deg` | degrees | roll |
| `depth_rel` | ratio | disk size relative to the clip median (depth proxy) |
| `interocular_headwidths` | head-widths | inter-ocular distance (shrinks with depth *and* yaw; provided for reference) |

Gaps are linearly interpolated and lightly smoothed (Gaussian, σ = 1.2 frames).
The disk pair is found on 100% of frames for nine study clips and on 65% of
frames for Sadness, where the head bows until the disks are partly hidden
behind the body; those frames carry `detected = 0`. Among the unevaluated clips,
detection is 100% for six, 92% for Sad_alt, 84% for Raged, 82% for Scared and
**29% for Sleepy**, whose head droops out of view for most of the clip: its
head descriptors are mostly interpolation and should not be used without
checking `detected`. `data/descriptors/head_qc.csv` gives, per clip,
`detection_rate`, `continuity_rejects` (pairs rejected by the continuity
check) and `max_step_headwidths` (largest accepted frame-to-frame midpoint
step; at most 0.09 on the study clips, 0.18 on the unevaluated clips).

### `data/descriptors/head_kinematics.csv` — one row per clip

Per axis `a` ∈ {`tx`, `ty`, `roll`, `depth`} (units: head-widths for `tx`,
`ty`; degrees for `roll`; relative size for `depth`):

| Column | Unit | Description |
|---|---|---|
| `a_excursion` | axis unit | peak-to-peak range |
| `a_speed_rms` | unit s⁻¹ | RMS first derivative |
| `a_accel_rms` | unit s⁻² | RMS second derivative |
| `a_jerk_rms` | unit s⁻³ | RMS third derivative |
| `a_reversals_hz` | Hz | direction-reversal rate |

Pooled and summary columns:

| Column | Unit | Description |
|---|---|---|
| `trans_speed_rms`, `trans_accel_rms` | head-widths s⁻¹, s⁻² | pooled over `tx`,`ty` |
| `accel_speed_ratio` | s⁻¹ | acceleration relative to speed |
| `total_reversals_hz` | Hz | mean reversal rate across the four axes |
| `effective_dof` | 1–4 | **participation ratio** (Σλ)²/Σλ² of the four-axis velocity covariance: 1 = motion on one axis, 4 = spread evenly |
| `dof_pc1_frac` | 0–1 | velocity-variance share on the leading component |
| `n_axes_above_10pct` | 0–4 | axes carrying >10% of velocity variance |
| `detection_rate` | 0–1 | fraction of frames with landmarks found |
| `duration_s`, `n_frames` | s, count | clip length |
| `head_width_px` | px | median inter-ocular distance (the head-width unit) |
| `disk_major_px` | px | median disk major-axis length (the depth unit) |

That is 20 per-axis and 7 pooled descriptor columns (27), plus 6 bookkeeping
columns.

**Tables from the calibrated generic route** (`code/extract_generic.py`, for
robots without ocular disks) have the same columns and definitions, plus
`route = generic`. There, translation is centred on the calibrated head box,
the head-width unit is the box width (or `head_width_px` from the calibration),
`depth` is the scale of the whole head box relative to its clip median, and
`disk_major_px` and `interocular_headwidths` are empty. Its `head_qc.csv`
reports `median_inliers`, the typical number of feature tracks supporting each
frame's fit.

---

## 3b. Antenna kinematics

Each antenna is tracked per frame as a line segment from its base (the end
nearest the head) to its tip. `L` and `R` are image left and right, assigned
by where the antenna meets the head. Angles are in **degrees from image
vertical, positive when splayed outward** (0 = straight up, 90 = horizontal
outward, >90 = drooping below horizontal). `*_rel` subtracts head roll, so it
reflects antenna actuation rather than head tilt.

### `data/descriptors/antenna_traces/<clip>.csv` — one row per video frame

| Column | Unit | Description |
|---|---|---|
| `frame`, `time_s` | int, s | frame index and time |
| `L_detected`, `R_detected` | 0/1 | antenna found this frame |
| `L_angle_deg`, `R_angle_deg` | deg | splay in the image; empty when not found |
| `L_angle_rel_deg`, `R_angle_rel_deg` | deg | splay relative to the head (roll removed); empty when not found |
| `*_angle_deg_smooth`, `*_angle_rel_deg_smooth` | deg | interpolated through missed frames and smoothed (Gaussian, σ = 1.2 frames) |
| `L_length_hw`, `R_length_hw` | head-widths | visible base-to-tip length |
| `*_base_x`, `*_base_y`, `*_tip_x`, `*_tip_y` | px | endpoints in the source video |

### `data/descriptors/antenna_kinematics.csv` — one row per clip

Computed from the smoothed head-relative angle. Per side `s` ∈ {`L`, `R`}:

| Column | Unit | Description |
|---|---|---|
| `s_detection_rate` | 0–1 | fraction of frames with the antenna found |
| `s_mean_splay_deg` | deg | mean splay |
| `s_excursion_deg` | deg | peak-to-peak range |
| `s_speed_rms` | deg s⁻¹ | RMS angular velocity |
| `s_accel_rms` | deg s⁻² | RMS angular acceleration |
| `s_reversals_hz` | Hz | direction-reversal rate |

Pooled:

| Column | Unit | Description |
|---|---|---|
| `antenna_speed_rms` | deg s⁻¹ | RMS of the two sides' RMS speeds |
| `antenna_excursion_deg` | deg | mean of the two excursions |
| `antenna_symmetry` | −1 to 1 | correlation of the two angular velocities: +1 mirrored (both open or close together), −1 one opens as the other closes, ~0 independent |

---

### `data/descriptors/region_flow.csv` — one row per clip

Dense Farneback optical flow between consecutive frames, computed on a copy
downscaled to 360 px wide, summarised over three regions per frame: the whole
frame; a head box centred on the ocular-disk midpoint, 2.2 head-widths on a
side; and the antenna region, the bounding box of both tracked antenna
segments padded by 0.15 head-widths, minus the head box. Per region
`r` ∈ {`whole`, `head`, `antenna`}:

| Column | Unit | Description |
|---|---|---|
| `r_flow_px` | px frame⁻¹ | mean flow magnitude, native resolution (framing-dependent; for reference) |
| `r_flow_hw_s` | head-widths s⁻¹ | the same divided by the clip's head-width and multiplied by the frame rate: **comparable across recordings** |
| `r_flow_p95_hw_s` | head-widths s⁻¹ | 95th percentile of the per-frame mean |
| `r_moving_frac` | 0–1 | share of frames whose mean exceeds 0.05 head-widths s⁻¹ |
| `antenna_region_frac` | 0–1 | share of frames on which an antenna was found, so the antenna region exists |
| `flow_width_px`, `head_width_px` | px | analysis width and the clip's head-width unit |

`data/descriptors/region_flow_frames/<clip>.csv` gives the three per-frame
series in head-widths s⁻¹ (empty where the region does not exist).

---

## 4. Sound

### `data/descriptors/spectral_136.csv` — one row per clip, 136 columns

34 short-term features over 50 ms windows with 50 ms step, first-order deltas
appended (68), then mean and standard deviation over 1 s mid-term windows
(136). Feature names follow the extraction library: `zcr`, `energy`,
`energy_entropy`, `spectral_centroid`, `spectral_spread`, `spectral_entropy`,
`spectral_flux`, `spectral_rolloff`, `mfcc_1`…`mfcc_13`, `chroma_1`…`chroma_12`,
`chroma_std`.

> **`energy` is not loudness.** The extraction library normalises each signal by
> its own peak before computing features, so any global gain applied beforehand
> cancels exactly. This representation describes **spectral shape** and is
> invariant to recording level. Read `energy` as density or sustain — roughly
> the inverse of crest factor — not as volume. Clip-level loudness is not
> recoverable from this table.

### `data/descriptors/spectral_midterm.csv` — one row per 1 s mid-term window

The same 136 columns before averaging, with `clip` and `window_index`.

### `data/descriptors/spectral_shortterm/<clip>.csv` — one row per 50 ms frame

The 34 short-term features (without deltas) and `time_s`, for trajectory
analyses.

### `data/descriptors/prosody.csv` — one row per clip, 18 descriptors plus quality columns

F0 is tracked as the dominant spectral peak per frame with parabolic
interpolation, resolved by a Viterbi path through the top four candidates under
a semitone-jump penalty (audio mixed to mono, 22.05 kHz, 150 Hz high-pass,
2048-point frames, 256-sample hop). Standard autocorrelation trackers
octave-fail on these signals, which are narrowband glissandi rather than
harmonic voices.

| Column | Unit | Description |
|---|---|---|
| `voiced_fraction` | 0–1 | frames above the voicing threshold |
| `f0_median_hz` | Hz | median F0 over voiced frames |
| `f0_range_st`, `f0_iqr_st` | semitones | full range and interquartile range |
| `f0_slope_st_s` | st s⁻¹ | linear trend of the contour |
| `f0_curvature` | st s⁻² | quadratic term |
| `f0_velocity_st_s` | st s⁻¹ | mean absolute rate of change |
| `f0_dir_changes_s` | Hz | pitch-direction reversals |
| `f0_final_initial_st` | semitones | phrase-final minus phrase-initial pitch |
| `onset_rate_hz`, `n_onsets` | Hz, count | detected onsets |
| `onset_strength_mean/std/max` | a.u. | onset envelope statistics |
| `tempo_bpm` | BPM | estimated tempo |
| `ioi_mean_s`, `ioi_cv` | s, ratio | inter-onset interval mean and coefficient of variation |
| `npvi` | — | normalised pairwise variability index of intervals |
| `duration_s` | s | audio duration |
| `n_voiced_runs`, `voiced_run_mean_s` | count, s | number and mean length of voiced stretches (fragmentation of the contour) |
| `octave_jump_frac` | 0–1 | share of steps between successive voiced frames (bridging unvoiced gaps of up to 0.2 s) larger than 7 semitones: the track switching between unrelated partials |
| `contour_reliable` | 0/1 | **1 when `voiced_fraction` ≥ 0.10 and `octave_jump_frac` < 0.02; 0 = exclude from F0 analyses** |

Five clips have `contour_reliable = 0`: the study clips Fear and Pleasure, and
the unevaluated clips Surprised (6% voiced), Enthusiastic and Dying (fragmented,
jumping tracks). Fear's sound is one short call (about 0.6 s of a 6.7 s clip), so
fewer than 10% of frames are voiced; its values agree with the same tracker run on
the library's own recording of the move (`fear1`: F0 IQR 1.3 st, median 684 Hz;
clip: 1.2 st, 673 Hz). Pleasure matches no move in the library, so there is no
clean reference; its track alternates between two bands about two octaves apart
(near 460 Hz and 1,800–1,950 Hz; 6% of steps are jumps), so its F0 interquartile
range (23.4 st) reflects that alternation rather than the pitch movement. They are
flagged rather than dropped so the reuser decides; onset, tempo and interval
descriptors do not depend on the F0 track. `data/descriptors/f0_overlays/<clip>.png`
shows each track on its spectrogram.

### `data/descriptors/f0_contours/<clip>.csv` — one row per audio frame (11.6 ms)

| Column | Unit | Description |
|---|---|---|
| `frame`, `time_s` | int, s | frame index and time |
| `f0_hz` | Hz | tracked F0; empty when unvoiced |
| `voiced` | 0/1 | voicing decision |
| `strength` | 0–1 | peak strength relative to the clip maximum |

---

## 5. Missing data conventions

- Empty cell = not applicable (for example `gew_intensity` when `None`/`Other`
  was selected, or `f0_hz` on an unvoiced frame).
- Interpolated head-tracking frames are **not** blanked; they carry values with
  `detected = 0`.
- There are no missing perceptual responses: all 1,000 trials are complete on
  every measure.

---

## 6. Extended descriptors (`data/descriptors/extended.csv`, one row per clip)

Computed by `code/extract_extended.py` from the head and antenna traces and the
audio. Per-frame companions are in `data/descriptors/extended_frames/<clip>.csv`
(`yaw_deg`, `pitch_deg`, `disk_width_ratio`, `disk_height_ratio`,
`loudness_dbfs`, `motion_composite`).

**Out-of-plane head turns.** The ocular disks are circular, so a yaw shortens
them along the eye line and a pitch shortens them across it:
`yaw = arccos(width / major)` and `pitch = arccos(height / major)`, reported as
change from the robot's neutral pose at the clip start. Yaw is unsigned (left
and right turns foreshorten alike). Pitch is positive when more foreshortened
than neutral. When both co-occur the smaller is under-estimated. Columns:
`yaw_*` and `pitch_*` with the kinematic suffixes of section 3.

**Posture** (`<dof>_posture_*`, for `tx ty roll depth yaw pitch antL antR`),
relative to the neutral pose (`neutral_frames`, the frames before motion
starts): `offset_mean`, `offset_peak`, `offset_abs_mean`, and
`time_displaced_frac` (share of the clip displaced by more than 25% of the peak).

**Rhythm** (`<dof>_dominant_hz`, `<dof>_periodicity`): dominant frequency of the
velocity (Welch, 0.3–8 Hz) and the first autocorrelation peak of the velocity
(1 = perfectly periodic).

**Path and phrasing**: `head_path_length`, `head_hull_area`, `head_directness`,
`head_mean_turning_deg` for the head midpoint (head-widths);
`motion_n_phrases`, `motion_stillness_frac`, `motion_phrase_mean_s`,
`motion_onset_latency_s` from the composite speed of all eight DoFs.

**Laban Effort proxies** (after Larboulette & Gibet, 2015), per channel
(`head_translation`, `head_rotation`, `antennae`): `effort_<ch>_weight` (peak
0.5 s mean kinetic energy), `effort_<ch>_time` (peak 0.5 s mean acceleration
magnitude, i.e. suddenness), `effort_<ch>_flow` (mean jerk magnitude; higher =
more bound); `effort_space_directness` (mean within-phrase straightness of the
head path). These are computable proxies, not Laban annotations.

**Loudness** (`loud_*`): RMS level in dBFS per video frame. `level_median_db`,
`level_p95_db`, `dynamic_range_db`, `noise_floor_db`, `sounding_frac`,
`level_slope_db_s`. The clips' silences are digital zero (−80 dBFS floor),
so the audio was processed after recording and absolute level cannot be
verified as comparable across clips. Within-clip dynamics (range, slope,
sounding fraction) do not depend on gain.

**Sound–motion coupling** (`couple_*`): `xcorr_peak` and `lag_s` (peak
normalised cross-correlation between loudness envelope and composite motion
speed within ±1 s; positive lag = sound follows motion), `envelope_r`
(zero-lag correlation), and `onset_sync` (share of sound onsets with a motion
onset within ±100 ms), with `onset_sync_chance` and `onset_sync_z` against
circularly shifted motion onsets.

**`effective_dof_8`**: participation ratio over all eight DoF velocities
(head translation, roll, depth, yaw, pitch, both antennae).

Not measured: **base (body) rotation**. The body is a featureless surface of
revolution, so its rotation leaves no reliable trace in the video.

---

## 7. Validation tables (`data/validation/`)

**`ground_truth_validation.csv`** (`code/validate_ground_truth.py`), one row
per clip: `library_move` (the Emotions Library move identified by audio,
revision `152e84b`), `audio_r` and the runner-up's (identification strength),
`move_start_s` (the move's start within the clip). Then, prefixed `spec_` for
the released traces: `lag_extra_s` (additional alignment, within +/-0.4 s),
`n_frames`, `R_lateral`, `R_vertical`, `R_depth` (multiple correlation with
the commanded DoFs that move the eyes in the image), and, where the commanded
range is at least 10 degrees, `abs_r_roll`, `roll_abs_slope` (measured degrees
per commanded degree), `roll_rms_err_deg` (after removing the offset),
`roll_speed_ratio` (measured / commanded RMS angular speed), and the same four
per antenna (`abs_r_antenna_L`, `antenna_L_abs_slope`,
`antenna_L_rms_err_deg`, `antenna_L_speed_ratio`, and `_R`).
`roll_cmd_range_deg` and `body_yaw_cmd_range_deg` give the commanded ranges.
`ground_truth_summary.json` has the medians.

**`generic_route_validation.csv`**: per clip, the generic route (calibrated by
a head box on one frame) against the specialised tracker: per-frame `r_tx`,
`r_ty`, `r_roll`, `r_depth`, `r_antenna_L/R`, and `speed_ratio`.
**`generic_route_jitter.csv`**: the same with the box centre shifted by up to
10% and its size changed by up to 10% (`dx`, `dy`, `sw`, `sh`; five draws per
clip, seed 20260924). The `*_summary.json` files hold medians and percentiles.

**`microduck_validation.csv`** (`code/validate_microduck.py`): one row per
Microduck emotion of the evaluated camera set-up (default A, the 11 clips filmed
from the same angle): `setup`, `detection` (share of frames with the head
detected), `measured_speed_boxwidths_s` (RMS head translation speed, unit =
calibrated box width), `commanded_head_speed_rad_s` (RMS angular speed of the
commanded neck and head DoFs) and `R_within_<axis>` for `tx`, `ty`, `roll`,
`depth` (multiple R of a linear fit, with intercept, of the tracked axis on the
six commanded DoFs, on detected frames). `microduck_calibrations.json` holds the
head box of each camera set-up and its clips; `microduck_summary.json` holds the
set-up, the Spearman rho between measured and commanded head speed, and the
median, minimum and maximum of each `R_within_<axis>`.

## 8. Supplementary entry: Microduck (`data/microduck/`)

Built by `code/build_microduck_entry.py` from Pollen Robotics' Microduck Emotions
(revision `b9b49d9`, Apache-2.0; see `NOTICE.md`): 14 MuJoCo renders (640x480,
30 fps) with the robot's sound. The descriptor files in `descriptors/` have the
same columns and units as their Reachy Mini counterparts (sections 3, 4 and the
region-flow table), with two differences: the head is tracked by the generic
route, so translation is in calibrated box widths and depth is whole-head scale;
and there are no antenna, extended or perceptual tables.

**`manifest.csv`** — one row per clip: `clip`, `setup` (camera set-up A, B or
C), `evaluated_setup` (1 for the 11 set-up A clips used in the second-robot
check), `n_frames`, `duration_s` (video), `pollen_duration_s` (as listed by the
source), `source` (repository, revision and file) and `sha256` of the render.

**`stimuli/<clip>.mp4`** — the 14 renders of the source, unmodified (Apache-2.0, `LICENSE-APACHE-2.0`).

**`calibrations/<clip>.json`** — the head box used for that clip (one per set-up).

**`commanded/<clip>.csv`** — one row per video frame: `frame`, `time_s`, and the
commanded `neck`, `head_pitch`, `head_yaw`, `head_roll` (rad, deltas on top of
the active policy), `body_pitch` (rad) and `body_z` (m), linearly interpolated
from the 10 Hz source keyframes.

**`microduck_frames.csv`** — one row per clip x video frame: `clip`, `setup`,
the columns of `descriptors/head_traces/<clip>.csv`, and `cmd_<DoF>` for the six
commanded DoFs.

**`microduck_clips.csv`** — one row per clip: the manifest columns, the columns of
`head_kinematics.csv`, `region_flow.csv` and `prosody.csv`, `R_within_<axis>`
(as in `microduck_validation.csv`, section 7, computed for every clip),
`f0_validated` and `commanded_head_speed_rad_s`.

| Column | Unit | Description |
|---|---|---|
| `f0_validated` | 0/1 | 0 for every Microduck clip: the F0 track can follow an overtone of this harmonic voice for a whole call, which `contour_reliable` does not detect; do not use the F0 columns without inspecting `descriptors/f0_overlays/` |
| `commanded_head_speed_rad_s` | rad s⁻¹ | RMS angular speed of the commanded neck and head DoFs |
