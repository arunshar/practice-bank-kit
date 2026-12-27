# k036: In-memory database with a user lock on each key

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not stated | **Round:** online assessment | **Reported:** Apr 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Coinbase interview (Apr 2026). Only the core idea was available. The source gives the locking rules, four method names and a list of open points. It gives no input format, no return values, no size limits and no examples.

## Problem

You write a small database in memory that maps a key to a record. Several users work with it. A user can lock a key.

- While a key is locked, the holder of the lock may change its data.
- A change to that key by any other user must fail.

Implement at least these four calls. The source writes them as `setByUser`, `deleteByUser`, `lock` and `unlock`. We use Python names.

| Call | What it does |
|---|---|
| `set_by_user(user, key, value)` | Stores the value. Returns `True` on success and `False` when the user may not change the key. |
| `delete_by_user(user, key)` | Removes the record. Returns `True` when a record was removed and `False` otherwise. |
| `lock(user, key)` | Returns `True` when the user holds the lock after the call and `False` otherwise. |
| `unlock(user, key)` | Returns `True` when the call released the user's lock and `False` otherwise. |

So that results can be checked, also write `get(key)` (the value or `None`) and `holder(key)` (the user who holds the lock or `None`). Put all six in a class named `UserLockDatabase`.

## Examples

The source gives no examples. Both examples below were written for this bank, and they follow the choices in the Assumptions section.

**Example 1:** Only the holder changes a locked key.

| Call | Result |
|---|---|
| `set_by_user("ann", "doc", "v1")` | `True` |
| `lock("ann", "doc")` | `True` |
| `set_by_user("bob", "doc", "v2")` | `False` |
| `delete_by_user("bob", "doc")` | `False` |
| `get("doc")` | `"v1"` |
| `set_by_user("ann", "doc", "v3")` | `True` |
| `unlock("bob", "doc")` | `False` |
| `holder("doc")` | `"ann"` |
| `unlock("ann", "doc")` | `True` |
| `set_by_user("bob", "doc", "v2")` | `True` |
| `get("doc")` | `"v2"` |

**Example 2:** Missing keys and delete.

| Call | Result |
|---|---|
| `lock("ann", "x")` | `False` |
| `unlock("ann", "x")` | `False` |
| `delete_by_user("ann", "x")` | `False` |
| `set_by_user("ann", "x", "1")` | `True` |
| `lock("ann", "x")` | `True` |
| `delete_by_user("ann", "x")` | `True` |
| `holder("x")` | `None` |
| `get("x")` | `None` |
| `set_by_user("bob", "x", "2")` | `True` |

## Constraints

- The source gives no size limits.
- We take users and keys to be non-empty strings, and values to be strings. An empty value is a real record.
- Any other argument raises `ValueError`.

## Variants

The source shows no variants as such. It asks whether there is a wait queue, re-entrant locks or expiry. Each of these became a variant here, and the thread-safety one was added. All names and rules here were written for this bank.

1. **Re-entrant lock** (`ReentrantLockDatabase`): The holder may call `lock` several times. The key becomes free after the same number of `unlock` calls. A delete forgets the count.
2. **Wait queue** (`QueuedLockDatabase`): `lock` returns `"locked"`, `"waiting"` or `"missing"`. The module constants `LOCKED`, `WAITING` and `MISSING` hold these strings. An `unlock` by the holder gives the lock to the user who has waited longest. Asking again keeps the same place. A delete sends every waiting user away. `waiting(key)` lists the users in line.
3. **Lock expiry** (`ExpiringLockDatabase`): The calls become `set_by_user(timestamp, user, key, value)`, `delete_by_user(timestamp, user, key)`, `lock(timestamp, user, key, ttl)`, `unlock(timestamp, user, key)` and `holder(timestamp, key)`. `get(key)` is unchanged. A lock taken at time `t` is held at `t + ttl - 1` and free at `t + ttl`. The holder may call `lock` again to restart the lifetime. Timestamps are integers that never go back, and `ttl` is a positive integer.
4. **Many threads** (`ThreadSafeDatabase`): The base rules hold when many threads call the database at once.

The bank also has two related but different questions, k012 (an in-memory database in levels) and k037 (an operation-count version).

## Follow-ups

1. What happens for a missing key?
2. What happens when the same user locks a key twice?
3. What happens when a user who does not hold the lock calls `unlock`?
4. Would you add wait queues, re-entrant locks or lock expiry, and what changes?
5. What breaks when many threads call the database? (added for practice)
6. How would you run this on several servers? (added for practice)

## Assumptions

The source leaves all of these open, so each one was chosen for this bank.

1. **Unlocked key:** Any user may set or delete it. The source only restricts locked keys.
2. **Missing key:** `set_by_user` creates it without a lock. `lock`, `unlock` and `delete_by_user` return `False`.
3. **Re-lock by the holder:** It returns `True` and changes nothing. One `unlock` then frees the key.
4. **Unlock by another user:** It returns `False` and changes nothing.
5. **Delete:** The holder, or any user when the key is free, may delete. The lock goes away with the record.
6. **Reads:** Any user may read a locked key, because a read changes nothing.
7. **Records:** A record is one string value. The source writes `...` after `key`, so the real assessment may pass fields.
8. **Waiting and expiry:** The base class has neither. A failed `lock` returns at once.
