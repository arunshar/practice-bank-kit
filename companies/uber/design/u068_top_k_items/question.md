# u068: Top-K popular items

**Kind:** system-design | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** before May 2026 (the six months before the May to Oct 2026 window) | **Mentions:** 3 in that earlier period, 0 from May to Oct 2026

**Source:** a reported Uber interview (before May 2026). The source is a trend guide that gives only the title and the mention counts. It groups the question with the Uber Eats design prompts. The rest of this page follows the standard form of the problem, and the added parts are marked.

## Problem

Design a system that returns the K most popular items.

The prompt is this short in the source. The version below is the standard form, set in a food delivery app.

People view menu items and order them, and each action produces an event. A caller asks for the K items with the highest count over a recent time window, along with the count of each one. The app shows this list on its home page, so the answer must come back quickly.

Settle these points before you draw anything:

1. What is an item, and does "popular" mean views or orders?
2. How long is the window, and how old may a result be?
3. Is there one global list, or one list for each city?
4. Must the counts be exact, or is an estimate acceptable?
5. How many events are written per second, and how many queries are read per second?

The design then has to do three jobs:

- It takes in the stream of events.
- It counts events for each item inside the window.
- It answers a query with the top K items and their counts.

## Examples

The source gives no example. Both examples here are mine.

**Example 1:** The order counts in one window are below, and the query asks for K = 2.

| Item | Orders in the window |
|---|---|
| burger | 120 |
| ramen | 90 |
| salad | 40 |

The result is `burger` with 120 and then `ramen` with 90.

**Example 2:** The window is one hour and K = 1. At 12:00, `burger` has 120 orders, and 50 of them were placed between 11:00 and 11:05. `ramen` has 90 orders, all placed after 11:30. No new order arrives. The 12:00 result is `burger` with 120, and the 12:05 result is `ramen` with 90, because `burger` has dropped to 70.

## Constraints

The source states no numbers. These are practice values.

| Quantity | Practice value |
|---|---|
| Event rate | about 100,000 per second on average, made of 99,000 views and 1,000 order lines |
| Peak | 3 times the average |
| Distinct active items in the latest hour | about 10 million |
| Cities | about 500 |
| Read rate | about 1,000 queries per second |
| Read latency | below 50 ms at p99 |
| K | 1 to 100 |
| Window | the last 60 minutes, moving forward one minute at a time |
| Lateness | an event can arrive up to 2 minutes late |
| Counting rule | each accepted event counts once |

## Variants

The source reports no variant. These practice variants cover the usual forms of the problem:

- **Window length:** The window is the last hour, the last 24 hours, or all time.
- **Accuracy:** The counts are exact, or memory is limited and an estimate from a count-min sketch plus a heap is allowed.
- **Scope:** There is one global list, one list per city, or one list per cuisine.
- **Signal:** The ranking uses orders, views, distinct customers, or growth.

## Follow-ups

The source lists no follow-up for this question. It does say that Uber interviewers add scale and edge cases in the middle of a design round. These practice follow-ups fit that pattern:

1. One item gets a large share of the traffic during a promotion. How do you keep one worker from being overloaded?
2. Some events arrive late or out of order. What happens to them, and what does the caller see?
3. When is an estimated count good enough, and what do you pay for exact counts?
4. The same event is delivered twice. How do you make sure that it counts once?
5. A customer cancels an order. How does the count change?
6. How do you prove that the published totals are correct?
7. The product now wants a list for each city. What changes?
8. The product now wants the last 24 hours. What changes?
9. A restaurant tries to push its own item into the list. How do you respond?

## Assumptions

1. **Item:** An item is one menu entry of one restaurant, named by `item_id`. It belongs to one city.
2. **Popularity:** The default ranking uses orders. The same pipeline counts views as a second metric, and views set the load.
3. **Order count:** One order line counts once, whatever its quantity, so a single bulk order cannot dominate. It counts when the restaurant accepts the order.
4. **Cancellation:** A cancellation after acceptance adds -1 in the minute when it happens. The count is therefore acceptances minus cancellations in the window, and it is never shown below zero.
5. **Window:** The main design serves the last hour in one-minute steps. The 24-hour list is a second job that advances every five minutes.
6. **Scope:** The service keeps one global list and one list for each city.
7. **Time:** The time on the event decides its window. The arrival time does not.
8. **Freshness:** A preliminary result for time T appears a few seconds after T. The final result appears a few seconds after T plus 2 minutes.
9. **Accuracy:** Counts are exact for all events that arrive within the 2-minute allowance.
10. **Events that are too late:** The stream does not add them to a published final result. They go to a metric and to the raw archive, and the batch path counts them. A large difference leads to a corrected result with a higher version.
11. **Duplicates:** Two deliveries of one event share the same `event_id`, `item_id` and `event_time`.
12. **Ties:** Higher counts come first. Equal counts are ordered by `item_id`, ascending.
13. **Availability of the item:** The list ranks demand. The page that shows it hides items that cannot be ordered at that moment.
