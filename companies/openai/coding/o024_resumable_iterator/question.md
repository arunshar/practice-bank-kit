# o024: Resumable iterator for one, two and three dimensions

- **Kind:** coding
- **Topic:** backtracking and recursion, iterators and object-oriented design (tags: iterator, OOP design, recursion, Python, testing)
- **Roles:** SWE
- **Level:** untagged
- **Round:** onsite coding, and a phone-screen version that starts with tests (see Variants)
- **Last asked:** Jun 2026
- **Mentions:** 3 linked discussions, with a low frequency label
- **Difficulty:** medium
- **Source:** a reported OpenAI interview (Jun 2026)

The class names, the methods, the four parts and the examples marked as source examples follow the page. The other rules are this bank's choices, and the Assumptions section lists them.

## Problem

Build a small family of iterators that can stop at any point, hand out a saved state, and later continue from that state. The saved state must also work in a new iterator object over the same data.

1. **Part 1, the rules:** Write an abstract class `ResumableIterator`. Nobody can create an object of it directly. Write tests for these rules too.
   - `__iter__()` returns the iterator.
   - `__next__()` returns the next item, or raises `StopIteration` when no item is left.
   - `get_state()` returns the current position as a dictionary that JSON can store. It does not move the iterator.
   - `set_state(state)` goes to a saved position. It can move forward or backward.
2. **Part 2, a list:** Write `ResumableListIterator(items)`. Its state holds the index of the next item and the number of items, as in `{"index": 2, "total_items": 5}`. `set_state` raises `ValueError` when the number of items does not match, because the state then belongs to other data. The source calls this check optional, and this bank requires it.
3. **Part 3, a list of lists:** Write `Resumable2DIterator(items)`, which goes row by row. Rows can have different lengths. Empty rows are skipped, and the outer list can be empty too.
4. **Part 4, three levels:** Write `Resumable3DIterator(items)` for a list of lists of lists. Empty lists are skipped at every level.

A state that is saved after $k$ items have been returned must make the next call return item $k$, counted from 0.

## Examples

Examples 1 to 4 come from the source. Example 5 is mine.

**Example 1, a list:**

```text
it = ResumableListIterator(["a", "b", "c", "d", "e"])
next(it), next(it)  -> "a", "b"
s = it.get_state()  -> {"index": 2, "total_items": 5}
next(it)            -> "c"
it.set_state(s)
next(it)            -> "c"
next(it), next(it)  -> "d", "e"
next(it)            -> StopIteration
```

**Example 2, a new object:** Take two items from an iterator over `[10, 20, 30, 40]` and save the state. A new iterator over the same list that loads this state returns 30 and then 40.

**Example 3, a list of lists:**

| Data | Items taken before the save | Items after the resume |
|---|---|---|
| `[[1, 2, 3], [], [4, 5], [6]]` | 3 | 4, 5, 6 |
| `[[1], [2], [3]]` | 1 | 2, 3 |
| `[[1], [2, 3, 4, 5], [6, 7]]` | 3 | 4, 5, 6, 7 |
| `[[1, 2], [3, 4]]` | 2 | 3, 4 |

`[[], [], []]` returns nothing, and `[[], [1, 2], []]` returns 1 and 2.

**Example 4, three levels:** The data is `[[[1, 2], [3]], [[], [4, 5, 6]], [[7]]]`. A state saved after 3 items makes the next calls return 4 and 5.

**Example 5, more empty lists:**

```text
list(Resumable3DIterator([[[1], [2, 3]], [], [[]], [[4]]]))  -> [1, 2, 3, 4]
list(Resumable3DIterator([]))                                -> []
```

## Constraints

The source gives no limits. These are my choices.

- The total number of items $N$ can reach $10^6$, so saving a state must not copy the data or the remaining items.
- Long runs of empty rows or empty matrices can occur.
- The state must survive `json.dumps` followed by `json.loads`.
- `set_state` raises `ValueError` for a state that does not fit the data, and the iterator then keeps its old position.
- An item can be any value, including `None`.

## Variants

**Reported:**

1. **Tests first, then a file:** This version comes back in phone screens. You write the test cases before any code, and the interviewer keeps asking you to sharpen them until they define the behavior completely. Your code should then pass at once. The steps are a list iterator and then a file iterator, without the 2D and 3D parts. Write `ResumableFileIterator(path)`, which returns the lines of a text file. Its state must be a lasting position such as a byte offset. It must not hold the open file, because a new process has to open the file again and continue at the same place. In this bank, the state is `{"offset": n}`.
2. **Async iteration (bonus question):** Write an abstract class `AsyncResumableIterator` for files or network streams, with `__aiter__`, an `async` method `__anext__`, a normal method `get_state` and an `async` method `set_state`. Setting a state is async because the source may have to open a file again. Then write `AsyncResumableFileIterator(path)` with the same items and states as the file iterator. An `async for` loop can break, save the state, and continue later in a new object.

**This bank's own practice variants:**

3. **Parts that open on demand:** Write `PartsIterator(num_parts, open_part)`. The call `open_part(i)` returns a `ResumableIterator` over part `i`, for example one file. The result goes through part 0, then part 1, and so on. A part must be opened only when it is needed, and a resume must not open the parts before the saved one.
4. **Nested lists of any depth:** Write `NestedIterator(data)`, where an element of a list is either a value or another list, to any depth. For `[1, [2, [3, []]], [], 4]` it returns 1, 2, 3, 4. Only the type `list` counts as nesting, so a tuple or a string is a value.

## Follow-ups

The source reports the async question above. It also says that explaining Part 4 is accepted when the time runs out.

These likely ones are mine.

1. You have five minutes left and Part 4 is not written. What do you say?
2. How much work do `__next__`, `get_state` and `set_state` do, and what does a long run of empty rows change?
3. How would you extend the design to $D$ dimensions without a new class for each one?
4. What happens when the data changes between the save and the resume?
5. What goes wrong in the async version when a call is cancelled?
6. The consumer crashes after it receives an item and before it finishes the work. Is that item lost or repeated?
7. Which tests would you write first, and how do they define the behavior completely?
8. How would you support a data loader with several workers and a shuffled order?

## Assumptions

1. **Meaning of a state:** The state is the position after the last returned item. A state that is taken inside a `for` loop body therefore resumes after the current item.
2. **State format:** The list state has the two keys shown in Part 2, and the file state has the key `offset`. Callers treat all other states as opaque. They only save them and pass them back.
3. **Empty lists:** Empty rows and empty matrices return nothing. They are not errors.
4. **End of data:** After the last item, `__next__` keeps raising `StopIteration`. A state can be saved at the end, and it resumes to an iterator with no items. `set_state` can also move a finished iterator back.
5. **Loops:** Starting a `for` loop continues from the current position. It does not go back to the first item.
6. **Independence:** A saved state never changes when the iterator moves, and one state can be used many times.
7. **Bad states:** A state that is not a dictionary, a missing or unknown key, a negative or too large index, or a boolean index raises `ValueError`. The position stays as it was.
8. **Stable data:** The iterators read the caller's lists without copying them. The data must not change between the save and the resume. The list iterator notices a changed size. The 2D and 3D iterators notice a change only when a saved index no longer fits.
9. **No cycles:** A nested list does not contain itself.
10. **Part count:** `num_parts` is a non-negative integer, and any other value raises `ValueError`.
11. **Lines of a file:** A line ends at the newline byte, and the returned text leaves that byte out. A last line without a newline is still a line, and an empty file has no lines. The text is UTF-8. A line with invalid bytes raises `UnicodeDecodeError`, and the position stays in front of it.
12. **File offsets:** An offset counts bytes and not characters. It is legal when it is 0, the file size, or a position right after a newline.
13. **Open files:** `ResumableFileIterator` has a method `close()`, which releases the file and keeps the position. A missing file raises the normal `OSError`.
14. **Threads and tasks:** One thread or one async task uses an iterator at a time.
