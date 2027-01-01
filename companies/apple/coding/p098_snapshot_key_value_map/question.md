# p098: Key-value map with point-in-time snapshots

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** MLE | **Level:** not stated | **Round:** phone screen and onsite system design (as tagged) | **Reported:** Dec 2025 | **Mentions:** 1

**Source:** a reported Apple interview (Dec 2025). The source files it under system design, but it asks for a class, so the bank treats it as coding.

## Problem

Build an in-memory map from strings to strings that can also answer questions about its past.

The **live state** is what the map holds right now. A **snapshot** is a frozen picture of the live state at one moment. It never changes afterwards.

Implement a class `SnapshotMap`.

1. `SnapshotMap()` creates an empty map. The first snapshot will get id 0.
2. `put(key, value)` sets the key to the value in the live state.
3. `get(key)` returns the live value, or `""` if the key was never set.
4. `snapshot()` freezes the live state and returns the id of that snapshot. Ids are 0, 1, 2 and so on.
5. `get_snapshot(snap_id, key)` returns the value that the key had when that snapshot was taken, or `""` if it was not set then. The source spells this method `getSnapshot`.

A later `put` affects the live state and later snapshots only.

The interviewer's limits on cost are part of the task. The number of `put` calls can be very large, so copying the whole map on each snapshot is too expensive. `snapshot` must take $O(1)$ time. `put`, `get` and `get_snapshot` must each take $O(\log U)$ time, where $U$ is the number of past versions of that key.

## Examples

All three examples come from the source.

**Example 1:** A write after a snapshot changes the live value only.

```
ops:    ["SnapshotMap","put","put","snapshot","put","get","getSnapshot","get","getSnapshot"]
args:   [[],["a","a-foo"],["b","b-foo"],[],["a","a-foo-prime"],["a"],[0,"a"],["b"],[0,"b"]]
output: [null,null,null,0,null,"a-foo-prime","a-foo","b-foo","b-foo"]
```

**Example 2:** Two snapshots keep two values of one key.

```
ops:    ["SnapshotMap","put","snapshot","put","snapshot","getSnapshot","getSnapshot","get"]
args:   [[],["k","v0"],[],["k","v1"],[],[0,"k"],[1,"k"],["k"]]
output: [null,null,0,null,1,"v0","v1","v1"]
```

**Example 3:** A key that was never set reads as the empty string.

```
ops:    ["SnapshotMap","snapshot","getSnapshot","get"]
args:   [[],[],[0,"missing"],["missing"]]
output: [null,0,"",""]
```

## Constraints

These come from the source.

- There are at most $10^5$ calls in total.
- Each key and each value has 1 to 100 characters. The characters are lowercase letters, digits and dashes.
- `snap_id` satisfies $0 \le$ `snap_id` $<$ the number of snapshots taken.

## Variants

The source shows no variants. Both of these are ours, for extra practice.

1. **Delete:** `DeletableSnapshotMap` adds `delete(key)`. It removes the key from the live state and returns `True` if the key had a value, and `False` otherwise. Earlier snapshots keep what they saw.
2. **Release old snapshots:** `ReleasingSnapshotMap` adds `release_before(snap_id)`, which gives up every snapshot with a smaller id. Reading a released snapshot raises `ValueError`. A version is a value that the live state or some snapshot can read, and all writes to one key between two snapshots count as one version. The method drops the versions that nothing can read any more and returns how many it dropped. `version_count()` returns how many versions are stored.

## Follow-ups

The source shows no follow-ups. These are ours.

1. Why not copy the map on each snapshot, and what would that cost?
2. How would you make the map safe for many threads?
3. Memory keeps growing. What can be freed, and when?
4. How would you list every key and value in one snapshot?
5. What changes if a new line of writes can start from any old snapshot?
6. The data no longer fits on one machine. How would you design the service?

## Assumptions

- **Method name:** The code uses the Python name `get_snapshot` for the source's `getSnapshot`.
- **Invalid input:** A key or value that breaks the constraints raises `ValueError`, and the map does not change. "Lowercase letters" means the ASCII letters a to z, and "digits" means the ten ASCII digits.
- **Invalid id:** A negative id, an id that was not handed out yet, or a value that is not an integer raises `ValueError`. A boolean also raises it.
- **Timing:** A snapshot holds every `put` made before the `snapshot` call and none made after it.
- **Quiet snapshots:** Two snapshots with no write between them get different ids and equal contents. A snapshot of an empty map is allowed.
- **Missing value:** `""` can stand for "not set" because a stored value has at least one character.
- **Equal writes:** Writing the value that a key already holds is a normal write.
- **Release range:** `release_before` accepts 0 up to the number of snapshots taken. The largest value releases every snapshot and keeps the live state. A value equal to or below an earlier one changes nothing. So if a key is written after every snapshot was released, one unreadable version of that key can stay stored until a later call with a larger value.
- **Threads and durability:** The base code serves one thread and keeps everything in memory.
