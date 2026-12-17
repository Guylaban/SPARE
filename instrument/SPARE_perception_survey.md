# SPARE perception survey: platform-independent version

This document gives every screen of the SPARE perception survey, in order, with its exact wording, response format and settings, so that the survey can be rebuilt in any platform (for example LimeSurvey, Gorilla, PsychoPy, jsPsych or on paper). It is generated from `SPARE_perception_survey.qsf`, the importable Qualtrics version in the same folder. Text in square brackets is a placeholder to fill in. To keep new data comparable with SPARE's, keep the wording, the response scales, their start positions and the order of the screens unchanged, and show one clip per intended expression.

## General settings

- One session, on the participant's own computer, with speakers or headphones.
- Participants cannot go back to a previous page.
- All responses are required, except the optional comment at the end.
- The participant's recruitment-platform ID is recorded (on Prolific, passed in the study URL as `PROLIFIC_PID`), and a bot check (reCAPTCHA) is shown before the survey starts.

## Screen 1. Information and consent

**Key Information for Online Analysis of Robotic Expressions**

**What Am I Being Asked To Do?**

You are being asked to be a volunteer in a research study.  This page will give you key information to help you decide if you would like to participate.  Your participation is voluntary. Please feel free to email any questions you may have about the research to \[CONTACT E-MAIL\].

**What Is This Study About and What Procedures Will You be Asked to Follow?**

In this study we are asking about participants to analyze video recordings. Participants will choose the emotion they believe the recording is trying to display and then answer some brief questions. The session will take about 15 minutes to complete.

**Are There Any Risks or Discomforts you Might Experience by Being in this Study?    **

There are no risks associated with this study beyond that which occur in daily use of a computer, watching harmless videos or listening to audio.

**Do You Have to Take Part in the This Study?**

It is fully your decision if you wish to be in this study or not.  If you choose not to participate, or choose to participate and later determine you no longer wish to, you will not lose any rights, services, or benefits as a result of your withdrawal.  The study is completely voluntary.

**CONSENT DOCUMENT FOR ENROLLING ADULT PARTICIPANTS IN A RESEARCH STUDY**

Protocol and Consent Title: Online Analysis of Low-DF Robot Expressions

**Purpose:   **

The purpose of this study is to understand how people perceive different movement designs and expressions from social robots

**Exclusion/Inclusion Criteria:**

Participants must be over 18 years old and speak English. Participants based in the EU are excluded from the study.

**  **

**Procedures**:

Each participant will complete the same task involving watching video samples and rating the sample on an emotion scale. You will use your own computer and speakers or headphones. This recording will take place in your own location, at whichever time you choose. You will rate 10 short videos (under 10 seconds each) and it must be completed in a single session of about 15 minutes.

**Risks or Discomforts:**

The risks involved are no greater than those involved in daily activities involving using a computer for watching harmless videos.

**Benefits:**

You are not likely to benefit in any way from joining this study. We hope that what we learn will help guide the future direction of human-robot interaction.

**Compensation to You:  **

Participants will be compensated GBP 1.50.

**Storing and Sharing your Information:**

Your participation in this study is gratefully acknowledged.  It is possible that your information/data will be enormously valuable for other research purposes.  By signing below, you consent for your  de-identified information/data to be stored by the researcher and to be shared with other researchers in future studies.  If you agree to allow such future sharing and use, your identity will be completely separated from your information/data.  Future researchers will not have a way to identify you.  Any future research must be approved by an ethics committee before being undertaken

**Confidentiality:**

The following procedures will be followed to keep your personal information confidential in this study:  We will comply with any applicable laws and regulations regarding confidentiality.  To protect your privacy, your records will be kept under a code number rather than by name.  Your records will be kept in locked files and unless you give specific consent otherwise, only study staff will be allowed to look at them.  Your name and any other fact that might point to you will not appear when results of this study are presented or published.

**  **

**Costs to You:**

There are no costs to you, other than your time, for being in this study.

**Questions about Your Rights as a Research Participant:**

Your participation in this study is voluntary. You do not have to be in this study if you don't want to be. You have the right to change your mind and leave the study at any time without giving any reason and without penalty. Any new information that may make you change your mind about being in this study will be given to you. You do not waive any of your legal rights by signing this consent form.

If you have any questions about your rights as a research participant, you may contact us at \[CONTACT E-MAIL\].

By completing the online survey, you indicate your consent to be in the study

## Screen 2. Instructions and practice item

You will be presented with 10 video clips each about 10 seconds long. For each sample, you will select the emotion you believe the sample is attempting to show. All videos have audio , make sure you have headphones or speakers on throughout the experiment.

For each sample 20 different emotions are arranged in a circle with clickable regions. Each emotion has different ratings of intensity, represented by the size of the circle. The bigger the circle and the closer it is to the rim of the wheel, the stronger the emotion displayed by the audio.  Afterwards, you will select how "positive (valence)"  you believe the emotion is, and how "intense (arousal)" you believe the emotion is. Finally, you will answer some questions about how the robot made you feel.

Please note that the words provided often represent a large "emotion family" and may thus refer to a whole range of similar emotions. Thus, the Anger family also covers emotions such as rage, annoyance, indignation, irritation, etc. Different intensities often correspond to different members of an emotion family. Thus, irritation can be considered a less intense emotion belonging to the Anger family and anxiety a less intense emotion belonging to the Fear family.

While it is possible to select None or Other, try to select one of the provided 20 emotions whenever possible.

Select only one circle for each question. In the example below choose the most intense version of Joy to continue (This may take a few seconds to process).

**Practice item.** The response wheel (below) is shown. The page can be submitted only when the most intense *Joy* circle (Joy, intensity 5) is selected and no other circle is. The selection is recorded and serves as an attention check. As run, the page required *Joy_5* to be among the selections but did not block further circles: 95 participants selected only *Joy_5* and five selected other circles as well (`attention_check_*` in `CODEBOOK.md`). This file enforces *Joy_5* alone.

![Response wheel](gew_wheel.png)

## Screens 3 to 12. One block per clip, in random order

All ten blocks are shown to every participant, in a random order (balanced across participants). Each block has two pages.

### Page 1

1. **The clip**, in an embedded video player, with sound, not playing automatically; it can be replayed.

2. **Please rate the emotion in the wheel which best describes what you believe the above video is trying to portray**  
   The response wheel: 20 emotion families arranged in a circle, each at five intensities drawn as circles that grow towards the rim (1 = smallest, nearest the centre; 5 = largest, at the rim), plus *None* and *Other* in the centre. Exactly one circle (or *None*, or *Other*) must be selected.

3. **Please enter your perceived Valence and Arousal level of the emotion above**  
   Two horizontal sliders:

   - *Valence (Negative/Positive)*
   - *Arousal (Passive/Intense)*

   Range 0 to 100, starting at 50, whole numbers, the current value shown; both required.

### Page 2

4. **Using the scale provided, how closely are the words below associated with the robot in the previous video?**  
   One slider per word, in this order:

   - Warm
   - Likeable
   - Trustworthy
   - Friendly
   - Alive
   - Natural
   - Real
   - Humanlike

   Range 1 (*Not at All*) to 7 (*Totally*), whole numbers, starting at 4; all required.

### Clips

| Block | Intended expression | Clip file |
|---|---|---|
| Shame | Shyness | `data/stimuli/Shyness.mp4` |
| Joy | Joy | `data/stimuli/Joy.mp4` |
| Fear | Fear | `data/stimuli/Fear.mp4` |
| Amusement | Amusement | `data/stimuli/Amusement.mp4` |
| Disgust | Disgust | `data/stimuli/Disgust.mp4` |
| Anger | Anger | `data/stimuli/Anger.mp4` |
| Sadness | Sadness | `data/stimuli/Sadness.mp4` |
| Love | Love | `data/stimuli/Love.mp4` |
| Pleasure | Pleasure | `data/stimuli/Pleasure.mp4` |
| Interest | Interest | `data/stimuli/Interest.mp4` |

## Screen 13. About you, and the end

- **In which country do you currently reside?** Drop-down list of 195 countries (see the end of this document); required.
- **What is your year of birth?** Free text; required.
- **To which gender do you most identify?** One of: Male, Female, Other (with a text box); required.
- **Do you have any general comments about the experiment? What was your opinion on the robot? Were the emotions easy to recognize?** Free text; optional.
- **End page:** The completion code is: YOUR_COMPLETION_CODE. Enter this code below and in Prolific to complete the study. The next page will redirect you to the completion link.

## Scoring

- **Recognition**: the selected family matches the intended one, whatever the intensity; *None* and *Other* are excluded from the denominator.
- **Intensity**: 1 to 5, from the smallest circle (centre) to the largest (rim).
- **Valence, arousal**: the slider values, 0 to 100.
- **Sociability**: mean of warm, likeable, trustworthy and friendly; **animacy**: mean of alive, natural, real and humanlike (each 1 to 7).

To add responses to SPARE, record one row per participant and clip with the columns of `data/responses/trials.csv` (see `CODEBOOK.md`, section 2).

## Appendix: countries in the drop-down list

Afghanistan, Albania, Algeria, Andorra, Angola, Antigua and Barbuda, Argentina, Armenia, Australia, Austria, Azerbaijan, Bahamas, Bahrain, Bangladesh, Barbados, Belarus, Belgium, Belize, Benin, Bhutan, Bolivia, Bosnia and Herzegovina, Botswana, Brazil, Brunei Darussalam, Bulgaria, Burkina Faso, Burundi, Cambodia, Cameroon, Canada, Cape Verde, Central African Republic, Chad, Chile, China, Colombia, Comoros, Congo, Republic of the..., Costa Rica, Côte d'Ivoire, Croatia, Cuba, Cyprus, Czech Republic, Democratic People's Republic of Korea, Democratic Republic of the Congo, Denmark, Djibouti, Dominica, Dominican Republic, Ecuador, Egypt, El Salvador, Equatorial Guinea, Eritrea, Estonia, Ethiopia, Fiji, Finland, France, Gabon, Gambia, Georgia, Germany, Ghana, Greece, Grenada, Guatemala, Guinea, Guinea-Bissau, Guyana, Haiti, Honduras, Hong Kong (S.A.R.), Hungary, Iceland, India, Indonesia, Iran, Islamic Republic of..., Iraq, Ireland, Israel, Italy, Jamaica, Japan, Jordan, Kazakhstan, Kenya, Kiribati, Kuwait, Kyrgyzstan, Lao People's Democratic Republic, Latvia, Lebanon, Lesotho, Liberia, Libyan Arab Jamahiriya, Liechtenstein, Lithuania, Luxembourg, Madagascar, Malawi, Malaysia, Maldives, Mali, Malta, Marshall Islands, Mauritania, Mauritius, Mexico, Micronesia, Federated States of..., Monaco, Mongolia, Montenegro, Morocco, Mozambique, Myanmar, Namibia, Nauru, Nepal, Netherlands, New Zealand, Nicaragua, Niger, Nigeria, North Korea, Norway, Oman, Pakistan, Palau, Panama, Papua New Guinea, Paraguay, Peru, Philippines, Poland, Portugal, Qatar, Republic of Korea, Republic of Moldova, Romania, Russian Federation, Rwanda, Saint Kitts and Nevis, Saint Lucia, Saint Vincent and the Grenadines, Samoa, San Marino, Sao Tome and Principe, Saudi Arabia, Senegal, Serbia, Seychelles, Sierra Leone, Singapore, Slovakia, Slovenia, Solomon Islands, Somalia, South Africa, South Korea, Spain, Sri Lanka, Sudan, Suriname, Swaziland, Sweden, Switzerland, Syrian Arab Republic, Tajikistan, Thailand, The former Yugoslav Republic of Macedonia, Timor-Leste, Togo, Tonga, Trinidad and Tobago, Tunisia, Turkey, Turkmenistan, Tuvalu, Uganda, Ukraine, United Arab Emirates, United Kingdom of Great Britain and Northern Ireland, United Republic of Tanzania, United States of America, Uruguay, Uzbekistan, Vanuatu, Venezuela, Bolivarian Republic of..., Viet Nam, Yemen, Zambia, Zimbabwe.
