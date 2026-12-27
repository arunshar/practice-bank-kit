# o029: Set of integers with snapshots

**Kind:** coding. **Topic:** binary search on index and on answer. **Roles:** SWE (general infrastructure). **Level:** L5. **Round:** coding round before the onsite, length not stated. **Reported month:** Aug 2026. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported OpenAI interview (Aug 2026). The candidate gave only a two-sentence summary. It names a set with add and remove, snapshot creation, and reading the state of the set at any snapshot. The exact operations, the text format, the limits and the example come from a panel that the site generated on the same page. The candidate did not confirm them.

## Problem

Build a set of integers that remembers its past. The set starts empty and changes over time. At any moment the caller can freeze the current contents as a snapshot, and later ask questions about that snapshot. A change made after a snapshot never alters what that snapshot reports.

Write this class:

```python
class SnapshotSet:
    def add(self, x: int) -> None: ...
    def remove(self, x: int) -> None: ...
    def snapshot(self) -> int: ...
    def contains(self, sid: int, x: int) -> bool: ...
    def size(self, sid: int) -> int: ...
    def members(self, sid: int) -> list[int]: ...
```

- `add(x)` puts `x` into the current set. It does nothing when `x` is already there.
- `remove(x)` takes `x` out of the current set. It does nothing when `x` is not there.
- `snapshot()` freezes the current set and returns the id of the snapshot. The first id is 0, and each new id is one higher.
- `contains(sid, x)` returns whether `x` was in snapshot `sid`.
- `size(sid)` returns how many elements snapshot `sid` had.
- `members(sid)` returns all elements of snapshot `sid`, from smallest to largest. I added this method, because the candidate's summary asks for reading the state at a snapshot and the panel has no such operation.

**Text form (from the panel):** Write `run_operations(text: str) -> str`. The first line of the input holds the number of operations `Q`. Each of the next `Q` lines holds one operation: `ADD x`, `REMOVE x`, `SNAP`, `CONTAINS sid x` or `SIZE sid`. Handle them in order. `SNAP` prints the new id, `CONTAINS` prints `true` or `false`, and `SIZE` prints a number. `ADD` and `REMOVE` print nothing.

## Examples

**Example 1 (from the source):**

```text
Input          Output
10
ADD 5
ADD 7
SNAP           0
REMOVE 5
SNAP           1
CONTAINS 0 5   true
CONTAINS 1 5   false
SIZE 0         2
SIZE 1         1
SNAP           2
```

Each output is shown beside the operation that prints it. The real output is the seven lines `0`, `1`, `true`, `false`, `2`, `1`, `2`.

**Example 2 (mine):** After the operations of Example 1, `members(0)` is `[5, 7]`, and `members(1)` and `members(2)` are both `[7]`.

**Example 3 (mine):** The calls are `snapshot()`, `add(3)`, `remove(3)`, `snapshot()`, `add(3)`, `snapshot()`. Then `contains(0, 3)` and `contains(1, 3)` are False, and `contains(2, 3)` is True.

## Constraints

- `1 <= Q <= 2 * 10^5`.
- `x` is a signed 32-bit integer.
- Every `sid` in a query names a snapshot that already exists.

## Variants

The source confirms no variant. One commenter linked this question to the snapshot part of the social network question (o002), and nobody confirmed the link. I added the two variants below for practice.

**Variant 1, iterator (mine):** Add `iterate(sid) -> Iterator[int]`. It yields each element of snapshot `sid` once, in any order. The caller may change the set and take new snapshots while the iterator is only partly used, and the iterator must still yield exactly the elements of `sid`.

**Variant 2, known input (mine):** Write `run_operations_batch(text: str) -> str`. It returns the same output as `run_operations`. The whole input is available before the first answer is due. Can you use this to make the queries cheaper?

## Follow-ups

The source reports no follow-ups. I expect these questions, and they are all mine.

1. How much memory do you use when there are many snapshots and few changes, or many changes and few snapshots?
2. How would you read a full snapshot when the set has held millions of values but the snapshot is small?
3. How would you delete an old snapshot and get its memory back?
4. How would you make the class safe for many reader threads and one writer thread?
5. How would you restore the current set to an old snapshot, or branch from it?
6. How would you support queries on the current set?

## Assumptions

- **What a snapshot contains:** It contains the result of every change made before the `snapshot()` call. A change made after the call belongs to the next snapshot.
- **Changes that undo each other:** Only the state at the moment of the snapshot counts. An add followed by a remove between two snapshots leaves no trace.
- **Empty and repeated snapshots:** A snapshot of an empty set is valid and has size 0. Two snapshots with no change between them get different ids and equal contents.
- **Unknown snapshot:** The source promises valid ids. I still raise `ValueError` for a negative id, for an id that does not exist yet, and for an id that is not an integer.
- **Values:** Anything outside $[-2^{31}, 2^{31}-1]$ raises `ValueError`, and so does a boolean or any other non-integer.
- **Unknown value:** `contains` returns False for a value that was never added.
- **Return values:** `add` and `remove` return nothing, because the source prints nothing for them.
- **Text form:** The output lines are joined by newlines with no newline at the end. Bad text raises `ValueError`. Bad text includes a first line that does not match the number of operations, an unknown or lowercase operation name, a wrong number of arguments, a plus sign, a blank line between operations, two operations on one line, and any non-ASCII character. Blank space at the end of the input is allowed.
- **Limits:** The code accepts `Q = 0`, and it does not enforce the upper limit on `Q`.
- **Threads:** One thread uses the object at a time. Follow-up 4 removes this assumption.
