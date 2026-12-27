# h055: Design the home page backend with search, availability and ranking

**Metadata:** kind system-design | topic ML system design | roles SWE | level senior or staff | round 60 minutes, stage not shown | reported month not shown | mentions 1 (tagged as a single report) | difficulty untagged

**Source:** a reported Airbnb interview. Only a short summary of the prompt is available, so this entry marks clearly what was reported and what was written for this bank.

**Related entries:** h051 covers the booking pipeline and is the prompt to prepare next to this one. h061 and h063 cover the ranking model in more depth for machine learning roles.

## Problem

A guest opens Airbnb and sees homes that suit them. The guest may then enter a place, dates and a party size, and expects homes that are open for those dates in a useful order. Design the backend that serves this experience.

The report names three parts that your design must cover:

1. **Search:** Find the homes that match what the guest asked for.
2. **Availability filtering:** Remove the homes that cannot be booked for the dates in question.
3. **Ranking:** Order the remaining homes, and connect the serving path to machine learning models.

The report describes this as the version of the booking system prompt for senior and staff candidates. It puts more weight on the recommendation layer, so plan to spend real time there. The booking transaction itself matters less here, but you must say how the search side stays in step with it.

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

- The source gives no traffic numbers, latency target or catalog size. Agree on them with the interviewer.
- The source does not say how deep the machine learning part should go. Ask early, because it changes the time plan.
- The round lasts 60 minutes.

## Variants

The source shows no variants of this prompt. Two related prompts in this bank change the focus:

- **Booking pipeline (h051):** The center is the hold, the payment and the race on one listing and date.
- **Ranker only (h061):** The candidates are given, and the whole round is about the model.

## Follow-ups

The source lists no follow-ups for this prompt. The first three questions below were reported for the related booking prompt (h051), and they fit this one well:

1. How does the read path scale?
2. How do you page through search results efficiently?
3. Which relational indexes serve the date and location filters?

The next questions were written for this bank as extra practice. They were not reported.

4. How do you serve a guest who has no history and gives no destination?
5. How do you support flexible dates, such as any 3 nights in June?
6. A listing appears open in search but is already booked. How often is that acceptable, and how do you reduce it?
7. One city gets ten times its normal traffic during a large event. What happens?
8. How does a new listing get its first bookings?
9. Why can a normal A/B test give a wrong answer in a marketplace?
10. How would you roll out a new ranking model safely?

## Assumptions

Each line settles an open point for this bank. None of these numbers comes from Airbnb.

- **Scope:** The design covers the home page before a search and the results page after one, because both share retrieval, availability and ranking.
- **Catalog:** There are 8 million active listings, and hosts open calendars for up to 365 nights ahead.
- **Traffic:** There are 40 million daily visitors. Each one makes 2 home page loads and 3 search requests on average. Peak traffic is 4 times the average.
- **Page size:** A home page has 6 shelves of 8 cards. A search page has 20 cards.
- **Bookings:** Guests make 500,000 bookings per day.
- **Latency:** The server answers in 300 ms at p95 for both pages.
- **Freshness:** A calendar change reaches the search index within 10 seconds at p99.
- **Consistency:** Search may be slightly stale. The booking service is the only authority, and it never confirms one night twice.
- **Dates:** A stay covers the nights from check-in up to, but not including, check-out.
- **No dates given:** A home qualifies if it has at least one bookable stay in the shelf's date window.
- **Machine learning depth:** The answer designs the full ranking system at the level a strong backend engineer should reach. h061 goes deeper into the model.
- **Out of scope:** Payment, refunds, messaging, ads and image storage are out of scope.
