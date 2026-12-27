# w041: Search autocomplete system

**Kind:** system-design | **Topic:** general system design | **Roles:** software engineer | **Level:** L4 according to a commenter, not confirmed | **Round:** onsite system design | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (May 2026). The evidence for this topic is thin. The report itself says only that both design questions were standard ones, and that both design rounds came back with hire ratings. A commenter later named the two topics as a scheduling system and a search completion system.

## Problem

A user types into a search box. After each few keystrokes, the box shows a short list of likely full queries, and the user can pick one to finish the search early.

Design the system behind that list. The source gives no scope, traffic or quality goals, so the first task is to agree on them with the interviewer. A complete answer should cover these areas:

1. What counts as a good suggestion, and how suggestions are ranked.
2. The interface between the search box and the service.
3. The data structure that answers a prefix lookup quickly.
4. The pipeline that turns past searches into that data structure.
5. How new and trending queries reach users.
6. Growth, caching, failures and monitoring.
7. Unsafe, private or manipulated suggestions.

## Examples

The source shows no examples. The data below was written for this bank, and it is for practice only.

| Past query | Score |
|---|---|
| weather today | 900 |
| weather tomorrow | 700 |
| web browser | 650 |
| wedding dress | 400 |
| weather radar | 300 |

| Typed prefix | Expected top 3 |
|---|---|
| `we` | weather today, weather tomorrow, web browser |
| `weat` | weather today, weather tomorrow, weather radar |
| `wed` | wedding dress |
| `xq` | an empty list |

## Constraints

The source states no constraints. The report does not give a request rate, a latency goal, a data size or a freshness goal. The Assumptions section fixes each one, and a candidate should ask about them before reading it.

## Variants

No variants are reported. The other design topic in the same loop was a scheduling system with no details. It is a separate question.

## Follow-ups

No follow-ups are reported. The questions below are practice additions written for this bank, and no report confirms them.

1. A news event starts now. How does its query appear within minutes?
2. How do you handle a spelling mistake in the prefix?
3. How do you personalize the list without losing the shared cache?
4. How do you remove a harmful suggestion quickly?
5. How do you stop a group of bots from promoting a query?
6. What changes when the index no longer fits on one machine?
7. What changes when the box completes places for a ride pickup?
8. How would a learned ranker replace a popularity score?

## Assumptions

- **Topic:** The commenter's topic is treated as correct. The commenter was not tagged as the original reporter, so this remains unconfirmed.
- **Product:** The box belongs to a general text search product. It completes whole queries and does not return search results.
- **Match rule:** A suggestion must start with the normalized prefix. Spelling correction runs only as a fallback.
- **List size:** The service returns at most 10 suggestions.
- **Users:** There are 100 million daily users, and each one makes 10 searches a day.
- **Requests:** Each search sends 6 autocomplete requests on average, after the client waits for short typing pauses.
- **Peak:** Peak traffic is 3 times the daily average.
- **Latency:** The list arrives within 100 ms at the 99th percentile, measured from the moment the client sends the request. The server's share is 20 ms.
- **Freshness:** Normal ranking updates daily. A trending query can appear within 5 minutes.
- **Consistency:** Two users may see slightly different lists for a few minutes. A removed suggestion must disappear within 2 minutes.
- **Availability:** The goal is 99.9%. The search box must keep working when autocomplete is down.
- **Data size:** One locale keeps 100 million distinct queries, with an average length of 24 bytes.
- **Privacy:** A query becomes a shared suggestion only after at least 50 different users have searched it on the same day.
- **Personalization:** The first version has shared suggestions plus the user's own recent searches, which stay on the device.
- **Round length:** The answer is planned for about 45 minutes, because the report does not state the length of its design rounds.
