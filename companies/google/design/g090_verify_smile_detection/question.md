# g090: Verify a smile-detection feature for launch (Google Photos scenario)

**Metadata:** kind ml-system-design, topic evaluation and experiment design, roles SWE (useful for Research Scientist and MLE prep), level targeted L5 and down-leveled to L4, round technical phone screen asked in a behavioral style, reported Jul to Sep 2026, mentions 1.

**Source:** a reported Google interview (Sep 2026).

## Problem

You work on the Google Photos team, and you own a feature that finds smiling faces in a user's photos. The interviewer asks a short question: how would you check that the smile detection is correct?

The question sounds behavioral, but a strong answer is a launch-readiness plan for an ML classifier. The interviewer expects the candidate to cover these points:

1. Define what "correct" means for smile detection, including the unit being judged and the cases that are genuinely ambiguous.
2. Build an offline evaluation dataset that people can trust, with clear labeling rules and good coverage.
3. Pick metrics, and explain how to balance false negatives (missed smiles) against false positives (non-smiles marked as smiles).
4. Measure quality across demographic groups, capture conditions and photo types, and not only on the overall average.
5. Check quality both before launch and after launch.
6. Explain what to do when the model performs badly in particular scenarios.

## Examples as data

The record gives no numeric examples. The following illustrative cases make the problem concrete, and they are not from the report.

| Photo | Faces | Ground truth | Model output | Outcome |
|---|---|---|---|---|
| Birthday party, bright indoor light | 5 | 3 smiling, 2 neutral | 3 smiling, 1 neutral, 1 smiling | 3 TP, 1 FP, 1 TN |
| Hiking selfie, strong backlight | 1 | smiling | not smiling | 1 FN |
| Group photo, one face 20 pixels wide | 12 | 7 smiling | 6 smiling (small face missed) | 6 TP, 1 FN |
| Person with a face mask | 1 | ambiguous (mouth hidden) | smiling | excluded or labeled "unknown" |
| Drawing of a smiley face | 0 real faces | no person | smiling | FP if counted, so define scope |

## Variants

1. A related behavioral-round prompt asks how you would test a newly built image-detection app before launch. The same plan applies with a general detection target in place of smiles.

## Follow-ups

The record lists no separate follow-up questions, and it gives no hint or solution. The interviewer's six expansion points act as the follow-ups, and a practice session should expect these probes:

1. What exactly counts as a smile, and who decides on ambiguous faces?
2. How do you build and label the evaluation set, and how do you know the labels are good?
3. Which metric would you report, and which error matters more for this product?
4. How do you check that the model works equally well for different skin tones, ages and genders?
5. How would you run the launch, and what do you watch after launch?
6. The model does poorly on dark, backlit photos. What do you do?

## Assumptions

**Assumptions:**

1. The feature labels each detected face as smiling or not smiling. Photos then get a derived label ("has a smiling person") that powers search ("smiling photos") and best-shot selection in a burst.
2. A separate, already-launched face detector supplies face boxes. Smile detection is judged per face, and face-detection misses are tracked separately.
3. The model runs on Google servers in batch after upload, with an on-device version as a later option. Per-photo latency is not user-facing, so throughput and cost matter more.
4. Precision matters more than recall for the first launch. A wrong "smiling" result in search or best-shot picks is visible and annoying, while a missed smile is mostly invisible.
5. Labelers may see consented, internal or licensed photos only. User photos are never used for labeling without explicit consent, so live quality signals come from aggregate, privacy-safe feedback.
6. Perceived demographic attributes for fairness slicing come from rater annotation under an approved protocol on the evaluation set only. The production system never infers or stores such attributes.
7. Ambiguous faces (masks, half-smiles, extreme profile, heavy blur) get an explicit "unsure" label and are reported separately. They are not forced into either class.
8. The launch bar is a precision of at least 0.95 at a recall of at least 0.80 overall, with no slice more than 5 points of precision below the overall value. These numbers are a stated choice for the exercise.
