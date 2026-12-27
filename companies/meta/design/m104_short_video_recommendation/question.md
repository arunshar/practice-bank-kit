# m104: Short video recommendation

**Metadata:** kind ml-system-design | topic ML system design | roles MLE, Research Scientist, Research Engineer | level not stated | round onsite system design, 45 minutes | reported Jun 2026 | mentions 4 | difficulty hard | frequency medium

**Source:** a reported Meta interview (Jun 2026).

## Problem

Design the recommendation system behind Reels, which is a feed of short videos. A person opens the feed and swipes through one full-screen video after another. The system picks which videos to show and in what order, and the choice is personal to each viewer.

The product goal is engagement. The report names three signals of it: how long people watch, whether they finish a video, and whether they share it.

Your design should cover these areas:

- It should show the full path from a very large pool of videos to the few that a person sees next.
- It should name the features you collect and explain how you collect them.
- It should define success offline and online, and it should include the experiment that decides a launch.
- It should explain how new users and new videos are handled.
- It should explain how you correct the bias in the logged data.

## Examples

The source gives no example input or output.

The small case below was made for this bank, and it only fixes the expected behavior.

| Step | Event | Expected result |
|---|---|---|
| 1 | Ana watches three cooking videos to the end. | Cooking gains weight in her next page, but it does not fill the page. |
| 2 | Ana swipes past a dance video after 1 second. | The event is logged as a weak negative signal for that video. |
| 3 | Ana marks a prank video as "not interested". | The video never returns, and similar videos drop in rank. |
| 4 | Ben uploads his first video. | The video gets a small test audience after it passes the safety checks. |
| 5 | Cho opens the app for the first time. | Cho gets a varied, popular feed for the region, and it adapts within the session. |
| 6 | A video is removed for a policy violation. | It stops appearing, even in pages that were already prepared. |

## Constraints

| Item | Value | Origin |
|---|---|---|
| Interview length | 45 minutes | reported |
| Objective | watch time, completion and shares | reported |
| Candidates that enter the light ranking step | about 10,000 | reported |
| Candidates that leave the light ranking step | a few hundred | reported |
| Users, traffic, corpus size and latency | not given | ask, or use the Assumptions list |

## Variants

- **Feature and experiment focus:** One candidate reported a session that stayed on feature collection and A/B testing for the whole time. Be ready to spend 40 minutes on those two topics alone.
- **Metrics focus:** The source notes say that interviewers now weigh metric design, evaluation and feature engineering above new model architecture. Open with the metrics and present the models after them.

The source records no other variant.

## Follow-ups

1. How do you evaluate the system offline, and how do you evaluate it online?
2. How do you design the metrics, from the top product goal down to the training objective and the guardrails?
3. How do you handle a new user and a new video?
4. How do you handle position bias and the other biases in the logs?
5. How do you detect a gap between training features and serving features?
6. How do you keep the feedback loop from narrowing the feed?
7. How do you design the A/B test? Cover the hypothesis, the randomization unit, the smallest effect that you want to detect, the sample size, the segments and the novelty effect.

## Assumptions

The source leaves these points open. Each choice below is made for this bank and is not a reported fact.

1. **Users:** The service has 500M daily active users, and each one watches 30 minutes per day.
2. **Video length:** The average view lasts 15 seconds, which includes quick swipes.
3. **Page size:** The client asks for 10 videos at a time and fetches the next page early.
4. **Peak traffic:** The peak is twice the daily average.
5. **Corpus:** People upload 20M videos per day. About 100M videos are eligible for retrieval at any time after age, quality and safety filters.
6. **Latency:** The page request finishes within 300 ms at p99 on the server.
7. **Freshness:** A new action changes the next page within about 10 seconds. A safe new video becomes eligible within minutes.
8. **Scope:** Upload, transcoding, video delivery and ads are out of scope. The safety classifiers exist, and this design consumes their results.
9. **Level:** The source gives no level, so the answer aims at E5 and marks what E6 adds.
10. **Product goal:** Long-term retention is the top goal. Watch time is a proxy for it and is never the only target.
11. **Region and privacy:** The system uses only the features that consent and local law allow, and accounts of minors get stricter rules.
