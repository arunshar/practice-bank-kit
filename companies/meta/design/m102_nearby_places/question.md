# m102: Recommend nearby places

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, Research Scientist | level not stated | round onsite system design, 45 minutes | reported Aug 2026 and Oct 2026 | mentions 6 | difficulty medium | frequency medium

**Source:** a reported Meta interview (Aug 2026 and Oct 2026).

## Problem

A person opens a mobile app and wants to find somewhere to go close by. Design the machine learning system that answers with an ordered list of places. A place can be a shop with a Marketplace presence or a business or venue with a Facebook Places page.

The system receives two main inputs:

- **Location:** This is where the person is now, and it can change many times during one session.
- **Intent:** This is what the person is trying to do. Opening a general "near me" view is one example.

Your design should cover these parts:

1. Find candidate places around the user with a spatial index.
2. Personalize the order, so that two people at the same corner can see different lists.
3. Keep results current while the user moves, without refetching all the time.
4. Define how you will measure success, both offline and online.

## Examples

The source names one intent, which is browsing for places near the current position. It gives no input and output pair.

The small case below was written for this bank. It only fixes the expected behavior.

**Request:** The user stands downtown at 12:10 on a Tuesday, is on foot, and has the intent "lunch".

| Place | Distance | Open now | Other facts |
|---|---|---|---|
| A, noodle shop | 250 m | yes | The user often saves noodle places. |
| B, burger bar | 120 m | yes | Several recent users reported wrong opening hours. |
| C, noodle shop | 300 m | no | It has the highest rating of the five. |
| D, salad bar | 400 m | yes | Two friends shared a visit with this user. |
| E, steak house | 6 km | yes | It is very popular in the city. |

| Check | Expected result |
|---|---|
| Eligible places | A, B and D can be shown. C is closed, and E is too far for a lunch on foot. |
| A reasonable order | A, D, B |
| The user walks 20 m | The app keeps the order and only updates the distances. |
| The user takes a train for 5 km | The app fetches a new list, because the old one is no longer useful. |

## Constraints

- The client is a phone, so its location changes often and its network can be weak.
- The design must state a refresh interval and explain how stale a cached result may be.
- The round lasts 45 minutes.
- The source gives no traffic, catalog size or latency target. State your own numbers.

## Variants

The source describes no separate variant. It names two kinds of item for the same prompt:

1. **Marketplace shops:** The items are sellers, so stock and seller trust matter.
2. **Facebook Places:** The items are businesses and venues, so opening hours and physical visits matter.

## Follow-ups

**Reported areas of probing:** Several reports say that the interviewer spends more time on the first two areas than on the architecture.

1. Which metrics would you use, and why? The source lists click-through, conversion to a visit, and complaint rate.
2. Which features would you build? The source lists distance, past dwell time, hour of the day, device, and visits by friends.
3. How do you set the refresh interval when a longer cache life gives staler results?
4. When would you choose a geohash, and when a quadtree? How does the answer change when locations are fixed or moving?
5. How would you design the A/B test for a mobile product?

**Practice follow-ups written for this bank:**

6. How do you label a visit when most users do not share location history?
7. How do you rank a place that opened yesterday?
8. How do you avoid sending everyone to the same few popular places?
9. What changes for a user in a rural area, or a user in a moving car?
10. How do you protect users near sensitive places such as clinics?

## Assumptions

The source leaves the points below open. Each choice is ours.

1. **Surface:** One "Nearby" tab serves both item kinds. Places are the main case, and shops add stock and seller features.
2. **Traffic:** The tab has 100 million daily users with 2 sessions each. A session makes 3 list requests.
3. **Peak:** Peak load is 3 times the daily average.
4. **Catalog:** There are 200 million places worldwide, and their positions rarely change.
5. **Page size:** One response holds 20 places.
6. **Latency:** Server time stays below 250 ms at p95. The mobile network is not included.
7. **Intent:** The client sends a category chip or a short text. An empty intent means general browsing. Full text search is out of scope.
8. **Goal:** The product succeeds when a user finds a place and acts on it. A click alone is a weak sign of success.
9. **Visits:** A visit label exists only for users who opted in to location history. We assume 20 percent of users did.
10. **Location privacy:** The service uses precise location to answer the request and does not keep it in long-term logs.
11. **Freshness:** Opening status is checked on every response. A closure or removal reaches results within 1 minute, and ordinary edits arrive within 5 minutes.
12. **A/B unit:** The source notes suggest mobile session length as the randomization unit. Session length is an outcome that the treatment can change, so it cannot be a unit. This bank randomizes by user and reports session length as a secondary metric.
13. **Out of scope:** Paid placement, reservations, turn-by-turn navigation and notifications are left out.
