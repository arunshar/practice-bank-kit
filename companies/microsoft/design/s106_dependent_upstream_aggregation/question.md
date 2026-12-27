# s106: Low-latency aggregation over slow dependent services

**Metadata:** kind system-design | topic ML system design | roles SWE | level not stated | round system design, length not stated | reported month not stated | mentions 1 | reported frequency single report | difficulty not stated

**Source:** a reported Microsoft interview (month not stated). Only a short listing summary was available, and its last sentence was cut off. The summary carries tags for ETL, caching, data engineering and distributed systems.

## Problem

You own Service C. One call to C must return a single response that combines data from two other systems.

1. **System A:** It returns a user's profile and takes 500 ms.
2. **System B:** It returns the user's orders and takes 500 ms. A caller needs data from A's profile before it can query B.

Service C has a latency budget of 500 ms. Design C so that it meets this budget.

The design must also stay easy to extend, because a new System D will be added as another source later.

## Examples

The source shows no examples. This request was written for practice, and it shows the shape of the data.

| Step | Call | Input | Output | Time |
|---|---|---|---|---|
| 1 | System A | `user_id = u42` | `{name: "Mina", account_id: "acc7"}` | 500 ms |
| 2 | System B | `account_id = acc7` | `[{order_id: o9, status: SHIPPED}, {order_id: o5, status: DELIVERED}]` | 500 ms |
| Goal | Service C | `user_id = u42` | the profile and both orders in one response | at most 500 ms |

## Constraints

The source fixes these facts:

- A takes 500 ms and B takes 500 ms.
- B cannot be queried until the caller holds data from A's profile.
- C has 500 ms in total.
- C must accept a new System D without a redesign.

The source does not give the following values. Ask for them, or state your own:

- the request rate, the number of users and the number of orders
- how old the profile and the orders may be when C returns them
- whether 500 ms is a typical value or a tail value such as the 99th percentile
- which field of the profile B needs, and how often that field changes
- whether A and B can publish changes, export data in bulk, or be modified at all

## Variants

The source reports no variants. These changes were written for this bank, and each one alters the design:

- **No change feed:** A and B offer only their 500 ms read calls, and their teams will not change them.
- **Fresh orders required:** The product cannot show an order list that is more than one second old.
- **Live-only System D:** D holds data that C may not copy, so C must call D during the request.
- **Dependent System D:** D needs an order id from B, so the chain becomes A, then B, then D.

## Follow-ups

The source reports no follow-up questions. Its summary does say that sequential calls and parallel calls are both ruled out, and that this pushes the design toward doing work ahead of time. The text ends there.

These are likely probes, written for this bank:

1. Why does caching only A's profile fail to meet the budget?
2. Why is an ordinary cache with an expiry time not enough for a 99th percentile target?
3. What does C return for a user whose data it has never seen?
4. A user places an order and opens the page one second later. What does the user see?
5. What happens when the profile field that B depends on changes?
6. How do you handle duplicate, late and out-of-order updates?
7. How do you load the existing data without overloading A and B?
8. What exactly does the team do to add System D?
9. What does C do when A or B is down for an hour?
10. How do you prove that C's copy matches the sources?

## Assumptions

Each open point is settled with a stated choice, and `answer.md` uses these values:

1. **Latency target:** The 500 ms budget is a 99th percentile target, measured at the edge of Service C. The 500 ms figures for A and B are typical times, so their tails are worse.
2. **Dependency:** B is keyed by `account_id`, which appears only in A's profile. The field rarely changes.
3. **Freshness:** The profile and the orders may be up to 60 seconds old, and 5 seconds is the normal target. The response states the age of each part.
4. **Users:** There are 50 million users and 10 million of them are active on a day. Each active user opens the page 5 times, in 2 sessions.
5. **Orders:** There are 2 million new orders per day, and each order changes state 5 times. The page shows the latest 20 orders from the last 12 months.
6. **Profile changes:** There are 500,000 profile changes per day.
7. **Peak:** Peak traffic is 5 times the daily average.
8. **Change feed:** A and B can publish changes through an outbox table or change data capture. The answer also covers the case where they cannot.
9. **Ownership:** A and B remain the sources of truth. C is read-only and never writes back to them.
10. **Partial answers:** C may return one part without the other when it labels the missing part.
11. **System D:** D is a loyalty service keyed by `user_id`, and its section is optional.
12. **Out of scope:** Making A or B faster is worth asking about, but the design does not depend on it.
