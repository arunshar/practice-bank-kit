# u078: Driver review leaderboard

**Kind:** system-design | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design | **Reported month:** Aug 2026 | **Mentions:** 1 for May to Oct 2026 | **Difficulty:** simple (the candidate's view)

**Source:** a reported Uber interview (Aug 2026). The report was posted in Aug 2026, and its header places the interview between Apr and Jun 2026.

## Problem

Design a leaderboard that ranks drivers by the reviews that riders give them.

The report gives only this one-line prompt. It states no scale, ranking formula, region, time window or freshness target. A large part of the round is therefore to ask for these points and to settle them early.

A complete design should cover these parts, which this bank adds to make the drill concrete:

- Accept a review after a trip, and count it once.
- Turn many reviews into one fair score for each driver.
- Return the top K drivers of a board.
- Return one driver's own rank and the drivers next to them.
- Keep the board correct when a review is edited, removed or leaves the time window.

## Examples

The report gives no example data. The small case below was made for this bank, and it shows why the ranking formula matters. The city average is 4.70 stars.

| Driver | Reviews | Sum of stars | Plain average |
|---|---|---|---|
| A | 3 | 15 | 5.00 |
| B | 400 | 1,960 | 4.90 |
| C | 60 | 297 | 4.95 |
| D | 2,000 | 9,760 | 4.88 |

- **Order by plain average:** A, C, B, D
- **Question to settle:** Should driver A be first after only three reviews?

## Constraints

- The report states no numeric limits.
- The trend guide files the question under ranking and top-k.
- The candidate must state capacity numbers and targets. The values that this bank uses are in the Assumptions section.

## Variants

- **Reported comparison:** The candidate described the question as an easy variation of a frequently asked heatmap design, joined with the leaderboard part of a LeetCode problem. The heatmap in this bank is u072. The report does not name the LeetCode problem.
- **Bank practice variants:** These are not in the report.
  1. Rank by the last 500 reviews, with no time window.
  2. Offer a worldwide board next to the city boards.
  3. Offer weekly and all-time boards.

## Follow-ups

The report lists no follow-up questions. These are likely ones, written for this bank:

1. How do you treat a driver with very few reviews?
2. A rider edits a review, or support removes it. What changes?
3. How does a driver see their own rank when they are far from the top?
4. How does the design change for a worldwide board?
5. The ranking store loses all its data. How do you recover?
6. How do you stop fake or coordinated reviews?
7. Can a driver work out which rider left a bad review?
8. How would you write the leaderboard as one in-memory class?

## Assumptions

These choices are mine, because the report leaves every point open. State them aloud and let the interviewer change them.

- **Users of the board:** Drivers see it in the driver app, and city operations teams see it in an internal tool. Riders do not see it.
- **Scope:** Each driver belongs to one home city, which is the city with most of their trips in the window. The main board is the city board.
- **Window:** The last 90 calendar days in UTC, by the date on which the trip ended.
- **Review:** One rider can leave one review of 1 to 5 whole stars for one completed trip, within 30 days. The rider can edit it in that time.
- **Formula:** The formula is left open. The candidate chooses one and explains why it is fair to drivers with few reviews.
- **Minimum:** A driver needs 50 reviews in the window to be ranked. Below that, the app shows how many are missing.
- **Ties:** The driver with more reviews ranks first, and then the lower driver ID.
- **Volume:** There are 8 million active drivers and 30 million trips per day. One trip in four gets a review.
- **Largest city:** It has 200,000 active drivers.
- **Freshness:** A new review reaches the board within one minute at p99.
- **Latency:** Reads finish within 100 ms at p99 on the server side.
- **Use:** The board is for recognition. It does not set pay or decide who may drive.
