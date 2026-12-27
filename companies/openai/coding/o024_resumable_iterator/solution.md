# o024 solution: Resumable iterator for one, two and three dimensions

The source gave only a short summary and no examples, so there was no source example to check. The interface and the rules come from the Assumptions list in question.md.

**Clarifying questions:**

- Does a saved state point at the last returned item or at the next one? I use the next one.
- Must the state work in a new object or in a new process? I assume yes, so it holds only JSON values.
- Can rows be empty, and can they have different lengths? I assume yes to both.
- Can the data change between the save and the resume? I assume no.
- What should a bad state do? I raise `ValueError` and keep the old position.

**Brute force:** Flatten all the data into one list at the start, and save one integer. This is short, and saving and resuming cost $O(1)$. The constructor takes $O(N + R)$ time and $O(N)$ extra memory for $N$ items in $R$ rows, even when the caller reads one item. It also loads every part, which fails for data in files. A second simple idea saves only the count of returned items and replays from the start, so a resume costs $O(N + R)$ time.

**Optimal approach:** A position in a 2D list is a row number plus a position inside that row. The position inside the row is exactly the state of a 1D iterator. The key insight is that the state of an outer iterator is a pair: the index of the current part, and the state of the inner iterator over that part.

1. `ListIterator` stores the index of the next item. Its state is that integer, from 0 to `len(items)`.
2. A private helper, `_PartWalker`, stores the current part number and the open inner iterator. Its state is `[part, inner_state]`. The inner state is `None` when the part has not been opened yet.
3. `__next__` asks the inner iterator for an item. If the inner iterator is finished, the helper moves to the next part and tries again. This must be a loop, because several parts in a row can be empty.
4. `MatrixIterator` opens each row as a `ListIterator`. `CubeIterator` opens each layer as a `MatrixIterator`. Neither class needs any new position logic.
5. `set_state` checks the part number, opens that one part, and passes the inner state down. It assigns the new position only after every check has passed.

For the matrix `[[], [1, 2], [], [], [3]]`, the state after two items is `[1, 2]`. It means that row 1 is open and its next index is 2. The next call finds row 1 finished, skips rows 2 and 3, and returns 3.

**Why it is optimal:** A full pass returns $N$ items, so it needs at least $N$ steps. It must also look at each of the $R$ rows, because a row that was never checked could hold an item. The full pass therefore needs $\Omega(N + R)$ time, and this solution meets that bound. The state must tell apart $N + 1$ positions, since each one leaves a different number of items. It therefore needs at least $\log_2(N + 1)$ bits. For a fixed number of dimensions, the solution stores a constant number of indices, and each index takes a logarithmic number of bits.

**Complexity:** Let $N$ be the number of items, $R$ the number of rows, $L$ the number of layers and $D$ the number of dimensions.

| Operation | Time | Extra space |
|---|---|---|
| Full pass, 1D | $O(N)$ | $O(1)$ |
| Full pass, 2D | $O(N + R)$ | $O(1)$ |
| Full pass, 3D | $O(N + R + L)$ | $O(1)$ |
| One `__next__` call, 2D or 3D | $O(1)$ plus one step for each empty part that it skips | $O(1)$ |
| `get_state` and `set_state` | $O(D)$ | $O(D)$ |

**Variants:**

1. **Parts that open on demand:** `PartsIterator` exposes the same helper with a caller's `open_part` function. The constructor opens nothing. A resume opens only the saved part. If `open_part` raises an error during `__next__`, the position still points at that part, so the caller can try again.
2. **Nested lists of any depth:** `NestedIterator` keeps a path of indices and a matching stack of open lists. When it meets a list, it pushes that list with index 0. When a list is finished, it pops the list and moves one step forward in the parent. A full pass takes time linear in the number of values and lists. The state is the path, so `get_state` and `set_state` cost $O(d)$ at depth $d$. A recursive version is shorter, but it fails near Python's default recursion limit of 1000. The tests use a depth of 20,000.

**Follow-ups:**

1. **Cost of each call:** Saving and resuming cost $O(D)$, whatever the position is. One `__next__` call is slow only when it skips a run of empty parts. Each empty part is skipped once in a pass, so the total stays linear. If one slow call is a problem, build a list of the non-empty rows first. That costs $O(R)$ time and memory at the start.
2. **Any number of dimensions:** Write one factory. For `depth == 1` it returns a `ListIterator`. Otherwise it returns `PartsIterator(len(data), lambda i: make(data[i], depth - 1))`. The recursion goes only as deep as the number of dimensions. The three named classes are the first three cases of this factory.
3. **Data that changes:** An index has a meaning only for the same data. Store a version, a file checksum or the lengths next to the state, and refuse the resume when they differ. The current code catches only an index that no longer fits. If items are only added at the end of the last part, a state saved before the end stays correct. A 2D or 3D state saved after `StopIteration` already points past the last part, so it misses the new items. Inserts and deletes need stable item ids, and the state then stores the last id.
4. **Asynchronous source:** Keep the same state format, and use `__aiter__`, `__anext__` and `StopAsyncIteration`. `get_state` can stay a normal method. Opening a part becomes a coroutine, so `set_state` becomes one too. Change the position only after the `await` returns, because a cancelled call would otherwise skip an item. Two tasks must not call `__anext__` at the same time, so document that rule or use a lock.
5. **Crash of the consumer:** The order of the work and the save decides this. A save before the work can lose the item, which is at-most-once processing. A save after the work can repeat the item, which is at-least-once processing. I choose the second one and make the work safe to repeat, for example by writing each result under its item index. If the results live in a database, save the result and the state in one transaction.
6. **Testing:** The main property is simple. For every $k$, save after $k$ items, pass the state through JSON, load it into a new object, and compare the rest with a flattened list. Then add empty parts in every place, bad states, a repeated use of one state, and a random mix of calls. The test file does all of these.
7. **Data loader:** Save the random seed and the epoch with the position, and rebuild the same shuffled order of indices from them. Give each worker a fixed set of parts and its own state. The checkpoint then holds one state per worker plus the turn order. Items that were prefetched but not used yet must not count as returned, so save the state that belongs to the last item the training loop used.

**Pitfalls:**

- An `if` in place of the loop in `__next__` fails on two empty rows in a row.
- A negative index in a loaded state silently reads from the end of a Python list. `True` also passes as the integer 1, so the code rejects both.
- The index `len(items)` is legal in a state, because it means that the list is finished. Rejecting it breaks a save at the end of a row.
- Returning the internal path list from `get_state` without a copy lets later moves change the saved state.
- Changing the part number before the inner state is checked leaves a broken position after an error.
- An item can be `None`, so `None` cannot mark the end of the data.
- A Python generator is a tempting short answer, but the language has no built-in way to save its position, and `pickle` rejects it.

**How to say it in the interview:**

1. "I will first fix the meaning of the state. It is the position of the next item, so resuming never repeats or drops one."
2. "The base class has `__next__`, `get_state` and `set_state` as abstract methods. `__iter__` returns the object itself."
3. "The 1D version stores one index. I will write it and test a save at the start, in the middle and at the end."
4. "In 2D, the state is the row number plus the 1D state of that row. A loop skips empty rows."
5. "The 3D version has the same shape, with a matrix iterator inside. I will move the shared logic into one helper so I do not write it twice."
6. "My test saves at every position, loads the state into a new object through JSON, and compares the rest with a flattened list. A resume costs one step per dimension."
