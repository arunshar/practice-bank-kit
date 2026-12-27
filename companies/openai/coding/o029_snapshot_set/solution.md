# o029: Set of integers with snapshots, solution

I wrote this answer from scratch.

**Clarifying questions:**

1. Which reads do you need on a snapshot: membership, size, the full contents, or an iterator? The candidate's summary says only that the state must be readable, so this question matters most.
2. Do I also need reads on the current set?
3. Are snapshots frequent compared with changes? The answer decides whether a full copy per snapshot is acceptable.
4. Can a snapshot be deleted, or restored as the current set?
5. Are snapshot ids trusted, and do they start at 0?
6. Is there one thread, or are there concurrent readers?

**Brute force:** Keep a normal set and copy it at every `snapshot()`. Membership and size are then $O(1)$ on the copy. A snapshot costs $O(n)$ time and memory for a set of $n$ elements. With $Q = 2 \times 10^5$, the input can add $10^5$ values and then take $10^5$ snapshots. That stores $10^{10}$ elements, which does not fit in memory. The copy is still a good first version and a good test reference.

**Optimal approach:** Most of the set stays the same between two snapshots, so store the changes and not the copies.

The key insight is to give each change a version number. A change made after $k$ snapshots exist will first be visible in snapshot $k$, so its version is $k$, the id of the next snapshot. The state of `x` in snapshot `sid` is set by the last change of `x` whose version is at most `sid`.

A set makes this simpler, because each value has only two states. Real changes of one value alternate: add, remove, add, and so on. So one sorted list of versions per value is enough, and no true or false flag is needed. I call each entry a flip.

1. `flips[x]` is an increasing list of versions. The value starts absent, so `x` is present after an odd number of flips and absent after an even number.
2. `add(x)` acts only when `len(flips[x])` is even. `remove(x)` acts only when it is odd.
3. To act, compare the last flip with the next snapshot id. When they are equal, the two changes have no snapshot between them and cancel, so pop the last flip. Otherwise append the next id. The pop only saves memory. Two equal entries add 2 to every count that includes them, so the odd or even answer is the same without it.
4. `snapshot()` appends the current size to a list and returns its index. That makes `size(sid)` a single lookup.
5. `contains(sid, x)` counts the flips that are at most `sid` with `bisect_right`. The value is present when the count is odd.

The core fits in a few lines, and this is the version to type first:

```python
def _flip(self, flips):
    next_id = len(self._size_at)
    if flips and flips[-1] == next_id:
        flips.pop()
    else:
        flips.append(next_id)

def contains(self, sid, x):
    return bisect_right(self._flips.get(x, ()), sid) % 2 == 1
```

Worked example: in Example 1, the value 5 is added before snapshot 0 and removed before snapshot 1, so its flips are `[0, 1]`. For `sid = 0` the count is 1, which is odd, so 5 is present. For `sid = 1` the count is 2, so 5 is absent. The value 7 has flips `[0]` and stays present.

The panel on the source page uses a close relative of this method. It keeps `(version, present)` pairs per value, a separate current set, and a history of `(version, size)` pairs that needs a binary search. The pair form is easier to extend to values with more than two states. The flip form stores less and makes `size` constant time.

`members(sid)` needs the list of values that could be in the snapshot. I keep every value in order of its first add, and each snapshot records how long that list was. The method checks each value in that part of the list and sorts the ones that are present.

**Why it is optimal:** `add`, `remove`, `snapshot` and `size` take $O(1)$ expected time, and no method can do better than constant time per operation. Memory is also close to the minimum. Consider an input that adds either $2i$ or $2i+1$ at step $i$ and then takes a snapshot, for $m$ steps. There are $2^m$ such inputs, and membership queries can tell all of them apart, so any correct structure needs at least $m$ bits in the worst case. This method stores $O(m)$ integers for $m$ changes and snapshots, so it is within a factor of one machine word of that bound. I do not claim that the binary search in `contains` is a lower bound. A full copy per snapshot answers membership in $O(1)$ expected time, but it pays for that with memory.

**Complexity:** Let $h$ be the number of flips stored for the value, $S$ the number of snapshots, and $D$ the number of distinct values added before the snapshot.

| Operation | Time |
|---|---|
| `add`, `remove` | $O(1)$ expected, amortized |
| `snapshot` | $O(1)$ amortized |
| `size` | $O(1)$ |
| `contains` | $O(\log h)$ expected, with $h \le S + 1$ |
| `iterate`, whole walk | $O(D \log h)$ expected, where $h$ is the longest flip list |
| `members` | the walk above, plus $O(n \log n)$ to sort $n$ results |

Memory is $O(Q)$ in total. Each change adds at most one flip and one value, and each snapshot adds two integers.

**Variants:**

- **Variant 1, iterator:** The iterator walks the list of values up to the length recorded for the snapshot. Two facts keep it correct while the set changes. The list only grows at its end, so old positions stay valid. New flips have a version above every existing snapshot id, and a pop removes only such a flip, so the count for `sid` never changes. A loop directly over the dictionary would fail, because Python raises `RuntimeError` when a dictionary grows during a loop. The id check runs before the generator starts, so a bad id fails at the call.
- **Variant 2, known input:** File each query under its snapshot in a first pass. In a second pass, replay the changes on one plain set, and answer the filed queries when their snapshot is reached. Each operation is handled a constant number of times, so the total is $O(Q)$ expected time and $O(Q)$ memory. No binary search is needed. This works only when all queries are known before the first answer is due.
- **Link to o002:** The social network question asks for follow lists at a snapshot. The same idea applies there, with the pair (follower, followee) in place of `x`. Listing the followers of a user then needs one value list per user.

**Follow-ups:**

1. **Memory in both extremes:** With many snapshots and few changes, each snapshot costs two integers, whatever the size of the set. With many changes and few snapshots, the cancel rule keeps at most one flip per value for each gap between snapshots. The value itself stays stored even when all its flips cancel. If short-lived values are common, I would drop a value whose flip list is empty, but only when it was first added after the last snapshot, because older positions must not move.
2. **Small snapshot, many old values:** The walk costs $O(D)$ even when only a few values are present. There are three fixes.
   - **Path copying:** Store the set as a balanced tree or a trie, and copy only the nodes on the path that changes. Each snapshot keeps a root pointer. A full read then costs $O(n)$ for a balanced tree with $n$ elements. An update costs $O(\log n)$ time and new memory, and so does a membership check in time.
   - **Checkpoints:** Store a full copy after about as many changes as the set has elements, and replay the changes from the nearest checkpoint. The copies then cost constant memory per change on average.
   - **Cached lists:** When a few snapshots are read often, cache their member lists.
3. **Deleting a snapshot:** Mark the id as deleted, and reject later queries on it. A flip now matters only through the next kept snapshot at or after it. For one value, group the flips by that kept snapshot. Flips after the last kept snapshot form one more group for the current set. An even group cancels completely, and an odd group keeps one flip. I would run this cleanup in the background, or when the value is next touched, because one delete can affect many values. If only the oldest snapshots expire, each list just needs its oldest flips folded into one starting state.
4. **Many readers and one writer:** A read lock around each call is the simple answer. For more speed, note that a reader of `sid` ignores flips above `sid`, so appends do not change its answer. The pop is harder, because it shortens a list during a search. I would leave the pop out and only append, which keeps every answer correct and costs some memory. I would also publish the new snapshot id last, so that no reader can see an id before its data is complete. The exact memory rules depend on the language, so I would state them for the language in use.
5. **Restore or branch:** To restore, compare the current set with the old snapshot and apply the difference as normal adds and removes. The history stays valid, and the cost is a walk over the values. If branches are common, integer versions no longer form one line, so I would switch to path copying. A branch is then just a new root pointer.
6. **Current set:** The value is in the current set when its flip list has odd length, so the check is $O(1)$ expected. The size is the running counter.

**Pitfalls:**

- A change must carry the id of the next snapshot. With the id of the last snapshot, a remove after snapshot 0 would alter snapshot 0.
- Use `bisect_right`, because a flip at version `sid` is visible in snapshot `sid`. `bisect_left` misses it.
- A repeated add must not create a flip, since an extra entry inverts every later answer. The parity method depends on this rule.
- Two changes can fall in the same gap. With `(version, present)` pairs, the search must then take the last pair of that version. The flip form gives the right answer with or without the pop.
- A negative `sid` reads from the end of a Python list. Check the range first.
- Reading `history[x]` on a `defaultdict` creates an entry for each value that is only queried. Use `.get` in read methods.
- A generator does not run its first line until the first `next()`. Put the validation in a normal method that returns the generator.

**How to say it in the interview:**

1. "First, which reads do you need on a snapshot? I will support membership, size and the full contents, unless you want only some of them."
2. "The simple version copies the set at each snapshot. That is linear per snapshot, and it fails when a large set has many snapshots."
3. "I will store changes per value. A change is tagged with the id of the next snapshot, because that is the first one that can see it."
4. "A value only switches between present and absent, so I keep the switch points and count how many are at or before the snapshot. An odd count means present."
5. Type `add`, `remove`, `snapshot`, `contains` and `size`. Then run Example 1, an add and remove in the same gap, and a snapshot of the empty set.
6. "Updates, snapshots and size are constant time, and membership is logarithmic in the changes of that one value. For fast full reads or for branches, I would move to a tree with path copying."
