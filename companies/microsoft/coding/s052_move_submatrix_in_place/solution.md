# s052 solution: Move a sub-matrix to a new position in place

The source gives only a short summary. The choices for its open points are in the Assumptions list of question.md.

**Clarifying questions:**

- What should the vacated cells hold? I assume a fill value of 0.
- Can the target go outside the matrix? I assume that this is an error, and I offer clipping as a variant.
- Does in place mean constant extra memory, or is a buffer of one row acceptable? I aim for constant extra memory.
- Are the coordinates a corner with a size, or two inclusive corners? I use a corner with a height and a width.

**Brute force:** Copy the block into a temporary matrix, write `fill` over the old block, and then write the temporary matrix at the new position. For a block of $h$ rows and $w$ columns, this takes $O(hw)$ time and $O(hw)$ extra memory. It handles overlap correctly, but the buffer breaks the in-place rule. The tests use this method as the reference.

**Optimal approach:** Choose the copy order so that the buffer is not needed.

Let $d = (d_r, d_c)$ be the move, so the cell $p$ goes to $p + d$. A copy destroys the old value at $p + d$. That matters only when $p + d$ is also in the old block, because its value must still move. So the cell $p + d$ has to be read before $p$ is copied.

The scan gets this order by starting on the side that the block moves toward.

1. If the block moves down, visit its rows from bottom to top. Otherwise visit them from top to bottom.
2. If the block moves right, visit the columns from right to left. Otherwise visit them from left to right.
3. Copy each cell to its new place.
4. Visit the old block once more, and write `fill` into each cell that the new rectangle does not cover.

The column order matters only when $d_r = 0$. With a vertical move, the source row and the target row are different rows. Setting both orders by sign is simple and correct in every case.

This is the two-dimensional form of what `memmove` does for overlapping memory.

**Why it is optimal:** Suppose that the move is not zero. Every one of the $hw$ source values can appear in the output at a new place. If an algorithm skips reading one of them, then a change to that value changes the required output but not the algorithm's output. So any correct algorithm reads $hw$ cells in the worst case, and it needs $\Omega(hw)$ time. The approach takes $O(hw)$ time for the move, and its extra memory is constant.

**Complexity:** The move takes $O(hw)$ time and $O(1)$ extra memory. The check for equal row lengths adds $O(R)$ time for $R$ rows, and you can drop it when the shape is guaranteed. The number of vacated cells is $hw - \max(0, h - |d_r|) \cdot \max(0, w - |d_c|)$.

**Variants:**

1. **Copy:** Run the same ordered copy and skip the fill step. The time is $O(hw)$ and the extra memory is $O(1)$.
2. **Target partly outside:** Keep only the source cells whose destination exists. The rows run from $\max(top, -d_r)$ up to, but not including, $\min(top + h, R - d_r)$, and the columns follow the same rule. Copy that smaller block in the safe order. Then fill the old cells that the full new rectangle does not cover. The cost stays the same.
3. **Lose nothing:** Start at a vacated cell $p$ and follow $p, p + d, p + 2d, \dots$ until the chain leaves the old block. Carry the value along, so each cell takes the value of the cell before it. The last cell of the chain is a covered cell outside the old block, and its value goes back to $p$. Every old cell is on exactly one chain, so the total time is $O(hw)$ and the extra memory is $O(1)$. When the positions do not overlap, each chain has two cells, and the method is a plain swap.

**Follow-ups:**

1. **Proof that no value is lost:** Take a cell $p$ whose target $p + d$ is also in the old block. If $d_r > 0$, the row of $p + d$ is lower, and the scan visits lower rows first. If $d_r < 0$, the row is higher, and the scan visits higher rows first. If $d_r = 0$, both cells are in one row, and the column order gives the same argument. In each case, $p + d$ was read before $p$ is written there. The fill step runs after all the copies, and it writes only to cells outside the new rectangle.
2. **Flat array in C or C++:** The cell $(r, c)$ is at index $r \cdot C + c$ for $C$ columns. I keep the row order rule and call `memmove` once per row with $w$ elements, which handles overlap inside a row. For cells that are plain data, `memmove` can use wide vector instructions. `memcpy` is not allowed when the ranges overlap. For C++ objects with their own copy logic, I use `std::move` or `std::move_backward`, chosen by direction. Scanning along rows also uses the cache well. In Python, the slice assignment `target[a:b] = source[x:y]` is faster than a loop, but it builds a temporary list of $w$ items.
3. **Several threads:** If the positions do not overlap, all rows can be copied in parallel. If $d_r = 0$, each row is independent, so rows can still run in parallel. If $d_r \ne 0$, row $r$ must wait only for row $r + d_r$. The rows therefore split into at most $|d_r|$ independent chains by their remainder modulo $|d_r|$, and each chain runs in order on one thread. The fill step starts after the copies finish.
4. **Data on disk:** I use the same row order, and I read and write one row segment at a time, or a batch of rows that fits in memory. A batch is read fully before it is written, and the batches follow the same direction rule. If the file is stored in tiles, I move tile by tile to reduce seeks. A crash in the middle leaves a half-moved block, so I would write a log of the old data first, or write a new file and swap it in.
5. **Many drags:** I keep the block as a separate layer with an offset. A drag only changes the offset, which takes $O(1)$ time. A read checks the layer first and then the matrix below it. When the user drops the block, I write it into the matrix once. This needs memory for the layer, but the cells under the block survive the drag.

**Pitfalls:**

- A scan in one fixed order works for some directions and corrupts others. Test all eight directions with overlap.
- Clearing the whole old block after the copy erases the part of the new block that overlaps it.
- Clearing the old block before the copy erases values that still have to move.
- Python accepts negative indices, so a bad corner edits the wrong cells without an error. Check the bounds first.
- Check everything before the first write, so that an error leaves the matrix unchanged.
- A matrix built as `[[0] * n] * m` has one shared row list, and no in-place edit can be correct on it.

**How to say it in the interview:**

1. "I will first confirm what the vacated cells hold, and whether the target must fit inside the matrix."
2. "The simple method copies the block to a buffer. It is correct, but it uses memory equal to the block."
3. "The only danger is overwriting a cell that I have not read yet. So I start from the side that the block moves toward."
4. "Moving down means that I go from the bottom row up. Moving right means that I go from the right column to the left."
5. "Then I fill the old cells that are outside the new rectangle. The time is proportional to the block area, and the extra memory is constant."
6. "I will test an overlap in every direction, a move within one row, a zero move and a block at the border."
