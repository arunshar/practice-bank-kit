# o024: Resumable iterator for one, two and three dimensions

- **Kind:** coding
- **Topic:** backtracking and recursion, iterators and object-oriented design (listed tags: iterator, OOP design, recursion and Python, plus two more that the card does not show)
- **Roles:** SWE
- **Level:** not shown
- **Round:** not shown
- **Reported month:** not shown
- **Mentions:** 3 linked discussions, with a low frequency label
- **Source:** a reported OpenAI interview (month not shown)

Only a two-line summary was available, and its last words were cut off. The summary gives the pause and resume goal and the four steps. The method names, the exact rules and all the examples below are mine.

## Problem

Build a small family of iterators that can stop at any point, hand out a saved state, and later continue from that state. The saved state must also work in a new iterator object over the same data, for example after a process restart.

Work through four steps.

1. **Base class:** Write an abstract class `ResumableIterator`. It fixes the interface that every later class follows, and nobody can create an object of it directly.
   - `__iter__()` returns the iterator itself.
   - `__next__()` returns the next item, or raises `StopIteration` when no item is left.
   - `get_state()` returns the current position as a saved state. It does not move the iterator.
   - `set_state(state)` moves the iterator to a saved position. It can move forward or backward.
2. **One dimension:** Write `ListIterator(items)`, which goes through a list from left to right.
3. **Two dimensions:** Write `MatrixIterator(matrix)`, which goes through a list of rows in row order. Rows can have different lengths, and a row can be empty.
4. **Three dimensions:** Write `CubeIterator(cube)`, which goes through a list of matrices in order. Any matrix and any row can be empty.

A state that is saved after $k$ items have been returned must make the next call return item $k$, counted from 0.

## Examples

All of these examples are mine, because the source showed none.

**Example 1, one dimension:**

```text
it = ListIterator([10, 20, 30])
next(it)            -> 10
s = it.get_state()
next(it)            -> 20
next(it)            -> 30
next(it)            -> StopIteration
it.set_state(s)
next(it)            -> 20
```

**Example 2, two dimensions with empty rows, resumed in a new object:**

```text
matrix = [[], [1, 2], [], [], [3]]
a = MatrixIterator(matrix)
next(a), next(a)    -> 1, 2
s = a.get_state()
b = MatrixIterator(matrix)
b.set_state(s)
list(b)             -> [3]
list(a)             -> [3]
```

**Example 3, three dimensions:**

```text
cube = [[[1], [2, 3]], [], [[]], [[4]]]
list(CubeIterator(cube))                       -> [1, 2, 3, 4]
the state after 2 items, set on a new iterator -> [3, 4]
```

**Example 4, no items at all:**

```text
list(MatrixIterator([[], []]))   -> []
list(CubeIterator([]))           -> []
```

## Constraints

The source gave no limits. These are my choices.

- The total number of items $N$ can reach $10^6$, so saving a state must not copy the data or the remaining items.
- Long runs of empty rows or empty matrices can occur.
- The state must survive `json.dumps` followed by `json.loads`.
- `set_state` raises `ValueError` for a state that does not fit the data, and the iterator then keeps its old position.
- An item can be any value, including `None`.

## Variants

The source reported none. These two are mine.

1. **Parts that open on demand:** Write `PartsIterator(num_parts, open_part)`. The call `open_part(i)` returns a `ResumableIterator` over part `i`, for example one file. The result goes through part 0, then part 1, and so on. A part must be opened only when it is needed, and a resume must not open the parts before the saved one.
2. **Nested lists of any depth:** Write `NestedIterator(data)`, where an element of a list is either a value or another list, to any depth. For `[1, [2, [3, []]], [], 4]` it returns 1, 2, 3, 4. Only the type `list` counts as nesting, so a tuple or a string is a value.

## Follow-ups

The source reported none, so prepare for these likely ones, which are mine.

1. How much work do `__next__`, `get_state` and `set_state` do, and what does a long run of empty rows change?
2. How would you extend the design to $D$ dimensions without a new class for each one?
3. What happens when the data changes between the save and the resume?
4. How would you make this work for an asynchronous source?
5. The consumer crashes after it receives an item and before it finishes the work. Is that item lost or repeated?
6. How would you test this code?
7. How would you support a data loader with several workers and a shuffled order?

## Assumptions

1. **Method names:** The source does not show them. This entry uses the Python iterator methods with `get_state` and `set_state`.
2. **Cut-off text:** The summary stops right after the 3D step. This entry treats the 3D step as the last one.
3. **Meaning of a state:** The state is the position after the last returned item. A state that is taken inside a `for` loop body therefore resumes after the current item.
4. **State format:** Callers treat the state as opaque, and they only save it and pass it back. It holds only JSON values.
5. **Empty lists:** Empty rows and empty matrices return nothing and are skipped. They are not errors.
6. **End of data:** After the last item, `__next__` keeps raising `StopIteration`. A state can be saved at the end, and it resumes to an iterator with no items. `set_state` can also move a finished iterator back.
7. **Loops:** Starting a `for` loop continues from the current position. It does not go back to the first item.
8. **Independence:** A saved state never changes when the iterator moves, and one state can be used many times.
9. **Bad states:** A wrong type, a negative or too large index, or a boolean index raises `ValueError`. The position stays as it was.
10. **Stable data:** The iterators read the caller's lists without copying them. The data must not change between the save and the resume. The code detects a changed size only when the saved index no longer fits.
11. **No cycles:** A nested list does not contain itself.
12. **Part count:** `num_parts` is a non-negative integer, and any other value raises `ValueError`.
13. **Threads:** One thread uses an iterator at a time.
