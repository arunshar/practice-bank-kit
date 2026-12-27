# p060: Top K most visited URLs over a time window

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** virtual onsite system design | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Oct 2026). The report was posted in October, and its tag places the interview between July and September 2026.

## Problem

People visit web pages, and every visit produces an event. Design a service that tells a caller which K URLs received the most visits during a time window, along with the visit count of each one.

The prompt is short on purpose. You are expected to settle four points before you draw anything:

1. How long is the window? The last hour and the last 24 hours lead to different amounts of state.
2. How old may a result be when a caller reads it?
3. Must the counts be exact, or is an estimate acceptable?
4. How many visits are written per second, and how many queries are read per second?

After that, present a design that runs from the visit event to the API response. It has to do three jobs:

- It takes in the stream of visit events.
- It counts visits for each URL inside the window.
- It answers a query with the top K URLs and their counts.

The discussion should also cover very popular URLs, uneven load, repeated events, and events that arrive late or out of order. It should compare exact counting with approximate counting.

## Examples

**Example 1 (reported):** The counts in one window are below, and the query asks for K = 2.

| URL | Visits in the window |
|---|---|
| /a | 120 |
| /b | 90 |
| /c | 40 |

The result is `/a` with 120 and then `/b` with 90. Two URLs with equal counts may be ordered by URL in lexicographic order. Any tie rule is fine if every part of the system uses the same one.

## Constraints

The interview report gives no numbers. The source page added the figures below so that the exercise can be solved. Treat them as practice values, and ask for the real ones in the room.

| Item | Practice value |
|---|---|
| Event fields | `event_id`, `url`, `event_time` |
| Write rate | about 100,000 events per second |
| Distinct URLs in the latest hour | about 10 million |
| Read rate | about 1,000 queries per second |
| K | 1 to 100 |
| Window | `[T - 60 minutes, T)`, where T falls on a minute boundary |
| Publishing | one new result every minute |
| Lateness | an event can arrive up to 2 minutes late |
| Result status | early results and final results must be told apart |
| Counting rule | each valid event counts once |

You must also state how URLs are normalized and how duplicates are removed.

## Variants

- **Window length:** The window is the last hour in one version and the last 24 hours in the other.
- **Accuracy:** The counts are exact in one version. In the other, memory is limited and estimates are allowed.
- **Window shape:** The report mentions both tumbling windows and sliding windows for the counting stage.

## Follow-ups

1. A small number of URLs receives a large share of the traffic. How do you keep one worker from being overloaded?
2. Some events arrive out of order or after their window has ended. What happens to them, and what does the caller see?
3. When is an estimated count good enough, and what do you pay for exact counts?
4. The same event is delivered twice. How do you make sure that it counts once?

The first three were listed as follow-ups. The fourth comes from the list of discussion topics.

## Assumptions

The reports leave these points open. The answer uses the choices below.

1. **Window:** The main design serves the last hour, and it moves forward one minute at a time. The 24-hour version is a second job that advances every five minutes.
2. **Meaning of trending:** The service ranks by total visits in the window. It does not rank by growth.
3. **Time:** The time on the event decides its window. The arrival time does not.
4. **Freshness:** An early result for T appears a few seconds after T. The final result appears a few seconds after T plus 2 minutes.
5. **Accuracy:** Counts are exact for all events that arrive within the 2-minute allowance.
6. **Events that are too late:** They do not change a published final result. The system counts them in a metric and keeps them in the raw archive for offline correction.
7. **Duplicates:** Two deliveries of one visit share the same `event_id`, `url` and `event_time`. Two visits by one person are two events, and both count.
8. **Normalization:** The scheme and host become lowercase, and the default port and the fragment are removed. Query parameters stay, except for a reviewed list of tracking parameters.
9. **Ties:** Higher counts come first. Equal counts are ordered by the normalized URL, ascending.
10. **Traffic:** The practice values above are averages, and the design allows a peak of 3 times the average.
11. **Scope:** The ranking is global. There is no split by country, user or device in the first version.
