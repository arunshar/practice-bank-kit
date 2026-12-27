# l063: Post search with required and excluded keywords

- **Kind:** system-design
- **Topic:** ML system design
- **Roles:** Software Engineer
- **Level:** Senior, applications track
- **Round:** Onsite system design
- **Reported month:** The interview took place in Sep 2026, and the trends report lists it under Oct 2026.
- **Mentions:** 1
- **Source:** a reported LinkedIn interview (Sep 2026)

## Problem

Members write short text posts. Design the service that lets someone search those posts by keyword.

A search request carries two lists. The first list holds keywords that a post must contain, and the second list holds keywords that a post must not contain. For example, a user may want posts that mention "apple" and do not mention "banana". The service returns the matching posts in order of how often the wanted keywords occur in them.

The interviewer spent the deep dive on three questions:

1. How does the system find the posts that contain a keyword without reading every post?
2. How does the system apply the excluded keywords?
3. How does the system order the results by keyword frequency?

The service must also do the following:

- It accepts new posts, edits and deletions, and later searches reflect them.
- It takes at least one required keyword and any number of excluded keywords, including none.
- It returns the matching posts, the score of each one, and a cursor for the next page.

Explain how text is processed and indexed, how a query runs, and how results are ranked. Then cover sharding, replication, indexing delay and failures. Show the architecture, the main data structures, the path of a query and the main trade-offs. You do not need to write a full implementation.

## Examples

| Post ID | Text |
|---|---|
| 1 | `apple apple pie` |
| 2 | `apple banana` |
| 3 | `fresh apple` |

The query is required = [`apple`], excluded = [`banana`].

| Rank | Post ID | Score |
|---|---|---|
| 1 | 1 | 2 |
| 2 | 3 | 1 |

Post 2 contains `apple`, but it also contains `banana`, so it does not appear.

## Constraints

The report gave no numbers. The source page added these figures to make the exercise concrete, so confirm them with the interviewer.

- The corpus holds about 100 million posts.
- The peak load is 10,000 searches per second and 1,000 post changes per second.
- The P95 search latency is under 200 ms.
- A normal change may take a few seconds to show up in search.
- A keyword matches a whole normalized term. Substring search is out of scope.

## Variants

The source shows no variants. The trends report lists the same question by title, with the keywords search, inverted index and ranking.

## Follow-ups

**Reported:** The report names only the three deep-dive questions in the Problem section. It lists no further follow-ups.

**Added for practice, not reported:**

1. How would you support an exact phrase, such as "machine learning"?
2. How would you change the ranking to include post length, rare terms, freshness or engagement?
3. How would you search posts that only the author's connections may see?
4. How would you handle a corpus of 10 billion posts?
5. How would you let authors find their own post right after they publish it?
6. How would you handle a query that holds only excluded keywords?
7. How would you change the tokenizer without downtime?

## Assumptions

The first five choices come from the source page, which says that the original report did not specify them. The rest are choices made for this bank.

1. **Required keywords:** They combine with AND, so a post must contain all of them.
2. **Excluded keywords:** One excluded keyword is enough to reject a post.
3. **Score:** The score is the sum of the occurrence counts of the required terms. Excluded terms never change the score.
4. **Ties:** The post with the lower ID comes first.
5. **Empty required list:** The service rejects the request, because every query needs at least one required keyword.
6. **Conflicting keywords:** A term that is on both lists after normalization gives an empty result.
7. **Repeated keywords:** Repeats are removed after normalization, so `apple, Apple` counts once.
8. **Normalization:** The service folds case, normalizes Unicode and splits on word boundaries. It does no stemming and removes no stop words.
9. **Keywords with several tokens:** The first version rejects them with a clear error. Phrase search is a follow-up.
10. **Visibility:** The first version searches only public posts.
11. **Deletions:** A deleted or hidden post must stop appearing at once, even while the index lags.
12. **Total count:** The response does not promise an exact number of matches.
13. **Page size:** The default is 20 and the maximum is 50. A cursor lasts five minutes.
14. **Request size:** A request may hold at most 20 keywords in total. The source sets no limit, so this is a safety limit that you should state.
15. **Post size:** A post averages 1 KB, 120 tokens and 80 distinct terms. These are planning estimates, not reported figures.
