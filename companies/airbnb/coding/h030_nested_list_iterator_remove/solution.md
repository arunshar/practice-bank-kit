# h030: Nested list iterator with remove, solution

**Clarifying questions:**

- Must `remove()` change my caller's list, or is a filtered view enough? The task says the caller's list, so I must not copy the data.
- May the caller call `hasNext()` between `next()` and `remove()`? I assume yes, and this case breaks many solutions.
- Which exceptions do you want? I propose `StopIteration` for `next()` and `RuntimeError` for `remove()`.
- Does a row that becomes empty stay in the outer list? I assume it stays.
- Can other code change the data while I iterate? I assume it does not.
- Is the nesting exactly two levels deep?

**Brute force:** Let $N$ be the number of integers and $R$ the number of rows. Build a flat list of all positions `(row, col)` at the start, and walk over it. After a removal, subtract one from the column of every later position in the same row. This takes $O(N + R)$ time to build and $O(N)$ extra memory. One `remove()` also costs up to the row length in extra updates. It is easy to get right, but it breaks the memory rule. The tests use a similar idea as the reference. They number every integer, record the removed numbers, and rebuild the expected data after each step.

**Optimal approach:** Keep two separate facts:

- The cursor `(row, col)` is the place where the search for the next integer starts.
- `last` is the position of the integer that `next()` returned most recently. It is `None` when `remove()` is not allowed.

The key insight is that these two facts answer different questions, so neither one should be computed from the other. The integer to delete is not simply "one before the cursor". A call to `hasNext()` may already have moved the cursor to a later row.

| Call | Cursor | `last` |
|---|---|---|
| `hasNext()` | It moves past finished rows only. | It does not change. |
| `next()` | It moves to the next integer, and then one column further. | It becomes the returned position. |
| `remove()` | If it is still in the row of `last`, the column drops by one. Otherwise it does not change. | It becomes `None`. |

The column drops by one because `del row[col]` moves the rest of the row one place to the left. The integer that was at the cursor is now one place earlier. If the cursor is in a later row, nothing moved there.

On Example 2 the state after the second `next()` is cursor `(1, 2)` and last `(1, 1)`. The removal deletes position 1 and sets the cursor to `(1, 1)`, which now holds 3.

**Why it is optimal:** A full visit takes $O(N + R)$ time. No correct method can do better by more than a constant factor. It must read each of the $N$ integers to return it. It must also look at every row, because a row that it never looked at could hold one more integer. The extra memory is already constant.

The cost of `remove()` comes from the Python list and not from the iterator. A list keeps its elements side by side, so a deletion moves everything after it.

**Complexity:** Let $L$ be the length of the row.

| Operation | Time |
|---|---|
| Constructor | $O(N + R)$ for the type checks, or $O(1)$ without them |
| `hasNext()`, `next()` | $O(R)$ for one call in the worst case, and $O(N + R + C)$ for a full visit with $C$ calls |
| `remove()` | $O(L)$ in the worst case |

When empty rows are not much more common than integers, this is $O(1)$ amortized per call over a full visit. A visit that stops early may still pay for a long run of empty rows. The total holds because the cursor passes each row once and never goes back to an earlier row. The extra memory is $O(1)$.

**Variants:**

1. **Any depth:** `DeepNestedIterator` keeps a stack with one frame for each open list. A frame holds the list and the index of its next element. When the top element is a list, the code first moves the parent's index past it and then pushes a frame for the child. When a list is finished, its frame is popped. `last` stores the frame and the index of the returned integer.

   After a removal, the index of that frame always drops by one, because it is always past the deleted place. This is true even when `hasNext()` has opened a child list in the meantime. If the frame was already popped, nobody reads it again, so the change does no harm.

   The code uses its own stack because Python's default recursion limit is 1000. A full visit takes time linear in the number of integers and lists that it visits. The stack uses $O(D)$ memory for depth $D$. The constructor also checks the types and looks for a list that contains itself, and it uses memory linear in the number of lists. In an interview I would offer to drop that check.

**Follow-ups:**

1. **Cost of removal:** One removal costs $O(L)$. Removing every integer of a row from the front moves $L(L-1)/2$ elements in total, which is quadratic. To make the total linear, I would mark removals and compact each row once, when the visit leaves it. A write index copies the kept integers to the front, and one slice deletion cuts off the tail. The price is a weaker promise, because the caller sees the changes only after the row is finished. The caller also needs a `close()` method for a visit that stops early. The task wants the change at once, so I keep the simple version and mention this one. A linked list per row would delete in $O(1)$, but the input is a Python list.
2. **Two iterators:** The second iterator keeps an old column index. After the first one deletes an earlier integer in that row, the second one skips an integer. Its `remove()` could also delete the wrong one. Java's `ArrayList` detects this with a counter of changes. Each iterator remembers the counter and raises an error when it differs. A plain Python list has no such counter, so I would wrap the data in a small class that owns the counter and creates the iterators. Comparing row lengths is a weaker check, because one insertion and one deletion cancel out.
3. **The `for` loop:** I add `__iter__`, which returns `self`, and `__next__`, which calls `next()`. This is why `StopIteration` is a good choice for the end. Calling `iterator.remove()` inside the loop is safe, because the iterator fixes its own cursor. Changing `data` directly inside the loop is not safe. One warning applies to `StopIteration`: when it escapes inside a generator function, Python turns it into `RuntimeError`.
4. **Rows outside memory:** I would load one row at a time and keep only the current row and its number. `hasNext()` may then need to load rows until it finds one that is not empty. `last` must hold a stable id, such as a row key and an item key, because an index can become stale. Removals would be sent in a batch for each row, and each one should be safe to retry.
5. **Tests:** I would write these first, in this order:
   - the full source example, which has two empty rows in a run
   - the removal of 2 from `[1, 2, 3]`, followed by `next()`
   - repeated `hasNext()`
   - `remove()` before `next()`, and two removals in a row
   - `next()`, then `hasNext()`, then `remove()` on the last integer of a row
   - calls after the end
   - a row with equal values
   - a random comparison with the brute force, if time allows

**Pitfalls:**

- **Skipping the successor:** Deleting without moving the cursor back returns 4 after 2 in Example 2, and 3 is lost.
- **Moving the wrong cursor:** Moving the column back without comparing the rows breaks Example 3. The column becomes $-1$, and Python reads from the end of the row with no error. The value 2 then comes out twice.
- **Deleting by value:** `row.remove(value)` deletes the first equal value, which may be a different position. Use `del row[col]`.
- **Copying the input:** A flattened copy or a generator over a copy never changes the caller's list. Assigning `data[r] = new_row` also fails for a caller who holds a reference to the row.
- **Clearing `last` in `hasNext()`:** This makes a legal `remove()` fail.
- **Forgetting to clear `last` in `remove()`:** A second call then deletes the integer that moved into the gap, with no error.
- **Using `if` for empty rows:** One check passes only one empty row, so a run of them needs a loop.

**How to say it in the interview:**

1. "I will confirm that `remove()` changes your list in place, and that `hasNext()` may be called between `next()` and `remove()`."
2. "I keep a cursor for what comes next, and a separate position for what I returned last. The position is `None` when a removal is not legal."
3. "`hasNext()` moves the cursor over finished rows only, so it can be repeated. `next()` uses it, records the position, and moves one step."
4. "`remove()` deletes by index and clears the position. If the cursor is still in that row, it moves one step back, because the row shifted left."
5. "A full visit is linear with constant extra memory. A removal costs the length of the row, because a Python list is stored side by side."
6. "I will now run the source example, then a removal at the end of a row after `hasNext()`, then the error cases."
