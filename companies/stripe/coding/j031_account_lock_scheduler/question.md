# j031: Account scheduler with locks and automatic pick

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 45 minutes | **Reported:** March 2026 | **Mentions:** 2

**Source:** a reported Stripe interview (Mar 2026). The source labels the frequency as low. The constructor, both method names, the two follow-ups and Example 1 come from it. Return values, tie rules, limits, variants and the other examples are mine.

## Problem

A service shares a fixed pool of accounts. Each account is locked until some time. Build a class `AccountScheduler` that knows which accounts are available.

**Base problem:**

- `AccountScheduler(accounts, locked_until)` starts the class. The argument `accounts` is a list of account ids. The argument `locked_until` is a dictionary from account id to the time until which that account is locked.
- `is_available(account_id, t) -> bool` answers `True` when no lock holds the account at time `t`. Calls arrive one after another, and no two calls overlap.

**Follow-up 1:** Add `acquire(account_id, duration)`. It locks the account for `duration` time units. The lock starts at the current query time `t`, so the new end is `t + duration`. The method itself receives no time.

**Follow-up 2:** Let the caller leave out the account id. The class then picks an account itself. Among the accounts that are available now, it takes the one that was used least recently. After the pick, both the end of the lock and the use order must be up to date.

The method returns the id of the account that it locked, or `None` when it locked nothing.

```python
scheduler.acquire(2, 5)         # lock account 2 for 5 time units
scheduler.acquire(duration=5)   # let the class pick
```

State the rule that your use order follows before you write code. Interviewers want you to defend the data structure that you choose.

The source names the account balance question (j020) as a sibling of this one. Both track a state that changes with each call.

## Examples

Example 1 comes from the source. Examples 2 and 3 are mine, and they follow the Assumptions section. All three start with these values:

```python
accounts = [1, 2, 3, 4]
locked_until = {1: 10, 2: 5, 3: 0, 4: 20}
```

**Example 1:** The base problem.

| Call | Result |
|---|---|
| `is_available(1, 8)` | `False` |
| `is_available(2, 8)` | `True` |
| `is_available(3, 1)` | `True` |
| `is_available(4, 21)` | `True` |

**Example 2:** Follow-up 1.

| Call | Result | Reason |
|---|---|---|
| `is_available(2, 8)` | `True` | the current time is now 8 |
| `acquire(2, 4)` | `2` | account 2 is locked until 12 |
| `is_available(2, 11)` | `False` | |
| `acquire(2, 50)` | `None` | account 2 is still locked at 11, and its end stays 12 |
| `is_available(2, 12)` | `True` | the lock ended at 12 |

**Example 3:** Follow-up 2.

| Call | Result | Reason |
|---|---|---|
| `is_available(1, 8)` | `False` | the current time is now 8 |
| `acquire(duration=4)` | `2` | 2 and 3 are available and unused, and 2 comes first in the list |
| `acquire(duration=1)` | `3` | account 3 is locked until 9 |
| `acquire(duration=1)` | `None` | all four accounts are locked |
| `is_available(4, 12)` | `False` | accounts 1, 2 and 3 are available at 12 |
| `acquire(duration=30)` | `1` | account 1 was never used |
| `acquire(duration=30)` | `2` | account 2 was used before account 3 |
| `acquire(duration=30)` | `3` | |

Account 3 became free at 9 and account 2 became free at 12. The class still picks 2 before 3, because the time of last use decides.

## Constraints

The source states no limits. I chose these:

- There are 0 to $10^5$ accounts and up to $10^5$ calls.
- Each time is an integer from 0 to $10^{12}$, and each duration is an integer from 1 to $10^{12}$. The code does not check the upper limits.
- An account id is an integer or a string with at least one visible character.
- Bad input raises `ValueError` and changes nothing.

## Variants

The source suggests that you prepare more than one version of the class, and that you can write a least recently used cache by hand. Variants 1, 2 and 5 follow that advice. Variants 3 and 4 are the bank's own practice from an earlier edition.

1. **Large pool:** Write `LargePoolScheduler` with the same interface and the same results. Make the automatic pick fast when $10^5$ accounts are in the pool and nearly all of them are locked.
2. **Time never goes back:** Write `ForwardTimeScheduler` with the same interface and the same results. Here each `t` is at least as large as the one before, and a smaller `t` raises `ValueError`. Use this promise.
3. **Early release and next free time:** Add three methods to `AccountScheduler` and `LargePoolScheduler`. They use the current time. `release(account_id) -> bool` ends a lock now, and it returns `False` when the account is already available. A release is not a use. `locked_accounts() -> dict` maps each locked account to the end of its lock. `next_free_time() -> int | None` returns the earliest time, now or later, at which some account is available. It returns `None` when there are no accounts.
4. **One fixed lock length:** Write `FixedLengthScheduler(accounts, duration)` with `is_available(account_id, t)` and `acquire(account_id=None)`. Every lock lasts exactly `duration`, all accounts start unlocked, and a `t` that goes back raises `ValueError`. Use the fixed length to make the class simple and fast.
5. **Least recently used cache:** Write `LRUCache(capacity)` by hand, without a library class that already keeps a use order. `get(key)` returns the value, or -1 when the key is absent. `put(key, value)` stores a value, and it drops the least recently used key when a new key does not fit. Both must take constant time on average.

## Follow-ups

The first two come from the source and are part of the problem above. The source also names the topics of 3 to 6. I wrote the rest.

1. (Source) Add an `acquire` method.
2. (Source) Pick the account automatically by least recently used order.
3. (Source) What happens when all accounts are available, when all are locked, and when several available accounts have equal recency?
4. (Source) Compare two data structures for the automatic pick. When does each one win?
5. (Source) How does this differ from a standard least recently used cache?
6. (Source) Several threads call the class at the same time. What changes?
7. Several servers share the same pool of accounts. How do you keep two of them from getting one account?
8. A job runs longer than its lock. What can go wrong, and how do you prevent it?
9. Accounts can join the pool later. Where do they go in the use order?
10. How would you test this class?

## Assumptions

1. **End of a lock:** An account is available at `t` when its lock ends at `t` or earlier. Example 1 does not test the exact end.
2. **Current time:** It is the `t` of the latest valid `is_available` call, whatever that call returned. It is 0 before the first query.
3. **Time may go back:** Example 1 asks about time 8 and then about time 1, so the base class accepts any order of times. The answer depends only on the stored end of the lock.
4. **Locked account:** The source does not say what `acquire` does with a locked account. I refuse it, return `None` and change nothing.
5. **What counts as a use:** Only a successful `acquire` is a use. A query, a refused `acquire` and a release are not.
6. **Equal recency:** Accounts that were never used come before all used accounts, in the order of the `accounts` list. A lock from the constructor is not a use. Two uses at the same time are ordered by call order.
7. **Nothing available:** The automatic pick returns `None` when every account is locked or when there are no accounts.
8. **Missing lock:** An account that is not in `locked_until` starts unlocked. An id in `locked_until` that is not in `accounts` raises `ValueError`. The class does not change the caller's dictionary.
9. **Durations:** A missing duration or one below 1 raises `ValueError`.
10. **Numbers:** Only an `int` is a time. A float, a string, a `bool` or a negative number raises `ValueError`.
11. **Account ids:** `1` and `"1"` are different accounts. A blank id, a repeated id, an unknown id or a `bool` raises `ValueError`.
