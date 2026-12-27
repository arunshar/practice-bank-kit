# x029: Limit how often a member sees an ad

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer, Ads | **Level:** L5 in two reports, otherwise not stated | **Round:** onsite system design | **Reported:** Feb 2026, Mar 2026, Apr 2026 | **Mentions:** 8

**Source:** a reported Netflix interview (Feb 2026), a reported Netflix interview (Mar 2026) and a reported Netflix interview (Apr 2026). Most candidates only named the topic. The detailed requirements come from the summaries on the report pages, so treat them as likely probes. The trend guide adds that interviewers drill into the Redis implementation, the Kafka key, atomic updates and the strict cap of one.

## Problem

A streaming service shows ads to its members. Advertisers do not want one person to see the same ad again and again. Design the system that enforces a limit of the form "at most N views per person in the last T".

The system has two halves, and the interviewer wants them kept apart.

- **Read path:** Each ad request arrives while a member waits. The system must decide quickly which ads are still under their limits.
- **Write path:** Each ad that was shown must be counted. The counting must survive heavy traffic, retries and duplicate events.

The design must cover these points.

- **Who is counted:** The person may be known by a user id, a device id or a cookie.
- **What is counted:** A limit can sit on an ad, an ad group, a campaign or an advertiser.
- **How long:** Windows run from an hour to 30 days, and old views must expire.
- **How exact:** Slightly stale counts are allowed if you can say how large the error is and how you shrink it.
- **How it is stored:** Explain the keys, the indexes, the sharding, and the job of each store you pick.
- **How it fails:** Explain replay, disaster recovery, graceful degradation, capacity and the metrics you watch.

## Examples

The report pages give these two calls:

```text
ShouldServeAd(userId, adId, timestamp) -> bool
RecordImpression(userId, adId, timestamp)
```

One page gives this scale, which the candidates do not confirm:

```text
P99 latency on the serving path:  under 50 ms
Daily active users:               tens of millions
Peak load:                        hundreds of thousands of requests per second
```

This small trace is ours, and it shows a rolling window. The rule is at most 2 views of campaign C in 24 hours.

```text
Mon 09:00  C shown            views in window: 1
Mon 21:00  C shown            views in window: 2
Mon 23:00  C requested        blocked, 2 views since Sun 23:00
Tue 08:59  C requested        blocked, Mon 09:00 is still inside the window
Tue 09:01  C requested        allowed, only Mon 21:00 is inside the window
```

## Constraints

- The windows named in the reports are 1 hour, 24 hours, 1 day, 7 days and 30 days.
- The levels named are ad, ad group, campaign and advertiser. One ad request can touch limits at all four levels.
- Concurrent requests must not cause double counts or missed counts.
- Eventual consistency is acceptable when you state the error bound and the repair.
- One Mar 2026 page says that its candidate gave no traffic, latency or accuracy targets. Ask for them.

## Variants

**Capping with budget pacing (Apr 2026):** Each campaign also has a total budget B and a flight that runs from a start time to an end time. For every ad request, decide whether the campaign may bid or serve.

- One person sees the campaign at most K times in 24 hours.
- Total spend must not pass B.
- Spend should be spread as evenly as possible over the flight, without spending too fast or too slowly at the start.
- Explain how delivery reacts to the time left, the spend so far, and forecasts of traffic and spend.
- Compare strong and eventual consistency for both overspend and going over the cap, and explain how you compensate.
- Hand over an architecture, the main data structures, the decision steps for one request, and metrics such as spend rate, pacing error and cap hit rate.

## Follow-ups

1. How does Redis work, and what are its deployment modes?
2. How do you handle the traffic, and how do you make updates atomic? Why is atomicity needed?
3. Walk through the online and offline paths, for reads and for writes.
4. Which message queue feeds the offline path, and what is its key?
5. How do you implement a strict cap of exactly one view?
6. How do you spread a campaign budget smoothly? The Apr 2026 candidate said this was the one new part.
7. What happens when late data causes over-delivery or under-delivery, and how do you compensate?
8. How do user with campaign, user with creative, and user with advertiser compare as counting keys?
9. When would you use a sliding window or a fixed window, and how do TTL and accuracy trade off?
10. When would you use exact counts, a Bloom filter or a Count-Min Sketch?
11. How do you handle duplicates, replay, disaster recovery and graceful degradation?

## Assumptions

- **Person:** The default identity is the signed-in profile. A device id or cookie is used only when no profile is known.
- **Scale:** We assume 40 million daily and 100 million monthly ad viewers. A live event sets the peak at about 333,000 decisions per second.
- **Latency:** The 50 ms P99 covers the whole ad decision. Capping gets at most 15 ms of it.
- **Window:** All windows roll. "1 day" and "24 hours" mean the same thing.
- **What counts:** An ad counts when playback of it starts. An ad that was chosen but not yet shown holds a reservation, which counts until it is confirmed, released or expired.
- **Accuracy:** Normal caps may be exceeded by fewer than 1 in 1,000 impressions. Strict caps prefer not to show the ad when the system is unsure.
- **"Exactly one":** We read this as at most one. No system can force a member to stay and watch, so it cannot promise exactly one.
- **Ambiguity without ad tech experience:** One commenter asked about this and no answer is shown. Our choice is to define the four levels and the word impression aloud, state defaults, and confirm them before drawing.
- **Hierarchy:** An ad never moves to a different ad group. A move creates a new ad id.
- **Budget:** Price is a fixed cost per thousand impressions, and "even" means equal daily budgets that follow the traffic curve inside each day.
- **Missing material:** The hints were collapsed and no solution was shown, so the answer in this folder is entirely ours.
