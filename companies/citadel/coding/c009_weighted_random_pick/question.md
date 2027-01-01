# c009: Random pick by weight with insert and delete

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE intern | **Level:** intern | **Round:** phone screen and onsite coding, weighted form in onsite round 2, 60 minutes | **Reported month:** Nov 2026 | **Mentions:** 2

**Source:** a reported Citadel interview (Nov 2026). A full question page is available. It names three calls, a phone version and two follow-ups of that phone version. It gives no examples and no input limits, and its follow-up details were not visible. The source rates the question hard and reports it as asked with low frequency.

## Problem

You keep a set of items that changes over time. Each item has a weight. Build a class `WeightedPicker` that supports these calls:

- `insert(item, weight)` adds a new item.
- `remove(item)` removes an item that is present.
- `sample()` returns one random item and leaves the set unchanged. The chance of each item is its weight divided by the total weight of the items that are present now.

Items keep arriving and leaving while samples are taken. All three calls must stay fast, so preparing the set once for one batch of samples is not enough.

This bank also accepts `delete(item)` as another name for `remove`, and `pick()` as another name for `sample`. It adds a few small calls so that the class can be checked exactly:

- `len(picker)`, `item in picker`, `weight_of(item)` and `total_weight()` report the current state.
- `owner_of_ticket(ticket)` makes the random choice testable without randomness. Think of a lottery with tickets numbered from 0 to `total_weight() - 1`. Every ticket has one owner, and each item owns exactly as many tickets as its weight. You decide which tickets go to which item, and that choice may change after any insert, delete or weight update.

The constructor takes an optional `random.Random` object, so that a run can be repeated.

## Examples

The source shows no examples. All six examples below were written for this bank.

**Example 1:** Insert, delete and insert again.

| Call | Total weight | Chance of each item |
|---|---|---|
| `insert("A", 1)`, `insert("B", 3)`, `insert("C", 6)` | 10 | A 1/10, B 3/10, C 6/10 |
| `delete("B")` | 7 | A 1/7, C 6/7 |
| `insert("B", 7)` | 14 | A 1/14, B 7/14, C 6/14 |

**Example 2:** After `insert("X", 5)`, every `pick()` returns `"X"`. After `delete("X")`, the total weight is 0 and `pick()` raises `ValueError`.

**Example 3:** The set holds only A with weight 2. The calls `insert("A", 9)`, `insert("B", 0)` and `delete("Z")` each raise `ValueError`. The set still holds only A with weight 2.

**Example 4:** This one uses the fixed version under Variants. The pairs are `("AAA", 2)`, `("BBB", 1)` and `("CCC", 1)`. The chances are 2/4, 1/4 and 1/4, so AAA owns two of the four tickets.

**Example 5:** This one uses the phone version under Variants. The calls `add("AAA")`, `add("BBB")` and `add("CCC")` each return `True`, and a second `add("AAA")` returns `False`. Each ticker then has chance 1/3. After `remove("AAA")`, BBB and CCC each have chance 1/2.

**Example 6:** This one uses the stream version under Variants. The arrivals are AAA with weight 2, BBB with weight 1 and CCC with weight 3. The chances of the answer are 2/6, 1/6 and 3/6.

## Constraints

- The source expects $O(\log n)$ time for each operation of the weighted set, where $n$ is the number of items present.
- The source expects constant time for each call of the phone version.
- The source gives no input limits. This bank plans for up to about $10^5$ items and $10^5$ calls.
- Weights are positive integers with no upper limit, and the chances must be exact even for very large weights.

## Variants

1. **Phone version, uniform tickers (from the source):** A portfolio holds ticker symbols. Add a ticker, remove a ticker, and pick a random ticker so that each one has the same chance. All three calls must run in constant time. Build `TickerPortfolio(rng)` with `add(ticker)`, `remove(ticker)`, `random_ticker()`, `len`, `in` and `owner_of_number(number)`. The numbers run from 0 to `len - 1`, and each ticker owns exactly one of them. Make the random choice with one call to `rng.randrange`, so that it can be checked exactly. The bank also keeps this problem on its own as c049.
2. **Stream of symbols (from the source):** The symbols now arrive one at a time. The source gives only this heading, so the rest is a choice of this bank. Build `TickerStreamSampler(rng)` with `add(symbol, weight=1)`, `current()` and `total_weight()`. At any moment, `current()` must answer with each arrival so far with chance equal to its weight over the total weight. You may not store every arrival. Take all randomness from `rng.randrange`, so that the chances can be checked exactly. The bank treats streams in more depth in c048.
3. **Fixed weights (from a title only):** The listing also has a problem title about a weighted random pick of a ticker. It shows no further detail. This bank reads it as the version in which the weights are given once and never change. Build `FixedWeightPicker(pairs, rng)` with `pick()`, `owner_of_ticket(ticket)` and `total_weight()`.

## Follow-ups

**From the source:** Both follow the phone version, in this order.

- Each ticker now carries a weight. What do you change? This leads to the main problem above.
- The symbols arrive as a stream. What do you change? This is variant 2.

**Written for this bank:** The first two are part of the tests.

1. Support `update_weight(item, weight)` for an item that is already present.
2. Support `pick_distinct(count)`. It draws `count` different items one after another. Each draw is proportional to weight among the items not drawn yet, and the set is the same after the call.
3. What changes when the weights are floating-point numbers?
4. The weights never change and there are far more picks than items. Can one pick be faster?
5. The weights do change, but picks are far more common than changes. Can one pick be faster than $O(\log n)$?
6. How do you test that a random function is correct?
7. Many threads call `pick()` while a few threads insert and delete. What do you do?

## Assumptions

- **Weights:** A weight is a Python `int` greater than 0. Zero, negative numbers, floats and booleans raise `ValueError`. An item with weight 0 could never be picked, so the caller should delete it.
- **Items:** An item is any hashable value, and two equal values are the same item. A negative integer is a valid item, because an item is a name and never a position.
- **Repeated insert:** Inserting an item that is already present raises `ValueError`. Use `update_weight` to change its weight.
- **Method names:** `remove` behaves exactly as `delete`, and `sample` behaves exactly as `pick`.
- **Absent item:** `delete`, `remove`, `weight_of` and `update_weight` raise `ValueError` when the item is absent.
- **Empty set:** `pick()` and `sample()` raise `ValueError`, and `total_weight()` returns 0. `FixedWeightPicker` needs at least one item and no repeated items, and it raises `ValueError` otherwise.
- **Ticket limits:** Ticket 0 and ticket `total_weight() - 1` are valid. Ticket -1, ticket `total_weight()` and any value that is not an `int` raise `ValueError`.
- **Failed calls:** A call that raises `ValueError` leaves the set unchanged.
- **Distinct picks:** `pick_distinct(0)` returns an empty list, even for an empty set. A count raises `ValueError` when it is below 0, above the number of items, a boolean or any other value that is not an `int`.
- **Repeatable runs:** Two pickers with equal seeds and the same calls return the same picks.
- **Threads:** One thread uses the class at a time. Follow-up 7 covers the other case.
- **Portfolio tickers:** A ticker is a nonempty string. Any other value raises `ValueError` in `add` and `remove`, and `in` returns `False` for it.
- **Portfolio results:** Adding a present ticker or removing an absent one changes nothing and returns `False`. This matches c049 and differs from the weighted set, which raises.
- **Empty portfolio:** `random_ticker()` raises `ValueError`, and `owner_of_number` raises it for every number. In any portfolio, `owner_of_number` also raises `ValueError` for a number outside 0 to `len - 1`, for a boolean and for any other value that is not an `int`.
- **Stream weights:** The source does not say whether stream symbols have weights. This bank gives each arrival a positive integer weight that defaults to 1. A repeated symbol adds up the chances of its arrivals.
- **Stream answers:** `current()` makes no new choice, so two calls with no `add` between them agree. It raises `ValueError` before the first arrival.
