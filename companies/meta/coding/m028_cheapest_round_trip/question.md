# m028: Cheapest round trip from departure and return prices

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium | roles SWE and Perf Eng (the source's tag, which the catalog files under Production Engineer) | level not stated | round phone screen and onsite coding | reported Jun and Jul 2026 | mentions 2

**Source:** a reported Meta interview (Jun and Jul 2026). The July phone screen has full rules and one example. The June onsite report is a one-line summary, and it asks only for the lowest cost.

## Problem

An airline publishes two price lists for the same run of days. `departure_prices[i]` is the cost of flying out on day `i`. `return_prices[j]` is the cost of flying home on day `j`. Both lists have the same length, and days are numbered from 0.

Pick one day to fly out and a strictly later day to fly home, so that the two prices add up to as little as possible. Return the two day numbers as the pair `(i, j)`.

Several pairs may share the lowest total. In that case, take the earliest departure day among them. If that departure day has several cheapest return days, take the latest one.

The interviewer asks for two versions, one after the other:

1. Write `cheapest_round_trip_baseline(departure_prices, return_prices)` first. An $O(n^2)$ time cost is fine here.
2. Then write `cheapest_round_trip(departure_prices, return_prices)`, which gives the same answer in $O(n)$ time.

## Examples

The first row comes from the source. The remaining rows are mine.

| `departure_prices` | `return_prices` | Result | Reason |
|---|---|---|---|
| `[10, 7, 8, 3, 6]` | `[5, 4, 10, 7, 5]` | `(3, 4)` | The total is 3 + 5 = 8. |
| `[8, 6, 1]` | `[2, 9, 7]` | `(1, 2)` | The total is 13. The two lowest prices, 1 and 2, are in the wrong order. |
| `[3, 3, 9]` | `[9, 9, 2]` | `(0, 2)` | Days 0 and 1 both give 5, and day 0 is earlier. |
| `[1, 9, 9]` | `[9, 4, 4]` | `(0, 2)` | Return days 1 and 2 both give 5, and day 2 is later. |
| `[5, 2, 9]` | `[9, 1, 4]` | `(0, 1)` | `(0, 1)` and `(1, 2)` both cost 6. The departure rule is applied first. |
| `[4, 9]` | `[9, 6]` | `(0, 1)` | Two days allow only one pair. |
| `[4]` | `[6]` | `None` | One day has no later return day. |

## Constraints

- The two lists have the same length `n`.
- The return day must be strictly later than the departure day.
- The source gives no size or price limits. I use up to $10^5$ days as a working size.
- The final version must run in $O(n)$ time.

## Variants

The first variant comes from the June onsite summary, which does not say whether a same-day return is allowed. The second one is mine. The function names and exact contracts are mine in both.

1. **Cost only:** Write `cheapest_round_trip_cost(departure_prices, return_prices, same_day_allowed=False)`. It returns the lowest total. When `same_day_allowed` is true, the return day may equal the departure day. For `[8, 6, 1]` and `[2, 9, 7]`, the result is 13, and it is 8 when same-day trips are allowed.
2. **Limits on the stay:** Write `cheapest_round_trip_with_stay(departure_prices, return_prices, min_stay=1, max_stay=None)`. The stay is `j - i`, and it must lie from `min_stay` to `max_stay`, with both ends included. `None` means that there is no upper limit. The tie rules stay the same. For the source example with a stay of 2 to 3 days, the result is `(1, 4)` with a total of 12.

## Follow-ups

This one comes from the source, and it is part of the main task:

1. How do you improve the quadratic version to linear time, and which invariant makes it correct?

These are mine:

2. Which tests would you write for the tie rules?
3. Can the two tie rules pull in different directions?
4. What changes if the prices arrive one day at a time?
5. What would you do if single prices change often and the answer is needed after each change?

## Assumptions

- **Order rule:** Departure must be strictly before return, as the phone screen report says. Same-day trips are allowed only in the variants that ask for them.
- **Tie rule:** The lowest total comes first, then the earliest departure, then the latest return for that departure. The source names both preferences but does not say which one goes first.
- **No valid trip:** Every function returns `None` when no pair of days is allowed. This covers empty lists, a single day and a `min_stay` that is too long.
- **Length rule:** Lists of different lengths raise `ValueError`.
- **Prices:** Every price is a plain integer, for example a number of cents. Any other type, including `True`, `False` and floats, raises `ValueError`. Zero and negative prices are accepted.
- **Stay limits:** `min_stay` must be an integer of 0 or more, and 0 allows a same-day return. `max_stay` must be `None` or an integer that is at least `min_stay`. Anything else raises `ValueError`.
- **Zero-length stay:** When `min_stay` and `max_stay` are both 0, only same-day trips count.
- **Input lists:** No function changes the caller's lists.
