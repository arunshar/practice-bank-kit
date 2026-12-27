# c049: Portfolio with constant-time add, remove and random ticker

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** intern | **Round:** phone screen | **Reported month:** Nov 2026 | **Mentions:** 1

**Source:** a reported Citadel interview (Nov 2026). The source gives a short statement of the task and the titles of two follow-ups. It gives no method names, limits or examples, so those are choices made for this bank. The source presents this as the phone screen form of a weighted sampling question (c009), and it labels that report as an intern one.

## Problem

The source asks for a portfolio of ticker symbols that can add a symbol, remove a symbol and pick one at random, each in constant time. The details below are this bank's.

A portfolio holds a set of tickers that changes over time. Each ticker is a string and appears at most once. Build a class `Portfolio` that supports these calls:

- `add(ticker)` puts the ticker into the portfolio. It returns `True` if the ticker is new and `False` if it was already there.
- `remove(ticker)` takes the ticker out. It returns `True` if the ticker was there and `False` if it was not.
- `random_ticker()` returns one ticker and leaves the portfolio unchanged. Every ticker that is present now has the same chance.

Each of the three calls must run in $O(1)$ average time.

Two small calls report the state: `len(portfolio)` and `ticker in portfolio`.

The constructor takes an optional `random.Random` object, so that a run can be repeated.

## Examples

The source shows no examples. All four examples below were written for this bank.

**Example 1:** The calls run in order on an empty portfolio.

| Call | Result | Portfolio after the call |
|---|---|---|
| `add("AAPL")` | `True` | AAPL |
| `add("MSFT")` | `True` | AAPL, MSFT |
| `add("AAPL")` | `False` | AAPL, MSFT |
| `remove("NVDA")` | `False` | AAPL, MSFT |
| `random_ticker()` | AAPL or MSFT, each with chance 1/2 | AAPL, MSFT |
| `remove("AAPL")` | `True` | MSFT |
| `random_ticker()` | `"MSFT"` | MSFT |

**Example 2:** The portfolio holds only `"TSLA"`. After `remove("TSLA")` it is empty, and `random_ticker()` raises `ValueError`. After `add("TSLA")` returns `True`, `random_ticker()` returns `"TSLA"` again.

**Example 3:** Add A, B, C and D, and then remove B. Each of A, C and D now has chance 1/3.

**Example 4:** Add A, B and C, and then remove C, which was added last. A and B each have chance 1/2, and C is never returned.

## Constraints

- Each call must run in $O(1)$ average time. The source asks for constant time on all three.
- The source gives no input limits. This bank plans for up to about $10^5$ tickers and $10^5$ calls.
- The chances must be equal after any mix of adds and removes.

## Variants

The source lists the portfolio above as the phone screen form of a larger question. The first variant is that larger question. The second is an addition for practice.

1. **Weighted items, the onsite form (source):** Items with weights can be inserted and removed. A draw returns an item with chance proportional to its current weight. That form is its own entry, c009. Follow-up 1 below is the ticker version of it.
2. **Repeated lots (added for practice):** The same ticker may now be held many times, once for each lot. Write a class `LotPortfolio` with these calls, each in $O(1)$ average time:
   - `add_lot(ticker)` adds one lot. It returns `True` if the ticker had no lots before the call.
   - `remove_lot(ticker)` removes one lot. It returns `True` if there was a lot to remove.
   - `random_ticker()` returns a ticker with chance equal to its lots divided by all lots.
   - `lots_of(ticker)` returns the number of lots of that ticker, and `len(portfolio)` returns the number of all lots.

   For example, two lots of A and one lot of B give A chance 2/3 and B chance 1/3.

## Follow-ups

The first two follow-ups come from the source, which shows only their titles. Their method names and rules were written for this bank. The other five are additions for practice.

1. **Weights (source):** Each ticker now carries a weight. Write a class `WeightedPortfolio`. Weights are positive integers, and each call should stay fast with $10^5$ tickers.
   - `add(ticker, weight)` returns `True` if the ticker is new. For a present ticker it returns `False` and keeps the old weight.
   - `remove(ticker)` returns `True` if the ticker was there.
   - `set_weight(ticker, weight)` changes the weight of a present ticker and returns `True`. It returns `False` for an absent ticker.
   - `random_ticker()` returns a ticker with chance equal to its weight divided by the total weight.
   - `weight_of(ticker)` returns the weight, or 0 if the ticker is absent. `total_weight()`, `len` and `in` report the state.

   For example, weights A 1 and B 3 give A chance 1/4 and B chance 3/4.
2. **Stream (source):** Symbols now arrive one at a time, and you may not keep them all. Write a class `StreamPicker`.
   - `add(ticker)` records one arrival.
   - `current()` returns the chosen symbol. After $n$ arrivals, each arrival must be the chosen one with chance exactly $1/n$.
   - `seen` is a property that holds the number of arrivals.

   For example, after the arrivals A, B and A, the chances are A 2/3 and B 1/3.
3. **Several at once:** Add `sample(count)` to `Portfolio`. It returns `count` different tickers in random order, and every ordered choice has the same chance. The portfolio does not change.
4. **Average or worst case:** Which calls can be slow once in a while, and does that matter on a trading path?
5. **Fair random index:** You only have a source of random bits. How do you choose fairly among $n$ tickers when $n$ is not a power of two?
6. **Many threads:** What can go wrong when threads add, remove and draw at the same time?
7. **Insertion order:** The portfolio must also list its tickers in the order they were added. What changes?

## Assumptions

- **Source detail:** The source names the three operations and the constant-time target. The method names, return values and errors are choices made here.
- **Repeated add:** Adding a ticker that is present changes nothing and returns `False`.
- **Missing remove:** Removing a ticker that is absent changes nothing and returns `False`.
- **Empty portfolio:** `random_ticker()` raises `ValueError`.
- **Ticker rules:** A ticker is any nonempty string. An empty string or a value that is not a string raises `ValueError` in every call that takes a ticker. The `in` test is the exception, and it returns `False` for such a value.
- **Exact match:** Tickers are compared exactly, so `"aapl"` and `"AAPL"` are different. Spaces are kept.
- **Order:** The portfolio promises no order for its tickers.
- **Independent draws:** Each draw is independent of earlier draws, so the same ticker can come up twice in a row.
- **Sample size:** `sample(0)` returns an empty list, even for an empty portfolio. A `count` that is negative, larger than the portfolio or not an integer raises `ValueError`. The values `True` and `False` do not count as integers here.
- **Lots:** Removing a lot of a ticker with no lots returns `False`. `lots_of` returns 0 for a ticker with no lots.
- **Weights:** A weight is an integer of at least 1. Zero, a negative number, a non-integer, `True` or `False` raises `ValueError`, even when the call would change nothing. Removing a ticker is the way to give it no chance.
- **Random source in follow-ups 1 and 2:** Take all randomness from `rng.randrange` or `rng.randint`, so that tests can try every outcome and check the chances exactly.
- **Stream choice:** `current()` does not draw again. It returns the same symbol until a later `add` replaces it. Before the first arrival it raises `ValueError`.
- **Stream meaning:** Every arrival counts, so a repeated symbol has a larger chance. The stream has no removals.
