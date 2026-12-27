# j043: Currency exchange rate converter

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: not stated | round: not stated | reported month: not stated | mentions: 1 | difficulty: not stated

**Source:** a reported Stripe interview. Only a short listing summary was available. It says that a payments platform converts money with a set of given rates, that the task has four phases, that the first phase is a direct lookup in O(1), and that the last phase asks for the best rate over a path of any length. The summary does not describe phases 2 and 3, and it shows no signature, example or limit. Those parts were rebuilt for this bank from the usual form of the task, so a live round may differ.

## Problem

You build the currency conversion part of a global payments platform. You receive a list of exchange records. A record `(from, to, rate)` says that one unit of `from` buys `rate` units of `to`. Build a converter that answers rate questions about these records. The task grows in four phases, and each phase must keep the earlier ones working.

1. **Direct rate:** Return the rate that was recorded from one currency to another. Each lookup takes O(1) time.
2. **Inverse rate:** When only the opposite record exists, use it backward at `1 / rate`.
3. **One stop:** Allow at most one other currency between the source and the target, and return the best rate. The rates along a chain multiply.
4. **Any number of stops:** Return the best rate over chains of any length in which no currency appears twice. Also return the chain, and convert an amount of money at that rate.

A rate question returns `None` when no allowed exchange exists.

```python
class CurrencyConverter:
    def __init__(self, records=(), allow_inverse=True): ...
    def set_rate(self, source, target, rate) -> None: ...    # adds or replaces one record
    def direct_rate(self, source, target): ...               # phase 1
    def two_way_rate(self, source, target): ...              # phase 2
    def one_stop_rate(self, source, target): ...             # phase 3
    def best_rate(self, source, target): ...                 # phase 4, the rate
    def best_route(self, source, target): ...                # phase 4, (rate, [currencies in order])
    def convert(self, amount, source, target): ...           # phase 4, amount times the rate

def parse_rates(text) -> list: ...                           # "USD:EUR:0.9,EUR:GBP:0.8" to records
```

## Examples

The source shows no examples. All of these were written for this bank.

Records: `USD EUR 0.9`, `EUR GBP 0.8`, `USD GBP 0.7`, `GBP CHF 1.25`.

| Query | Phase 1 | Phase 2 | Phase 3 | Phase 4 |
|---|---|---|---|---|
| USD to GBP | 0.7 | 0.7 | 0.72 | 0.72 |
| EUR to USD | None | 1.111111 | 1.142857 | 1.142857 |
| USD to CHF | None | None | 0.875 | 0.9 |
| CHF to USD | None | None | 1.142857 | 1.142857 |
| USD to USD | 1.0 | 1.0 | 1.0 | 1.0 |
| USD to JPY | None | None | None | None |

- USD to CHF in phase 4 uses `["USD", "EUR", "GBP", "CHF"]`, because 0.9 x 0.8 x 1.25 = 0.9. Converting 200 USD gives 180 CHF.
- EUR to USD in phase 3 goes through GBP, because 0.8 / 0.7 = 1.142857 beats 1 / 0.9 = 1.111111.
- With records `A B 0.9`, `A C 0.5` and `C B 3.0`, the best rate from A to B is 1.5. A poor first exchange can still lead to the best total.
- With records `A B 2`, `B A 0.6` and `B C 1`, the best rate from A to C is 2.0. The chain A, B, A, B, C would earn 2.4, but it repeats currencies.

## Constraints

The source states only that phase 1 must answer in O(1) time. The other limits were chosen for this bank.

- Every rate is a finite number above 0. A rate may be above 1.
- A currency code is a non-empty string with no whitespace, colon or comma.
- Up to 20,000 records can be given when the rates offer no way to gain money by trading in a loop. The Assumptions list gives the limit for the other case.

## Variants

The source shows no variants. These were written for this bank.

1. **One-way records:** `allow_inverse=False` means that phases 3 and 4 and the variants below use each record in its stated direction only.
2. **Limited number of exchanges:** `best_rate_limited(source, target, max_exchanges)` returns the best rate with at most `max_exchanges` exchanges. A currency may repeat here.
3. **Repeats allowed:** `best_rate_with_repeats(source, target)` lets a chain repeat currencies as often as it likes. It returns `math.inf` when the rate has no upper limit.
4. **Find a money machine:** `find_gain_loop()` returns one loop of exchanges that multiplies to more than 1, or `None`.
5. **Money in minor units:** `convert_minor_units(amount, rate, source_digits, target_digits)` converts whole cents to whole target units with one exact rounding step. For example, 1099 cents at 149.5 yen per dollar gives 1643 yen.

## Follow-ups

The source shows no follow-up questions. These were added for this bank.

1. Which algorithm fits phase 4, and which property of the rates decides that?
2. What happens when a loop of exchanges makes a profit?
3. Why is a float a poor type for money, and what would you store?
4. How do you serve many queries while rates change every second?
5. How do you use a quote safely in a real payment, with fees and a rate that expires?
6. How would you test this class?

## Assumptions

- **Phases 2 and 3:** The summary does not describe them. This bank uses the inverse rate and then one stop.
- **Inverse:** An inverse may be used from phase 2 on. With `allow_inverse=False`, `two_way_rate` still uses the inverse, because that is its whole purpose.
- **Both directions recorded:** The recorded rate wins, even when the inverse of the opposite record is better. The two records can hold a buy price and a sell price.
- **Repeated record:** A later record for the same ordered pair replaces the earlier one.
- **Best rate:** Best means the largest number of target units per source unit.
- **No repeats in phase 4:** The best chain visits each currency at most once, so the answer is finite. Variant 3 covers the other reading.
- **Loops that gain:** When some loop between source and target multiplies to more than 1, `best_rate`, `best_route` and `convert` support at least 15 currencies that can lie between source and target, counting both ends. They raise `ValueError` above 15. The limit does not apply when no such loop exists.
- **Same source and target:** The rate is `1.0`, even for a currency that appears in no record. Two methods can return more. `best_rate_limited` can use a profitable loop, and `best_rate_with_repeats` returns `math.inf` when a profitable loop can be reached from that currency and leads back to it.
- **Unknown currency:** A query with a currency that appears in no record returns `None`, unless source equals target.
- **No route:** `best_route` returns `(None, [])`, and `convert` returns `None`.
- **Ties:** Any best route is accepted.
- **Break-even loops:** A loop that multiplies to exactly 1 is not a gain. A gain so small that it is near the rounding error of floats may be treated as break-even.
- **Precision:** Rates are floats. For ordinary rates and chains of at most 1,000 exchanges, answers are correct within a relative error of $10^{-8}$.
- **Number range:** A finite answer that is too large for a float raises `OverflowError`. An answer too small for a float becomes `0.0`.
- **Invalid input:** A bad code, a record that is not a triple, a record from a currency to itself, or a rate that is zero, negative, NaN, infinite, boolean or not a number raises `ValueError`. A rate whose inverse does not fit in a float also raises it. Codes are case sensitive.
- **Amounts:** The amount in `convert` is a number of at least 0 that fits in a float, and the result is not rounded. Only the final amount has to fit in the number range, so `convert` can answer even when the rate alone is too large or too small for a float.
- **Limited exchanges:** `max_exchanges` is an integer of at least 0. Anything else raises `ValueError`.
- **Text input:** Spaces around a field are ignored, and blank text gives no records. Numbers use ASCII digits, and an empty item raises `ValueError`.
- **Minor units:** The amount is an integer of at least 0, the rate is a positive `Decimal`, and an exact half rounds up.
- **Loop result:** The loop is a list whose first and last entries are the same currency. Any gaining loop is accepted.
