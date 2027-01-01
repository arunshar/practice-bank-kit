# t009: Snapshot set with a consistent iterator, solution

**Clarifying questions:**

1. If an element is removed and added again, does it go last or return to its old place?
2. Can many iterators be unfinished at once, or only one? The answer decides how much machinery is needed.
3. Do callers finish their iterators, or can they abandon them? This matters for freeing memory.
4. What should `next()` do when nothing is left?
5. Is there one thread, or are there several?
6. Do you want a set, or a key-value store with snapshot ids?

**Brute force:** Keep a list for the order and a hash set for membership. `iterator()` copies the list. An `add` and a `contains` take $O(1)$ expected time. A `remove` takes $O(n)$ on a plain list, and `iterator()` takes $O(n)$ time and memory. With $k$ unfinished iterators the copies need $O(kn)$ memory. With $10^5$ operations, $5 \times 10^4$ adds and $5 \times 10^4$ iterators would store $2.5 \times 10^9$ references. The copy is still the right first version, and the tests use it as the reference.

**Optimal approach:** Do not copy anything when an iterator is created. Leave removed elements in place, and record when they were removed.

The key insight is that an iterator needs only two numbers to define its view. The first is its version, which is the count of iterators created before it. The second is the length of the log at that moment.

1. The log is a list of records in order of `add`. It only grows. A dictionary maps each present element to its record.
2. `add(x)` appends a new record when `x` is absent.
3. `remove(x)` takes `x` out of the dictionary and writes the current count of iterators into `record.removed`. The log does not move.
4. `iterator()` stores `version = created` and `end = len(log)`, and then raises `created` by one.
5. The iterator walks the records before `end`. It shows a record when `removed` is empty or `removed > version`.

The check on the add time disappears, because every record before `end` was added before the iterator existed. The removal check is exact. If `removed > version`, then iterator `version` already existed when the element left, so it must still show the element. If `removed <= version`, the element left first.

The code to type first is short:

```python
def remove(self, x):
    if x in self._live:
        self._live.pop(x).removed = self._created

def iterator(self):
    version = self._created
    self._created += 1
    return SnapshotIterator(self._walk(version, len(self._log)))

def _walk(self, version, end):
    for i in range(end):
        record = self._log[i]
        if record.removed is None or record.removed > version:
            yield record.value
```

`hasNext()` must find out whether a visible record is left, so it reads one item ahead and stores it. `next()` hands out the stored item.

Worked example: in Example 2, `it1` has version 0 and `end = 4`. Then `remove(3)` writes `removed = 1`, because one iterator exists. `it2` has version 1. For `it1` the test $1 > 0$ holds, so it shows 3. For `it2` the test $1 > 1$ fails, so it skips 3. The later `add(6)` lies at index 4, which is outside both ranges.

A new record for each stay is what makes a re-add safe. If a re-add overwrote the old record, an older iterator would lose the element or show it at the wrong time.

**Why it is optimal:** Every method of the set takes $O(1)$ expected time (amortized for the growth of the list), and no method can take less than constant time. The set stores at most one record per `add` call, and each iterator adds only constant memory. The walk is where the log version is not the best possible. It can pass many removed records before it finds a visible one. Take $33{,}333$ adds, then as many removes, then as many iterators with one `hasNext()` each. That costs about $1.1 \times 10^9$ checks, although the set is empty. Variant 4 removes this weakness.

**Complexity:** Let $n$ be the number of present elements, $a$ the number of effective adds so far, $s$ the number of items that an iterator shows, and $h$ the largest number of successors that one node has had.

| Version | `add`, `remove`, `contains` | `iterator()` | Whole walk | Memory, plus $O(1)$ per iterator |
|---|---|---|---|---|
| Copy | $O(1)$, $O(n)$, $O(1)$ | $O(n)$ | $O(s)$ | $O(n + kn)$ |
| `SnapshotSet` | $O(1)$ | $O(1)$ | $O(a)$ | $O(a)$ |
| `SparseSnapshotSet` | $O(1)$, $O(\log h)$, $O(1)$ | $O(1)$ | $O((s + 1) \log h)$ | $O(\text{changes})$ |
| `ReclaimingSnapshotSet` | $O(1)$ amortized | $O(1)$ amortized | linear in the records that are still linked | present elements, records that an unfinished iterator holds back, and one small entry per queued iterator |

All hash operations are expected time. One `next()` in `SnapshotSet` can take $O(a)$ in the worst case, but the skipped records are charged once to the whole walk.

**Variants:**

- **Variant 1, one iterator at a time:** While an iterator is unfinished, freeze the main part and collect changes in two buffers, one for added and one for removed elements. The iterator then reads the main part directly, so no copy is needed. The source's own code still copies the main list. Before each `add`, `remove` or `iterator()`, the set checks whether the iterator is finished, and it applies the buffers if so. The removals go first and the additions second, so a returning element goes last. `contains` checks the added buffer, then the main part without the removed buffer. Applying $m$ changes costs $O(m)$, which is $O(1)$ amortized per change. A weak reference to the iterator lets an abandoned iterator count as finished. The source's code has no such rule, so one abandoned iterator blocks the set forever.
- **Variant 2, key-value form:** Each key keeps a sorted list of versions and a list of values. A change made after $s$ snapshots gets version $s$, since snapshot $s$ is the first one to see it. A deletion stores a special marker, so that `None` stays a legal value. `get_at(sid, key)` uses `bisect_right` to find the last version that is at most `sid`, in $O(\log h)$ for $h$ versions of the key. The order comes from the same log as in the base problem. The iterator walks the log prefix of its snapshot and reads each visible key with one binary search.
- **Variant 3, original place:** Keep every element in order of its first add ever, with a list of versions at which it enters or leaves. The element is present at version $v$ when an odd number of entries are at most $v$. One visibility check then takes $O(\log h)$.
- **Variant 4, few elements left:** Keep a linked list of the present elements, and let each node remember all successors that it has had, with the version of each change. An iterator at version $v$ follows, at every node, the last successor whose version is at most $v$. That chain is exactly the list as it was at version $v$, so the walk never meets a removed element. Appending changes one successor and takes $O(1)$. Unlinking also changes one successor, but the code finds the current successor of the node with a binary search, so `remove` takes $O(\log h)$. Reading the last stored successor directly would make it $O(1)$. A removed node keeps its own successors, because an older iterator may be standing on it. The price is a binary search per step and history that is never trimmed. The technique is known as the fat node method for persistent structures.

**Follow-ups:**

1. **Free removed elements:** A removed record is needed only by an unfinished iterator with `version < removed`. So find the oldest unfinished iterator, and free each record with `removed` at most its version. If no iterator is unfinished, free every removed record.
   - Removals happen in time order, so the removed records form a queue that is sorted by `removed`. Iterators are created in version order, so they form a second queue. Both are cleaned from the front, and each entry leaves once. The cost is $O(1)$ amortized.
   - The log becomes a doubly linked list, so that a record can be unlinked in $O(1)$. A paused iterator stands on a record that it can see, and such a record is not freed while the iterator is unfinished.
   - Abandoned iterators are the real risk. The code keeps only weak references, so a dropped iterator counts as finished once Python reclaims it. In production I would also give iterators a time limit.
   - One old iterator holds back every element that was removed after its creation. This includes elements that no other iterator can see. Databases have the same problem with long transactions.
2. **Share memory between snapshots:** Use a persistent tree. A change copies only the nodes on the path from the root to the changed place, and all other nodes are shared. A snapshot is then one root pointer, taken in $O(1)$. A hash array mapped trie (HAMT) is the usual choice for a set, but it iterates in hash order. Insertion order needs a second persistent tree from a sequence number to the element, plus a map from the element to its number. An update then costs $O(\log n)$ time and new memory. The gain is that old versions free themselves: when the last iterator drops its root, reference counting or garbage collection reclaims the nodes that nobody shares.
3. **Threads:**
   - Take one lock in `add`, `remove` and `iterator()`. The check and the change in `add` must be one step, and `iterator()` must read the version and the log length together.
   - Walking the log needs no lock for correctness of the logic. A record before `end` never moves. If a writer removes an element during the walk, `removed` changes from empty to a number above `version`, and both values mean visible.
   - The memory model still matters. CPython keeps single list reads and attribute reads whole. In Java or C++, a growing array can be reallocated during a read, so I would use fixed blocks and an atomic `removed` field.
   - `contains` reads the dictionary, so it takes the lock too, or the language's concurrent map replaces the dictionary.
   - One iterator object belongs to one thread, because its position is not protected.
   - `ReclaimingSnapshotSet` needs more care, because a writer relinks nodes that a reader may be passing. The walk needs the lock for each step, or a scheme such as epoch-based reclamation.

**Pitfalls:**

- The third sample solution in the source stores versions but then filters, sorts and copies all visible items when an iterator is created. It saves nothing over the copy, and it is slower. A reader comment on the page says the same.
- That sample also overwrites the version record when an element returns. The copy hides the problem. If you only make the walk lazy, an older iterator breaks, so keep one record per stay.
- The samples disagree on the order of a returning element. The first one puts it last. The third one keeps its old place. The second one puts it last when no iterator runs, but keeps the old place when an iterator is active. Ask before you code.
- One comment in the third sample gives the removal version 0. By then the counter is already 1, and the code stores 1. The printed results are correct.
- The test is `removed > version`. With `>=`, an iterator would show an element that left just before it was created.
- Record the log length when the iterator is created. A generator does not run its first line until the first `next()`, so a length read inside the generator would be too late.
- Do not loop over a Python `dict` or `set` that changes during the loop. Python raises `RuntimeError` when its size changes.
- Use a special marker for the item read ahead. With `None` as the marker, an element `None` would end the iteration.
- Calling `pop(x, None)` on an empty Python `dict` returns without hashing `x`. An element that cannot be hashed then passes silently, so test `x in self._live` first.
- If `next()` raises `StopIteration` inside someone else's generator, Python turns it into `RuntimeError`. Callers should test `hasNext()` or use a `for` loop.

**How to say it in the interview:**

1. "An iterator must show the set as it was when it was created. If an element is removed and added again, may I treat it as new and put it last?"
2. "The simple version copies the list for each iterator. That is linear time and memory per iterator, so I want to create an iterator without a copy."
3. "I keep a log of adds that never shrinks. A remove only stamps the record with the number of iterators created so far. An iterator stores its number and the current log length."
4. "It shows a record when the record has no stamp, or when the stamp is larger than the iterator's number. This is the idea behind multi-version concurrency control in databases."
5. Type the two classes. Then run Example 1, an empty set, a removed and returning element with an open iterator, and two calls to `hasNext()` in a row.
6. "All set operations are constant time. The walk can pass removed records, so next I would free the records that the oldest unfinished iterator cannot see. If one old iterator holds many records back, I would version the links of a linked list."
