# t009: Snapshot set with a consistent iterator

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** untagged. **Round:** phone screen, 55 minutes. **Reported month:** Jul 2026. **Mentions:** 6. **Difficulty:** medium.

**Source:** a reported Databricks interview (Jul 2026). The full problem page was available. The listing also describes a key-value form in one short summary, with no interface.

## Problem

Build a generic set that can be read safely while it changes. The caller asks the set for an iterator, and that iterator shows the elements exactly as they were at that moment. Any `add` or `remove` that comes later leaves the iterator's output unchanged.

Write these two classes:

```python
class SnapshotSet(Generic[T]):
    def __init__(self, items: Iterable[T] = ()) -> None: ...
    def add(self, x: T) -> None: ...
    def remove(self, x: T) -> None: ...
    def contains(self, x: T) -> bool: ...
    def iterator(self) -> SnapshotIterator[T]: ...

class SnapshotIterator(Generic[T]):
    def hasNext(self) -> bool: ...
    def next(self) -> T: ...
    def close(self) -> None: ...      # my addition
```

- `SnapshotSet(items)` starts with the given elements, added from left to right.
- `add(x)` puts `x` into the set. It does nothing when `x` is already there.
- `remove(x)` takes `x` out of the set. It does nothing when `x` is not there.
- `contains(x)` reports whether `x` is in the set now. It never looks at an iterator's view.
- `iterator()` returns a read-only iterator over the current elements, in the order in which they were added.
- `hasNext()` reports whether an item is left, and `next()` returns the next item.
- `close()` ends an iterator early. The source has no such method. I added it because variant 1 and follow-up 1 need a way to give up an unfinished iterator.

The constructor of `SnapshotIterator` is yours to design. The tests get every iterator from `iterator()`, and they also use iterators in `for` loops.

## Examples

**Example 1 (from the source):**

```text
ss = SnapshotSet([1, 2, 3])
ss.add(4)
it1 = ss.iterator()
it1.next()        -> 1
it1.next()        -> 2
ss.remove(3)
it1.next()        -> 3
it1.next()        -> 4
it2 = ss.iterator()
ss.add(6)
it2.next()        -> 1
it2.next()        -> 2
it2.next()        -> 4
it2.hasNext()     -> False
ss.contains(3)    -> False
ss.contains(6)    -> True
```

**Example 2 (from the source), three iterators at different positions:**

```text
ss = SnapshotSet([1, 2, 3])
ss.add(4)
it1 = ss.iterator()      it1 covers 1, 2, 3, 4
it1.next()        -> 1
it1.next()        -> 2
ss.remove(3)
it2 = ss.iterator()      it2 covers 1, 2, 4
it1.next()        -> 3
it2.next()        -> 1
ss.add(6)
it3 = ss.iterator()      it3 covers 1, 2, 4, 6
it1.next()        -> 4
it2.next()        -> 2
it3.next()        -> 1
```

**Example 3 (mine), for variant 2:**

```text
store = SnapshotMap()
store.put("a", 1)
store.put("b", 2)
store.snapshot()         -> 0
it = store.iterator(0)
it.next()                -> ("a", 1)
store.put("b", 20)
store.delete("a")
store.put("c", 3)
store.snapshot()         -> 1
it.next()                -> ("b", 2)
it.hasNext()             -> False
store.iterator(1)        yields ("b", 20), ("c", 3)
store.get_at(0, "a")     -> 1
store.get_at(1, "a")     -> None
```

## Constraints

- Elements can be hashed and compared with each other.
- There are up to $10^5$ operations.
- An operation should avoid work that is linear in the size of the set, where that is possible.
- Several iterators can be unfinished at once, each at its own position.

## Variants

**Variant 1, one iterator at a time (from the source):** At most one iterator is unfinished at any moment. Write `SingleIteratorSnapshotSet` with the same methods. `iterator()` raises `RuntimeError` while an earlier iterator still has items to give.

**Variant 2, key-value form (the summary is from the source, the interface is mine):** Values keep their history by snapshot id, and an iterator returns one consistent view. Write `SnapshotMap`:

- `put(key, value)` and `delete(key)` change the current contents. A `put` on a present key keeps the place of the key.
- `snapshot()` freezes the current contents and returns an id. The ids are 0, 1, 2 and so on.
- `get(key, default=None)` reads the current value.
- `get_at(sid, key, default=None)` reads the value in snapshot `sid`.
- `iterator(sid)` returns an iterator over the `(key, value)` pairs of snapshot `sid`.

**Variant 3, original place (mine, from an unclear point in the source):** Write `OriginalPlaceSnapshotSet`. An element that is removed and added again returns to the place of its first add ever, and does not go last.

**Variant 4, few elements left (mine):** Write `SparseSnapshotSet` with the same methods as `SnapshotSet`. A set may have lost almost all of its elements, while one old iterator still needs them. A new iterator must still be fast over the few elements that remain.

## Follow-ups

All three come from the source.

1. Removed elements can stay in memory forever. How do you free them safely? For the code version, write `ReclaimingSnapshotSet`, which adds `stored_count()`. That method returns the number of present elements plus the number of removed elements that are not freed yet.
2. How can snapshots share memory without copying lists?
3. How do you make the set safe for many threads?

## Assumptions

- **Order of a returning element:** The source asks for the order in which items were first added, and it does not say what happens after a remove. Its three sample solutions do not agree. I choose that the element counts as new and goes last, as in Python's `dict`. Variant 3 covers the other reading.
- **Repeated add:** Adding a present element changes neither the contents nor the order.
- **Moment of the snapshot:** The view is fixed when `iterator()` returns, and not at the first `next()`.
- **End of the iteration:** `next()` raises `StopIteration` when nothing is left, as the source's code does. An iterator that has ended stays ended. `hasNext()` can be called many times and never skips an item.
- **Empty set:** Its iterator is valid and has no items.
- **Elements:** `None` is a legal element. Elements that compare equal and have equal hashes, such as `1` and `True`, are one element. An element that cannot be hashed raises `TypeError`. The code never needs to compare elements by size.
- **Finished iterator:** In variant 1, an iterator is finished once its last item was read, it was closed, or the caller dropped every reference to it. In follow-up 1, it is finished once `hasNext()` returned False, `next()` raised `StopIteration`, it was closed, or it was dropped. An iterator that has read its last item but was not asked again is still unfinished there.
- **Unknown snapshot id in variant 2:** A negative id, an id that does not exist yet, and an id that is not an integer all raise `ValueError`. They do so at the call to `iterator` or `get_at`.
- **Same-snapshot changes in variant 2:** Only the state at the call to `snapshot()` counts. Deleting an absent key does nothing.
- **Threads:** One thread uses the objects at a time. Follow-up 3 removes this assumption.
