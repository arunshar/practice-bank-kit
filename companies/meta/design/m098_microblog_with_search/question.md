# m098: Microblog with posting, timelines and search

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design, 45 minutes (the usual length, not stated for this report) | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** medium (set for this bank, the source has no tag)

**Source:** a reported Meta interview (Jul 2026).

## Problem

Design a public microblog in the style of Twitter. The interviewer's prompt was short. It named three jobs, which are adding a post, retrieving posts and searching posts.

A longer practice version gives those jobs more detail:

- **Posting:** A user publishes a short text post. The post can carry hashtags and references to media files.
- **Following:** A user can follow another user and can stop following them later.
- **Home timeline:** A user reads posts from the accounts they follow, mixed with their own posts. The newest post comes first, and the result comes in pages.
- **Profile timeline:** Anyone can list the posts of one author.
- **Search:** A user searches public posts by keyword, by hashtag and by time range. The user picks either relevance order or newest-first order.
- **Deletion:** A post that its author deletes must stop showing in every timeline and in search.

Walk through the API, the data model and the path of a write, a home timeline read and a search. Explain why you chose each store, cache, index and stream.

## Examples

The source gives no example input or output.

The small case below was made for this bank, and it only fixes the expected behavior.

| Step | Event | Expected result |
|---|---|---|
| 1 | Ana follows Ben. | Ana's home timeline can hold posts by Ana and Ben. |
| 2 | Ben posts P1, "Lake run today #duluth". | P1 is on Ben's profile at once for Ben. It reaches Ana's home timeline and search within seconds. |
| 3 | Ana posts P2, "Coffee first". | Ana's home timeline is P2, P1. |
| 4 | Cho searches for the hashtag duluth, newest first. | The result is P1, although Cho does not follow Ben. |
| 5 | Ben deletes P1. | Ana's home timeline is P2, and Cho's search is empty. |
| 6 | Ana unfollows Ben, and then Ben posts P3. | Ana's home timeline is still P2. |

## Constraints

These numbers come from the longer practice version. The report does not confirm that the interviewer gave them.

| Quantity | Value |
|---|---|
| Daily active users | 200 million |
| Peak post writes | 200,000 per second |
| Peak home timeline reads | 5 million per second |
| Peak searches | 500,000 per second |
| Post text | at most 280 characters |
| Default home page | 50 posts |

## Variants

- **Short prompt:** The interviewer asks only for add, retrieve and search, and gives no numbers. The candidate must set the scope and the scale. This is the version in the candidate's own account.
- **Search-centered version:** A trend guide lists the same question as posting plus search, with the keywords feed, search and inverted index. Expect more time on the index and less on the timeline.
- **Full version:** The practice card adds follows, a home timeline, a profile timeline, deletion and the traffic numbers above.

## Follow-ups

The practice version asks for these topics. The candidate's account does not list the interviewer's exact follow-ups.

1. How do you deliver posts by celebrities and other very active authors?
2. How does a deletion reach every timeline, cache and search index?
3. How do you page through a timeline or a result list that keeps changing?
4. Which reads must be consistent, and which may lag?
5. How do you limit abuse and overload?
6. How do you stay available and add capacity as traffic grows?
7. Which metrics do you watch, and what happens when each part fails?

**Reported feedback:** The candidate covered architecture, API, streaming, database choice, scaling and a feature walkthrough. The interviewer asked only two or three clarifying questions. The feedback praised breadth, but it marked down weak narrowing and weak follow-up depth. The candidate also reached the data flow only at the end.

## Assumptions

| Open point | Choice |
|---|---|
| Is the full version in scope? | Yes. The core is post, home timeline and search. Follow, profile and deletion support that core. |
| Are the traffic numbers real? | I use them as the peak design target, and I say aloud that they look high per user. |
| What is the ratio of peak to average? | 5 to 1. It is not given. |
| Is the timeline ranked? | No. It is newest first, and ranking is a later extension. |
| Are there private accounts? | A post has a visibility field, but every post is public in the first version. |
| Can a post be edited? | No. A user deletes and posts again. |
| Who handles media bytes? | A separate upload service does. This design stores only media ids. |
| How fresh must results be? | The p99 target is 5 seconds for home and 10 seconds for search. |
| How fast must a deletion act? | The author sees it at once. Everyone else stops seeing the post within 5 seconds. |
| What latency is acceptable? | The p99 target is 300 ms for home, and 500 ms for search and posting. |
| How does a query combine words? | All words must match. Phrases and explicit operators are out of scope. |
| How far back does search go? | The hot index holds 7 days. Older posts sit in a slower archive tier. |
| What is out of scope? | Replies, likes, reposts, direct messages, notifications, ads and trends are out of scope. |
