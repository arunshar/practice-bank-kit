# r014: Currency conversion queries

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** intern | **Round:** phone technical | **Reported:** Sep 2026, for an interview tagged Apr to Jun 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Rippling interview (Sep 2026). The candidate passed and wrote only a short summary. It gives the rates, the queries, the `-1` rule and one follow-up. The source then adds a full write-up with the two-way rule, the text format, the limits and an example, so the live round may have differed on those points. The hints and test cases were not available.

## Problem

You receive a list of exchange rates. A rate `(A, B, r)` says that one unit of currency `A` buys `r` units of currency `B`. Every rate also works backward, so one unit of `B` buys `1 / r` units of `A`.

You then receive a list of queries. A query `(amount, source, target)` asks how many units of `target` you get for `amount` units of `source`. The exchange may go through any number of other currencies. The answer is `-1` when the rates give no way to get from `source` to `target`.

Return one answer per query, in query order.

```python
def convert_queries(rates, queries) -> list[float]: ...   # rates: (from, to, rate), queries: (amount, from, to)
def solve(text) -> str: ...                               # reads and prints the text format below
```

**Text format:** The first line holds `n`, and the next `n` lines each hold `source target rate`. The line after them holds `q`, and the next `q` lines each hold `amount source target`. Print one answer per line.

## Examples

Example 1 comes from the source.

```
2
USD EUR 0.9
EUR JPY 160
3
10 USD JPY
320 JPY USD
5 USD GBP
```

The output is:

```
1440.0
2.2222222222
-1
```

One USD becomes 0.9 x 160 = 144 JPY, so 10 USD become 1440 JPY. The second query uses the rates backward. No rate mentions GBP.

The remaining examples were written for this bank.

| # | Rates | Query | Answer | Reason |
|---|---|---|---|---|
| 2 | A B 2, C D 5 | 3 A D | -1 | Both currencies are known, but nothing links them. |
| 3 | A B 2 | 7 A A | 7 | No exchange is needed. |
| 4 | A B 2 | 7 Z Z | -1 | Z appears in no rate. |
| 5 | A B 4, C B 8 | 6 A C | 3 | 6 A become 24 B, and 24 B become 3 C. |

## Constraints

These limits come from the source:

- $1 \le n, q \le 10^4$.
- $0 < \text{rate} \le 10^9$ and $0 < \text{amount} \le 10^9$.
- Currency codes contain no whitespace.

This bank adds one point. A single chain may use all $10^4$ rates, so a running total can leave the range of a double even when the final answer is an ordinary number. Such a query must still be answered correctly.

## Variants

The source lists no variants. These were written for this bank.

1. **Rates keep arriving:** `RateBook()` mixes `add_rate(source, target, rate)` with `convert(amount, source, target)`, in any order.
2. **Conflicting rates:** `find_conflict(rates)` returns the index of the first rate that disagrees with the rates before it, or `None`.

## Follow-ups

1. **From the source:** Find the largest amount of the target currency that you can obtain. The candidate says that this step needed backtracking. The report gives no signature and no rule about visiting a currency twice. This bank therefore asks for both readings:
   - `max_amount(rates, amount, source, target, two_way=True)` lets you hold each currency at most once.
   - `max_amount_with_reuse(rates, amount, source, target, two_way=True)` lets you visit a currency any number of times. It returns `math.inf` when the amount has no upper limit.
2. **Added for this bank:** When does the maximum differ from the base answer at all?
3. **Added for this bank:** What changes when there are millions of queries, or when rates change during the day?
4. **Added for this bank:** How would you handle rounding if these amounts were real payroll money?
5. **Added for this bank:** What changes when each exchange charges a fee?

These four rows were written for this bank and show the maximum follow-up. The amount is 1 in each row.

| Rates | Query | `two_way` | `max_amount` | `max_amount_with_reuse` |
|---|---|---|---|---|
| A B 2, B C 3, A C 5 | A to C | True | 6 | inf |
| A B 2, B C 3, A C 6 | A to C | True | 6 | 6 |
| A B 2, B C 3, A C 5 | A to C | False | 6 | 6 |
| A B 2, B A 0.6, B C 1 | A to C | False | 2 | inf |

## Assumptions

- **Two-way rates:** A rate works backward at `1 / rate`. The source itself calls this an assumption, so confirm it. The follow-up functions accept `two_way=False` for the other reading.
- **Agreeing rates:** In the base problem, all rates agree, so every chain between two currencies gives the same result. The source leaves this open. When rates conflict, `convert_queries` does not promise which chain it uses.
- **Unknown currency:** A currency that appears in no rate gives `-1`, even when source and target are equal. The code in the source does the same. This rule also holds for `RateBook` and for both follow-up functions.
- **Same known currency:** The base answer is the amount itself. `max_amount` also returns the amount, because coming back would hold the currency twice. `max_amount_with_reuse` returns `math.inf` when a gaining loop can be used and otherwise the amount.
- **Repeated and self rates:** The same pair may appear several times and in both directions. A rate from a currency to itself is legal, and it agrees with the others only when it is 1.
- **Precision:** An answer is correct within a relative error of $10^{-9}$.
- **Number range:** An answer that is too large for a double raises `OverflowError`. An answer that is too small becomes `0.0`.
- **Text output:** An unreachable target prints `-1`. Other answers are rounded to 10 decimal places, and trailing zeros are removed, but one digit always stays after the point. This matches the source example. A tiny answer can therefore print as `0.0`.
- **Text input:** Blank lines are ignored. A wrong line count, a count below 1 or a number not written with ASCII digits raises `ValueError`.
- **Invalid input:** An empty code, a code with whitespace, or a rate or amount that is zero, negative, NaN, infinite, boolean or neither an `int` nor a `float` raises `ValueError`. So does an entry that is not a list or tuple of three items. Codes are case sensitive. The upper limits are not enforced.
- **Conflict rule:** A rate conflicts when it differs from the implied rate by more than a relative $10^{-9}$, as `math.isclose` measures it. A smaller difference counts as rounding.
- **RateBook:** `add_rate` returns `True` when the rate adds information and `False` when it was already implied. A conflicting rate raises `ValueError` and changes nothing.
- **Break-even loops:** A loop of exchanges that multiplies to exactly 1 is not a gain. With `two_way=True`, the conflict rule decides what counts as a gain. With `two_way=False`, a loop that gains one part in 1,000,000 or more is found within the limits above. A smaller gain may be treated as break-even. Two choices for one currency that differ by less than one part in $10^{11}$ count as a tie, and either may be used.
- **Order of the special results:** An unreachable target gives `-1`, even when a gaining loop can be reached from the source.
- **Size of the first maximum version:** `max_amount` is meant for a small group of conflicting currencies, about ten.
