# s112: Search autocomplete (typeahead)

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** untagged | **Round:** Microsoft AI (MAI) virtual onsite, system design, 45 min | **Reported month:** untagged | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** untagged

**Source:** a reported Microsoft interview (month not shown). Only a one-line summary was available, and the full write-up was not available. The answer is reused from the waymo bank (w041).

## Problem

A user types into a search box. After every few keystrokes, the box shows a short list of likely full queries, and the user can pick one to finish the search early.

Design the service behind that list. It takes a prefix and returns suggestions with low latency. Low latency is the only quality goal that the source names, so the first task is to agree on scope, traffic and targets with the interviewer.

The source tags the question with trie, search, caching and scaling. The areas below were written for this bank, and a complete answer should cover them:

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

- The service must have low latency. The source gives no number for it.
- The round lasts 45 minutes.
- The source gives no request rate, data size, ranking rule or freshness goal. Ask about each one, or state your own figure.

## Variants

The source reports no variants.

## Follow-ups

The source shows no follow-ups. The questions below are practice additions written for this bank, and `answer.md` answers each of them.

1. A news event starts now. How does its query appear within minutes?
2. How do you handle a spelling mistake in the prefix?
3. How do you personalize the list without losing the shared cache?
4. How do you remove a harmful suggestion quickly?
5. How do you stop a group of bots from promoting a query?
6. What changes when the index no longer fits on one machine?
7. What changes when the box completes files and people inside a company, where each user may see different items?
8. How would a learned ranker replace a popularity score?

## Assumptions

- **Missing detail:** The full question write-up was not available, so this entry uses the standard form of the problem.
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
- **Round length:** The source lists 45 minutes, and the answer follows that plan.
