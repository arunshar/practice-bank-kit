# s053: Key-value store with snapshots and versioned reads

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** MLE, SWE | **Level:** untagged | **Round:** a coding round of 60 minutes, stage not stated | **Difficulty:** untagged | **Reported month:** not stated | **Mentions:** 1

**Source:** a reported Microsoft interview (month not stated). Only a one-sentence listing summary was available. It asks for three things: point-in-time snapshots, reads by snapshot id, and writes that branch from a snapshot and leave earlier snapshots unchanged. The method names, examples, limits, variants and follow-ups below are ours, so a real interviewer may ask for a different interface.

## Problem

Build an in-memory key-value store that can remember its full state at chosen moments. Later reads can ask about any remembered state, and new work can start again from any of them.

A **snapshot** is a remembered state. It never changes after it is taken. A **branch** is a line of work with its own current state. The store starts with one empty branch, whose id is `MAIN_BRANCH` (0).

Implement a class `SnapshotStore` with these methods.

1. `put(key, value, branch_id=MAIN_BRANCH)` sets the key in the current state of that branch.
2. `delete(key, branch_id=MAIN_BRANCH)` removes the key from the current state of that branch. It returns `True` when the key was present and `False` otherwise.
3. `get(key, branch_id=MAIN_BRANCH)` returns the current value on that branch, or `None` when the key is absent.
4. `snapshot(branch_id=MAIN_BRANCH)` remembers the current state of that branch and returns a new snapshot id. Ids are 0, 1, 2 and so on, and all branches share this one counter.
5. `get_at(key, snapshot_id)` returns the value that the key had in that snapshot, or `None` when the key was absent.
6. `branch_from(snapshot_id)` creates a branch whose current state equals that snapshot, and returns the new branch id. Branch ids are 1, 2, 3 and so on.

A write on one branch must not be visible in any existing snapshot or on any other branch.

## Examples

All examples are ours, because the source shows none.

**Example 1:** The main branch moves on, and the snapshots stay the same.

| Call | Result |
|---|---|
| `put("color", "red")` | none |
| `snapshot()` | `0` |
| `put("color", "blue")` | none |
| `put("size", "L")` | none |
| `get_at("color", 0)` | `"red"` |
| `get_at("size", 0)` | `None` |
| `get("color")` | `"blue"` |
| `snapshot()` | `1` |
| `delete("color")` | `True` |
| `get("color")` | `None` |
| `get_at("color", 1)` | `"blue"` |

**Example 2:** A branch starts from an old snapshot.

| Call | Result |
|---|---|
| `put("x", "1")` | none |
| `snapshot()` | `0` |
| `put("x", "2")` | none |
| `snapshot()` | `1` |
| `branch_from(0)` | `1` |
| `get("x", 1)` | `"1"` |
| `put("x", "9", 1)` | none |
| `put("y", "new", 1)` | none |
| `snapshot(1)` | `2` |
| `get_at("x", 0)`, `get_at("x", 1)`, `get_at("x", 2)` | `"1"`, `"2"`, `"9"` |
| `get("x")` | `"2"` |
| `get("y")` | `None` |

## Constraints

The source states no limits. These are our working limits.

- There are at most $2 \times 10^5$ calls in total.
- There are at most $10^5$ different keys.
- Any number of the calls may be `snapshot` or `branch_from`, so neither may copy the whole store.
- A chain of branches, where each branch starts from a snapshot of the branch before it, may be $10^5$ long. A read at the end of the chain must stay fast.

## Variants

All variants are ours. The first four are extra methods on `SnapshotStore`, and the last one is a separate class.

1. **Write straight from a snapshot:** `write_from(snapshot_id, changes)` takes a dictionary of changes, where the value `None` means delete. It applies them on top of the snapshot and returns the id of a new snapshot. No branch changes. If any change is invalid, nothing happens at all.
2. **Full view:** `items_at(snapshot_id)` returns a dictionary with every key that is present in the snapshot and its value.
3. **Difference:** `diff(old_id, new_id)` returns a dictionary with only the keys whose values differ between the two snapshots. Each one maps to a pair `(old value, new value)`, and `None` marks an absent key. It should be fast when the two snapshots are nearly the same.
4. **Release:** `release_snapshot(snapshot_id)` forgets a snapshot. Later calls that name it are rejected. Every other snapshot and branch keeps working, even when it grew out of the released one.
5. **No branching:** `LinearSnapshotStore` has `put(key, value)`, `delete(key)`, `get(key)`, `snapshot()` and `get_at(key, snapshot_id)`, with the same meanings. It has only one line of history. Use this restriction to find a simpler design.

## Follow-ups

All follow-ups are ours.

1. How would you make the store safe for many threads?
2. How would you merge one branch back into another?
3. How would you use this design to run transactions, and which conflicts would you detect?
4. Snapshots are rare and writes are very frequent. How would you make writes cheaper?
5. How does memory grow, and when can it be freed?
6. How would you support range scans over sorted keys at a snapshot?
7. How would you keep the store on disk and recover after a crash?

## Assumptions

- **Naming a branch:** The source says that writes can branch from a snapshot, but it does not say how a branch is named. We use branch ids, and variant 1 covers the style without them.
- **Keys and values:** A key must be a non-empty string, and a value must be a string. Anything else raises `ValueError`. The empty string is a legal value, and it differs from an absent key.
- **Missing result:** `get` and `get_at` return `None` for an absent key. This is never confused with a stored value, because `None` cannot be stored.
- **Ids:** A snapshot or branch id must be an integer that the store has handed out. A negative number, a boolean, a float, an unknown id or a released id raises `ValueError`.
- **Timing:** A snapshot holds every write that its branch made before the `snapshot` call and none that came after it.
- **Snapshot without changes:** Two snapshots in a row with no write between them get two different ids and equal contents. A snapshot of an empty store is allowed.
- **Writes after branching:** `branch_from` leaves the parent snapshot and its branch alone. Two branches may start from one snapshot, and they do not see each other.
- **Delete of an absent key:** It changes nothing and returns `False`.
- **Difference:** A key that was rewritten with an equal value does not appear in `diff`. The two snapshots can come from different branches, and `diff(a, a)` is empty.
- **Empty change set:** `write_from` with no changes returns a new id with equal contents. A `None` for an absent key changes nothing.
- **Release:** An id is never reused. Releasing the same snapshot twice raises `ValueError`.
- **Lifetime:** Branches are not removed. A restart loses all data.
- **Threads:** The base code serves one thread.
