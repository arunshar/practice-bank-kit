# m101: Detect harmful content and weapon sales

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, Research Scientist | level not stated | round onsite system design, 45 minutes | reported Aug 2026, Oct 2026 and Nov 2026 | mentions 6 | difficulty hard | frequency medium

**Source:** a reported Meta interview (Aug 2026, Oct 2026 and Nov 2026).

## Problem

Design a machine learning system that finds policy-breaking posts and ads on a very large social platform. The lead example is content that offers weapons for sale.

The platform will act on the output, for example by removing a post or rejecting an ad. The system must therefore be precise enough to act on, and it must rarely punish creators who did nothing wrong.

Your design should cover these parts:

- The system reads the text and the images of a post or an ad and scores it for harm.
- The scores map to written policies, and each policy leads to an action.
- Training uses a small set of careful human labels and a much larger set of weak labels.
- An active learning loop decides which items people should label next.
- Uncertain items go to human review in a sensible order, and the reviewers' decisions return to the system.
- Metrics show the balance between precision and recall for each policy.

## Examples

The source names two example targets, and it gives no sample input or output:

- ads that sell weapons
- harmful ads in general

The cases below were made for this bank. They only fix the expected behavior under the assumed policy.

| Item | Expected result |
|---|---|
| A post shows a handgun with a price and "message me to buy". | The system removes it when confidence is high. |
| A news article shows the same handgun in a crime report. | The post stays up, because nothing is for sale. |
| A post sells a toy water gun for a child. | The post stays up. |
| A post says "selling my camping gear, ask about the special item" beside a partly hidden rifle. | The post goes to human review. |
| A new advertiser submits an ad for rifle parts with a link to a shop. | The ad does not run until a decision is made. |

## Constraints

| Item | Reported value |
|---|---|
| Content types | posts and ads |
| Inputs | text and images |
| Precision | high enough to support enforcement |
| False positives | as few as possible, because they hurt creators |
| Scale | very large, with no number given |
| Share of content that breaks policy | not given |
| Latency | not given |
| Session length | 45 minutes |

## Variants

1. **Harmful content in general:** One system covers several policies. The output can be a single harmful or safe label, or one score per policy.
2. **Weapon sales in posts:** The target is an offer to sell, so a picture of a weapon is not enough evidence.
3. **Harmful ads:** The system also reads signals about the advertiser. The source names account history, payment and account age.

A related report describes an ads system for a sensitive category with a focus on data collection. The bank keeps it as m111, and it may be the same prompt.

## Follow-ups

1. How do you handle noise in the labels?
2. How do you handle policies with subtle distinctions and exceptions?
3. What do you do when two reviewers disagree?
4. Why should thresholds differ between policies, for example hate speech and spam?
5. How do you measure policy drift? The source suggests an answer of three sentences.
6. How do you build a weak supervision pipeline from rules to a calibrated model?
7. How does the active learning loop choose items, and how are reviewers assigned?
8. How do you order the review queue and use model confidence for routing?
9. Can you answer ML fundamentals questions during the design? In one reported loop the interviewer accepted a standard design and mixed such questions in throughout.

## Assumptions

The prompt leaves the points below open. Each choice is ours, and none is a Meta figure.

1. **Volume:** The platform receives 1 billion new posts and 10 million new or edited ads per day.
2. **Peak load:** Peak traffic is 3 times the daily average.
3. **Prevalence:** Weapon sales make up 0.01% of posts, which is 1 in 10,000.
4. **Policy:** Offers to sell firearms, firearm parts or ammunition are banned in both posts and ads. News, sport, history and toys are allowed.
5. **Latency for posts:** A post is published first. A fast check finishes within 200 ms, and the full score arrives within 10 seconds at p95.
6. **Latency for ads:** An ad stays on hold until it has a decision. Most ads get one within minutes.
7. **Precision target:** Automatic removal for weapon sales needs at least 95% precision on audited removals.
8. **Review capacity:** The review band for this policy holds 100,000 items per day, and one decision takes 60 seconds.
9. **Actions:** The choices are allow, reduce distribution, send to review, remove or reject. Account penalties need repeated confirmed violations.
10. **Appeals:** Every creator and advertiser can appeal, and a person decides the appeal.
11. **Modalities:** The first version covers text, images and text inside images. Video uses sampled frames later.
12. **Out of scope:** Private encrypted messages, legal reporting to authorities and ad ranking are left out.
