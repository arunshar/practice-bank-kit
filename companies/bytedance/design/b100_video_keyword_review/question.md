# b100: Score batches of videos against keywords

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round onsite system design (60 min) | reported Jul 2026 | mentions 2 | difficulty medium | source: a reported ByteDance interview (Jul 2026)

## Problem

Design a backend module that measures how strongly a batch of uploaded videos relates to a batch of keywords.

A user creates a submission. The submission contains a list of videos and a list of keywords, and both lists are large. The service scores the relevance of each video to the keyword set and shows the results to the user.

The service must support these behaviors:

1. A user can submit a large batch of videos together with a large batch of keywords.
2. The service evaluates how each video is associated with the keywords and returns relevance scores.
3. A user can change a submission after sending it. The service must keep every earlier version, and an update must never overwrite old data.
4. An upload can stop partway, and the user can resume it later without starting again.

The interviewer expects a schema as well as a system design. The coding interface may have no drawing canvas, so be ready to describe tables, relationships and data flow in typed text.

The original prompt was longer and tied to a product. The report kept only the requirements above.

## Examples

The sources show no example. The data below was written for this bank to show the shape of the input and output, and every score in it is made up.

```
Version 1
  videos:   A, B, C
  keywords: "street food", "night market", "guitar lesson", "hiking"

  output, one row per video:
    A: overall 0.88, matches "street food" 0.93, "night market" 0.83
    B: overall 0.91, matches "guitar lesson" 0.91
    C: overall 0.07, no strong match

Version 2, made by editing version 1
  videos:   A, B, D            (C was removed and D was added)
  keywords: "street food", "night market", "guitar lesson", "camping"
                               ("hiking" was removed and "camping" was added)

Version 1 and its scores must still be readable after version 2 is published.
```

## Constraints

- One submission can hold more than 50 videos.
- One submission can hold more than 1,000 keywords.
- Old versions stay intact after an update.
- An interrupted upload can continue later.
- The sources give no target for latency, traffic, accuracy or video length. The Assumptions section states a choice for each.

## Variants

The sources show no variant. These practice variants were written for this bank and were not reported:

1. **Smaller scale:** The service has 100 submissions per day and one engineer. State which parts of the design you would remove.
2. **Live editing:** The user changes one keyword at a time and wants new scores within two seconds.
3. **Shared keyword set:** One keyword set of 100,000 terms is used by many submissions.
4. **Generated videos:** The videos come from a video generation model, and the keywords describe what each video was supposed to show.

## Follow-ups

The source lists these as the main design decisions:

1. What data model covers submissions, submission versions, video assets, keyword sets, evaluation jobs and the results of each version?
2. Should the system score every pair of video and keyword at once, or should an index or embedding retrieval reduce the pairs first?
3. How is the state of a resumable upload stored, and how are incomplete batches kept apart from active versions?
4. How are results recomputed when only some videos or keywords change?

These extra probes were written for this bank and were not reported:

5. Two browser tabs edit the same submission. What happens?
6. Version 5 finishes scoring before version 4. Which version is active?
7. A new scoring model is released. What happens to the results of old versions?
8. One video out of 50 cannot be decoded. Does the version fail?
9. A user asks for a video to be deleted, but an old version still refers to it. What do you do?

## Assumptions

1. **Meaning of the score:** The service returns a score for each video and keyword pair, and an overall score for each video against the whole set. Both scores lie between 0 and 1.
2. **Batch size:** A typical submission has 50 videos and 1,000 keywords. The hard limits are 200 videos and 5,000 keywords.
3. **Traffic:** The service receives 10,000 new submissions and 20,000 edits per day. The peak rate is five times the average.
4. **Edit size:** A typical edit replaces 5 videos and 50 keywords.
5. **Video size:** An average video lasts 60 seconds and takes 20 MB. The hard limits are 10 minutes and 2 GB.
6. **Latency:** Scoring is asynchronous. The p95 target is 10 minutes after submit for a new submission and 2 minutes for a typical edit.
7. **Accuracy:** The service helps a person to review matches, so ranking quality and calibrated scores matter more than one accuracy number. The target is a candidate recall of at least 95% against human labels.
8. **Update meaning:** An edit creates a complete new version. The old version stays read-only.
9. **Active version:** The active version is the newest version whose results are published. The previous active version stays visible while the new one is being scored.
10. **Incomplete uploads:** An unfinished batch is a draft. A draft becomes a version only after every file in it is uploaded and verified.
11. **Draft lifetime:** An untouched draft expires after 7 days.
12. **Ownership:** One user or team owns a submission, and assets are never shared between owners.
13. **Languages:** Keywords and speech can be in several languages.
14. **Retention:** Versions, manifests and results are kept until the owner deletes the submission. A valid deletion request also removes the video bytes and everything derived from them.
