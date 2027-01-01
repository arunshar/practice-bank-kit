# o024 solution: Resumable iterator for one, two and three dimensions

The source examples and its test cases are in the class `TestSourceExamples` of `test_solution.py`.

**Clarifying questions:**

- Does a saved state point at the last returned item or at the next one? The source's example shows the next one.
- Must the state work in a new object or in a new process? Yes, so it holds only JSON values.
- Can rows be empty, and can they have different lengths? Yes to both.
- Can the data change between the save and the resume? I assume no, and I check the size where that is cheap.
- What should a bad state do? I raise `ValueError` and keep the old position.
- Do you want the tests first? One reported version starts that way.

**Brute force:** Flatten all the data into one list at the start, and save one integer. This is short, and saving and resuming cost $O(1)$. The constructor takes $O(N + R)$ time and $O(N)$ extra memory for $N$ items in $R$ rows, even when the caller reads one item. A second simple idea saves only the count of returned items and replays from the start, so a resume costs $O(N + R)$ time.

**Optimal approach:** Save one index for each level. The last index points at the next item inside the innermost list, and the earlier ones say which list that is.

1. `ResumableListIterator` stores the index of the next item, from 0 to `len(items)`. Its state adds the number of items, so a state from other data is refused when the sizes differ.
2. For two levels, `__next__` looks at the row under the outer index. If the inner index is inside the row, it returns that item and adds 1 to the inner index. If the row is finished or empty, it adds 1 to the outer index, sets the inner index to 0 and tries again.
3. The "try again" must be a loop, because several rows in a line can be empty. The iteration ends when the outer index passes the last row.
4. Three levels follow the same rule. The code walks down with the indices until one of them is past the end of its list. It then adds 1 to the index above and sets all indices below it to 0. If the outermost index is past the end, the data is finished.
5. The private class `_Levels` holds this rule once, for any fixed number of levels. The 2D and 3D classes only name their state keys.
6. `set_state` checks every index against the real lists first. It assigns the new position only after every check has passed.

For the matrix `[[1, 2, 3], [], [4, 5], [6]]`, the state after three items is `{"outer_index": 0, "inner_index": 3}`. The next call finds row 0 finished, skips row 1, and returns 4 from row 2.

**Why it is optimal:** A full pass returns $N$ items, so it needs at least $N$ steps. It must also look at each of the $R$ rows, because a row that was never checked could hold an item. The full pass therefore needs $\Omega(N + R)$ time, and the 2D solution meets that bound. The state must tell apart $N + 1$ positions, since each one leaves a different number of items. It therefore needs at least $\log_2(N + 1)$ bits. For a fixed number of dimensions, the solution stores a constant number of indices, and each index takes a logarithmic number of bits.

**Complexity:** Let $N$ be the number of items, $R$ the number of rows, $M$ the number of matrices and $D$ the number of levels. For a file, let $B$ be its size in bytes and $b$ the length of the current line.

| Operation | Time | Extra space |
|---|---|---|
| Full pass, 1D | $O(N)$ | $O(1)$ |
| Full pass, 2D | $O(N + R)$ | $O(1)$ |
| Full pass, 3D | $O(N + R + M)$ | $O(1)$ |
| One `__next__` call on lists | $O(D)$, plus $O(D)$ for each finished or empty list that it steps past | $O(1)$ |
| `get_state` and `set_state` on lists | $O(D)$ | $O(D)$ |
| Full pass over a file | $O(B)$ | one line and the read buffer |
| `__next__` on a file | $O(b)$ | $O(b)$ |
| `get_state` and `set_state` on a file | $O(1)$, and `set_state` opens the file once to check | $O(1)$ |

**Variants:**

1. **Tests first, then a file:** Write the list of tests from follow-up 7 and say why each one exists. The file iterator then needs only one number, the byte offset of the next line. It reads the file in binary mode, so the length of each line in bytes moves the offset exactly. Text mode would count characters, and a letter such as an accented e takes two bytes in UTF-8. The open file is only a cache of the position. `close()` can drop it at any time, and the next call opens the file and seeks to the offset. `set_state` checks that the offset lies inside the file and right after a newline. This catches many states that belong to another file, but it cannot catch all of them. A stronger check also saves the file size or a checksum.
2. **Async iteration:** `AsyncResumableFileIterator` keeps the same offset. The standard library has no async file reading, so the code runs a normal read in a worker thread with `asyncio.to_thread`. It changes the offset only after the `await` has returned. Each call opens the file again, which makes a cancelled call harmless, because no shared file handle can move. The price is one open and at least one buffer of reading for each line. For large files I would read a block of lines per call and hand them out one by one.
3. **Parts that open on demand:** `PartsIterator` keeps the part number and the open inner iterator. Its state is the part number plus the state of the inner iterator, so states nest in the same way as the data. The constructor opens nothing. A resume opens only the saved part. If `open_part` raises an error during `__next__`, the position still points at that part, so the caller can try again.
4. **Nested lists of any depth:** `NestedIterator` keeps a path of indices and a matching stack of open lists. When it meets a list, it pushes that list with index 0. When a list is finished, it pops the list and moves one step forward in the parent. A full pass takes time linear in the number of values and lists. The state is the path, so `get_state` and `set_state` cost $O(d)$ at depth $d$. A recursive version is shorter, but it fails near Python's default recursion limit of 1000. The tests use a depth of 20,000.

**Follow-ups:**

1. **Five minutes left:** I would say four sentences. "I need three indices in place of two. The loop gets one more level, and it moves the middle index when an inner list ends. It moves the outer index and resets both lower indices when a middle list ends. Empty lists are skipped at every level, and the state gets one more number."
2. **Cost of each call:** Saving and resuming cost $O(D)$, whatever the position is. One `__next__` call is slow only when it skips a run of empty lists. Each list is stepped past once in a pass, so the total stays linear for a fixed $D$. If one slow call is a problem, build a list of the non-empty rows first. That costs $O(R)$ time and memory at the start.
3. **Any number of dimensions:** `_Levels` already takes a list of key names, so four levels need only one more name. If the depth is known only at run time, I would store the indices as one list under a single key.
4. **Data that changes:** An index has a meaning only for the same data. Store a version, a checksum or the sizes next to the state, and refuse the resume when they differ. The list iterator does this with `total_items`. The 2D and 3D versions catch only an index that no longer fits. If items are only added at the end of the last row, a 2D state saved before the end stays correct. A 2D or 3D state saved after `StopIteration` already points past the last row, so it misses the new items. Inserts and deletes need stable item ids, and the state then stores the last id.
5. **Cancelled async call:** If the code moves the position before the `await` finishes, a cancelled call skips an item that nobody received. I change the position after the `await`, with no other `await` before the return. Two tasks that call `__anext__` at the same time would both get the same line, so I document one task at a time or add a lock.
6. **Crash of the consumer:** The order of the work and the save decides this. A save before the work can lose the item, which is at-most-once processing. A save after the work can repeat the item, which is at-least-once processing. I choose the second one and make the work safe to repeat, for example by writing each result under its item index. If the results live in a database, save the result and the state in one transaction.
7. **Tests that define the behavior:** I would write these first.
   - The state is a dictionary, and it survives `json.dumps` and `json.loads`.
   - Calling `get_state` twice without moving gives the same state and does not move the iterator.
   - For every $k$ from 0 to $N$, save after $k$ items, load the state into a new object, and compare the rest with a plain list. This one test covers the start, the middle, the end and every border between rows.
   - Load the same state into the old object, also after it has finished, and load it twice.
   - Empty data, all rows empty, and empty rows at the start, in the middle and at the end.
   - A state from other data and a broken state raise `ValueError`, and the position does not move.
   - For a file: an empty file, a last line without a newline, blank lines, and letters that take more than one byte.
8. **Data loader:** Save the random seed and the epoch with the position, and rebuild the same shuffled order of indices from them. Give each worker a fixed set of parts and its own state. The checkpoint then holds one state per worker plus the turn order. Items that were prefetched but not used yet must not count as returned, so save the state that belongs to the last item the training loop used.

**Pitfalls:**

- An `if` in place of the loop in `__next__` fails on two empty rows in a row.
- A recursive `__next__` is short, but it must still stop when every remaining list is empty. In Python it also fails on a run of about 1000 empty rows, because each one adds a call.
- The inner index must go back to 0 when the outer index moves. Forgetting this skips items at the start of the next row.
- Saving the open file, the list or the iterator object in the state breaks the resume in a new process.
- A negative index in a loaded state silently reads from the end of a Python list. `True` also passes as the integer 1, so the code rejects both.
- The index `len(items)` is legal in a state, because it means that the list is finished. Rejecting it breaks a save at the end of a row.
- Returning an internal list from `get_state` without a copy lets later moves change the saved state.
- Changing the position before every check has passed leaves a broken position after an error. The source's sample list iterator sets the index first and then checks the size.
- An item can be `None`, so `None` cannot mark the end of the data.
- A Python generator is a tempting short answer, but the language has no built-in way to save its position, and `pickle` rejects it.

**How to say it in the interview:**

1. "I will first fix the meaning of the state. It is the position of the next item, so resuming never repeats or drops one."
2. "The base class has `__next__`, `get_state` and `set_state` as abstract methods. `__iter__` returns the object itself, and the state is a small dictionary."
3. "The list version stores one index and the size. I will write it and test a save at the start, in the middle and at the end."
4. "For rows, the state is two indices. I will draw the state after the last item of a row, because that is where the mistakes happen."
5. "The 3D version adds one index and one more level to the loop. I will move the shared logic into one helper so I do not write it twice."
6. "My main test saves at every position, loads the state into a new object through JSON, and compares the rest with a plain list."

If the interviewer asks for tests first, spend real time on them. Say each rule as a test name, and ask whether anything is still open before you write the class.
