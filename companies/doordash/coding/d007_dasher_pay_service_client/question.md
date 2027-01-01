# d007: Dasher pay behind a mock order service

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, 60 minutes | **Reported month:** Sep 2026 | **Mentions:** 2 | **Difficulty:** medium

The source is a reported DoorDash interview (Sep 2026). The source gives the rules in short form and has no starter code. The exact names, error rules and numbers below are therefore choices made for this bank, except where a line says otherwise.

## Problem

You are given a mock `DasherService`. You pass it a dasher ID, and it returns the orders that this dasher finished. Each order is a pair `(start, end)`.

**Part 1:** Compute what the dasher earns from those orders at a given wage per minute. A dasher can carry several orders at once. The dasher is paid for the time that really passed, so a minute with two open orders is paid once.

**Part 2:** Partway through the round, the interviewer asks for an API layer. Write a small client class whose `getPay(dasher_id)` asks the service for the orders and returns the pay. The pay calculation must also be usable and testable when no service exists.

**Part 3 (a separate version of the question):** The story is a monolith that is being split into microservices. Build a payout endpoint that receives a `dasherId` by POST and answers with a dollar amount. It reads one day of the dasher's order activity from another upstream endpoint. The base rate is $0.3 per minute, and each minute pays the base rate times the number of deliveries that are open. This rule differs from Part 1 on purpose. You must also write tests.

Write these public names:

- `elapsed_minutes(orders)` returns the number of minutes with at least one open order.
- `elapsed_time_pay(orders, rate_per_minute)` returns the exact pay for Part 1.
- `MockDasherService(orders_by_dasher)` has the method `fetchOrders(dasher_id)`.
- `DasherPayClient(service, rate_per_minute)` has the method `getPay(dasher_id)`.
- `per_order_pay(activities, base_rate)` returns the exact pay for Part 3.
- `PayoutEndpoint(upstream, base_rate)` has the method `handle(method, path, body)`, which returns `(status, response)`. The upstream object has the method `fetchActivities(dasher_id)`.
- `round_to_cents(amount)` returns a dollar amount with two decimals.
- `UnknownDasherError` and `UpstreamError` are the two errors that a service can raise.

## Examples

**From the source:** Two orders overlap by 10 minutes. In Part 1 those 10 minutes add 10 paid minutes and not 20. The source gives no other numbers.

**Example 1 (ours):** This example puts numbers on the source example.

```text
orders = [(0, 30), (20, 50)], rate = 0.30
elapsed minutes          = 50
Part 1 pay               = 15.00
Part 3 pay, same orders  = 18.00
```

**Example 2 (ours):** One order sits inside another, one has zero length, and one comes after a gap.

```text
orders = [(540, 600), (550, 560), (600, 600), (630, 645)], rate = 0.30
elapsed minutes          = 75
Part 1 pay               = 22.50
Part 3 pay, same orders  = 25.50
```

**Example 3 (ours):** The dasher is known and has no orders.

```text
orders = [], rate = 0.30
Part 1 pay = 0.00
Part 3 pay = 0.00
```

**Example 4 (ours):** This is one call to the payout endpoint.

```text
upstream activities for "d1" = [(0, "A", "started"), (20, "B", "started"),
                                (30, "A", "ended"), (50, "B", "ended")]
request   = POST /payout with body {"dasherId": "d1"}
response  = 200 with {"dasherId": "d1", "amount": "18.00"}
```

## Constraints

The source states no size limits. This bank uses the following limits and formats.

- Times are whole minutes, stored as integers that are at least 0. Orders can arrive in any order.
- An order has `start <= end`. Bad data raises `ValueError`. A boolean is bad data, both as a time and as a rate.
- A rate is a `Decimal` or an `int`, and it is finite and at least 0. A `float` raises `ValueError`.
- The calculation functions return exact `Decimal` values. `getPay` and the endpoint return dollar amounts that are rounded to two decimals.
- An activity is `(minute, order_id, kind)`, where `kind` is `"started"` or `"ended"` and `minute` runs from 0 to 1440.
- Aim to handle 100,000 orders within about one second.
- The endpoint answers 404 for a wrong path, 405 for a wrong method, 400 for a bad body, 404 for an unknown dasher and 502 when the upstream fails or sends bad data. It checks the path first, then the method, and then the body. Every error response is `{"error": <message>}`.

## Variants

1. **Payout endpoint with pay per open order:** This is Part 3, and it comes from the source. It conflicts with the rule in Part 1, so you must ask which pay rule applies before you write code.

## Follow-ups

1. (From the source) The dasher accepts several orders that overlap. How do you pay for the time that passed and not for the sum of the order lengths?
2. (From the source) An interviewer says that your total is wrong after you count overlapping time once. How do you defend it with a worked example?
3. (Ours) The service times out or returns an error. What should `getPay` do?
4. (Ours) A dasher has an order that is still open, or one that crosses midnight. What changes?
5. (Ours) Payouts are requested very often for the same dasher and day. How do you make this fast and safe?

## Assumptions

1. **Pay rule:** Part 1 pays each covered minute once. Part 3 pays each open order separately. The two functions stay separate.
2. **Time unit:** Times are integer minutes. Real timestamps would be converted before the calculation.
3. **Interval ends:** An order covers the time from `start` up to `end`, so its length is `end - start`. Two orders that touch, such as `(0, 10)` and `(10, 20)`, cover 20 minutes with no overlap and no gap.
4. **Zero length:** An order with `start == end` is valid and adds nothing under either rule.
5. **Duplicates:** Two equal pairs in Part 1 are two orders over the same time, and they are paid once.
6. **Ties in Part 3:** Activities in the same minute can arrive in any order. A start counts as happening before an end in the same minute, so a zero-length order is valid.
7. **Order IDs in Part 3:** An ID is a non-empty string. Each order starts once and ends once, and its end is not before its start. An order with a missing start or end raises `ValueError`.
8. **Rounding:** The total is rounded once, at the edge, to whole cents. Half a cent rounds up.
9. **Unknown dasher:** The service raises `UnknownDasherError`. A known dasher with no orders earns 0.00.
10. **Service failure:** `getPay` lets the service's error reach the caller, and it never reports 0 after a failure. It makes one call and does not retry. The source does not state this behavior.
11. **Dasher ID:** It is a string that holds more than spaces. Anything else raises `ValueError` in `getPay` and gives 400 at the endpoint.
12. **Amount format:** The endpoint sends the amount as a string with two decimals, so that JSON never turns it into a binary float.
