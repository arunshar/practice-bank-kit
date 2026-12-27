# h057: Design a query system for user activity by time and region

**Metadata:** kind system-design | topic spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | roles SWE | level not shown | round 60 minutes, stage not shown | reported month not shown | mentions 1 | difficulty untagged

**Source:** a reported Airbnb interview (month not shown). Only a short summary of the problem was visible. Everything beyond that summary is marked as an assumption or a practice item.

## Problem

Employees at a travel marketplace sometimes need to see what one end user did on the site. Design the internal system that answers this question.

The employee names one end user and gets back that user's searches and bookings. Two filters narrow the result:

- **Time window:** Only activity between a start time and an end time is returned.
- **Geographic region:** Only activity that relates to a chosen area of the map is returned.

Explain how the data gets into the system, how you model and index it, and how a query runs from the request to the result page.

## Examples

The source shows no examples. The cases below were made for this bank, and they only fix the expected behavior.

User `u42` has this activity:

| Event | Kind | Event time (UTC) | Location data |
|---|---|---|---|
| e1 | search | 2026-03-02 10:00 | a small map box inside Paris |
| e2 | booking | 2026-03-02 10:20 | a listing at 48.8566, 2.3522 (Paris) |
| e3 | search | 2026-03-05 09:00 | a map box that covers all of France |
| e4 | booking | 2026-05-01 12:00 | a listing at 45.7640, 4.8357 (Lyon) |

| Case | Query for u42 | Expected result |
|---|---|---|
| 1 | March 2026, region Paris, default match | e3 (marked `overlaps`), e2, e1, newest first |
| 2 | March 2026, region Paris, `match=contained` | e2, e1 |
| 3 | March to May 2026, region France | e4, e3, e2, e1 |
| 4 | April 2026, region Paris | an empty list, plus the time up to which data is loaded |
| 5 | Any query from an employee with no valid case | a refusal, and the attempt is recorded |

## Constraints

- The load is mostly reads.
- The data may be some time behind, because batch loading is acceptable.
- The catalog is large.
- The source tags mention geohash, location, search and data modeling. Two more tags were hidden.
- The source gives no traffic numbers, latency target or retention period.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-ups. These practice items are likely next steps, and they were written for this bank:

1. What changes when one account has a million events?
2. How do you handle points near a geohash cell border?
3. What if the business now needs activity within one minute?
4. How do you answer "which users were active in this region last week"?
5. How do you delete one user's data?
6. How do you stop an employee from looking up a person without a reason?
7. What happens when a booking changes status after it was loaded?

## Assumptions

1. **Unit of query:** Each query names exactly one end user. Queries across users are a separate system, covered as a follow-up.
2. **Meaning of region for a search:** The region is the area that the user searched for. The user's own physical position is not used.
3. **Meaning of region for a booking:** The region is the location of the listing when the booking was made.
4. **Region format:** The API accepts a box, a circle or a named place. The server turns each one into a polygon.
5. **Match rule:** A search covers an area, so the default keeps any overlap and labels it `contained` or `overlaps`. A booking is a point, so it is inside or outside.
6. **Meaning of time:** The window filters on when the activity happened, in UTC, with the start included and the end excluded. Stay dates are shown but not filtered.
7. **Freshness:** Data is loaded every hour, and results are at most two hours behind in normal operation.
8. **Large catalog:** This phrase means the listing catalog. The design assumes 10 million listings, and it also plans for a large activity history.
9. **Retention:** Searches are kept for 400 days and bookings for 7 years. Legal owners must confirm both values.
10. **Identity:** Only activity tied to an account is in scope. Merged accounts resolve to one current user ID.
11. **Access:** Users of the tool need a role, an open case and a stated purpose, because the data is personal.
12. **Latency:** The target is 300 ms at p95 and 1 second at p99 for one page of 50 results.
