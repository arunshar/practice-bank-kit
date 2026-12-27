# u079: Product page view counting

**Kind:** system-design | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer, full-time | **Level:** untagged | **Round:** onsite system design, reported as the bar raiser round | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Uber interview (May 2026). A trend guide lists the same question once, with the keywords counters and analytics.

**Coverage:** The candidate's own report describes this round in one line. The detailed requirement list comes from the question card attached to that report. The source shows no solution, no numbers and no examples.

## Problem

A large online store, similar to Amazon, has one detail page for each product. Design the system that counts how often each of these pages is viewed.

The system must do three things:

1. It records one view each time a person opens a product detail page.
2. It adds up the views for each `product_id`.
3. It returns the count, so that the page or another service can show it.

The answer must cover these topics:

- Estimate the traffic and the capacity.
- Describe the data model, how the counters are stored, and how they are sharded.
- Keep counts correct and fast when many people open pages at the same moment. Discuss atomic increments, batched or asynchronous writes, and caching.
- Compare counts that are almost live with counts that catch up later.
- Control abuse if it is needed, for example by counting a user or session once within a time window.
- Handle a product that gets far more traffic than the others (a hot key).
- Define the write endpoint and the read endpoint.
- Draw the architecture as text, show how the data flows, and explain the main decisions.

## Examples

The source gives no example. Both examples here were made for this bank.

**Example 1:** Five different opens arrive, and the first one is also sent twice.

| Event | Product | Viewer | Opened at |
|---|---|---|---|
| e1 | P1 | u1 | 10:00 |
| e1 (network retry) | P1 | u1 | 10:00 |
| e2 | P1 | u1 | 10:05 |
| e3 | P1 | u2 | 10:06 |
| e4 | P1 | u1 | 10:31 |
| e5 | P2 | u3 | 10:32 |

| Product | Count of every open | Count with a 30-minute limit per viewer |
|---|---|---|
| P1 | 4 | 3 |
| P2 | 1 | 1 |

- The retry of e1 never changes a count, because it is the same open.
- The 30-minute rule drops e2, because u1 already had a counted view at 10:00.
- It keeps e4, which comes 31 minutes after that counted view. The dropped view e2 does not restart the clock.

**Example 2:** P1 has 500 views, and 100 different people open its page in the same instant. The count must reach 600. A design that reads 500, adds one and writes 501 loses most of these views.

## Constraints

The source states no numbers. These are practice values.

| Quantity | Practice value |
|---|---|
| Page opens | 1 billion per day |
| Peak | 5 times the average, and 10 times in a major sale |
| Catalog | 500 million products |
| Products viewed on one day | 100 million |
| Hottest single product | 20,000 opens per second |
| Places that show a count | every product page, and listing pages with 20 products each |
| Listing page opens | 500 million per day |
| Freshness | a view appears in the count within 30 seconds at p95 |
| Read latency | below 50 ms at p99 |
| Accuracy | within 0.1 percent of the accepted events in the live count |

The page must still load when the counting system is down.

## Variants

The source describes one main form with one optional part:

- **Reported form:** Every page open counts as one view.
- **Reported option:** Repeated views by the same user or session count once within a time window.

These practice variants were added for this bank:

- **Unique viewers:** Show how many different people viewed the product.
- **Recent views:** Show the views of the last hour or the last 24 hours.
- **Seller analytics:** Give each seller a daily history of views.
- **Small store:** Serve one million views per day with as few parts as possible.

## Follow-ups

The source lists no separate follow-up. Its topic list suggests the first five, and the others are practice questions:

1. Two requests increase the same counter at the same time. How do you avoid losing one?
2. The write times out and the client tries again. How do you avoid counting twice?
3. A product goes viral and gets 20,000 views per second. What breaks first?
4. How stale may the count be, and what does a fresher count cost?
5. A seller runs a script that opens the page all day. What do you do?
6. The stream job stops for one hour. What do users see, and how do you recover?
7. How do you prove that the counts are right?
8. The product now needs unique viewers. What changes?
9. The product now needs views in the last 24 hours. What changes?
10. The store runs in several regions. Where does each count live?
11. The store has one million views per day. Which parts would you remove?

## Assumptions

- **Total or unique:** The main count is total views, because the prompt records one view for each open. Unique viewers are a variant.
- **Two numbers:** The system keeps `views` (every accepted open) and `qualified_views` (after the 30-minute limit). The page shows `views`, and a product setting can switch it to `qualified_views`.
- **Retry:** Every open has its own `event_id`. A repeated `event_id` never counts, whether or not the limit is on.
- **Time window:** A view qualifies when the same viewer has no qualified view of that product in the previous 30 minutes. A dropped view does not extend the window.
- **Viewer:** The viewer is the signed-in user, or else the session cookie. The system stores a keyed hash and never the plain ID.
- **Refresh:** Reloading the page is a new open. Only the 30-minute limit removes it.
- **Late events:** An app may send a view up to 24 hours late. Older events go to the archive and are not counted.
- **Days:** Daily counts use UTC and the time when the page was opened.
- **Consistency:** Eventual consistency is acceptable, because no payment depends on this count. People do not need to see their own view at once.
- **Loss:** The system may miss a view when a browser closes before it sends the event. Once the system accepts an event, it must not lose it.
- **Scope:** The rest of the product page, search ranking and ad billing are outside the design.
