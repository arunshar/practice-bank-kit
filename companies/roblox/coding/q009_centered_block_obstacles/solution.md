# q009: Solution

**Clarifying questions:**

- What does a blocked question produce? I assume `"0"`, and I keep it as a parameter.
- Do you want a list of results or one joined string? I return a list and join it in a separate function.
- Does an obstacle exactly on an end cell block the block? I assume yes, because the stated range includes both ends.
- Is `size` at least 1? I assume yes, and I raise `ValueError` otherwise.
- How many operations are there, and how large are the coordinates? The answer decides which version I write.
- Is the full list known before I start, or do operations arrive one at a time?

**Brute force:** Keep the obstacles in a set. For each question, check every cell from $x-(s-1)$ to $x+(s-1)$, where $s$ is the size. One question costs $O(s)$ time, so a size of $10^9$ is far too slow. A second brute force scans all $n$ obstacles for each question. It costs $O(n)$ per question and $O(nq)$ for $q$ questions.

**Optimal approach:** The question does not need the number of obstacles in the range. It needs only one of them. Look at the first obstacle at or after the left end of the block. If it lies past the right end, or if it does not exist, then the whole range is free. If it lies at or before the right end, it blocks the block. No other obstacle can change this answer, because every other obstacle is either left of the range or even farther right.

A sorted list finds that obstacle with one binary search:

1. For `[1, x]`, insert `x` into the sorted list with `insort`.
2. For `[2, x, size]`, set `low = x - (size - 1)` and `high = x + (size - 1)`.
3. Find `index = bisect_left(cells, low)`.
4. The block fits when `index == len(cells)` or `cells[index] > high`.

The insert has a hidden cost. It finds the position in $O(\log n)$ steps, but the list then shifts up to $n$ elements. This shift is a fast memory move, so the short version works well for small inputs. It becomes slow when many obstacles arrive in descending order. In one local run on Python 3.14, 100,000 descending inserts took about 3 seconds and 200,000 took about 20 seconds. A second run took about 1.5 and 6 seconds, so only the growth is meaningful.

`process_operations_batch` removes that cost when the whole list is known first. It sorts all coordinates that ever hold an obstacle and gives each one a rank. A Fenwick tree, which is an array that supports point updates and prefix counts in $O(\log n)$, then counts the obstacles placed so far. A block fits when the count of placed obstacles inside its rank range is zero. The same 200,000 descending inserts took about 0.2 to 0.6 seconds.

**Why it is optimal:** The batch version costs $O(\log n)$ per operation, and no method that only compares linear expressions of the inputs can beat this in the worst case for real-valued coordinates. Here is the argument:

1. Place obstacles at $n$ fixed distinct points, and then ask $n$ questions of size 1 at points $b_1, \dots, b_n$.
2. The answers are all `"1"` exactly when every $b_i$ lies in one of the $n+1$ open gaps between or beside the obstacles. There are $(n+1)^n$ ways to assign the questions to gaps.
3. Take two inputs that use different assignments and suppose that they follow the same path of comparisons. Every point on the straight segment between them satisfies the same linear comparisons, so it also follows that path and gets the same all-`"1"` output.
4. Some $b_i$ changes gap along that segment, so it crosses an obstacle. The correct answer there is `"0"`, which is a contradiction.
5. Each assignment therefore needs its own path. The decision tree has at least $(n+1)^n$ leaves, and its depth is at least $n \log_2 (n+1)$ when each comparison has two outcomes. Three outcomes change only the constant.

That is $\Omega(\log n)$ per operation on average over the $2n$ operations. The bound covers comparison methods only. Hashing answers a size 1 question in expected $O(1)$ time, and structures for bounded integers, such as a van Emde Boas tree, can go below $\log n$ for general questions.

**Complexity:** Let $n$ be the number of obstacles and $m$ the number of operations.

| Function | Obstacle | Question | Space beyond the results |
|---|---|---|---|
| `process_operations` | $O(n)$ worst case, from the shift | $O(\log n)$ | $O(n)$ |
| `process_operations_batch` | $O(\log n)$ | $O(\log n)$ | $O(n)$ |
| `process_operations_with_removal` | $O(n)$ to place or remove | $O(\log n)$ | $O(n)$ |
| `process_operations_building` | $O(k)$ | $O(\log k)$ if blocked, $O(k)$ if built | $O(k)$ |
| `largest_block_size` | not used | $O(n)$ for one call | $O(n)$ for the copy |

In the building row, $k$ is the number of taken intervals. The batch version makes two passes, so it copies the operations first when they arrive as an iterator. It also sorts once in $O(n \log n)$, so its total is $O(m \log n + n \log n)$.

**Variants:**

- **V1, large input:** Use the rank and count method above. If operations arrive one at a time, use a balanced search tree. C++ offers `std::set` with `lower_bound`, and Java offers `TreeSet` with `ceiling`. In Python, a list split into blocks of bounded length keeps each insert cheap.
- **V2, removal:** Delete the coordinate from the sorted list. The question code does not change. In the batch version, a removal adds $-1$ at the rank of that coordinate. The duplicate check there must then track which obstacles are present at each moment.
- **V3, build on success:** Store the taken cells as disjoint intervals $[l, r]$ and treat an obstacle as an interval of length 1. Disjoint intervals have the same order by left end and by right end. Find the first interval with $r \ge \text{low}$. The new block fits when that interval does not exist or has $l > \text{high}$. Storing whole intervals matters because one block may cover a billion cells.
- **V4, largest block:** Let $d$ be the distance from $x$ to the nearest obstacle. A block fits exactly when $s - 1 < d$, which for integers means $s \le d$. The largest size is therefore $d$ itself, and it is 0 when $x$ holds an obstacle.

**Follow-ups:**

1. **Why not an array indexed by coordinate?** The line has no bounds, and coordinates can be negative. A negative index in Python reads from the end of the list and gives a wrong answer without an error. If the coordinates were bounded and small, an array with an offset would work.
2. **When does the insert cost matter?** It matters when there are around 100,000 obstacles or more and many of them land near the front. I would first ask for the limits. I would then use the batch method if the list is known, or a balanced tree if it is not.
3. **What if all operations are known first?** I can rank the coordinates and use the Fenwick tree. A second option handles the operations backward. Placements then become removals, and a union-find structure can point from each removed obstacle to the next one that remains.
4. **What if obstacles can be removed?** The sorted list handles it with a delete. I would ask what should happen when the cell is already free. My version raises an error.
5. **What if a success builds the block?** The state becomes a set of disjoint intervals, as in V3. I must also ask whether two blocks may touch. I allow touching because they share no cell.
6. **What is the largest block that fits?** It is the distance to the nearest obstacle. In a sorted list, only the neighbors on the two sides of $x$ can be nearest, so one binary search answers it in $O(\log n)$.
7. **How does this extend to two dimensions?** A square block of size $s$ at $(x, y)$ is free when no obstacle has $\max(|x-x'|, |y-y'|) \le s-1$. For known operations, I can split them by time and count points in rectangles with a sweep and a Fenwick tree, in $O(m \log^2 m)$. For live operations, a k-d tree or a grid of buckets is practical, but its worst case is weaker.
8. **How would you test it?** I compare the code with the cell-by-cell brute force on small random inputs. I also test an obstacle on each end cell, an obstacle one cell outside each end, negative coordinates, size 1, and questions before the first obstacle.

**Pitfalls:**

- The block covers $2s-1$ cells. Using `size` cells, or reaching `size` cells to each side, is the common off-by-one error.
- The left search must use `bisect_left`. `bisect_right` skips an obstacle that sits exactly on the left end.
- The right end test must be `cells[index] > high`. Using `>=` lets an obstacle on the right end through.
- A question must not change the state in the base problem.
- Appending and sorting again for every obstacle repeats work that one insert avoids.
- An expression such as `x + size - 1` can overflow a 32-bit integer in C++ or Java. Use 64-bit integers there.

**How to say it in the interview:** The report places this question in an online assessment, so you may have no interviewer. Use these steps to plan alone, or say them aloud in a live round.

1. "Let me confirm the output first. A blocked question gives 0, and I return a list. Is that right?"
2. "The range has both ends included. Size 3 at 0 means -2 to 2, so the block covers $2s-1$ cells."
3. "Checking every cell depends on the size, which may be huge. I only need to know whether the first obstacle at or after the left end is past the right end."
4. "A sorted list with binary search answers each question in $O(\log n)$. The insert can shift $n$ elements, so let me ask about the limits."
5. "If the limits are large and I have the full list, I will rank the coordinates and count with a Fenwick tree. Every operation is then $O(\log n)$."
6. "I will trace obstacles at 3 and -2 with size 3 at 0. The first is just outside, and the second is on the left end and blocks it."
