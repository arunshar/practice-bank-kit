# m108: Rank notifications from several sources

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, Research Scientist | level not stated | round system design, 45 minutes (stage not stated) | reported month not stated | mentions 2 | difficulty medium (bank estimate, because the source gives none) | frequency low

**Source:** a reported Meta interview (month not stated). The source holds only a short summary, so the details below that go beyond it are marked as bank additions.

## Problem

One app produces notifications for very different reasons. A friend comments on a photo, an advertiser wants to promote an offer, and the app itself has something to tell the user. All of these compete for the attention of the same person.

Design a machine learning system that ranks these notifications against each other under one shared objective. Your design must cover three areas in depth:

- **Several goals at once:** Say how the ranking combines goals that can conflict.
- **Frequency caps:** Say how you limit the number of notifications that a user receives.
- **Comparable values:** Say how a friend comment, an ad and a system message get scores that can be compared fairly.

## Examples

The source shows no example. The cases below were made for this bank, and they only fix the expected behavior.

A user has room for one more push today. These candidates are waiting:

| Candidate | Source | What it says |
|---|---|---|
| A | friend | A close friend commented on the user's photo. |
| B | ad | A shop that the user follows has a sale. |
| C | system | The app suggests that the user complete their profile. |
| D | system | The user just asked for a login code. |

| Case | Situation | Expected result |
|---|---|---|
| 1 | All four candidates are waiting. | D is sent at once and does not compete. A, B and C compete for the one remaining place. |
| 2 | D is absent, and none of the others is worth an interruption. | Nothing is pushed, and the place stays unused. |
| 3 | The ad team changes its score from a 0 to 1 range to a 0 to 100 range. | The final order does not change. |
| 4 | The user never agreed to promotional push messages. | B is never pushed, whatever its value is. |
| 5 | Two candidates are approved at the same moment on two servers. | At most one takes the last place. |

## Constraints

- The sources named in the report are friend activity, ads and system events.
- One objective must cover all sources.
- The source gives no traffic, latency target, objective or cap value. Agree on them with the interviewer.
- The round lasts 45 minutes.

## Variants

The source reports no variants.

## Follow-ups

The source lists no separate follow-up questions. It names three deep-dive subjects:

1. How do you rank with several objectives?
2. How do you design the frequency cap?
3. How do you normalize value across sources?

The source also tags the question with recommendation, ranking and calibration, so expect a question on calibrated predictions.

The next questions were written for this bank as extra practice. They were not reported.

4. How do you know that a notification caused a visit that would not have happened anyway?
5. A good candidate arrives at 9 a.m. and one place is left for the day. Do you send it or wait?
6. How do you add a fourth source that has no history?
7. The ads team asks for a higher weight to meet a revenue goal. How do you decide?
8. Opens rise by 3% in an experiment, and more users turn push off. Do you launch?
9. How do you rank for a new user?

## Assumptions

- **Scale:** The bank assumes 500 million reachable users per day and 40 candidates per user per day.
- **Surfaces:** The main decision is whether to send a push, which one and when. The in-app list uses the same predictions without the interruption cost.
- **Objective:** The bank maximizes long-term user value plus revenue, minus the cost of interruption. Limits on opt-outs and complaints apply at all times.
- **Critical messages:** Login codes, security alerts and legally required notices skip the ranker and the cap. A small allowlist defines them.
- **Consent:** Promotional push needs an explicit opt-in. Quiet hours and per-type settings are hard rules.
- **Cap:** The default hard cap is 5 pushes in any 24 hours, and at most 1 of them is an ad. The learned policy usually sends fewer, and the average is assumed to be 4.
- **Latency:** Critical messages reach the push provider within 5 seconds at p99. Other candidates may wait up to 15 minutes, or until they expire.
- **Scope:** Delivery, retries and provider integration belong to the platform in m096. The ad auction supplies eligible ads with bids. This design decides which candidates deserve the user's attention.
