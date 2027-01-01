# h055: Design the home page backend with search, availability and ranking

**Metadata:** kind system-design | topic ML system design | roles SWE | level senior or staff, with one related report from an L9 backend loop | round onsite system design, 60 minutes | reported Mar 2026 (last asked 29 Mar 2026) | mentions 1 | difficulty hard | frequency single report

**Source:** a reported Airbnb interview (Mar 2026). The requirements in the Problem section and the first three follow-ups come from the source. The examples, the traffic numbers and the other follow-ups were written for this bank.

**Related entries:** h051 covers the booking pipeline and is the prompt to prepare next to this one. h061 and h063 cover the ranking model in more depth for machine learning roles.

## Problem

A guest opens Airbnb and sees homes that suit them. The guest may then enter a place, dates and a party size, and expects homes that are open for those dates in a useful order. Design the backend that serves this experience.

**What the source requires:**

1. **Search:** The guest can type free text and can filter by location, dates, number of guests, price band and amenities.
2. **Availability filtering:** The results must respect the requested dates.
3. **Ranking:** The order is personal. It uses features of the guest and features of the listing.
4. **Latency:** The guest gets an answer in under one second at p95.
5. **Scale:** The catalog holds tens of millions of homes, and the user base is in the hundreds of millions. At peak, guests send thousands of queries per second. Reads are far more frequent than writes.
6. **Freshness:** A listing edit may take seconds to appear. Ranking signals may be minutes old.

The report describes this as the version of the booking system prompt for senior and staff candidates. It puts more weight on the recommendation layer, so plan to spend real time there. The booking transaction itself matters less here, but you must say how the search side stays in step with it. The source adds that the senior signal is the depth of the machine learning integration. So name the point in the request where each model runs and the way its inputs are fetched. Then explain how live and stored feature values stay in agreement.

## Examples

The source shows no examples. The cases below were made for this bank, and they fix the expected behavior.

**One listing's calendar:** Night 0 is tonight, and 1 means open.

| Night | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Open | 1 | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 1 | 1 |

| Case | Request | Expected result |
|---|---|---|
| 1 | Check in on day 3 and check out on day 6. | The stay uses nights 3, 4 and 5, so the listing matches. |
| 2 | Check in on day 0 and check out on day 3. | Night 2 is taken, so the listing does not match. |
| 3 | Check in on day 0 and check out on day 2. | The stay uses nights 0 and 1, so the listing matches even though night 2 is taken. |
| 4 | Any 3 nights within the 10 days. | The stay can start on day 3 or day 4. |
| 5 | The guest has given no dates and opens the home page. | The page shows homes that have an open stay in a stated window, and each shelf says which dates its prices refer to. |
| 6 | Another guest books nights 3 to 5 while the results are on screen. | The booking service rejects a second booking, and the listing soon leaves the search results. |
| 7 | The ranking model does not answer in time. | The guest still gets available homes in a sensible simpler order. |

## Constraints

- The source gives ranges and no exact numbers. Agree on exact values with the interviewer.
- The source does not name a target for stale availability. Ask for one, because it decides how much work the final check must do.
- The round lasts 60 minutes.

## Variants

The source shows no variants of this prompt. Two related prompts in this bank change the focus:

- **Booking pipeline (h051):** The center is the hold, the payment and the race on one listing and date.
- **Ranker only (h061):** The candidates are given, and the whole round is about the model.

## Follow-ups

The source asks candidates to prepare these three, and it calls the first one the most common deep dive.

1. How do you rank for a guest with no history, and how does a new listing get its first bookings?
2. What do you gain and lose with a two-tower model as the light ranker?
3. Which features live online and which live offline? How do you keep the two in agreement, and how do you limit how old they get?

The next three questions were reported for the related booking prompt (h051), and they fit this one well:

4. How does the read path scale?
5. How do you page through search results efficiently?
6. Which relational indexes serve the date and location filters?

The last questions were written for this bank as extra practice. They were not reported.

7. How do you support flexible dates, such as any 3 nights in June?
8. A listing appears open in search but is already booked. How often is that acceptable, and how do you reduce it?
9. One city gets ten times its normal traffic during a large event. What happens?
10. Why can a normal A/B test give a wrong answer in a marketplace?
11. How would you roll out a new ranking model safely?

## Assumptions

Each line settles an open point for this bank. The source gives only ranges, and the exact numbers are ours.

- **Scope:** The design covers the home page before a search and the results page after one, because both share retrieval, availability and ranking.
- **Catalog:** There are 20 million active listings (source: tens of millions), and hosts open calendars for up to 365 nights ahead.
- **Traffic:** There are 200 million registered users (source: hundreds of millions) and 40 million daily visitors. Each one makes 2 home page loads and 3 search requests on average. Peak traffic is 4 times the average.
- **Page size:** A home page has 6 shelves of 8 cards. A search page has 20 cards.
- **Bookings:** Guests make 500,000 bookings per day.
- **Latency:** The source asks for under one second at p95. We give the server 300 ms of that, and the rest covers the network and drawing the page.
- **Freshness:** A calendar change or a listing edit reaches the search index within 10 seconds at p99. Counts that feed the ranker are at most 5 minutes old.
- **Consistency:** Search may be slightly stale. The booking service is the only authority, and it never confirms one night twice.
- **Dates:** A stay covers the nights from check-in up to, but not including, check-out.
- **No dates given:** A home qualifies if it has at least one bookable stay in the shelf's date window.
- **Machine learning depth:** The answer designs the full ranking system at the level a strong backend engineer should reach. h061 goes deeper into the model.
- **Out of scope:** Payment, refunds, messaging, ads and image storage are out of scope.
