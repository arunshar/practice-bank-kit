# e015: Credit tracker with expiring credits

- **Kind:** coding
- **Topic:** heaps, top-k, intervals and sweep line
- **Roles:** SWE
- **Level:** not stated
- **Round:** not stated, 45 minutes
- **Difficulty:** medium
- **Reported month:** not shown
- **Mentions:** 1 (a single report)
- **Source:** a reported Perplexity interview (month not shown). Only a short summary was available.

## Problem

Build an account that holds credits which expire. The source gives only the class name `CreditTracker` and three abilities. It adds credit for a time range, it subtracts credit at one moment, and it reports the credit available at a timestamp. The method names and the exact rules below are my standard form.

```python
class CreditTracker:
    def add_credit(self, amount: int, start: int, end: int) -> None: ...
    def subtract(self, amount: int, timestamp: int) -> None: ...
    def get_credit(self, timestamp: int) -> int: ...
```

- **Adding (from the source, edges are mine):** The credit can be used from `start` through `end`, and both ends count.
- **Subtracting (order is from the source):** Usage takes from the valid credit that expires earliest, then from the next one, and so on. Spent credit stays spent at every later moment.
- **Overspending (mine):** `subtract` never fails because of low credit. The missing amount becomes a debt, and later credit repays it first.
- **Order of calls (mine):** Calls may arrive in any time order. The answer for time `t` reflects every recorded event with a time up to and including `t`, as if the events had happened in time order.
- **Reporting (mine):** `get_credit` returns the unspent credit that is valid at `timestamp`, minus any debt.

## Examples

The source showed no examples. All of these are mine.

1. The calls are `add_credit(4, 20, 60)`, `add_credit(3, 30, 40)` and `subtract(2, 30)`.

   | Query time | Result | Reason |
   |---|---|---|
   | 19 | 0 | No credit has started. |
   | 20 | 4 | Only the first credit is valid. |
   | 30 | 5 | The second credit expires sooner, so it paid 2 and has 1 left. |
   | 40 | 5 | The second credit is still valid at 40. |
   | 41 | 4 | The second credit is gone. |
   | 61 | 0 | Both credits are gone. |

2. The call `subtract(4, 30)` arrives first, and `add_credit(6, 20, 50)` arrives second. The credit is 6 at time 20, 2 at time 30, 2 at time 50 and 0 at time 51.
3. The calls are `add_credit(5, 0, 10)`, `add_credit(5, 1, 100)` and `subtract(4, 5)`. The credit is 6 at time 5 and 5 at time 20.
4. The calls are `add_credit(5, 0, 100)`, `subtract(8, 10)` and `add_credit(10, 20, 100)`. The credit is 5 at time 5, -3 at time 10, 7 at time 20 and 0 at time 101.
5. The calls are `add_credit(20, 10, 40)`, `add_credit(20, 40, 70)`, `add_credit(20, 20, 50)`, `add_credit(20, 30, 60)` and `subtract(45, 30)`. The credit is 15 at time 30 and 35 at time 55.

## Constraints

- The source gives no size limits.
- Amounts and times are integers. Amounts are not negative.
- Several events may share one timestamp.

## Variants

The source showed no variants. These two are mine, because they are the natural other readings of the summary. In the code both use `OrderedCreditTracker`.

1. **Time-ordered calls:** Usage and queries arrive in time order, and credit may be added ahead of its start. Answer without going through the whole history again.
2. **No overspending:** `subtract` returns `False` and takes nothing when the amount exceeds the available credit. Otherwise it returns `True`. In the code this is `allow_overspend=False`.

## Follow-ups

The source showed no follow-ups. These are likely ones, and they are mine.

1. How would you support very long histories when events can still arrive late?
2. How would you make `subtract` safe when many requests for one account run at the same time?
3. How would you tell a user which credit is about to expire?

## Assumptions

Each item settles a point that the source leaves open.

1. **Signatures:** The methods are `add_credit`, `subtract` and `get_credit`. `start` and `end` are absolute times, and `end` is not a duration.
2. **End of the range:** The end is inclusive. Credit that ends at 40 can be used and counted at 40, and it is gone at 41. For an exclusive end with integer times, pass `end - 1`.
3. **Zero-length range:** `start == end` is legal, and the credit is valid at that one timestamp.
4. **Order of calls:** The base class accepts any time order.
5. **Ties at one timestamp:** Credit starts before usage applies. Among credits that start together, the one that expires sooner repays debt first. A query includes every event at its own time.
6. **Equal expiry:** Two valid credits with the same end are interchangeable, so the choice between them never changes an answer.
7. **Too much usage:** The result goes negative. Debt does not expire.
8. **Nothing valid:** The result is 0, or a negative number when debt exists. It is never `None`.
9. **Bad input:** A negative amount, an `end` before `start`, or a value that is not an integer raises `ValueError` and changes nothing. An amount of 0 is legal, and times may be negative.
10. **Clock in variant 1:** A new credit must start later than every earlier usage or query. An earlier start, or an equal one, raises `ValueError`. A usage or query that goes back in time also raises `ValueError`, and equal times are fine.
11. **Refused usage in variant 2:** A refused call takes no credit, but its timestamp still moves the clock.
