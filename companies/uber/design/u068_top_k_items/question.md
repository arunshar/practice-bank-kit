# u068: Top-K popular items

**Kind:** system-design | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design, 60 minutes | **Reported month:** last asked in Mar 2026 | **Mentions:** 3 in the six months before May 2026, 0 from May to Oct 2026 | **Difficulty:** hard

**Source:** a reported Uber interview (Mar 2026). Its frequency label is "medium". A trend guide gives the mention counts, and it groups the question with the Uber Eats design prompts. The Problem, the numbers and the variants marked "reported" come from the question page. The practice form under Variants is this bank's own.

## Problem

Design a service that returns the K most popular items over a recent time window.

The reported form is set in a food delivery app. People view menu items and order them, and each action produces an event. A caller asks: "What are the top K items of restaurant R over the last N minutes, hours or days?"

The service has to do two jobs:

- It takes in view events and order events at a high rate.
- It answers the query for one restaurant, for any supported N, with the top K items.

The interviewer expects you to compare these choices and to defend one side of each:

1. Do you run a batch path and a streaming path together, or a streaming path alone?
2. Do you count exactly, or do you accept an estimate?
3. How do you split the data and the work by restaurant?

Settle the meaning of "popular", the window and the slices before you draw anything. Starting to draw too early is the most common reported mistake. Write down the read API and the event format as well. Several candidates skipped the API and were asked for it.

## Examples

**Example 1 (from the source, shopping home page):** The request asks for `segment=global` and `limit=20`. The service returns 20 products that can be bought right now, each with its title, image and price. A product that is out of stock does not appear, and the list still has 20 entries when enough products are available.

**Example 2 (mine):** The order counts of one restaurant in one window are below, and the query asks for K = 2.

| Item | Orders in the window |
|---|---|
| burger | 120 |
| ramen | 90 |
| salad | 40 |

The result is `burger` with 120 and then `ramen` with 90.

**Example 3 (mine):** The window is one hour and K = 1. At 12:00, `burger` has 120 orders, and 50 of them were placed between 11:00 and 11:05. `ramen` has 90 orders, all placed after 11:30. No new order arrives. The 12:00 result is `burger` with 120, and the 12:05 result is `ramen` with 90, because `burger` has dropped to 70.

## Constraints

These numbers come from the source.

| Quantity | Reported value |
|---|---|
| Event rate | more than 1 million per second over all restaurants |
| Event size for planning | 1 KB |
| Query latency | 100 to 500 ms at p99 |
| K | 10 to 100 |
| N | 5 minutes to 30 days |
| Number of restaurants | millions |
| Shopping home page form | about 200 million clicks a day, with a peak of 20 times the average |

## Variants

The first six are reported.

1. **Restaurants per city:** Return the top K restaurants of one city.
2. **Search queries:** Return the top K search queries over the whole app.
3. **Offline batch only:** The result may be a day old.
4. **Near real time:** The result must be fresh within about a minute.
5. **Popular products for a shopping home page:** Rank products by recent clicks. The list can be split by market, category, device type, or signed-in and anonymous visitors.
6. **Weighted signals:** A purchase counts more than an item added to the cart, and that counts more than a click. The source uses 10, 3 and 1 as an example.
7. **Practice form (this bank's own):** Serve one global list and one list for each of 500 cities, for the last hour only, moving forward one minute at a time. Use 100,000 events per second on average with a peak of 3 times that, 10 million active items in an hour, 1,000 reads per second, and a read latency below 50 ms at p99.

## Follow-ups

The first eight are reported, or they restate a point that the page tells candidates to prepare.

1. K can be larger than 100. How does a caller page through the result?
2. Item names exist in several languages. What do you count, and what do you return?
3. An item is removed from the menu in the middle of a window. What happens to the list?
4. One item in a big city suddenly gets a large share of the traffic. Which part overloads first, and what do you do?
5. The batch job finishes late and has different counts. How do you keep it from replacing fresher results?
6. Bots and the restaurant's own staff click on an item. How do you keep the ranking honest?
7. Compare a fixed hourly window with a window that slides. What does the sliding one need to keep?
8. Write pseudocode for the update step of the streaming path.

These follow-ups are mine.

9. Some events arrive late or out of order. What happens to them, and what does the caller see?
10. The same event is delivered twice. How do you make sure that it counts once?
11. A customer cancels an order. How does the count change?
12. How do you prove that the published totals are correct?

## Assumptions

1. **Item:** An item is one menu entry of one restaurant, named by `item_id`. It belongs to one restaurant and one city.
2. **Popularity:** The default ranking uses orders. The same pipeline counts views as a second metric, and views make most of the load.
3. **Order count:** One order line counts once, whatever its quantity, so a single bulk order cannot dominate. It counts when the restaurant accepts the order.
4. **Cancellation:** A cancellation after acceptance adds -1 in the minute when it happens. A count is never shown below zero.
5. **Window edges:** A window ends at the last full minute. Its start is exact to the minute for N up to 24 hours and is rounded down to the hour for a longer N. The response states both edges.
6. **Time:** The time on the event decides its window. The arrival time does not. Day boundaries are in UTC.
7. **Freshness:** The last minute is visible a few seconds after it ends. Its count is final 2 minutes later.
8. **Accuracy:** Counts of one restaurant are exact for events that arrive at most 2 minutes late. The batch path adds the events that arrive later.
9. **Duplicates:** Two deliveries of one event share the same `event_id`, `item_id` and event time.
10. **Ties:** Higher counts come first. Equal counts are ordered by `item_id`, ascending.
11. **Availability:** The counts measure demand. The read path removes items that cannot be ordered at that moment, and the returned list can be shorter than K when too few items remain.
12. **Planning sizes (mine):** There are 1 million restaurants with about 100 menu items each, and the service gets 50,000 queries per second.
