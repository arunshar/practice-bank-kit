# f080: Quota management system

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Difficulty:** untagged | **Reported month:** untagged | **Mentions:** 1 (single report)

**Source:** a reported Snowflake interview (month untagged).

**What is known:** Only a one-line summary and four topic tags are visible: quotas, distributed systems, rate limiting and caching. A fifth tag is hidden. The report gives no numbers, examples or follow-ups. Everything beyond the first paragraph of the problem is a standard reading of it, and this file marks what was constructed.

## Problem

Many backend services spend shared resources on behalf of customers. Design the system that keeps track of how much each customer has used and stops the customer from going past its limits, whichever service the use comes from.

A standard reading gives the system five jobs (constructed for this bank).

1. It stores limits that operators can change, for example per account and per project.
2. It answers a service that asks, "May this customer use this much more?"
3. It records what was really used, even when the first estimate was wrong.
4. It gives capacity back when work ends, fails or disappears.
5. It shows customers and operators the current usage and the reason for a denial.

## Examples

The report gives no example. Both examples below were constructed for this bank.

**Trace:** The account limit is 100 units. Projects A and B each have a limit of 60 units. A request must fit under both levels. "Held" means reserved for work that has not finished.

| Step | Event | Decision | Account used / held | Project used / held |
|---|---|---|---|---|
| 1 | r1 reserves 40 for A | allow | 0 / 40 | A: 0 / 40 |
| 2 | r2 reserves 50 for B | allow | 0 / 90 | B: 0 / 50 |
| 3 | r3 reserves 15 for A | deny, account limit | 0 / 90 | A: 0 / 40 |
| 4 | r1 finishes and used 25 | recorded | 25 / 50 | A: 25 / 0 |
| 5 | r4 reserves 40 for A | deny, project limit (checked first) | 25 / 50 | A: 25 / 0 |
| 6 | r5 reserves 20 for A | allow | 25 / 70 | A: 25 / 20 |
| 7 | r5 is sent again after a timeout | same allow, no new charge | 25 / 70 | A: 25 / 20 |
| 8 | r2 expires because its worker is silent | hold removed | 25 / 20 | B: 0 / 0 |
| 9 | r2 reports late that it used 50 | recorded | 75 / 20 | B: 50 / 0 |

**Race to prevent:** An account has 10 units left. The query service and the ingest service both read "10 left", and each starts a job of 10 units. The account is now 10 units over its limit.

## Constraints

- One limit covers use that comes from several services, so a counter inside one service is not enough.
- The check runs before the work starts, so it must be fast and highly available.
- Retries, crashes and late reports must not count the same use twice or lose it.
- The report gives no traffic figures and no accuracy target. Ask for them, or state your own.

## Variants

No variant was reported. The visible tags allow two narrower readings, so ask which one the interviewer wants.

- **Rate limiting reading:** The limits are requests per second, and the talk centers on token buckets. The bank's tiered limiter question (f008) is the closest coding round.
- **Usage budget reading:** The limits are amounts per month or amounts held at once, and the talk centers on correct accounting. The answer in this folder leads with this reading and covers the first one too.

## Follow-ups

No follow-up was reported. These probes were constructed for practice.

1. Which kinds of quota exist, and why do they need different handling?
2. How do you stop two services from spending the last units at the same time?
3. The cost is unknown until the work ends. What do you charge at the start?
4. A worker crashes after it reserves. How does the capacity come back?
5. How do you check project and account limits in one step?
6. One account sends a large share of all traffic. What do you do?
7. What can be cached, and how wrong can the cached answer be?
8. What happens when a monthly quota resets?
9. An operator lowers a limit below the current usage. What happens?
10. The quota service is down. Does work continue?
11. How do you find and fix counters that have drifted from the truth?
12. How does one limit work across regions?
13. Can billing use these counters?

## Assumptions

Each item settles a point that the report leaves open.

- **Resource types:** We support four kinds: rate, use per period, amount stored and work running at once.
- **Hard or soft:** Each limit names its own mode. A hard limit denies new work. A soft limit allows it and sends an alert.
- **Hierarchy:** An account holds projects. Every request is checked at both levels. An optional organization budget sits above accounts.
- **Traffic:** The peak is 500,000 checks per second from 20 services with 2,000 instances. Of these, 475,000 are rate checks and 25,000 reserve a budget.
- **Size:** There are 100,000 accounts with 10 projects each.
- **Latency:** A rate check should take less than 5 ms at p99. A budget reservation should take less than 25 ms at p99, because it guards work that runs for seconds.
- **Accuracy:** Hard budgets are never oversold by a race between holds. A job that uses more than it reserved, or that reports after its hold expired, can still pass the limit, and we state that gap. Rate limits may overshoot by a small, stated amount.
- **Periods:** Monthly and daily periods use UTC. Work is charged to the period in which it was reserved.
- **Regions:** Each account has one home region, which owns its budget counters.
- **Outage policy:** Each limit names what happens when the quota service cannot answer.
- **Trust:** Callers are internal services that have already authenticated the customer.
- **Billing:** Invoices come from a separate stream of usage events. The quota counters only control admission.
