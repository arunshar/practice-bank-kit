# i039: Leaderboard of the most clicked posts per category

**Metadata:** kind system-design | topic ML system design | roles SWE | level not tagged | round onsite system design, 60 minutes | difficulty medium | frequency medium | reported Jul and Oct 2026 (last asked 21 Oct 2026) | mentions 2

**Source:** a reported Pinterest interview (Oct 2026). A trend guide adds the second mention and the July report, but it gives only the title and three keywords.

## Problem

Every post on the platform belongs to one or more categories, such as recipes or home decor. Users click on posts all day. Design the service that answers one question: which K posts in a given category have the most clicks right now?

The same service should be able to rank pins or users inside a category. A new click should change the board within a short delay.

Your design must cover six points:

1. It has an API that a client calls to read a board.
2. It updates scores as clicks arrive.
3. It orders equal scores by a fixed rule, so that two reads of the same data never disagree.
4. It works with millions of categories.
5. It survives a category that receives far more clicks than the others.
6. It supports boards over a past period or over a window that moves with time.

Interviewers expect you to open with one Redis sorted set per category. They then spend the round on the number of categories, the write rate and consistency.

## Examples

The source gives no example data. The two examples below were made for this bank.

**Example 1, a tie:** The rule here is that more clicks win, and then the post with the earlier last click wins.

| Post | Clicks | Minute of its last counted click |
|---|---|---|
| B | 5 | 10:02 |
| C | 5 | 10:01 |

C ranks above B. If B receives one more click, B has 6 and ranks first. The tie rule must never beat a real difference of one click.

**Example 2, a rolling window:** The window is three one-minute buckets, and K = 2.

| Bucket | A | B | C |
|---|---|---|---|
| 10:00 | 5 | 2 | 0 |
| 10:01 | 1 | 2 | 5 |
| 10:02 | 0 | 1 | 0 |
| 10:03 | 0 | 1 | 0 |

| Read during | Live buckets | Totals | Top 2 |
|---|---|---|---|
| 10:02 | 10:00 to 10:02 | A 6, B 5, C 5 | A, C |
| 10:03 | 10:01 to 10:03 | A 1, B 4, C 5 | C, B |

A falls from first place to third when the 10:00 bucket expires. B enters the top 2 although it was outside it one minute earlier.

## Constraints

- There are millions of categories.
- Results are near real time. The source does not state the allowed delay.
- Ties must be broken in a deterministic way.
- Some categories are hot.
- Both historical and rolling windows are in scope.
- The source gives no value for K, the click rate, the read rate or the retention time. The candidate must propose them.

## Variants

- **Entity:** The board ranks posts, pins or users.
- **Window:** The board covers all time, a rolling window or a past period.

## Follow-ups

1. How do you break ties so that the order is always the same?
2. What do you do when one category receives a large share of all clicks?
3. How does the rolling window work, and what happens when its oldest bucket expires?
4. How much delay does batching add, and how many writes does it save for a hot category?
5. How stale may a board be, and what does a reader see while updates are still in flight?
6. How do you serve millions of categories, most of which are quiet?

Follow-ups 1 to 3 are the reported ones. Follow-ups 4 to 6 restate points that the source asks a candidate to prepare.

## Assumptions

These choices are mine, because the reports leave the points open. State them aloud and let the interviewer change them.

1. **Click rate:** There are 1 billion clicks per day. The design target is 100,000 clicks per second at peak.
2. **Categories:** There are 5 million categories, and about 1 million receive a click on a given day. The list is flat. A post has 1 to 3 categories, with an average of 1.5.
3. **K:** The default is 20 and the maximum is 100.
4. **Reads:** The peak is 100,000 board reads per second.
5. **Windows:** The boards are the last hour, the last 24 hours, the last 7 days and all time.
6. **Freshness:** The one-hour board is at most 5 seconds behind at p99. The other boards are at most 15 seconds behind.
7. **Consistency:** Boards are eventually consistent. Every response states the time that it covers.
8. **Tie rule:** More clicks win. Next, the post whose last counted click has the earlier minute wins. Last, the larger post ID wins, which means the newer post, because IDs grow with time and have a fixed width.
9. **What counts:** Each click has a `click_id`, and a retry of the click carries the same ID. It counts once. Known bots are removed first.
10. **Late clicks:** A click counts by its own time. It is accepted by a window while its bucket is live, for up to 24 hours. Older clicks go only to the archive and the batch job.
11. **Change of category:** Past clicks stay in the category where they happened. New clicks go to the new category.
12. **Users as entities:** A user's score in a category is the sum of clicks on that user's posts there.
13. **History:** Past periods are answered by the hour, and such a query may take a few seconds.
