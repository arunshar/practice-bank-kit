# m085: Search over posts, with AND and OR queries

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** not stated | **Round:** onsite system design, 45 minutes | **Reported:** Aug 2026 | **Mentions:** 4 | **Difficulty:** medium

**Source:** a reported Meta interview (Aug 2026).

## Problem

People write short text posts on a large social network. Design the service that lets a user find posts by the words in them.

The service has three jobs:

1. It takes in each new post and makes the post searchable soon after it is written.
2. It accepts a query made of several words. The user can join words with the explicit operators AND and OR.
3. It returns the best K matching posts quickly, at the scale given under Constraints.

Think of it as building a small search engine from its parts. You should design the index itself, so naming an existing search product is not enough.

## Examples

No report included an example. The small one below was written for this bank to fix the meaning of the operators. A larger id means a newer post, and results are listed newest first.

| Post id | Text |
|---|---|
| 1 | Coffee in Duluth this morning |
| 2 | Tea and coffee with friends |
| 3 | Duluth trail run |
| 4 | Tea before the trail run |

| Query | Result |
|---|---|
| `coffee AND duluth` | 1 |
| `tea OR duluth` | 4, 3, 2, 1 |
| `coffee AND duluth OR tea` | 4, 2, 1 |
| `coffee AND (duluth OR tea)` | 2, 1 |

## Constraints

- The index holds about 10 billion posts.
- Peak load is about 10,000 queries per second.
- The p95 latency must stay below 200 ms.
- New posts must become searchable in near real time.
- The round lasts 45 minutes.

## Variants

1. **Ranked keyword search:** The user types words, and the service returns the top K posts by relevance. This version carries the scale numbers above.
2. **Boolean status search:** The service indexes plain-text statuses and answers multi-word queries with explicit AND and OR. Ranking and relevance are out of scope. The notes for this version expect you to explain how posting lists are merged, how a new status reaches the index, and how sharding by term compares with sharding by document. No scale was reported for it.
3. **Status search, short report:** One software engineer reported only that the onsite design question was a status search with AND and OR. No other requirement was given.

## Follow-ups

These follow-ups were reported:

1. How do you rank the results?
2. How fresh must the results be, and what does "real time" mean here?

The preparation notes also suggest that you practice these calculations:

3. How long is an average posting list, and how large is the whole index?
4. A query goes to N shards and waits for the slowest one. What does that do to latency?

These probes were added for this bank and were not reported:

5. How do you enforce post privacy?
6. How do edits and deletes reach the index?
7. How would you add NOT and exact phrases?
8. What happens when a shard is slow or down?

## Assumptions

1. **Scope:** The main design covers Boolean matching with newest-first order. Relevance ranking is a second mode on the same index, so one design serves variants 1 and 2.
2. **Scale for the Boolean variant:** It uses the same 10 billion posts and 10,000 queries per second, because its reports give no numbers.
3. **"All matches" against "top K":** One summary asks for all matching posts, and the detailed page asks for the top K. The API returns pages of K with a cursor, so a client can walk through every match.
4. **Page size:** K is 20 by default and 50 at most.
5. **Operator rules:** AND binds tighter than OR, parentheses are allowed, and two words with no operator mean AND. Only uppercase AND and OR are operators.
6. **Query limits:** A query has at most 20 terms and 5 levels of nesting.
7. **Freshness:** A new post is searchable within 10 seconds at p95. The notes call 5 to 30 seconds the common answer.
8. **Write rate:** No rate was reported. The design assumes 20 million new posts per day, with a peak of 5 times the average.
9. **Post size:** An average post has 15 distinct terms after normalization and about 200 bytes of text.
10. **Privacy:** No report mentions it. The design returns only posts that the viewer may see.
11. **Content:** Only text is searched. Images, video, comments, spelling correction and autocomplete are out of scope.
12. **Source of truth:** A separate post store already exists. The search index is derived data and can be rebuilt from it.
