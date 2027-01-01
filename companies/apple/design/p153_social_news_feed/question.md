# p153: Social news feed at large scale, with ranking added last

**Kind:** system-design | **Topic:** ML system design | **Roles:** MLE in the report, and the source's tag says SWE | **Level:** not stated | **Round:** phone screen, presented as ML system design (the source also tags it for the onsite system design round) | **Difficulty:** untagged | **Frequency:** single report | **Reported month:** Jan 2026 (last asked 14 Jan 2026) | **Mentions:** 1

**Source:** a reported Apple interview (Jan 2026). Parts of the answer are reused from the Meta bank (m084). The numbers were worked out again, and the order of the answer follows what this interviewer wanted.

## Problem

Design the feed of a social product. A person follows other people, and the feed shows the recent posts of everyone they follow.

The product needs these functions:

1. **Follow:** A user can follow and unfollow another user.
2. **Post:** A user can publish a post.
3. **Like:** A user can like a post.
4. **Read the feed:** A user sees what the followed accounts posted. The newest post comes first, or a ranking decides the order.
5. **Fresh delivery:** A new post reaches followers almost in real time.

The product runs at a very large scale.

**What the interviewer wanted:** The round was called ML system design, and the candidate applied for a machine learning role. The interviewer still expected the feed architecture first. Three subjects had to be covered before any talk of ranking:

- the choice between doing the work when a post is written and doing it when a feed is read
- what happens when an account has an enormous number of followers
- how each user's feed is cached

## Examples

The report shows no example. This small case was written for this bank to fix the expected behavior.

| Step | Event | Expected result |
|---|---|---|
| 1 | Ana follows Ben and Cho. | Ana's feed can include posts from both. |
| 2 | Ben posts P1, and a minute later Cho posts P2. | In time order, Ana's feed shows P2 and then P1. |
| 3 | Ana scrolls while Ben posts P3. | Ana's next page does not repeat P1 and does not skip a post. |
| 4 | Ana likes P1, and her phone sends the like twice. | The like counts once. |
| 5 | Ana unfollows Ben. | Ben's posts are gone from her next page. |
| 6 | Cho deletes P2. | P2 is gone from every feed. |
| 7 | An account with 50 million followers posts. | Followers see the post soon, and the service does not slow down for others. |

## Constraints

The report gives no numbers. It says only that the scale is very large and that delivery should be close to real time. Ask for the number of daily users, the posts per day, the follower counts, the freshness target and the latency target, or state your own.

## Variants

1. **Time order:** The feed is sorted by time, with the newest post first. Finish this version before you add anything.
2. **Ranked:** A model picks the order. The data flow from the first version must still hold.

## Follow-ups

The report names three subjects and gives no exact follow-up question. These practice questions were written for this bank.

1. Why not always do the work when a post is written?
2. At how many followers do you change your approach, and how do you defend that number?
3. What is stored in the cached feed of one user, and how large is it?
4. A user unfollows someone or blocks someone. What happens to posts that are already in the cached feed?
5. A person returns after three weeks. Where does the feed come from?
6. One post goes viral. Which parts get hot, and what do you do?
7. How does paging stay stable while new posts arrive?
8. You now add a ranking model. Which parts of the system change, and which stay the same?
9. Where do training labels come from, and how are they biased?
10. The ranking service is down. What does the user see?
11. How do you prove that ranking is better than time order?

## Assumptions

The report leaves everything below open. All numbers are planning figures for this bank.

1. **Users:** 500 million people use the product each day. Each one opens the feed 4 times and reads 10 pages in total. A page has 20 posts.
2. **Posts and likes:** Users write 200 million posts and give 2.5 billion likes per day.
3. **Followers:** An average post goes to 200 followers, and half of them were active in the last two weeks. The largest account has 50 million followers, and the worst case counts all of them as active.
4. **Peak:** Peak traffic is 3 times the daily average.
5. **Freshness:** 95% of new posts are visible to followers within 10 seconds, or within 30 seconds for very large accounts.
6. **Latency:** The server answers a feed request within 200 ms at p95. Downloading pictures is not part of this.
7. **Strict cases:** Deleted posts, blocks and privacy changes are checked on every page.
8. **Relations:** Following goes in one direction. A friendship is two follow relations.
9. **Content:** A post is text with optional pictures or video. Media files live in an object store behind a CDN.
10. **Out of scope:** Ads, comments, messages, search and recommended posts from strangers are left out.
11. **Order:** Time order is the first version, and it stays as the fallback after ranking is added.
12. **Round length:** The report gives no length, so the plan in the answer assumes 45 minutes.
