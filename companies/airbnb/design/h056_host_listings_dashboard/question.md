# h056: Speed up the host listings page with totals per listing

**Metadata:** kind system-design | topic ML system design | roles SWE | level not tagged | round 45 minutes, stage not shown | reported month not shown | mentions 1 (single report) | difficulty not tagged

**Source:** a reported Airbnb interview (month not shown). Only a short summary was visible. The task below keeps to that summary, and every added detail is marked as an assumption.

## Problem

Hosts have a dashboard page that lists their homes. The host chooses a start date and an end date, and the page shows summary numbers for each listing over that period. Two of those numbers are the nights that were booked and the average price.

The page already exists, and it works well for small hosts. It gets slow for a host who has 100 or more listings.

Your task has two parts:

- **Diagnose:** Explain how you would find the cause of the slowness, and name the likely causes.
- **Redesign:** Change the queries, the schema and the serving path so that the page is fast for large hosts.

The source tags the problem with scaling, caching, query optimization and schema design. Two more tags were hidden.

## Examples

The source gives no worked example beyond a host with more than 100 listings. The case below was made for this bank, and it fixes the meaning of the two numbers.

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
- The source gives no current schema, query, traffic, latency target or freshness target. Agree on them with the interviewer.
- The round lasts 45 minutes, which is shorter than the usual 60 minute design round in reports about the process.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-ups. These are practice follow-ups written for this bank, and `answer.md` answers them:

1. The host wants to sort by nights booked or by average price. How does paging work?
2. One host has 5,000 listings and picks a full year. What changes?
3. A guest cancels while the host is looking at the page. What does the host see, and when?
4. How do you move to the new table without downtime or wrong numbers?
5. The product team wants occupancy rate and median price as well. Which of them fits the design?
6. The listings use several currencies. What does the total row show?
7. You have one day to ship a fix. What do you ship?

## Assumptions

| Open point | Choice for this entry |
|---|---|
| Current schema | It has `listings`, `reservations` and `reservation_nights` tables in one relational database. |
| Current code | The page loads the listings, and then it runs separate queries for each listing. |
| Date range | The start is included and the end is excluded. The longest range is 366 days. |
| Night booked | It is one listing on one calendar date with a confirmed or completed reservation. Cancelled stays do not count. |
| Calendar date | It is the local date at the listing, so no time zone conversion is needed. |
| Average price | It is the total nightly price of booked nights divided by the number of booked nights. Fees and taxes are left out. |
| No bookings | Nights show 0, and the average is null. |
| Freshness | A change shows within 1 minute. The page displays the time of its data. |
| Latency target | The server answers in under 300 ms at p99 for a host with 100 listings and a one month range. |
| Large host | The design must also work for 5,000 listings. |
| Listing owner | The page shows the listings that the host owns now, with the nights that were booked under that host. |
| Access | The host and approved co-hosts can see the page. |
