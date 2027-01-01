# o021: Solution

**Clarifying questions:**

- Is the board a grid of cells or a plane? The grid includes both corner cells, and the plane includes the border.
- May the two corners come in any order? This solution accepts any order.
- Does adding a known id replace the old rectangle? The source says yes.
- What does removing an unknown id do? Here the call returns `False` and changes nothing.
- Does a failed call, a count or an undo use up an undo step? Here none of them does.
- Is one level of undo enough, or may the user go back several changes? This solution allows all of them.
- Is a replace with the same rectangle a change? Here it is, and it uses one step.
- How large are the grid and the typical rectangle? The answer decides whether an update in proportion to area is acceptable.

**Brute force:** Keep a dictionary from id to rectangle and scan it for every count. A change costs $O(1)$ on average and `count_at` costs $O(n)$ with $n$ rectangles on the board. For undo, copy the whole dictionary before each change. That costs $O(n)$ time and memory for each change. The scan is a good answer for Parts 1 and 2, and it fails the $O(1)$ rule of Part 3.

**Optimal approach:** The grid version keeps three pieces of state.

1. `_rects` maps each id to its rectangle.
2. `_cover[row][col]` holds the number of rectangles over that cell, so `count_at` is one lookup.
3. `_history` holds one entry for each successful change.

The key insight is that every change has the same shape. It is a list of edits, and each edit is `(id, rectangle before, rectangle after)`, where `None` means "not on the board".

| Change | Edits |
|---|---|
| add with a new id | one edit, from `None` to the new rectangle |
| add with a known id, which replaces | one edit, from the old rectangle to the new one |
| remove | one edit, from the old rectangle to `None` |
| remove at a cell | one edit to `None` for each covering rectangle |

One function, `_set`, moves an id from one state to another and repaints the counters. Doing a change calls `_set(id, before, after)`. Undoing it calls `_set(id, after, before)`. Undo therefore needs no separate case for replace or for a batch.

A single line in `add` covers both cases. It records `self._rects.get(rect_id)` as the state before, and that value is `None` for a new id.

Settle this record before you write Part 1. The source warns that adding a history to finished add and remove code is slow.

The warm-up needs less. `PlaneBoard` keeps the active rectangles in a list, oldest first. An add appends, an undo pops the last one, and a count scans the list with inclusive comparisons.

**Why it is optimal:** `count_at` does a constant amount of work, and no method can beat that asymptotically. An add changes the correct answer in every cell that it covers. A structure that stores each cell's answer separately must therefore write all of those cells, so its cost in proportion to area cannot be avoided. This argument covers only structures of that kind. Follow-up 3 shows a different structure with cheaper updates and slower counts. In the warm-up, add and undo take amortized $O(1)$ time, but the $O(r)$ scan is not the best known bound for a long list of commands. It is enough here, because 5000 commands lead to at most $2500 \times 2500 = 6.25$ million rectangle checks.

**Complexity:** Let $n$ be the number of rectangles on the board, $a$ the area of a rectangle in cells, and $k$ the number of rectangles that `remove_at` removes. Dictionary costs are averages.

| Operation | Time |
|---|---|
| `count_at` | $O(1)$ |
| `add` with a new id, `remove` | $O(a)$ |
| `add` with a known id | $O(a_{old} + a_{new})$ |
| `remove_at` | $O(n)$ for the scan, plus the areas of the $k$ removed rectangles |
| `undo` | the areas of the rectangles in the change that it takes back |

From Part 3 on, adding and removing should cost time in proportion to area. The scan in `remove_at` breaks that rule, because it also reads rectangles that do not cover the cell. Follow-up 2 removes the scan and uses more memory.

The memory is $O(RC + m)$ for an $R \times C$ grid and $m$ successful changes in the history. A batch may hold many edits, but the bound still holds. Each removal edit in the history matches one earlier add edit for the same id, so the removals never outnumber the adds.

In the warm-up, `add` and `undo` take amortized $O(1)$ time and `count` takes $O(r)$ with $r$ active rectangles. A run of $q$ commands takes $O(q^2)$ time at worst and $O(q)$ memory.

**Variants:**

- **Plane version:** `PlaneBoard` and `run_commands` solve it. The interview form reads standard input and prints. It needs only `print(*run_commands(sys.stdin.read()), sep="\n")`, with a check that skips the print when there are no answers.
- **Separate replace (this bank's own):** `SeparateReplaceBoard` checks the id first and then calls the `add` of `GridBoard`. The history needs no change, because a refused call never reaches it.
- **Unknown grid size:** Replace the list of lists with a dictionary keyed by `(row, col)`, and delete a key when its counter returns to 0. The costs stay the same on average, and memory grows only with the covered cells.

**Follow-ups:**

1. **Redo:** Keep a second list. `undo` moves the entry from the history to the redo list. `redo` applies the entry's edits forward and moves it back to the history. Every new successful change clears the redo list, because its edits no longer match the board.
2. **Faster `remove_at`:** Store a set of ids in each cell in place of a counter. The count is the size of the set, and the covering ids are read directly, so the $O(n)$ scan disappears. Memory grows from one number per cell to the sum of all areas. I would keep the counters when that sum is large or when `remove_at` is rare.
3. **Huge areas:** Use a two-dimensional Fenwick tree over differences. A rectangle becomes four signed corner updates, and a count becomes a prefix sum. Both cost $O(\log R \log C)$. The count is no longer $O(1)$, so I would ask which operation is more frequent. The edit history does not change, because only `_paint` and `count_at` do.
4. **Many commands on the plane:** If all commands are known in advance, turn each add into four signed points with a time, and turn each undo into the same points with opposite signs. The points beyond the right and top borders sit one unit outside, because the border counts. A count is then a sum over points with smaller or equal $x$, $y$ and time. Divide and conquer over time with a Fenwick tree on compressed $y$ values gives $O(q \log^2 q)$. If commands arrive live, a spatial index such as an R-tree often helps, but its worst case is still linear.
5. **History limit:** Keep the last $h$ changes in a `deque` with `maxlen=h`. Older changes then become permanent, and the product must accept that. One batch can still be large, so a limit on the total number of edits is safer.
6. **Threads:** Put one lock around each public method. A change touches many counters, the dictionary and the history, so a reader without the lock can see a half-painted board. A lock per cell or row would allow more parallel work, but undo needs one global order of changes, so I would start with one lock.

**Pitfalls:**

- A missing id and an empty `remove_at` must not enter the history. Otherwise the next undo appears to do nothing.
- Undo of a replace must restore the old rectangle and not just remove the new one. Look up the old rectangle before you overwrite it.
- A replace must also lower the counters of the old rectangle. Otherwise the old cells keep a count for a rectangle that is gone.
- `remove_at` must collect the ids first and remove them afterwards. Changing a dictionary while looping over it raises an error in Python.
- `remove_at` must not call the public `remove` in a loop, because each call would add its own history entry.
- The far corner is included, so the loops need `bottom + 1` and `right + 1`.
- A negative row silently reads from the end of a Python list, so check the bounds before indexing.
- Validate every argument before the first write, so that an error never leaves half of a change behind.
- `[[0] * cols] * rows` repeats one row object, and then every row changes together.

**How to say it in the interview:**

1. "I will first confirm the touching rule, the corner order and what counts as a successful change."
2. "For the first two parts I will use a dictionary from id to rectangle, and I will scan it to count. It is short and easy to check."
3. "For constant-time counts I will keep one counter per cell. Every change repaints only the cells that it touches."
4. "Before I write undo, I note that each change is a list of edits with a before and an after. One function applies an edit, and undo swaps the two sides."
5. "Remove at a cell is one entry with several edits, so the undo that I already have restores the batch."
6. "I will test a failed call before an undo, a replace that overlaps its old place, and an empty batch. Then I will discuss memory and larger areas."

**Plan for the time:** Aim to finish Parts 1 to 3 in 25 minutes, and compare `count_at` with a recount over all stored rectangles on random boards. Then aim for 20 minutes for undo and the batch removal. Test that one undo brings back all rectangles and all counters.

The parts arrive one at a time, and the reported results show that time is the main risk. One candidate ran out of time in Part 3. One solved all five parts with the help of hints. One completed Part 3, only talked through Part 4 and did not pass. One of the onsite reports says that the candidate needed a hint at the last step and finished with a little under 10 minutes left. That candidate also wrote the code by hand, without AI help. Mention the edit list early, because it makes the last two parts short.
