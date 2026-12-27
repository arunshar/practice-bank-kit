# l061: Ranked news feed or timeline

- **Kind:** system-design
- **Topic:** ML system design
- **Roles:** SWE
- **Level:** The report gives no level.
- **Round:** Onsite system design. The source page shows no length for this question, and design rounds in the same loop are reported at about 60 minutes.
- **Reported month:** Aug 2026
- **Difficulty:** medium
- **Mentions:** 1
- **Source:** a reported LinkedIn interview (Aug 2026)
- **Related entry:** l069 covers the ranking model for a feed. This entry covers the system around that model.

## Problem

You are building the home feed of a social product. A member opens the app and sees posts written by the accounts that the member follows.

The system must do four things:

1. It assembles each member's feed from the posts of followed accounts.
2. It orders the feed by a ranking score, so a plain newest-first list is not enough. You may treat the ranking model as a black box that somebody else owns.
3. It keeps a limited number of recent entries in each member's inbox. A member who scrolls past that window still gets older posts, and the read path finds them.
4. It shows a member's own new post in that member's feed immediately after publishing.

Design the publish path, the storage, the cache and the read path. Explain how the paths fit together.

## Examples

The source gives no worked example. These small cases were written for this bank, and they show the expected behavior.

| Situation | Expected result |
|---|---|
| Member A follows B and C. B posts p1 and C posts p2. | A's feed holds p1 and p2 in score order, and p2 may appear below p1 even though it is newer. |
| A publishes p3 and reloads at once. | The first page of A's feed contains p3. |
| B has 300 followers and publishes p4. | The followers can see p4 within a few seconds. |
| D has 10,000,000 followers and publishes p5. | The publish call returns quickly, and it does not wait for 10,000,000 inbox updates. |
| A scrolls past the last entry held in the inbox. | The feed continues with older posts and shows no duplicates. |

## Constraints

- Reads greatly outnumber writes.
- An ordinary post may take seconds to reach followers.
- The author must see the new post with no such delay.
- Some creators have millions of followers, so the publish call cannot fill every follower's inbox before it returns.
- Inbox history is bounded.
- The source gives no member count, request rate, latency target or retention period. Ask for these numbers, or state your own.

## Variants

- **Short form:** The listing page describes the same problem in two sentences: a ranked feed, a workload with many reads, and freshness measured in seconds. It adds no requirement.
- **Other variants:** The source reports none.

## Follow-ups

The source reports no follow-up from the interviewer. Its preparation notes suggest three things to rehearse:

1. Put numbers on one post by a creator with a very large audience, and show the point where your design changes its behavior.
2. Draw the publish, inbox, cache and read paths one at a time, and then show where they meet.
3. Compare the consistency that followers get with the consistency that the author gets.

The next questions were written for this bank as practice:

4. An account grows from 40,000 to 60,000 followers this week. What changes, and can a post be lost or shown twice?
5. A member returns after six months. What does the first page load do?
6. The member unfollows an account, or an author deletes a post. When does the content disappear?
7. The ranking order changes while the member scrolls. How do you avoid repeats and gaps?
8. The whole inbox cache is lost in one region. What happens in the next ten minutes?
9. The member publishes on a phone and refreshes on a laptop that reaches another region. Does the post appear?
10. The feed should also hold recommended posts from accounts that the member does not follow. Where do they enter?

## Assumptions

Every number here is a choice made for this bank. None comes from the source or describes LinkedIn's real traffic.

1. **Daily members:** 200 million members open the feed on a normal day.
2. **Reads:** Each member loads 10 feed pages a day across 4 sessions, and a page holds 20 posts.
3. **Writes:** Members publish 10 million posts a day.
4. **Followers:** A post by an ordinary author reaches 300 followers on average.
5. **Peak:** Peak traffic is 3 times the daily average.
6. **Freshness:** An ordinary post reaches 95% of its active followers within 5 seconds.
7. **Latency:** The first page returns within 200 ms at p95, measured at the server.
8. **Inbox bound:** An inbox holds the 500 most recent entries.
9. **Older history:** The read path can go back 12 months. Older posts stay on the author's profile.
10. **Follow model:** Following is one-way. A mutual connection counts as two follows.
11. **Own post:** "Immediately" means that every first-page request started after a successful publish response includes the post. The guarantee lasts 10 minutes or until the member has seen the post.
12. **Ranking:** The model is a service with a fixed contract. It takes a viewer and a list of candidates, and it returns scores.
13. **Media:** Images and video go to an object store and a CDN. The post holds only references to them.
14. **Out of scope:** Ads, recommended posts, notifications and the comment system are left out, except where a follow-up asks about them.
