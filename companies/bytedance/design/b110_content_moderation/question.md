# b110: Content moderation for short video, live and shopping

**Metadata:** kind ml-system-design | topic ML system design | roles SWE, MLE | level untagged | round onsite system design, 60 minutes | reported Aug 2026 | mentions 5

**Source:** a reported ByteDance interview (Aug 2026). The reported difficulty is hard.

## Problem

A large platform hosts short videos, live streams and a shopping section with product listings. Users send in a very high volume of video, images and text. Design the end-to-end system that decides whether each item may be shown.

The system must support this behavior:

1. **Check before publishing:** Every new item is checked before other users can see it. The input can be video, images, text, or a mix of them.
2. **Return the outcome:** The publishing service receives the decision and acts on it.
3. **Involve people:** Items that look like violations but are not certain go to a queue for human reviewers. The human decision also returns to the publishing service.
4. **Serve several models:** The platform runs models for vision, for text from speech, for text found in frames (OCR), and for written text.
5. **Prepare features:** A feature pipeline samples frames and computes embeddings for the models.
6. **Keep learning:** An offline loop retrains the models from new labels.
7. **Scan twice:** A short video gets a fast first decision. The whole video is then scanned again within minutes.
8. **Survive failures:** Messages between stages can arrive more than once, and the result must still be correct.
9. **Replay the past:** When a rule changes, the platform can run old content through the new rule.
10. **Keep a record:** Every decision is written to an audit log.

The interviewer will choose at least three of these four areas and go deep on them: the functions, the ML infrastructure, the scale, and the reliability.

## Examples

The source gives no example. The cases below were written for this bank, and they only make the requirements concrete.

| Case | Input | Required result |
|---|---|---|
| Clean short video | A 30-second cooking clip with a harmless caption | The clip is published in under one second, and the full scan later agrees. |
| Short violation | A 30-second clip that shows a banned item for 2 seconds near the end | The full scan catches the item within minutes, even if the first check missed it. |
| Unclear case | A clip where a word may be a slur or may be quoted in a news report | A person decides, and the publishing service receives that decision. |
| Rule change | A product type becomes banned today, and 30 days of old listings exist | Old listings are checked under the new rule, and new uploads are not slowed. |
| Repeated message | The same "video uploaded" event is delivered twice | The video has one effective decision, and the creator is penalized at most once. |

## Constraints

- **Volume:** The platform receives more than 100M uploads per day.
- **Fast decision:** A short video gets its first decision in under one second.
- **Full scan:** The complete video is scanned again within minutes.
- **Delivery:** Each stage receives every message at least once, so duplicates are possible.
- **Replay:** Past content can be processed again after a rule change.
- **Audit:** Every decision is recorded.
- **Time:** The round lasts 60 minutes.

## Variants

1. **ML inference version:** The interviewer concentrates on how the models are served, including batching, GPU use, latency and model versions.
2. **Feature pipeline version:** The interviewer concentrates on frame sampling, embeddings, feature storage, and agreement between training and serving.
3. **Job scheduler version:** The interviewer concentrates on how moderation work is queued, ordered and retried.
4. **Review queue version:** The interviewer concentrates on the order in which human reviewers see items.
5. **Shopping version:** The content is product listings and sellers. The interviewer often asks for fraud features that come from a graph of buyers, sellers and items.
6. **Live version:** A live stream has no finished file, and it cannot wait for a decision of about one second on each piece. Design a path that acts while the stream runs, and explain how to undo an action that a later decision reverses.

## Follow-ups

1. Design a job scheduler on top of this pipeline for content that must be moderated often, such as trending videos that are scored again. Cover the priority queue, the worker pool and at-least-once delivery.
2. Which decisions are synchronous, and which are asynchronous?
3. How do you replay old content under a new rule without disturbing live traffic?
4. Why should a cheap filter run before an expensive model?
5. How do you undo an enforcement action when a later verdict reverses it?

Follow-ups 2 to 5 restate discussion points from the source as questions.

## Assumptions

1. **Focus areas:** The interviewer picks at least three areas. The answer covers all four, and it goes deepest on ML serving, scale and reliability.
2. **Upload mix:** The source does not split the 100M uploads by type. The capacity plan treats all of them as short videos, because this is the most expensive case.
3. **Video length:** An average short video lasts 30 seconds and takes about 10 MB.
4. **Peak:** The daily average is about 1,157 uploads per second. The plan uses a peak of 5,000 per second, which is a little more than four times the average.
5. **Start of the clock:** The one-second clock starts when the creator presses publish and the last chunk is stored. Work can start earlier, while chunks arrive.
6. **Latency target:** "Under one second" means a 99th percentile below 1,000 ms for the automatic decision. Human review is outside this target.
7. **Meaning of "within minutes":** The full scan finishes within 5 minutes for 99% of videos.
8. **Quality targets:** The source gives no precision or recall target. The answer uses a precision of at least 98% for automatic removal, and it maximizes recall at the review budget. The policy team must confirm the target for each rule.
9. **Violation rate:** About 1% of uploads break a rule. This number is a planning assumption.
10. **Review capacity:** The source gives no team size. The answer uses 45 seconds per item and 6.5 working hours per day, and it derives the staff that a queue size needs.
11. **Slow or missing decision:** An undecided item stays visible only to its creator. The system never publishes because of a timeout.
12. **Live traffic:** The plan uses 300,000 streams at the same time. The action target for severe content is 10 seconds.
13. **Retention:** Evidence frames stay for 30 days, embeddings for 180 days, and decision records for 2 years. The legal team must confirm these periods.
14. **Regions:** Content and reviewer access stay in the region that the law or the business requires.
15. **Policy text:** A policy team writes the rules. The system stores and runs them, and it does not decide what they should be.
16. **Out of scope:** Video transcoding, the recommendation model, and payment processing are named as neighbors and are not designed.
