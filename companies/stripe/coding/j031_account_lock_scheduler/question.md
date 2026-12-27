# j031: Account scheduler with locks and automatic pick

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 45 minutes | **Reported:** month not shown | **Mentions:** 2

**Source:** a reported Stripe interview (month not shown). Only a short listing summary was available. It gives the class name `AccountScheduler`, the idea of accounts that are locked until some time, a follow-up named `acquire`, and a follow-up that picks an account by least recently used order. Every other signature, rule, example, limit and variant below is mine.

## Problem

A service shares a fixed pool of accounts among many jobs. A job needs an account for itself, so the account is locked until a given time. Build a class that knows which accounts are locked and until when.

Times are whole numbers of seconds. The caller passes the current time as `now`, and the class never reads a real clock. The value of `now` may stay the same or grow from call to call, and it never goes back.

Create the class with `AccountScheduler(accounts)`, where `accounts` lists the account ids. Every account starts unlocked and unused. The method `add_account(account_id) -> None` adds one more account later.

The problem grows in three steps.

**Step 1:** Track the locks.

- `lock(account_id, until) -> None` sets the end of the account's lock to `until`. It replaces any earlier end time, so it can make a lock longer or shorter.
- `is_locked(account_id, now) -> bool` tells whether the account is locked at `now`. An account is locked while `now < until`, and it is free again at `until` itself.
- `locked_accounts(now) -> dict[str, int]` maps every account that is locked at `now` to its end time.

**Step 2:** Write `acquire(account_id, now, duration) -> bool`. When the account is free, lock it until `now + duration` and return `True`. When it is locked, change nothing and return `False`.

**Step 3:** Write `acquire_any(now, duration) -> str | None`. The caller names no account, and the class picks one. Among the accounts that are free at `now`, take the one whose last use is the oldest. Lock it until `now + duration` and return its id. Return `None` when no account is free.

A use is a successful `acquire` or `acquire_any`. An account that was never used comes before every used account. Several unused accounts are taken in the order in which they were added.

## Examples

The source shows no examples. All of these are mine, and they follow the choices in the Assumptions section.

**Example 1:** Step 1 with the accounts `["a", "b"]`.

| Call | Result |
|---|---|
| `lock("a", 10)` | `None` |
| `is_locked("a", 9)` | `True` |
| `locked_accounts(9)` | `{"a": 10}` |
| `is_locked("a", 10)` | `False` |
| `locked_accounts(10)` | `{}` |

**Example 2:** Step 2 with the accounts `["a", "b"]`.

| Call | Result | Reason |
|---|---|---|
| `acquire("b", 0, 5)` | `True` | `b` is locked until 5 |
| `acquire("b", 4, 5)` | `False` | `b` is still locked, and its end stays 5 |
| `acquire("b", 5, 5)` | `True` | the lock ended at 5, and the new end is 10 |
| `locked_accounts(6)` | `{"b": 10}` | |

**Example 3:** Step 3 with the accounts `["a", "b", "c"]`.

| Call | Result | Reason |
|---|---|---|
| `acquire_any(0, 10)` | `"a"` | nothing was used yet, and `a` was added first |
| `acquire_any(1, 2)` | `"b"` | `b` is locked until 3 |
| `acquire_any(2, 20)` | `"c"` | `c` is locked until 22 |
| `acquire_any(3, 1)` | `"b"` | only `b` is free |
| `acquire_any(3, 1)` | `None` | all three are locked |
| `acquire_any(10, 5)` | `"a"` | `a` and `b` are free, and `a` has the older use |

In the last call, `b` became free at 4 and `a` became free at 10. The class still picks `a`, because the time of last use decides.

## Constraints

The source states no limits. I chose these:

- There are 0 to $10^5$ accounts and up to $10^5$ calls.
- Each time is an integer from 0 to $10^{12}$, and each duration is an integer from 1 to $10^{12}$.
- An account id is a string with at least one visible character.
- Bad input raises `ValueError` and changes nothing.

## Variants

The source shows no variants. These are mine.

1. **Early release:** Write `release(account_id, now) -> bool`. When the account is locked, free it at `now` and return `True`. When it is already free, return `False`. A release is not a use.
2. **Next free time:** Write `next_free_time(now) -> int | None`. Return the earliest time, `now` or later, at which `acquire_any` would find a free account if nobody makes another call before then. Return `None` when the class has no accounts.
3. **One fixed lock length:** Write a smaller class `FixedLengthScheduler(accounts, duration)` with `acquire(account_id, now) -> bool` and `acquire_any(now) -> str | None`. Every lock lasts exactly `duration`, and there is no `lock` or `release` method. The results match `AccountScheduler`. Use the fixed length to make the class simpler and faster.

## Follow-ups

The source names the first two follow-ups. They are Steps 2 and 3 above. I wrote the others.

1. (Source) Add an `acquire` method.
2. (Source) Pick the account automatically by least recently used order.
3. Several threads call the class at the same time. What changes?
4. Several servers share the same pool of accounts. How do you keep two of them from getting one account?
5. A job runs longer than its lock. What can go wrong, and how do you prevent it?
6. Callers want to wait for an account when none is free. How do you add that?
7. How would you test this class?

## Assumptions

1. **Method names:** The source gives only `AccountScheduler` and `acquire`. I chose all the other names and every signature.
2. **End of a lock:** A lock covers the times from its start up to, but not including, its end. An account whose lock ends at 10 can be acquired at 10.
3. **Lock on a locked account:** `lock` is a direct order, so the latest call wins. An `until` that has already passed leaves the account free.
4. **What counts as a use:** Only a successful `acquire` or `acquire_any` counts. A direct `lock`, a refused `acquire` and a `release` do not change the order.
5. **Uses at the same time:** Two uses with the same `now` are ordered by call order, so there is never a tie.
6. **Unused accounts:** They come first, in the order in which they were added. This also holds for an account that is added after others were used.
7. **Nothing free:** `acquire_any` returns `None` when every account is locked or when there are no accounts.
8. **Time going back:** A `now` below the largest `now` seen so far raises `ValueError`. An equal `now` is fine. Every valid call with a `now` counts here, including one that returns `False` or `None`.
9. **Durations:** A duration of 0 or less raises `ValueError`, because the lock would hold for no time at all.
10. **Numbers:** Only an `int` of 0 or more is a time. A float, a string or a `bool` raises `ValueError`.
11. **Account ids:** Ids are compared exactly. A blank id, a repeated id or an unknown id raises `ValueError`.
12. **One thread:** The class serves one caller at a time. Follow-ups 3 and 4 remove this limit.
