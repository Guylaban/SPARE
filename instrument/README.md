# SPARE perception survey

The survey that produced `data/responses/`, packaged so that the same responses
can be collected for another robot.

| File | What it is |
|---|---|
| `SPARE_perception_survey.qsf` | The survey, importable into Qualtrics. Contact e-mails, the completion code, account identifiers and branding are replaced by placeholders, and each video by a marked slot naming the clip it must show. |
| `SPARE_perception_survey.md`, `.docx`, `.pdf` | The same survey for any other platform or for paper: every screen in order, with its exact wording, response format and settings, the wheel, and the scoring. |
| `gew_wheel.png` | The response wheel (850 x 621 px), redrawn from the survey's own clickable regions so that they line up. The `.qsf` does not include the graphic, so upload this file with it. |
| `survey_items.csv` | Every question in presentation order: type, wording, response options, scale range, anchors, start position, whether a response is required. |
| `stimulus_blocks.csv` | Trial block -> intended expression -> clip file. |

## Reusing it

1. In Qualtrics, create a project from the file `SPARE_perception_survey.qsf`.
2. Upload `gew_wheel.png` to your library and select it as the graphic of the
   eleven heat-map questions (the practice wheel and one per trial). The
   regions are stored in the survey and match this image's pixel frame.
3. Embed each clip where the question text says `[VIDEO: ...]`
   (`stimulus_blocks.csv`). We used unlisted YouTube videos in an embedded
   player, with sound, not autoplaying; participants could replay them.
4. Replace `[CONTACT E-MAIL]`, set `YOUR_COMPLETION_CODE` (end-of-survey page
   and redirect), and adapt the information and consent page to your own
   ethics approval.
5. For a new robot: one block per intended expression, one clip per block,
   everything else unchanged, so that responses are comparable with this
   entry. `code/parse_responses.py` reads a Qualtrics CSV export of this
   survey (three header rows); change its `BLOCKS` list if the block names
   change.

## Flow

1. **Prolific ID** (filled from the study URL) and a reCAPTCHA check.
2. **Information and consent** page.
3. **Instructions and practice.** Participants are told that each clip has
   sound, that 20 emotion families are arranged in a circle, that "the bigger
   the circle and the closer it is to the rim of the wheel, the stronger the
   emotion", that each word stands for a family of related emotions, and to
   choose *None* or *Other* only when no family fits. The practice asks them to
   "choose the most intense version of Joy to continue": the page can be
   submitted only when *Joy_5*, and no other circle, is selected. The selection
   serves as the attention check. As run, the page required *Joy_5* to be among
   the selections but did not block further circles: 95 participants selected
   only *Joy_5* and five selected other circles as well (`attention_check_*` in
   `CODEBOOK.md`). This file enforces *Joy_5* alone.
4. **Ten trial blocks**, one per clip, in random order (block randomiser, all
   ten shown, evenly presented). The order each participant saw was not
   exported. Each block has two pages, and there is no back button:
   - *Page 1.* The clip, then the wheel ("Please rate the emotion in the wheel
     which best describes what you believe the above video is trying to
     portray"): exactly one of 102 regions (20 families x 5 intensities,
     *None*, *Other*), required. Then "Please enter your perceived Valence and
     Arousal level of the emotion above": two sliders, *Valence
     (Negative/Positive)* and *Arousal (Passive/Intense)*, 0-100, starting at
     50, value shown, no snapping, required.
   - *Page 2.* "Using the scale provided, how closely are the words below
     associated with the robot in the previous video?": *Warm, Likeable,
     Trustworthy, Friendly, Alive, Natural, Real, Humanlike*, each a slider
     from 1 (*Not at All*) to 7 (*Totally*), whole numbers, starting at 4,
     required, in that fixed order.
5. **Demographics and end.** Country of residence (list of 195, required),
   year of birth (text, required), gender (*Male*, *Female*, *Other* with a
   text box, required), an optional general comment (not released), and the
   completion code, then a redirect to Prolific.

## Recruitment, as run

Prolific; adults 18 or over, able to take part in English, resident in the United States
or the United Kingdom (the consent excludes participants based in the EU),
with normal or corrected-to-normal vision and hearing and no diagnosis or
self-diagnosis of autism, taking part on their own computer with speakers or
headphones. Payment was GBP 1.50 for an expected 10 minutes (GBP 9 per hour).
The sample size came from an a priori power
analysis for a two-tailed paired comparison (alpha = .05, power = .80,
d_z = .30), which gave about 90 participants; 100 were recruited to allow for
drop-out. The consent page told participants that their de-identified data
would be stored and shared with other researchers in future studies.

## Scoring (as in `code/parse_responses.py`)

- **Recognition**: the selected family matches the intended one, whatever the
  intensity. *None* and *Other* are excluded from the denominator; recognition
  over all responses is also released.
- **Intensity**: 1 = the smallest circle, nearest the centre; 5 = the largest,
  at the rim (the ordering holds in every family).
- **Valence, arousal**: the slider values, 0-100.
- **Sociability** (warm, likeable, trustworthy, friendly) and **animacy**
  (alive, natural, real, humanlike): the mean of the four items, 1-7.

## Source of the wheel

Adapted from the Geneva Emotion Wheel (Sacharin, Schlegel & Scherer, 2012,
Swiss Center for Affective Sciences, University of Geneva), which its authors
make freely available for non-commercial research use with citation.
