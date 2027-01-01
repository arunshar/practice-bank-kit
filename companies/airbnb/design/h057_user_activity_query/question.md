# h057: Design a query system for user activity by time and region

**Metadata:** kind system-design | topic spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | roles SWE | level not shown | round onsite system design, 60 minutes | reported Nov 2025 | mentions 1 | frequency single report | difficulty medium

**Source:** a reported Airbnb interview (Nov 2025). The source gives the query, the aggregation requirement, the size, the latency targets and the freshness target. Everything beyond them is marked as an assumption or a practice item.

## Problem

Employees at a travel marketplace sometimes need to see what one end user did on the site. Design the internal system that answers this question.

The system has two kinds of query:

1. **Lookup:** The input is `(user_id, start_ts, end_ts, geo_bbox)`. The output is the list of that user's search and booking events. Only events inside the time window and inside the map box are returned.
2. **Aggregation:** The output is a count and a sum of amounts for each region and time bucket. An example is the number and value of bookings in France for each day of March.

Explain how the data gets into the system, how you model and index it, and how each kind of query runs from the request to the result.

The prompt is short on purpose. The interviewer expects you to open with questions, such as who asks, whether most queries name a user or a region, and whether the work is interactive or a batch.

## Examples

The source shows no examples. The cases below were made for this bank, and they only fix the expected behavior.

User `u42` has this activity:

| Event | Kind | Event time (UTC) | Location data | Amount in USD |
|---|---|---|---|---|
| e1 | search | 2026-03-02 10:00 | a small map box inside Paris | none |
| e2 | booking | 2026-03-02 10:20 | a listing at 48.8566, 2.3522 (Paris) | 420 |
| e3 | search | 2026-03-05 09:00 | a map box that covers all of France | none |
| e4 | booking | 2026-05-01 12:00 | a listing at 45.7640, 4.8357 (Lyon) | 310 |

| Case | Query for u42 | Expected result |
|---|---|---|
| 1 | March 2026, region Paris, default match | e3 (marked `overlaps`), e2, e1, newest first |
| 2 | March 2026, region Paris, `match=contained` | e2, e1 |
| 3 | March to May 2026, region France | e4, e3, e2, e1 |
| 4 | April 2026, region Paris | an empty list, plus the time up to which data is loaded |
| 5 | Any lookup from an employee with no valid case | a refusal, and the attempt is recorded |

Suppose that `u42` is the only user with activity. This case shows an aggregation.

| Case | Query | Expected result |
|---|---|---|
| 6 | Bookings in France, March to May 2026, one bucket per month | March: count 1, sum 420. April: count 0, sum 0. May: count 1, sum 310. |

## Constraints

These come from the source:

- The history holds tens of terabytes.
- A typical lookup takes less than 1 second. Typical means one user, a window of one week and a region the size of a country.
- A query that sweeps over many users may take several seconds.
- New events may appear with a delay of up to about 5 minutes.
- The load is mostly reads, and the catalog is large.

The source gives no traffic numbers and no retention period.

## Variants

The source reports no separate variants. It asks you to compare three layouts: one that serves user queries best, one that serves region queries best, and one that serves both. You should be able to sketch the last one in under 4 minutes.

## Follow-ups

The source expects answers to the first two. The others are practice items that were written for this bank.

1. How do you index the location of an event, and which other spatial indexes did you consider?
2. Which filter should the system apply first, second and third, and why?
3. What changes when one account has a million events?
4. How do you handle points near the border of a map cell?
5. What if the business now needs activity within a few seconds?
6. How do you answer "which users were active in this region last week"?
7. How do you delete one user's data?
8. How do you stop an employee from looking up a person without a reason?
9. What happens to a lookup and to an aggregate when a booking is canceled after it was loaded?
10. Some countries require that a user's data stays in their region. What changes?

## Assumptions

1. **Unit of query:** A lookup names exactly one end user. An aggregation names no user and returns no user IDs.
2. **Meaning of region for a search:** The region is the area that the user searched for. The user's own physical position is not used.
3. **Meaning of region for a booking:** The region is the location of the listing when the booking was made.
4. **Region format:** The API accepts a box, a circle or a named place. The server turns each one into a polygon.
5. **Match rule:** A search covers an area, so the default keeps any overlap and labels it `contained` or `overlaps`. A booking is a point, so it is inside or outside. An aggregation counts a search once, at the center of its map box.
6. **Meaning of time:** The window filters on when the activity happened, in UTC, with the start included and the end excluded. Stay dates are shown but not filtered.
7. **Freshness:** Results are at most 5 minutes behind in normal operation, which is the reported target. The time is measured from the moment when the event reaches our log.
8. **Large catalog:** This phrase means the listing catalog. The design assumes 10 million listings, and it also plans for a large activity history.
9. **Retention:** Searches are kept for 400 days and bookings for 7 years. Legal owners must confirm both values.
10. **Identity:** Only activity tied to an account is in scope. Merged accounts resolve to one current user ID.
11. **Access:** Users of the tool need a role, an open case and a stated purpose, because the data is personal.
12. **Latency:** A lookup takes 300 ms at p95 and 1 second at p99 for one page of 50 results. An aggregation takes up to 1 second for a dashboard and up to 5 seconds for a wide sweep.
13. **Aggregates:** The buckets are an hour, a day or a month in UTC. Amounts are in US dollars at the rate of the booking day. The sum leaves out canceled bookings, and the count includes them. An empty bucket is returned with zeros. A real system would hide groups with very few users, and Case 6 leaves that rule out.
