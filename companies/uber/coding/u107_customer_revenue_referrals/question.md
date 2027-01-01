# u107: Customer revenue tracker with referral credit

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported:** Mar 2026 (last asked 2026-03-22) | **Mentions:** 1 (single report, with one linked discussion) | **Difficulty:** medium

**Source:** a reported Uber interview (Mar 2026). Parts of the answer adapt a related question in the databricks bank (t008).

## Problem

Build a class `CustomerRevenueTracker` that keeps the total revenue of each customer.

- `CustomerRevenueTracker()` starts with no customers.
- `insertNewCustomer(revenue) -> int` adds a customer and returns the new id. Ids start at 0 and go up by 1. The customer's total starts at `revenue`.
- `insertNewCustomerWithReferral(revenue, referrerId) -> int` adds a customer whom an existing customer referred. The new customer's total starts at `revenue`, and the referrer's total also grows by `revenue`. The call returns the new id.
- `getLowestK(k, minTotalRevenue) -> list[int]` looks only at customers whose total is at least `minTotalRevenue`. It returns the ids of the `k` customers with the smallest totals among them, or all of them when fewer than `k` qualify. The ids are sorted by total, and then by id.

The method names come from the source. Two parts of the wording can differ in the room, so confirm both:

- The interviewer may describe the result of `getLowestK` as a set without an order.
- The referral call may be an overload with the form `insertNewCustomer(revenue, referrerId)`. Support this form too.

## Examples

Examples 1 and 2 come from the source.

**Example 1:**

| Call | Returns | Totals afterward |
|---|---|---|
| `insertNewCustomer(10)` | 0 | 0: 10 |
| `insertNewCustomerWithReferral(30, 0)` | 1 | 0: 40, 1: 30 |
| `insertNewCustomerWithReferral(50, 1)` | 2 | 0: 40, 1: 80, 2: 50 |
| `getLowestK(1, 45)` | `[2]` | no change |
| `getLowestK(2, 45)` | `[2, 1]` | no change |

Customer 0 has 40, which is below 45. The revenue of customer 2 goes to customer 1 and not further up to customer 0.

**Example 2:**

| Call | Returns | Totals afterward |
|---|---|---|
| `insertNewCustomer(20)` | 0 | 0: 20 |
| `insertNewCustomer(20)` | 1 | 0: 20, 1: 20 |
| `getLowestK(2, 20)` | `[0, 1]` | no change |
| `insertNewCustomerWithReferral(5, 0)` | 2 | 0: 25, 1: 20, 2: 5 |
| `getLowestK(2, 20)` | `[1, 0]` | no change |

**Example 3 (mine):** After the calls of example 2, `getLowestK(10, 0)` returns `[2, 1, 0]`, and `getLowestK(3, 26)` returns `[]`.

## Constraints

- `0 <= revenue <= 10^9`, and every revenue is an integer.
- `0 <= minTotalRevenue <= 10^9`
- `1 <= k <= 10^4`
- `referrerId` always names an existing customer.
- There are at most `10^4` calls to the three methods in total.

## Variants

The source raises the first two points, and I turned them into tasks. The third one is mine.

1. **Queries far outnumber inserts:** Write `FrequentQueryTracker()` with the same methods and the same answers. A query should no longer look at every customer.
2. **Credit climbs the referral chain:** Write `ChainCreditTracker(max_levels=None)` with the same methods. When A refers B and B refers C, A also gets credit for C. `None` gives credit to everyone above the new customer, and a number limits how many levels get it. With the calls of example 1 and no limit, the totals are 90, 80 and 50.
3. **All customers known up front:** Write `chain_totals(revenues, referrers) -> list[int]`. Entry `i` of `referrers` is an id smaller than `i`, or `None`. Return every total of variant 2 with no limit, in one call.

## Follow-ups

The first two come from the source. The others are mine.

1. How would you choose between a design for few queries and a design for many queries? Describe how each one handles a referral.
2. Should credit reach only the direct referrer, or everyone above? What does the second rule cost?
3. An existing customer spends more, or a refund lowers a total. What changes?
4. How do you return the `k` largest totals at or below a limit?
5. Many threads insert and query at once. What do you protect?
6. The tracker no longer fits on one machine. How do you split it?

## Assumptions

- **Direct credit only:** In the base class, only the direct referrer gets credit. The source's first example shows this.
- **Threshold:** A total equal to `minTotalRevenue` qualifies. Any integer is accepted, also a negative one.
- **Size of k:** `k = 0` gives an empty list, although the source's limits start at 1. A negative `k` raises `ValueError`. There is no upper limit.
- **Overload:** `insertNewCustomer(revenue, None)` is the same as `insertNewCustomer(revenue)`. `insertNewCustomerWithReferral` needs a real id, so `None` raises `ValueError` there.
- **Bad input:** An unknown referrer, a negative revenue, a non-integer or a boolean raises `ValueError`. A failed call changes nothing and uses no id.
- **Self-referral:** A new customer cannot refer itself, because its id does not exist before the call.
- **Level limit:** `max_levels = 1` gives the same totals as the base class, and 0 gives no credit at all. A negative limit raises `ValueError`.
- **Lists in variant 3:** Lists of different lengths raise `ValueError`, and so does a referrer that is not an earlier id. Empty lists give an empty list. The input does not change.
- **Upper limits:** The code does not enforce the limits of $10^9$ or the number of calls.
- **Threads:** One thread uses a tracker at a time.
