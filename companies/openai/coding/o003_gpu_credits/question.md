# o003: GPU credit grants with expiration (GPU Credit and GPU Credit 2)

- **Kind:** coding
- **Topic:** heaps, top-k, intervals and sweep line
- **Roles:** SWE
- **Level:** untagged (one report was from a staff-target candidate)
- **Round:** phone screen and onsite coding, 75 minutes
- **Reported month:** Oct 2026
- **Mentions:** 18 linked discussions, 5 reports from Aug to Oct 2026, frequency label "very high"
- **Source:** a reported OpenAI interview (Oct 2026)

## Problem

Build a ledger for GPU credits. Customers receive grants of credit, and each grant stops being usable after some time. Customers also spend credit. The ledger must report the balance at any moment.

This page uses the keyed form, which is a common one in the reports. Write the class `GPUCredit` with three methods.

```python
class GPUCredit:
    def add_credit(self, credit_id: str, amount: int, timestamp: int, expiration: int) -> None: ...
    def subtract(self, amount: int, timestamp: int) -> None: ...
    def get_balance(self, timestamp: int) -> int | None: ...
```

- **Grant window:** `credit_id` is unique. `expiration` is a length of time and not a date. The grant can be used from `timestamp` through `timestamp + expiration`, and both ends count.
- **Usage:** `subtract` takes credit from the usable grant that expires soonest, then from the next one, and so on. One call may touch several grants. Spent credit stays spent for every later moment.
- **Overspending:** `subtract` never raises because of low credit. The balance may drop below zero, and it stays there until later grants make up the difference.
- **Order of calls:** Calls may arrive in any time order. Usage at time 30 may be recorded before the grant that covers it. The answer for time `t` must reflect every recorded event with a time up to and including `t`, as if the events had happened in time order.
- **Result of `get_balance`:** Return `None` when no grant is valid at that time, and also when the balance is negative. Return `0` when the balance is exactly zero.

## Examples

The first four examples come from the source.

1. The call `add_credit('a', 4, 20, 40)` is valid from 20 to 60, and `add_credit('b', 3, 30, 10)` is valid from 30 to 40. Then `subtract(2, 30)` runs.

   | Query time | Result | Reason |
   |---|---|---|
   | 30 | 5 | Grant b has 1 left and grant a has 4. |
   | 40 | 5 | Grant b is still valid at 40. |
   | 41 | 4 | Grant b is gone. |

2. The grants are `('c1', 20, 10, 30)`, `('c2', 20, 40, 30)`, `('c3', 20, 20, 30)` and `('c4', 20, 30, 30)`. Then `subtract(45, 30)` takes 20 from c1, 20 from c3 and 5 from c4. The balance is 15 at time 30 and 35 at time 55.
3. The call `subtract(4, 30)` arrives first, and `add_credit('a', 4, 20, 30)` arrives second. The balance is 4 at time 20, 0 at time 30 and 0 at time 50.
4. The calls are `add_credit('openai', 10, 10, 30)` and `subtract(100, 20)`. The balance is 10 at time 10. The result at time 20 is `None`, because the balance is -90.

The next two examples are mine.

5. The grants are `('a', 5, 0, 10)` and `('b', 5, 1, 100)`, and then `subtract(4, 5)` runs. The balance at time 20 is 5, because grant a paid for the usage while it was still valid.
6. The calls are `add_credit('a', 5, 0, 100)`, `subtract(8, 10)` and `add_credit('b', 10, 20, 100)`. The balance is 5 at time 5, `None` at time 10 and 7 at time 20.

## Constraints

- The source gives no size limits. Interviewers often say that speed does not matter at first.
- The source says to assume at most one event (grant or usage) per timestamp. Its own examples 1 and 2 break this, because a grant and a usage both happen at time 30. The Assumptions list settles the tie.
- The interviewer supplies 6 test cases at the start. The source does not list all six.

## Variants

1. **Base form:** The methods are `create_grant(amount, expire_at)`, `subtract(amount, at_time)` and `get_balance(at_time)`. A grant has no id and no start time, and `expire_at` is an absolute time. In the code this is `GrantLedger`.
2. **GPU Credit 2 (now the common form):** Usage also lowers every later balance, and it drains the grant that expires soonest first. The Problem section already includes both rules. An onsite may hand over this whole specification at once.
3. **Zero as None (minority form):** An earlier keyed version also returned `None` for a balance of exactly zero. In the code this is the option `zero_is_none=True`.
4. **Permanent negative (minority form, Sep 2026 onsite):** After the balance first goes negative, all subsequent `get_balance` calls return `None`. The word "subsequent" has two readings.
   - **Event time:** Every query about that moment or a later one returns `None`. A query about an earlier moment is normal. In the code this is `negative_is_permanent=True`.
   - **Call order:** Once a query has seen a negative balance, every query made after it returns `None`. In the code this is `CallOrderGPUCredit`.

## Follow-ups

1. How would you speed up the system when the number of credit changes becomes very large?
   - a. Assume that events and queries arrive in time order. At one timestamp, grants arrive before usage, and a grant that expires sooner arrives before one that expires later. In the code this is `ForwardGPUCredit`, and a call that breaks this order raises `ValueError` and changes nothing.
   - b. Assume that events may arrive late and queries may ask about any past time. In the code this is `HistoryGPUCredit`.
2. How would a live system enforce credits?

The reports say that follow-ups vary by interviewer, and one version had none.

## Assumptions

These choices are mine wherever the source is silent.

1. **Which form:** The main class uses a duration, and `GrantLedger` uses an absolute time. Confirm this first in the interview.
2. **Expiry edge:** A grant that ends at 40 can be used and counted at 40, and it is gone at 41. The source states this for the keyed form. I use the same edge for `expire_at`.
3. **Zero-length grant:** An `expiration` of 0 is legal. The grant is valid only at its own timestamp.
4. **Ties at one timestamp:** Grants apply before usage. Among grants, the one that expires sooner applies first. Arrival order therefore never changes an answer. Example 1 needs the first half of this rule.
5. **Query at an event's time:** The result includes the events at that same time.
6. **Fully spent grant:** It still counts as valid until it ends, so the balance is 0 and not `None`. Example 3 shows this at time 50.
7. **Debt:** Uncovered usage never expires. A later grant repays it first, and only the rest of the grant can be spent.
8. **Bad input:** A repeated id, an id that is not a string, a negative amount, a negative duration or a value that is not an integer raises `ValueError` and changes nothing. An amount of 0 is legal. Times may be negative.
9. **Base form result:** `GrantLedger.get_balance` returns a plain integer. It is 0 when nothing is left and negative when usage was not covered. Its grants are valid at every time up to `expire_at`.
10. **Permanent negative and late events:** Under event time, a late grant can remove an old overdraft, and then the later answers become normal again. Under call order, nothing removes the freeze.
11. **What freezes in call order:** Only a query that finds a negative balance freezes the account. A `None` caused by the lack of a valid grant does not.
