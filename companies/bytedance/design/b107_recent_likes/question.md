# b107: Like counts and top posts in the last minute

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design, 60 minutes | **Reported month:** Jun 2026 | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** medium

**Source:** a reported ByteDance interview (Jun 2026). This entry uses the full page. The page gives the three reads, the write traffic and a list of points to clarify. It gives no list size, no freshness target and no number of regions, so this entry sets them as assumptions.

## Problem

People like posts on a social platform all day. Design the backend that answers three questions about the likes of the past 60 seconds:

- **One post:** Given a `post_id`, how many likes did this post receive in the past 60 seconds?
- **Global top list:** Which posts received the most likes in the past 60 seconds across the whole platform?
- **Regional top lists:** Which posts received the most likes in the past 60 seconds within each region?

Assume about 1 million likes per second at the peak. The average is about 100,000 to 300,000 likes per second.

The source expects you to settle four points with the interviewer before you draw anything:

1. Does the 60-second window slide, or does it tumble, which means that it restarts every minute?
2. Must the numbers be exact?
3. How is the region of a like decided?
4. Does an unlike lower the count?

Your design should cover the write path for a like, the way old likes leave the window, the ranking, the read path, and the behavior under failures.

## Examples

The source shows no example. This small trace was written for this bank. It assumes that the window for time `T` holds every like with a time from `T - 60` up to but not including `T`, in seconds.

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

- The window is 60 seconds.
- The write peak is about 1 million likes per second, and the average is about 100,000 to 300,000.
- The source asks for an exact count of one post. Its notes soften this, and they ask only that the number stays near the exact one, because users see it.
- The source accepts approximate top lists, and it allows the count and the lists to use different paths. It does not ask that a count and a place in a list agree at every moment.
- Repeated likes by the same user must be removed before they are counted.

## Variants

The source shows no variant. These practice variants were written for this bank:

- **Lists that agree with the counts:** The product shows the count next to each post in a list, and the two numbers must match.
- **Post region:** A post belongs to the region of its author, and every like counts toward that region.
- **Small scale:** The platform receives 500 likes per second, and the team wants the simplest system that works.
- **More windows:** The product also wants the last 5 minutes and the last hour.

## Follow-ups

The source reports no exact follow-up from the interviewer. Numbers 1 to 6 are topics from its notes and its preparation list. The others were written for this bank.

1. How do you cut a sliding window into smaller parts, and how do old parts leave storage?
2. Why should the top lists be computed before anyone asks for them?
3. When do you accept approximate counts, and when do you need exact ones?
4. When is a design with only Redis enough, and when do you need a stream processor such as Flink?
5. What do you partition by for the global list and for the regional lists?
6. A celebrity post receives 100,000 likes per second. What breaks first?
7. What does "exact" mean when likes arrive on many machines with different clocks?
8. Why is a heap of size K not enough for the top list?
9. A user likes, unlikes and likes again within one minute. What is the count?
10. A counting process crashes. How do you recover without counting a like twice?
11. How would the design change if the answer had to be exact at the instant of the request?
12. What happens when one data center is cut off from the others?
13. How do you stop bots from buying a place in the list?

## Assumptions

1. **Unlike:** An unlike lowers the count when its like is still inside the window. The count is therefore the number of users whose current like on the post was made in the past 60 seconds.
2. **Repeated likes:** One user adds at most 1 to a post's count. A new like after an unlike gets a new time.
3. **Clock:** The server that commits the like assigns its time. The time on the phone is ignored.
4. **Window:** The window slides in steps of one second, and it is always 60 full seconds. Each answer states the time `T` that it describes.
5. **Exactness:** The count of one post is exact for the stated `T`, and it can be a few seconds old. A list may be approximate for a short time when a part of the system is slow, and it then says so.
6. **Region:** The region comes from the IP address of the person who likes. The server decides it when the like commits, and it stays fixed for that like.
7. **List size:** The product shows up to 100 posts per list. Ties go to the lower post ID, so the order is always the same.
8. **Regions:** There are 200 regions, and there is one global list.
9. **Freshness:** An answer is at most 3 seconds old at the 99th percentile.
10. **Unlike traffic:** The peak adds 100,000 unlikes per second, which is 10% of the likes.
11. **Reads:** The peak is 100,000 count reads and 20,000 list reads per second.
12. **Eligibility:** Deleted, private and blocked posts never appear in a list.
