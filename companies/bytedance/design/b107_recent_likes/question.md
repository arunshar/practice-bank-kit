# b107: Like counts and top posts in the last minute

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** 60 min slot | **Reported month:** not stated | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported ByteDance interview (month not shown). The report is only a short summary, so it confirms the topic and the three reads below. Every number and every edge rule in this entry is a stated assumption.

## Problem

People like posts on a social platform all day. Design the backend that answers three questions about the likes of the last minute:

- **One post:** How many likes did this post receive in the last minute? The answer must be exact.
- **Global top list:** Which posts received the most likes in the last minute across the whole platform?
- **Regional top lists:** Which posts received the most likes in the last minute within each region?

All three answers must use the same one-minute window. A post's count and its place in a list should therefore agree with each other.

Your design should cover the write path for a like, the way old likes leave the window, the ranking, the read path, and the behavior under failures. The summary leaves several points open, so ask about them before you draw anything.

## Examples

The sources show no example. This small trace was written for this bank. It assumes that the window for time `T` holds every like with a time from `T - 60` up to but not including `T`, in seconds.

| Like time | Post | Region of the like |
|---|---|---|
| 39.9 | P1 | BR |
| 40.0 | P1 | BR |
| 55.2 | P2 | US |
| 70.5 | P1 | US |
| 88.0 | P2 | US |
| 99.9 | P2 | US |
| 100.0 | P1 | BR |

| Read | Answer at T = 100 | Answer at T = 101 |
|---|---|---|
| Count of P1 | 2 | 2 |
| Count of P2 | 3 | 3 |
| Global top 2 | P2 (3), P1 (2) | P2 (3), P1 (2) |
| US top 2 | P2 (3), P1 (1) | P2 (3), P1 (1) |
| BR top 2 | P1 (1) | P1 (1) |

P1 keeps the count 2 at T = 101 because one like left the window at the same step as another like entered it.

## Constraints

- The window is one minute.
- The count for a single post must be exact.
- The count and both kinds of top list must share the same window.
- The sources give no traffic, no list size, no freshness target and no number of regions.

## Variants

The sources show no variant. These practice variants were written for this bank:

- **Post region:** A post belongs to the region of its author, and every like counts toward that region.
- **Small scale:** The platform receives 500 likes per second, and the team wants the simplest system that works.
- **More windows:** The product also wants the last 5 minutes and the last hour.

## Follow-ups

The sources show no follow-up. These likely questions were written for this bank:

1. What does "exact" mean when likes arrive on many machines with different clocks?
2. A celebrity post receives 100,000 likes per second. What breaks first?
3. Why is a heap of size K not enough for the top list?
4. A user likes, unlikes and likes again within one minute. What is the count?
5. An aggregator crashes. How do you recover without counting a like twice?
6. Could you use Redis sorted sets or a Count-Min sketch here?
7. How would the design change if the answer had to be exact at the instant of the request?
8. What happens when one data center is cut off from the others?
9. How do you stop bots from buying a place in the list?

## Assumptions

1. **Unlike:** An unlike lowers the count when its like is still inside the window. The count is therefore the number of users whose current like on the post was made in the last minute.
2. **Repeated likes:** One user adds at most 1 to a post's count. A new like after an unlike gets a new time.
3. **Clock:** The server that commits the like assigns its time. The time on the phone is ignored.
4. **Window:** The window moves in steps of one second, and it is always 60 full seconds. Each answer states the time `T` that it describes.
5. **Exactness:** The count is exact for the stated `T`. The answer can be a few seconds old, but it is never an estimate.
6. **Region:** The region is that of the person who likes. The server decides it when the like commits, and it stays fixed for that like.
7. **List size:** The product shows up to 100 posts per list. Ties go to the lower post ID, so the order is always the same.
8. **Regions:** There are 200 regions, and there is one global list.
9. **Freshness:** An answer is at most 3 seconds old at the 99th percentile.
10. **Traffic:** The platform receives 10 billion likes per day. The design peak is 500,000 likes and 50,000 unlikes per second.
11. **Reads:** The peak is 100,000 count reads and 20,000 list reads per second.
12. **Eligibility:** Deleted, private and blocked posts never appear in a list.
