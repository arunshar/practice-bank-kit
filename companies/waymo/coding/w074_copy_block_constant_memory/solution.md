# w074: Solution

Below, $h$ and $w$ are the height and width of the block, and $R$ is the number of rows of the array.

**Clarifying questions:**

- May the source and the target overlap? The answer decides whether the order of the copy matters.
- Is a buffer for one row acceptable, or must the extra memory be constant?
- What should happen when a block reaches outside the array: an error, or clipping?
- Must the old cells keep their values, or do I clear them?
- Can a row object appear twice in the array?

**Brute force:** Copy the source block into a temporary array, and then write it to the target. This takes $O(hw)$ time and $O(hw)$ extra memory. It is correct for every overlap, but it breaks the memory rule. The tests use this method as the reference.

**Optimal approach:** Choose the order of the copy so that no buffer is needed.

Let $d = (dr - r0,\ dc - c0)$ be the offset. The value of cell $p$ goes to $p + d$, and the old value at $p + d$ is lost. That only matters when $p + d$ is also a source cell. So the cell $p + d$ must be read before $p$ is copied.

Use reading order, which goes row by row from the top and from left to right inside a row.

1. If the target corner comes later in reading order than the source corner, then $p + d$ comes later than $p$ for every cell. Start at the last cell of the block and go backward.
2. Otherwise start at the first cell and go forward.

In Python the test is the tuple comparison `(dr, dc) > (r0, c0)`. The source gives the rule in four parts. It picks the row direction from the sign of $dr - r0$ and the column direction from the sign of $dc - c0$. That rule is also correct. The column direction only matters when $dr = r0$, because otherwise each row is copied into a different row. So one comparison is enough.

**Why it is optimal:** Suppose that the offset is not zero. Each of the $hw$ source values must appear in the target. If a method never reads one of them, then changing that value changes the required result, and the method cannot notice. So every correct method needs $\Omega(hw)$ time. The ordered copy uses $O(hw)$ time and constant extra memory.

**Complexity:** The copy takes $O(hw)$ time and $O(1)$ extra memory. The check that all rows have equal length adds $O(R)$ time. You can drop this check when the shape is guaranteed.

**Variants:**

1. **One dimension first:** Go backward when `target > start`, and forward otherwise. The cost is $O(\text{length})$ time and $O(1)$ extra memory. The 2-D case is the same idea in reading order.
2. **Blocks partly outside:** Row $i$ of the block is usable when $r0 + i$ and $dr + i$ are both valid rows. So $i$ runs from $\max(0, -r0, -dr)$ up to, but not including, $\min(h, R - r0, R - dr)$. Columns follow the same rule. Copy the smaller block with the same offset. The time is $O(R)$ for the shape check plus the number of copied cells.
3. **Flat array:** Every cell moves by the same index offset, $(dr - r0) \cdot cols + (dc - c0)$. Go backward when the offset is positive. This is the one-dimensional rule again. The cost is $O(hw)$ time and $O(1)$ extra memory, because no row lengths need a check.
4. **Move:** Copy first. Then visit the old block once more and write `fill` into each cell that is outside the new block. The cost stays $O(R + hw)$ time and $O(1)$ extra memory.
5. **Move and lose nothing:** Start at an old cell $p$ that the new block does not cover. Follow $p, p + d, p + 2d, \dots$ until you leave the old block, and carry the displaced value along. The last displaced value goes back to $p$. Every old cell is on exactly one such walk. Each walk has one more cell than the old cells on it, so the total time is $O(R + hw)$ and the extra memory is $O(1)$.

**Follow-ups:**

1. *Standard library function.* It is `memmove` in C. It gives the right result when the two ranges overlap. Its close relative `memcpy` has undefined behavior for overlapping ranges. The source says that the interviewer wants to hear this name, because it shows that you recognize the pattern.
2. *Proof for every direction.* Take a source cell $p$ whose target $p + d$ is also a source cell. If $d$ points later in reading order, the backward scan reads $p + d$ before it writes there from $p$. If $d$ points earlier, the forward scan does the same. If $d = 0$, each cell is copied onto itself. One test records every read and write for 16 target positions and checks this order cell by cell.
3. *Fast copy in C or C++.* Keep the row order rule and call `memmove` once per row. It handles overlap inside a row and can use wide vector instructions for plain data. For C++ objects with their own copy logic, use `std::copy` or `std::copy_backward`, chosen by direction. Going along rows also uses the cache well, because neighboring cells share a cache line.
4. *Several threads.* If the blocks do not overlap, all rows can be copied in parallel. If they overlap and $dr = r0$, each row depends only on itself, so the rows are still independent. Otherwise let $s = dr - r0$. The copy of row $r$ overwrites row $r + s$, so row $r + s$ must be copied first if it belongs to the source. The rows then form at most $|s|$ separate chains, one for each remainder of the row number modulo $|s|$. Each chain runs in order on one thread.
5. *Array on disk.* Use the same row order with a batch of rows that fits in memory. Read a batch fully before you write it. A crash in the middle leaves a half-copied block, so log the old target rows first, or write a new file and swap it in.

**Preparation notes from the source:**

- Write the one-dimensional version first. The 2-D version is two nested loops with a direction.
- Draw the four sign cases of the offset on paper, and label the order that each one needs.
- Prepare a small test that copies a block onto a shifted position of itself and checks every cell.

**Pitfalls:**

- One fixed order works for some directions and destroys values in others. Test all eight directions with overlap.
- A Python slice such as `row[a:b] = row[x:y]` builds a temporary list of $w$ items, which breaks the memory rule.
- The choice must also handle $dr = r0$. A test on $dr > r0$ alone fails for a move to the right within one row.
- Python accepts negative indexes, so a bad corner edits the wrong cells without an error. Check the bounds first.
- Finish all checks before the first write, so that an error leaves the array unchanged.
- An array built as `[[0] * n] * m` has one shared row list, and the code does not detect it.

**How to say it in the interview:**

1. "May the blocks overlap, and is a one-row buffer allowed? I will assume overlap and strictly constant memory."
2. "The only danger is to overwrite a source cell that I have not read yet. This is the problem that `memmove` solves."
3. "If the target corner comes later in reading order, I copy from the last cell backward. Otherwise I copy from the first cell forward."
4. "This works because every cell moves by the same offset, so the cell that I overwrite was already read."
5. "The time is the area of the block, which is needed just to read it. The extra memory is constant."
6. "I will test all eight directions, a shift within one row, a zero shift and a block at the border."
