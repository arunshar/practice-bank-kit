# u041: Best currency conversion rate

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: Software Engineer | level: intern | round: final round, coding 1 of 2 | reported month: Aug 2026, for an interview held between Oct and Dec 2025 | mentions: 1 | difficulty: untagged

**Source:** a reported Uber interview (Aug 2026). The candidate's own text is only a short summary. It gives the records and asks for the best rate between two currencies. The page then adds a full write-up with the `-1` rule, the `INF` rule, the input format, the limits and one example. The live round may not have included those parts. The source gave no hint and no test cases.

**Round context:** The loop was for an internship in Amsterdam. The final round had two coding interviews, and the second one was reported as a simple graph traversal problem.

## Problem

You receive a list of exchange records. A record `(from, to, rate)` says that one unit of `from` can be exchanged for `rate` units of `to`. A record works in the stated direction only.

You start with one unit of a `source` currency and want to end in a `target` currency. You may chain any number of exchanges, and the rates along the chain multiply. Return the largest number of `target` units that you can end with.

Two results are special:

- Return `-1` when no chain of exchanges leads from `source` to `target`.
- Return `INF` when the result has no upper limit. This happens when some loop of exchanges multiplies to more than 1, the loop can be reached from `source`, and `target` can be reached from the loop.

```python
def best_conversion(records, source, target) -> float: ...   # -1.0 and math.inf are the special results
def solve(text) -> str: ...                                  # reads and prints the text format below
```

**Text format:** The first line holds the number of records `m`. Each of the next `m` lines holds `from to rate`. The last line holds `source target`. Print `-1`, `INF`, or the multiplier with 6 decimal places.

## Examples

Example 1 comes from the source.

```
3
USD EUR 0.90
EUR GBP 0.80
USD GBP 0.70
USD GBP
```

The output is `0.720000`. Going through EUR gives 0.90 x 0.80 = 0.72, which beats the direct rate of 0.70.

The remaining examples were written for this bank.

| # | Records | Query | Output | Reason |
|---|---|---|---|---|
| 2 | A B 0.9, A C 0.5, C B 3.0 | A to B | `1.500000` | A poor first exchange can still lead to the best total. |
| 3 | A B 2, B A 0.6, B C 1 | A to C | `INF` | The loop A, B, A multiplies to 1.2, and C is reachable from it. |
| 4 | A B 0.5, A X 1, X Y 2, Y X 1 | A to B | `0.500000` | The loop X, Y, X gains, but B cannot be reached from it. |
| 5 | A B 0.5, B A 2, B C 3 | A to C | `1.500000` | The loop A, B, A multiplies to exactly 1, so it adds nothing. |
| 6 | A B 0.9 | B to A | `-1` | Records are one-way. |

## Constraints

These limits come from the source:

- $1 \le m \le 20{,}000$.
- Every rate is greater than 0. A rate may be above 1.
- Currency codes contain no whitespace.

## Variants

The source lists no variants. It only tags the problem as close to two public problems, Path with Maximum Probability (LC 1514) and Evaluate Division (LC 399). These variants were written for this bank.

1. **Show the trades:** `best_route(records, source, target)` returns the best rate together with the list of currencies visited.
2. **Every rate is at most 1:** `best_rate_all_losses(records, source, target)` solves the same task when no single exchange can gain. It should be clearly faster than the general solution on large inputs.
3. **Limited number of exchanges:** `best_rate_limited(records, source, target, max_exchanges)` allows at most `max_exchanges` exchanges.
4. **Records work both ways:** `best_rate_two_way(records, source, target)` also lets each record be used backward at `1 / rate`. A rate so small that `1 / rate` does not fit in a double raises `ValueError`.
5. **Find a money machine:** `find_gain_loop(records)` returns one loop of exchanges that multiplies to more than 1, from anywhere in the records, or `None`.

## Follow-ups

The source reports no follow-up questions. These were added for this bank.

1. Which standard algorithms fit this task, and which property of the rates decides whether each one is correct?
2. How do floating-point errors affect the answer and the `INF` decision?
3. How would you answer many (source, target) queries on the same records?
4. What changes when rates update every second?
5. What would make the result realistic for a real exchange, with fees and limited amounts?

## Assumptions

- **Direction:** A record does not allow the reverse exchange. The source calls the records directed. Variant 4 covers the other reading.
- **Same source and target:** The answer is `1.0`, because you can make no exchange at all. It is `INF` when a gaining loop can be reached from that currency and leads back to it. This holds even when the currency appears in no record.
- **Unknown currency:** A source or target that appears in no record is unreachable, so the answer is `-1` unless the two are equal.
- **Order of the special results:** An unreachable target gives `-1`, even when a gaining loop is reachable from the source.
- **Repeated visits:** A chain may visit a currency more than once.
- **Repeated and self records:** Several records may link the same pair, and any of them can be used. A record from a currency to itself is legal, and it is a gaining loop when its rate is above 1.
- **Break-even loops:** A loop that multiplies to exactly 1 is not a gaining loop.
- **Tolerance:** Rates are floating-point numbers, so gains near the rounding error cannot be trusted. For a loop with $L$ exchanges, `INF` is guaranteed when the natural log of its product is above $2L \cdot 10^{-12}$ and the running amount stays between $e^{-900}$ and $e^{900}$. A smaller gain may be treated as break-even. The tolerance grows slowly outside that range, so a break-even loop is not reported as a gain there.
- **Precision:** For ordinary rates and chains of at most 1,000 exchanges, answers are correct within a relative error of $10^{-8}$.
- **Number range:** A finite answer that is too large for a double raises `OverflowError`, so it is never confused with `INF`. An answer too small for a double becomes `0.0`.
- **Invalid input:** An empty code, a code with whitespace, a record that is not a triple, or a rate that is zero, negative, NaN, infinite, boolean or not a number raises `ValueError`. Codes are case sensitive.
- **Text input:** Lines that hold only whitespace are ignored. A wrong line count, `m` below 1, or a number not written with ASCII digits raises `ValueError`. The upper limit on `m` is not enforced.
- **Variant 1:** The route starts with the source and ends with the target. It is empty when the rate is `-1.0` or `math.inf`. Any best route is accepted on a tie.
- **Variant 2:** A rate above 1 raises `ValueError`.
- **Variant 3:** `max_exchanges` must be an integer of at least 0. The answer is never `INF`. Zero exchanges give `1.0` when source equals target and `-1` otherwise.
- **Variant 5:** The loop is a list whose first and last entries are the same currency, such as `["A", "B", "A"]`. Any gaining loop is accepted.
