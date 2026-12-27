# r017: Largest amount after two days of currency conversions

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Machine Learning Engineer | **Level:** not shown | **Round:** not shown | **Reported:** month not shown | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Rippling interview (month not shown). Only a short listing summary was available, and its last sentence was cut off. The summary gives the starting amount, the order of the two days and the free conversion of a currency to itself. It shows no signature, examples, limits, variants or follow-ups. This entry fills those gaps with the common form of the problem and with choices made for this bank.

## Problem

You hold 1.0 unit of one currency, called `initial`. You trade over two days, and each day has its own list of exchange rates.

On day 1 you may make any number of conversions with the day 1 rates. On day 2 you may make any number of conversions with the day 2 rates. You cannot use a day 1 rate on day 2, or a day 2 rate on day 1.

The lists for a day match by position. If `pairs[i] = [a, b]` and `rates[i] = r`, then 1 unit of `a` buys `r` units of `b` on that day. The same pair also works in reverse, so 1 unit of `b` buys `1 / r` units of `a`. You may keep any currency as it is, which is the same as converting it to itself at 1.0.

Return the largest amount of `initial` that you can hold at the end of day 2.

```python
def max_amount(initial, pairs1, rates1, pairs2, rates2) -> float: ...
```

## Examples

The source shows no examples. All of these were written for this bank.

| `initial` | Day 1 pairs and rates | Day 2 pairs and rates | Result |
|---|---|---|---|
| USD | [USD, EUR] 2.0, [EUR, GBP] 3.0 | [GBP, USD] 0.25, [EUR, USD] 0.4 | 1.5 |
| USD | [EUR, USD] 0.5 | [USD, EUR] 1.6 | 1.25 |
| USD | [USD, EUR] 2.0 | [EUR, USD] 0.3 | 1.0 |
| USD | [USD, EUR] 9.0 | [GBP, EUR] 4.0 | 1.0 |
| CHF | [USD, EUR] 2.0 | [EUR, USD] 3.0 | 1.0 |

- In the first row, you can hold 2 EUR or 6 GBP after day 1. The 6 GBP become 1.5 USD on day 2, and the 2 EUR would become only 0.8 USD.
- In the second row, both pairs are used in reverse. The amount is 2 EUR after day 1 and 2 / 1.6 = 1.25 USD after day 2.
- In the third row, trading would leave 0.6 USD, so you do nothing.
- In the fourth row, no day 2 pair leads back to USD, so you do nothing.
- In the fifth row, CHF is in neither list.

## Constraints

The source states no limits. This bank assumes these:

- Each day has up to 100,000 pairs, and either list may be empty. One long line of pairs can link all of the currencies.
- Currency names are non-empty strings, and they are case sensitive.
- Every rate is a finite number greater than zero.
- For variant 1 only, each day has up to 2,000 pairs.
- The rates within one day agree with each other. Any two ways to convert between the same two currencies on that day give the same amount.
- An answer counts as correct when it is within a relative error of $10^{-9}$.

## Variants

The source lists no variants. All of these were added for this bank.

1. **One-way pairs:** `max_amount_one_way(initial, pairs1, rates1, pairs2, rates2)` uses each pair only in its listed direction, and the rates within a day may disagree. Return `math.inf` when the amount can grow without limit. The source calls the pairs directed, so an interviewer may mean this form.
2. **Many days and any final currency:** `max_amount_many_days(initial, days, target=None)` takes a list of `(pairs, rates)` days and returns the largest amount of `target`. The default target is `initial`. Return `0.0` when the target cannot be reached.
3. **Show the plan:** `best_plan(...)` takes the base inputs. It returns the best amount and a list of `(day, from_currency, to_currency)` conversions that reaches it.
4. **Check the rates:** `rates_agree(pairs, rates, tolerance=1e-9)` says whether one day's rates agree with each other.
5. **Every starting currency:** `max_amount_every_start(pairs1, rates1, pairs2, rates2)` returns the base answer for every listed currency in one call.

## Follow-ups

The source lists no follow-ups. All of these were added for this bank.

1. What changes if a reverse conversion does not trade at exactly `1 / r`, as with real buy and sell prices?
2. What changes if each conversion costs a percentage fee? What if it costs a fixed fee?
3. What does it mean if a day's rates disagree, and what would you do?
4. How do floating-point numbers affect the answer, and would you use decimals for real money?
5. How would you serve this question for many starting currencies while the rates keep changing?
6. How would you extend the solution to many days?

## Assumptions

- **Final currency:** The summary was cut off before it named the final currency. The base problem ends in `initial`, as the common form does. Variant 2 covers any other currency.
- **Reverse conversions:** The base problem allows them at `1 / r`, as the common form does. Variant 1 covers the strict one-way reading.
- **Doing nothing:** It is valid on either day or on both days, so the base answer is at least 1.0.
- **Unknown start:** A starting currency that no pair names gives 1.0.
- **Holding one currency:** Converting only part of the money is not needed, because it cannot beat converting all of it along the best route.
- **Self pairs:** A listed pair such as `[A, A]` must have rate 1.0. Any other rate raises `ValueError` in every function, including `rates_agree`.
- **Repeated pairs:** They are allowed. In the two-way functions they must agree with each other.
- **Rates that disagree:** The two-way functions trust the promise in Constraints and do not check it. Call `rates_agree` first when the promise is in doubt.
- **Bad input:** Lists of different lengths, a pair that is not a list or tuple of exactly two names, an empty or non-string name, and a rate that is not a finite number above zero all raise `ValueError`. An integer too large for a float also counts as a bad rate.
- **Ties:** When several plans reach the best amount, any of them is correct.
- **No useful plan:** `best_plan` returns `(1.0, [])` when no plan gains more than one part in $10^9$. A tie with doing nothing therefore gives an empty plan.
- **Break-even loops:** In the one-way variant, a loop that returns to the same currency with a gain of at most one part in $10^9$ counts as break-even. A real gain is assumed to be clearly larger than one part in $10^9$ per conversion in the loop.
- **Unlimited gain:** The one-way variant returns `math.inf` only when the growing money can still be turned back into `initial` by the end of day 2.
- **Number range:** Every reachable amount fits in an ordinary Python float.
