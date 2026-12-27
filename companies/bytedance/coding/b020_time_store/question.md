# b020: Key-value store that answers queries by time

- **Kind:** coding
- **Topic:** binary search on index and on answer
- **Roles:** untagged
- **Level:** untagged
- **Round:** second round, with 35 minutes of technical questions followed by 25 minutes of coding
- **Reported month:** Sep 2026
- **Mentions:** 1
- **Difficulty:** untagged
- **Source:** a reported ByteDance interview (Sep 2026)

**Source coverage:** Only a one-line summary of the question was available. It asks for a key-value store that keeps values by time, and it names LeetCode 981. The method signatures and the rule of rising write times come from a standard practice version, which the report does not confirm.

## Problem

Build an in-memory store that remembers every value a key has had, together with the time of each write. A reader can then ask what the value was at any given moment.

Support two operations:

- `set(key, value, timestamp)` records that `key` took `value` at time `timestamp`.
- `get(key, timestamp)` returns the value that `key` had at time `timestamp`. That is the value of the write with the largest time that is less than or equal to `timestamp`. It returns an empty string when the key has no such write.

In the practice version, each new write has a later time than the writes before it.

## Examples

The source shows no example. All three examples below are mine.

**Example 1:** One key has two versions.

```text
set("theme", "light", 10)
set("theme", "dark", 20)
get("theme", 9)   -> ""        (before the first write)
get("theme", 10)  -> "light"   (exactly on a write)
get("theme", 15)  -> "light"   (between two writes)
get("theme", 20)  -> "dark"
get("theme", 99)  -> "dark"    (after the last write)
```

**Example 2:** Each key has its own history.

```text
set("a", "x", 5)
set("b", "y", 3)      (this is accepted, because order is checked per key)
get("a", 4)  -> ""
get("b", 4)  -> "y"
get("c", 4)  -> ""    (the key was never written)
```

**Example 3:** A write that does not move time forward is rejected.

```text
set("a", "x", 5)
set("a", "y", 5)  -> ValueError
get("a", 5)       -> "x"
```

## Constraints

- The source gives no limits on the number of keys, writes or reads.
- Write times rise strictly in the practice version.
- Aim for $O(1)$ amortized time per write and $O(\log m)$ time per read, where $m$ is the number of versions of the key.

## Variants

The source reports no variant. It only notes that writes out of time order would need a different way to insert. I added the second variant for practice.

1. **Writes in any order (`OutOfOrderTimeMap`):** A write may carry a time that is earlier than one already stored. A second write at the same time replaces the first one.
2. **Deletes, history and retention (`HistoryTimeMap`):** Write times still rise strictly, and the store gains three operations.
   - `delete(key, timestamp)` makes the key absent from that time until its next write.
   - `history(key, start, end)` lists the writes and deletes in a time range.
   - `prune(key, cutoff)` drops the versions that no read at or after `cutoff` can need.

## Follow-ups

The source reports no follow-up. These are mine, and they are natural next questions for this design.

1. What changes when writes arrive out of time order, or when two writes have the same time?
2. How can a caller tell a stored empty string from a missing value?
3. How would you support a delete without losing the older history?
4. How would you list all changes to a key between two times?
5. The history grows without bound. How would you limit it, and which version must you keep?
6. How would you make the store safe for many threads?
7. What would you change when the data no longer fits in memory on one machine?

## Assumptions

- **Tie rule:** A read exactly at a write time sees that write. The comparison is "less than or equal to".
- **Write order:** Times must rise strictly within one key. The practice version can be read as one order across all keys, and any such input also passes the per-key rule.
- **Equal or older write time:** The base store raises `ValueError` and leaves the stored data unchanged. `OutOfOrderTimeMap` accepts both cases, and the last call wins for an equal time.
- **Time type:** A time is a Python integer. Zero and negative times are valid. A float, a string, `None` or a bool raises `ValueError`, for reads and writes.
- **Values and keys:** Both are strings, and both may be empty. A value that is not a string raises `ValueError`. The code does not check the type of a key.
- **Missing value:** `get` returns `""` for an unknown key and for a time before the first write. The extra method `find` returns `None` in those cases, so a stored `""` can be told apart.
- **Reads have no side effects:** Reading an unknown key does not create it. `key in store` is true only when the key holds at least one version.
- **Deletes:** A delete follows the same time rule as a write. Deleting a key with no versions changes nothing and returns `False`. A successful delete returns `True`.
- **History range:** Both ends are included, so `start == end` returns the write at exactly that time, if one exists. A delete appears as `None`. `start > end` raises `ValueError`.
- **Retention:** `prune` keeps the newest version at or before the cutoff and returns the number of dropped versions. Later reads of that key before the cutoff raise `ValueError`. An older cutoff given later does not reopen them. Pruning a key with no versions changes nothing and returns 0. A later write only has to be newer than the last stored version, so it may lie before the cutoff. Reads at or after the cutoff then see it.
- **Threads:** One thread uses the store. Follow-up 6 covers several threads.
