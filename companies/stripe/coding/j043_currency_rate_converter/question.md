# j043: Currency exchange rate converter

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: not stated | round: phone screen and onsite coding | reported: November 2025 | mentions: 1 (the source calls it a single report) | difficulty: hard

**Source:** a reported Stripe interview (Nov 2025). The input format, the `getRate` method, the four phases and Examples 1 to 4 come from it. The source does not state limits, and it leaves several rules open. Assumptions lists the choices made for this bank.

## Problem

You build the currency conversion part of a global payments platform. The exchange rates arrive as one string. Entries are separated by commas, and each entry has the form `FROM:TO:RATE`. An entry says that one unit of `FROM` buys `RATE` units of `TO`.

```text
USD:EUR:0.85,EUR:GBP:0.88,USD:JPY:110
```

Write a class `CurrencyConverter` that reads the string, and give it the method `getRate(from, to)`. The task grows in four phases, and each phase changes the rules of `getRate`.

1. **Direct rate:** Return the rate when the string lists it. When the string lists only the opposite direction, return `1 / rate`. Otherwise return `None`. A version that returns `-1` is also accepted. A lookup takes O(1) time.
2. **One middle currency:** Try the rule of Phase 1 first. When it finds nothing, look for exactly one currency that connects the two, and multiply the two rates. Return `None` when no single currency connects them.
3. **Best rate:** Several paths may connect two currencies. Return the highest total rate over all of them. A path may use each entry forward or backward.
4. **Any length:** Allow any number of middle currencies. The program must end even when the rates form loops. Return `None` when nothing connects the two currencies.

In this bank the class takes the phase as an argument, so one test file can check all four:

```python
class CurrencyConverter:
    def __init__(self, rates="", phase=4, allow_inverse=True): ...
    def getRate(self, source, target): ...        # the rules of the chosen phase
    def set_rate(self, source, target, rate): ... # adds or replaces one rate
    def best_route(self, source, target): ...     # (best rate, [currencies in order])
    def convert(self, amount, source, target): ... # amount times the best rate

def parse_rates(text): ...                        # the string to (from, to, rate) records
```

The methods `best_route` and `convert` use the rules of Phase 4 in every case. The argument `rates` also accepts a list of `(from, to, rate)` records.

## Examples

Examples 1 to 4 come from the source. Example 5 was written for this bank.

**Example 1, Phase 1:** rates `USD:EUR:0.85,EUR:GBP:0.88,USD:JPY:110`.

| Call | Result |
|---|---|
| `getRate("USD", "EUR")` | 0.85 |
| `getRate("EUR", "USD")` | about 1.176, which is 1 / 0.85 |
| `getRate("USD", "GBP")` | `None`, because no entry links the two |

**Example 2, Phase 2:** the same rates.

| Call | Result |
|---|---|
| `getRate("USD", "GBP")` | 0.748, which is 0.85 x 0.88 |
| `getRate("GBP", "JPY")` | `None`, because it needs two middle currencies |

**Example 3, Phase 3:** rates `USD:EUR:0.85,USD:GBP:0.75,EUR:GBP:0.88,GBP:CAD:1.7,EUR:CAD:1.45`. The call `getRate("USD", "CAD")` returns 1.275.

| Path | Total rate |
|---|---|
| USD, GBP, CAD | 0.75 x 1.7 = 1.275 |
| USD, EUR, CAD | 0.85 x 1.45 = 1.2325 |
| USD, EUR, GBP, CAD | 0.85 x 0.88 x 1.7 = 1.2716 |

**Example 4, Phase 4:** rates `USD:EUR:0.85,EUR:GBP:0.88,GBP:JPY:150,JPY:AUD:0.012`. USD to AUD is 1.3464, and AUD to USD is 1 / 1.3464.

**Example 5 (mine):** rates `USD:EUR:0.9,EUR:GBP:0.8,USD:GBP:0.7,GBP:CHF:1.25`.

| Query | Phase 1 | Phase 2 | Phases 3 and 4 |
|---|---|---|---|
| USD to GBP | 0.7 | 0.7 | 0.72 |
| EUR to USD | 1.111111 | 1.111111 | 1.142857 |
| USD to CHF | None | 0.875 | 0.9 |
| CHF to USD | None | 1.142857 | 1.142857 |
| USD to USD | 1.0 | 1.0 | 1.0 |
| USD to JPY | None | None | None |

- The longer path wins for USD to GBP, because 0.9 x 0.8 = 0.72 beats the listed 0.7. Phase 2 still returns 0.7, because it uses a direct rate whenever one exists.
- USD to CHF in Phase 4 uses `["USD", "EUR", "GBP", "CHF"]`, because 0.9 x 0.8 x 1.25 = 0.9. Converting 200 USD gives 180 CHF.
- With rates `A:B:2,B:A:0.6,B:C:1`, the best rate from A to C is 2.0. The chain A, B, A, B, C would earn 2.4, but it repeats currencies.

## Constraints

The source states only that a direct lookup takes O(1) time. The other limits were chosen for this bank.

- Every rate is a finite number above 0. A rate may be above 1.
- A currency code is a non-empty string with no whitespace, colon or comma.
- Up to 20,000 entries can be given when the rates offer no way to gain money by trading in a loop. The Assumptions list gives the limit for the other case.

## Variants

The source shows no variants. These were written for this bank.

1. **One-way rates:** `allow_inverse=False` means that every phase and every variant uses each entry in its stated direction only.
2. **Limited number of exchanges:** `best_rate_limited(source, target, max_exchanges)` returns the best rate with at most `max_exchanges` exchanges. A currency may repeat here. With a limit of 2 this is the best of the direct rate and every rate with one middle currency. An earlier edition of this entry used that rule as its one-stop phase.
3. **Repeats allowed:** `best_rate_with_repeats(source, target)` lets a chain repeat currencies as often as it likes. It returns `math.inf` when the rate has no upper limit.
4. **Find a money machine:** `find_gain_loop()` returns one loop of exchanges that multiplies to more than 1, or `None`.
5. **Money in minor units:** `convert_minor_units(amount, rate, source_digits, target_digits)` converts whole cents to whole target units with one exact rounding step. For example, 1099 cents at 149.5 yen per dollar gives 1643 yen.

## Follow-ups

**Reported:**

1. A loop of trades multiplies to more than 1, so one dollar becomes 1.05 dollars. How do you detect this?
2. Floats are not exact. How do you keep the numbers exact?
3. New rates arrive every second. What do you add?
4. The system must answer millions of requests. What do you change?

**Practice (added for this bank):**

5. Which algorithm fits Phase 4, and which property of the rates decides that?
6. How do you use a quote safely in a real payment, with fees and a rate that expires?
7. How would you test this class?

The source also gives practice advice. Write all four phases in 45 minutes on one graph. Your tests should cover a currency that no entry names, a pair with no connection and a conversion from a currency to itself. They should also cover a pair for which the longer path wins. Build a loop of three currencies that makes a profit, and explain what it breaks.

## Assumptions

- **Phases 3 and 4:** The Phase 3 example already has a path with two middle currencies. Both phases therefore return the same rates in this bank.
- **Several middle currencies in Phase 2:** The source does not say which one to use. This bank returns the best rate among them.
- **Both directions listed:** The listed rate wins in every phase, even when the inverse of the opposite entry is better. The two entries can hold a buy price and a sell price. The sample code of the source would also try the inverse in Phases 3 and 4, so ask which rule applies.
- **Repeated entry:** A later entry for the same ordered pair replaces the earlier one. The source asks you to raise this question.
- **No repeats in Phases 3 and 4:** The best chain visits each currency at most once, so the answer is finite. Variant 3 covers the other reading.
- **Loops that gain:** When some loop between source and target multiplies to more than 1, Phases 3 and 4, `best_route` and `convert` support at least 15 currencies that can lie between source and target, counting both ends. They raise `ValueError` above 15. The limit does not apply when no such loop exists.
- **Same source and target:** The rate is `1.0`, even for a currency that appears in no entry. Two methods can return more. `best_rate_limited` can use a profitable loop, and `best_rate_with_repeats` returns `math.inf` when a profitable loop can be reached from that currency and leads back to it.
- **Unknown currency:** A query with a currency that appears in no entry returns `None`, unless source equals target.
- **No route:** `best_route` returns `(None, [])`, and `convert` returns `None`.
- **Ties:** Any best route is accepted.
- **Break-even loops:** A loop that multiplies to exactly 1 is not a gain. A gain so small that it is near the rounding error of floats may be treated as break-even.
- **Precision:** Rates are floats. For ordinary rates and chains of at most 1,000 exchanges, answers are correct within a relative error of $10^{-8}$.
- **Number range:** A finite answer that is too large for a float raises `OverflowError`. An answer too small for a float becomes `0.0`.
- **Invalid input:** A bad code, a record that is not a triple, an entry from a currency to itself, or a rate that is zero, negative, NaN, infinite, boolean or not a number raises `ValueError`. A rate whose inverse does not fit in a float also raises it. So does a phase other than 1, 2, 3 or 4. Codes are case sensitive.
- **Amounts:** The amount in `convert` is a number of at least 0 that fits in a float, and the result is not rounded. Only the final amount has to fit in the number range, so `convert` can answer even when the rate alone is too large or too small for a float.
- **Limited exchanges:** `max_exchanges` is an integer of at least 0. Anything else raises `ValueError`.
- **Text input:** Spaces around a field are ignored, and blank text gives no entries. Numbers use ASCII digits, and an empty item raises `ValueError`.
- **Minor units:** The amount is an integer of at least 0, the rate is a positive `Decimal`, and an exact half rounds up.
- **Loop result:** The loop is a list whose first and last entries are the same currency. Any gaining loop is accepted.
