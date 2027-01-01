# m106: Image and video copyright detection

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, Research Scientist | level E5 in one report, not stated in the others | round onsite system design, 45 minutes | reported Jan 2026, Apr 2026 and Nov 2026 | mentions 3 | difficulty hard | frequency low

**Source:** a reported Meta interview (Jan 2026, Apr 2026 and Nov 2026). The full question page was available.

## Problem

Users upload images to a large social platform. The platform keeps a registry of copyrighted images. Design a machine learning system that decides whether an uploaded image infringes any image in the registry.

The source also names three operating needs:

- The registry changes over time, so the design needs a way to update it.
- Uncertain cases go to human reviewers, based on the confidence of the model.
- Thresholds are set per region. The source does not say whether a region is a country or a part of the image, so ask.

You have 45 minutes. This bank expects the answer to cover these parts:

- what the system predicts, and what "violates copyright" means for a machine
- the data, the labels, the model and a simple baseline
- how one upload is checked against protected works at platform scale
- how you measure quality before and after launch
- what happens to the upload once the system has an opinion

The list of parts is this bank's own framing.

**How the round runs:** The source says that the second half of the round is about adversarial edits. A candidate who spends all the time on the basic pipeline does not reach the part that matters most. Start by agreeing on which copies count: exact, transformed, partial and re-captured.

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
| 7 | A phone photo of a screen that shows R1 | It matches R1, with the screen area reported. |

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
2. **Video version (reported):** Users now upload videos, and the registry contains protected videos. Decide whether an upload repeats any registered content. The two videos can differ a lot in length, and this is the hard part. For example, an upload of a few seconds can match one scene of a full film. One candidate had never worked on media retrieval and had to improvise here, so prepare a concrete answer.

## Follow-ups

The source reports the first six. They test two things, which are deliberate edits and partial copies.

1. How do you adapt the vision-language model (VLM) to this task with fine-tuning?
2. A user uploads a 3 by 3 collage, and only one of its nine cells infringes. What happens?
3. What if someone places text over the image to fool the model?
4. The original is protected, and the user uploads a photo of it taken with a phone. What happens?
5. An uploaded video may be far shorter or longer than the registered one. How do you match the two?
6. Can you do this with one model? In one report, the candidate proposed a segmentation model plus a similarity model, and the interviewer kept asking for a single model.

The questions below were added by this bank as likely probes:

7. How do you handle a protected work that is registered after copies are already on the platform?
8. How do you replace the embedding model without breaking the index?
9. How do you treat licensed use, the owner's own posts, and possible fair use?
10. How do you estimate recall when true matches are rare?
11. How do you stop a dishonest claimant from registering content that they do not own?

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
11. **Video variant:** The system finds full and partial copies of reference videos, and it reports the matching time ranges.
12. **Audio:** Music matching is a separate system. Its result can enter this one as an extra signal.
13. **Style and likeness:** Copied artistic style, trademarks and a person's likeness are out of scope.
14. **Appeals:** An uploader can dispute every action, and a trained person decides the dispute.
