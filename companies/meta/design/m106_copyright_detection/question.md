# m106: Image and video copyright detection

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, Research Scientist | level not stated | round system design, 45 minutes (stage not stated) | reported month not stated | mentions 3 | difficulty hard (this bank's rating) | frequency low

**Source:** a reported Meta interview (month not stated). Only a short summary of this question was available, so the full original wording is unknown.

## Problem

Users upload images to a large social platform. Design a machine learning system that decides whether an uploaded image breaks someone's copyright.

You have 45 minutes. This bank expects the answer to cover these parts:

- what the system predicts, and what "violates copyright" means for a machine
- the data, the labels, the model and a simple baseline
- how one upload is checked against protected works at platform scale
- how you measure quality before and after launch
- what happens to the upload once the system has an opinion

The list of parts is this bank's own framing. The source states only the core task, the video variant and the two follow-up areas below.

## Examples

The source gives no example input or output.

The small cases below were made for this bank, and they only fix the expected behavior. R1 is a protected photo and R2 is a protected 10-minute video.

| Case | Upload | Expected result |
|---|---|---|
| 1 | R1, saved again at lower JPEG quality | It matches R1. |
| 2 | R1, posted by the account that owns R1 | It matches R1, and no action is taken. |
| 3 | A different photo of the same landmark as R1 | It does not match R1. |
| 4 | A collage where R1 fills one quarter of the frame | It is a partial match to R1, with the matching region reported. |
| 5 | A 60-second video with 12 seconds copied from R2 | It is a partial match to R2, with both time ranges reported. |
| 6 | A photo that resembles nothing in the reference set | There is no match, and the post goes out normally. |

## Constraints

| Item | Reported value |
|---|---|
| Round length | 45 minutes |
| Upload volume | not stated |
| Size of the reference set | not stated |
| Latency target | not stated |
| Precision or recall target | not stated |

Ask about these values first. The Assumptions section gives the numbers that this bank uses.

## Variants

1. **Image version:** The input is one uploaded image, and the system decides whether it violates copyright. This is the main prompt.
2. **Video version:** The input is a video, and the task is duplicate detection against a reference set. The source text stops in the middle of this sentence, so any further detail of this variant is unknown.

## Follow-ups

The source names two follow-up areas and treats them as the hardest part of the question:

1. **Adversarial changes:** How does the system hold up when a user edits the content on purpose to avoid detection?
2. **Partial violations:** What happens when only part of the upload is protected, or when only part of a protected work is used?

The questions below were added by this bank as likely probes:

3. How do you handle a protected work that is registered after copies are already on the platform?
4. How do you replace the embedding model without breaking the index?
5. How do you treat licensed use, the owner's own posts, and possible fair use?
6. How do you estimate recall when true matches are rare?
7. How do you stop a dishonest claimant from registering content that they do not own?

## Assumptions

The prompt leaves the points below open. Every choice is ours.

1. **Meaning of a violation:** The model predicts whether an upload copies a registered work. A separate rule layer decides whether the copy is allowed. The system does not make a legal ruling.
2. **Scope of protection:** Only works in the reference set can be detected. The system does not guess that an unknown image is protected.
3. **Upload volume:** Users upload 500 million images and 50 million videos per day. An average video lasts 30 seconds.
4. **Peak load:** Peak traffic is 3 times the daily average.
5. **Reference set:** It holds 100 million images and 5 million videos. An average reference video lasts 10 minutes.
6. **Match rate:** About 0.5% of uploads contain a registered work. This includes allowed copies.
7. **Image latency:** The image check finishes within 1 second at p95, before the post is widely distributed.
8. **Video latency:** The video check runs asynchronously and finishes within 2 minutes at p95 for a typical short video.
9. **Quality target:** Automatic action needs a precision of at least 99.5% on matches. The recall target is 90% at that precision.
10. **Partial match floor:** Automatic action needs a copied region of at least 10% of the upload's area, or a copied clip of at least 5 seconds. Smaller matches can go to review.
11. **Video variant:** The truncated text is read as finding full or partial copies of reference videos, with the matching time ranges.
12. **Audio:** Music matching is a separate system. Its result can enter this one as an extra signal.
13. **Style and likeness:** Copied artistic style, trademarks and a person's likeness are out of scope.
14. **Appeals:** An uploader can dispute every action, and a trained person decides the dispute.
