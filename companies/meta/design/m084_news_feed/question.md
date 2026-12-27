# m084: Personalized news feed

**Metadata:** kind system-design | topic ML system design | roles SWE, MLE, Infra Eng | level E5+ (from the source notes) | round onsite system design, 45 minutes | reported May 2026 and Nov 2026 | mentions 5 | difficulty medium | frequency medium

**Source:** a reported Meta interview (May 2026 and Nov 2026).

## Problem

Design the home feed of a social network such as Instagram or Facebook. When a person opens the app, the system returns a feed that is ranked for that person.

The product must support these actions:

- A user can publish a post that holds a photo or a video.
- A user can follow other users.
- A user can open a personalized home feed.
- A user can like a post and comment on it.

You have 45 minutes. Cover how a post reaches its followers, how the data is stored and cached, and how the ranking layer personalizes the result. Explain why you made each choice, because the interviewer is reported to press on the reasons.

## Examples

The source gives no example input or output.

The small case below was made for this bank, and it only fixes the expected behavior.

| Step | Event | Expected result |
|---|---|---|
| 1 | Ana follows Ben and Cho. | Ana's feed can include posts from both. |
| 2 | Ben posts P1, and then Cho posts P2. | Ana's next fresh feed can hold P1 and P2 in either order, because ranking decides. |
| 3 | Ana likes P1. | The like is stored once, even if the client sends it twice. |
| 4 | Ana unfollows Ben. | P1 no longer appears in Ana's home feed. |
| 5 | Cho deletes P2. | P2 no longer appears in anyone's feed. |

## Constraints

| Item | Reported value |
|---|---|
| Registered users | about 2 billion |
| Daily active users | about 1 billion |
| New posts | hundreds of millions per day |
| Follower counts | very uneven, and celebrity accounts have millions of followers |
| Feed read latency | about 200 ms at p95 |

The caching design must explain how the read path meets the latency target.

## Variants

1. **Instagram version:** The feed is built around photos and videos, and following is one-directional.
2. **Facebook News Feed version:** The same prompt is asked for the Facebook feed. The source gives no separate requirements for it.

The source also says that the interviewer expects a deeper personalization discussion as the role becomes more senior.

## Follow-ups

1. How do you invalidate caches when a user unfollows someone?
2. How do you invalidate caches when a post is deleted?
3. How does the thumbnail generation pipeline work?
4. How do you detect abuse on the write path?
5. Why do you push posts to followers, pull them at read time, or do both?
6. Where do you choose consistency, and where do you choose availability?
7. How do you stop one viral post from overloading a single cache node?
8. How is ranking split into stages, and which features matter most?

The source names items 1 to 6 as drill-downs or trade-offs. Items 7 and 8 restate the hot-key and ranking decisions that it lists as central.

## Assumptions

The prompt leaves the points below open. Each choice is ours unless it is marked as reported.

1. **Post volume:** "Hundreds of millions" is taken as 300 million posts per day.
2. **Reads:** Each daily active user requests 10 feed pages per day in 3 sessions. A page holds 20 posts.
3. **Peak load:** Peak traffic is 3 times the daily average.
4. **Fan-out:** A post from a normal account goes to 200 followers on average. Half of them were active recently.
5. **Celebrity threshold:** An account counts as a celebrity at 100,000 followers. The source gives no threshold.
6. **Latency boundary:** The 200 ms covers server time for the feed response. It excludes the user's mobile network and the media download.
7. **Freshness:** A new post may take about 1 minute to appear in followers' feeds. This staleness budget is reported as acceptable.
8. **Strict cases:** Blocks, privacy changes and deletes do not use that 1-minute allowance. The server checks them on every page.
9. **Relationship model:** The design uses one-directional follows. A Facebook friendship is stored as two follow edges.
10. **Feed content:** The first version ranks posts from followed accounts. Recommended posts can join later as another candidate source.
11. **Out of scope:** Ads, stories, direct messages, search and notifications are left out.
12. **Order:** The feed is ranked. A chronological feed is kept as the baseline and as the fallback.
