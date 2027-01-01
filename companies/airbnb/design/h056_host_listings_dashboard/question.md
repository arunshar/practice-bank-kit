# h056: Speed up the host listings page with totals per listing

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged, with one related report from a G8 loop | round onsite system design, 45 minutes | reported Jan 2026 (last asked 10 Jan 2026), with a related report from Dec 2025 | mentions 1 | difficulty medium | frequency single report

**Source:** a reported Airbnb interview (Jan 2026). The three tables, the two numbers, the latency target and the first four follow-ups come from the source. The example, the sizes and the other follow-ups were written for this bank.

## Problem

Hosts have a dashboard page that lists their homes. The host chooses a start date and an end date, and the page shows summary numbers for each listing over that period. Two of those numbers are the nights that were booked and the average price.

**What the source gives:**

- There are three large tables: `Listings`, `Reservations` and `Pricing`.
- For each listing of the host, the page needs `nights_booked` and `avg_price` for the chosen range.
- The page must answer in under one second.

The page already exists, and it works well for small hosts. It gets slow for a host who has 100 or more listings.

Your task has two parts:

- **Diagnose:** Explain how you would find the cause of the slowness, and name the likely causes.
- **Redesign:** Change the queries, the schema and the serving path so that the page is fast for large hosts.

The source expects you to explain the bad query plan before you offer a fix. Expect hard questions about the schema. A cache alone is a weak answer.

The source tags the problem with scaling, caching, query optimization, schema design and SQL.

## Examples

The source gives no worked example beyond a host with more than 100 listings. The case below was made for this bank, and it fixes the meaning of the two numbers. The last column comes from `Pricing`, which has one price for each listing and date.

The host picks 1 Oct 2026 to 1 Nov 2026, and the end date is not included.

| Listing | Reservation | Stay (check-out is not a night) | Status | Price per night |
|---|---|---|---|---|
| A | R1 | 29 Sep to 3 Oct | confirmed | 100 each |
| A | R2 | 10 Oct to 14 Oct | confirmed | 150, 150, 200, 200 |
| A | R3 | 20 Oct to 22 Oct | cancelled | 150 each |
| B | R4 | 30 Oct to 2 Nov | confirmed | 80 each |
| C | none | | | |

| Listing | Nights booked | Booked value | Average price |
|---|---|---|---|
| A | 6 | 900 | 150.00 |
| B | 2 | 160 | 80.00 |
| C | 0 | 0 | not available |
| All | 8 | 1,060 | 132.50 |

Three details matter here:

- R1 and R4 cross the edge of the range, so only the nights inside it count.
- The average for A is 900 / 6 = 150. The average of the two reservation averages is 137.50, which is wrong.
- Listing C still appears, although it has no bookings.

## Constraints

- The page becomes slow at 100 or more listings per host.
- The host can pick any date range, so the set of possible ranges is large.
- The page must answer in under one second (source).
- The source names the tables, and it gives no columns, no traffic and no freshness target. Agree on them with the interviewer.
- The round lasts 45 minutes, which is shorter than the usual 60 minute design round.

## Variants

The source reports no variants.

## Follow-ups

**Reported topics:** The source asks candidates to prepare these four.

1. Write the bad SQL and the good SQL side by side, and explain how the two plans differ.
2. Sketch the schema of a daily summary table in under 3 minutes.
3. Do you update the summary from a stream of events or in a nightly batch? Pick one and defend it.
4. A reservation is canceled after its nights were added to the summary. What happens?

**Practice follow-ups written for this bank:**

5. The host wants to sort by nights booked or by average price. How does paging work?
6. One host has 5,000 listings and picks a full year. What changes?
7. A guest cancels while the host is looking at the page. What does the host see, and when?
8. How do you move to the new table without downtime or wrong numbers?
9. The product team wants occupancy rate and median price as well. Which of them fits the design?
10. The listings use several currencies. What does the total row show?
11. You have one day to ship a fix. What do you ship?

## Assumptions

| Open point | Choice for this entry |
|---|---|
| Current schema | `listings` has one row per home and names its host. `reservations` has check-in, check-out and status. `pricing` has one row per listing and date with the nightly price. All three sit in one relational database. |
| Current code | It is either one query that joins all three tables, or a loop with separate queries for each listing. The answer covers both. |
| Price of a booked night | It is the `pricing` row of that date. A booked night keeps its price, even when the host later changes the price of open nights. |
| Date range | The start is included and the end is excluded. The longest range is 366 days. |
| Night booked | It is one listing on one calendar date with a confirmed or completed reservation. Cancelled stays do not count. |
| Calendar date | It is the local date at the listing, so no time zone conversion is needed. |
| Average price | It is the total nightly price of booked nights divided by the number of booked nights. Fees and taxes are left out. |
| No bookings | Nights show 0, and the average is null. |
| Freshness | A change shows within 1 minute. The page displays the time of its data. |
| Latency target | The source asks for under one second for the page. The server gets 300 ms of that at p99, for a host with 100 listings and a one month range. |
| Large host | The design must also work for 5,000 listings. |
| Listing owner | The page shows the listings that the host owns now, with the nights that were booked under that host. |
| Access | The host and approved co-hosts can see the page. |
