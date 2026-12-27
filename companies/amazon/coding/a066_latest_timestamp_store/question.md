# a066: Key-value store that returns the latest timestamp's value

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Amazon interview (Sep 2026). The full question page was available, but it is short. It gives two requirements and a few study notes, and it has no examples. A Resilient Hub team asked this question, after behavioral questions about Ownership and about a challenge.

## Problem

Build an in-memory store in which the caller supplies the time of every write. Write a class `LatestStore` with two methods.

- `set(timestamp, key, value)` records that `key` had `value` at `timestamp`. The store never reads a clock of its own.
- `get(key)` returns the value that was written for `key` with the largest timestamp.

The prompt leaves three points open: what happens when two writes to one key carry the same timestamp, what `get` returns for a key that was never written, and whether the timestamps arrive in increasing order. Ask about all three before you write code.

## Examples

The source shows no examples. Both examples below are mine, and they follow the choices in the Assumptions section.

Writes can arrive late:

| Call | Returns |
|---|---|
| `set(5, "a", "x")` | nothing |
| `get("a")` | `"x"` |
| `set(3, "a", "y")` | nothing |
| `get("a")` | `"x"` |
| `set(9, "a", "z")` | nothing |
| `get("a")` | `"z"` |

Keys are independent, a missing key gives `None`, and the later call wins a tie:

| Call | Returns |
|---|---|
| `set(7, "a", 1)` | nothing |
| `set(2, "b", 2)` | nothing |
| `get("b")` | `2` |
| `get("c")` | `None` |
| `set(7, "a", 3)` | nothing |
| `get("a")` | `3` |

## Constraints

- The source gives no limits on the number of keys, the number of writes or the size of a timestamp.
- Assume many calls of both kinds, so neither method should slow down as the number of writes grows. This target is mine.
- Be ready to say how much memory your store needs and why.
- Amazon phone screens usually use an editor that does not run code, so check your code by hand.

## Variants

The source lists no variants. These three are mine, and each one has a class in this folder.

1. **The earlier call wins a tie:** `LatestStore(replace_on_tie=False)` keeps the value that is already there when a second write has an equal timestamp.
2. **Reads at a past time:** `HistoryStore` adds `get_at(key, timestamp)`. It returns the value with the largest timestamp that is at most the given one.
3. **Deletes with timestamps:** `DeletableStore` adds `delete(timestamp, key)`. The key is missing after the delete, unless a write with a larger timestamp exists. The Assumptions section covers equal timestamps. Deletes can arrive late, and so can writes.

## Follow-ups

The source lists no follow-ups. These are mine, and they are natural next questions.

1. Many threads call `set` and `get` at the same time. What can go wrong, and how do you fix it?
2. Two replicas receive the same writes in different orders. Do they end with the same values?
3. One client has a broken clock and sends a timestamp far in the future. What happens to that key?
4. The keys no longer fit on one machine. What changes?
5. In the version with deletes, when is it safe to forget a deleted key?

## Assumptions

The source says to settle the first three points with the interviewer, so I made each choice below.

- **Equal timestamps:** The later call wins by default, as it does in an ordinary map. The first variant covers the other choice.
- **Missing key:** `get` returns `None`, or the `default` that the caller passes as a second argument. It does not raise an error.
- **Stored None:** `None` is a legal value. `key in store` tells a stored `None` from a missing key.
- **Arrival order:** Timestamps can arrive in any order.
- **Timestamps:** A timestamp is any integer, and that includes zero and negative numbers. A boolean, a float or any other type raises `ValueError` and changes nothing.
- **Keys and values:** A key is any hashable object, and an unhashable key raises `TypeError`. A value is any object, and the store keeps a reference without copying it.
- **Size:** `len(store)` is the number of keys that currently have a value. I added it for tests.
- **History ties:** In `HistoryStore`, a later call with an equal timestamp replaces that one version. A `get_at` with a timestamp exactly equal to a write includes that write.
- **Delete ties:** In `DeletableStore`, the later call wins when a write and a delete of one key carry the same timestamp. A delete of an unknown key still counts, so an older write that arrives afterward has no effect.
