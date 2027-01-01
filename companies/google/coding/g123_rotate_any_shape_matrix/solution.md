# g123 solution

The matrix has $m$ rows and $n$ columns, and $(r, c)$ is a cell with row and column counted from 0.

**Clarifying questions:**

- Is the turn clockwise as seen on the page, with row 0 at the top?
- Can the matrix be a rectangle? If so, may I return a new matrix?
- How is the matrix stored, as a list of rows or as one flat buffer?
- When you say in place, are a few temporary variables allowed?
- Can the matrix be empty?

**Brute force:** Make an empty $n$ by $m$ matrix and copy each cell $(r, c)$ to its new place $(c, m - 1 - r)$. This already takes $O(mn)$ time, and it works for every shape. Only its extra memory can be improved.

**Optimal approach:**

1. **Any shape, new matrix:** Output row $c$ is input column $c$, read from the bottom row to the top row. One list comprehension builds all rows.
2. **Square, in place:** Work in rings from the outside to the inside. In a square, four cells trade places in a closed loop. A cell on the top side goes to the right side, right goes to bottom, bottom goes to left, and left goes to top. Save the top value, move the other three, and write the saved value to the right side.

For ring $i$ of a square with side $n$, let `last` be $n - 1 - i$. The position $k$ along the side runs from $i$ up to but not including `last`, because the corner at `last` already belongs to the next side. There are $\lfloor n/2 \rfloor$ rings, and the center of an odd square stays where it is.

An easier version to remember uses two mirror flips. Transpose the square, which swaps $(r, c)$ with $(c, r)$ for every $c > r$, and then reverse each row. The value from $(r, c)$ ends at $(c, n - 1 - r)$. Both versions have the same time and space bounds.

**Why it is optimal:** A new matrix has $mn$ cells to write, so $\Omega(mn)$ time is needed. For the in-place square, let all values differ. A cell keeps its value only if $r = c$ and $2r = n - 1$, which is the center of an odd square. All other cells must be written, so at least $n^2 - 1$ writes are needed.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `rotated_clockwise` | $O(mn)$ | $O(mn)$ for the result |
| `rotate_square_in_place` | $O(n^2)$ | $O(1)$ |
| `rotate_flat_fast` | $O(mn)$ | $O(mn)$ flags, one byte each in the code |
| `rotate_flat_in_place` | at most $O((mn)^2)$, see below | $O(1)$ |
| `rotate_window_in_place` | $O(m + s^2)$ for window side $s$ | $O(1)$ |
| `rotated_quarter_turns`, `reflected` | $O(mn)$ | $O(mn)$ for the result |

The $O(m)$ part of the window function is the check that all rows have equal lengths.

**Variants:**

1. **A rectangle in one flat buffer:** The value at index $i n + j$ must go to index $j m + (m - 1 - i)$. Every index has one source and one target, so this map is a permutation, and a permutation splits into separate cycles. Carry one value, drop it at its target, pick up the value that was there, and continue until the cycle closes.

   For the source example with $m = 2$ and $n = 3$, the cycles are $0 \to 1 \to 3 \to 0$ and $2 \to 5 \to 4 \to 2$.

   The remaining problem is to move each cycle exactly once. Moving it twice would give wrong results.
   - **With flags:** Mark every index of a finished cycle and skip marked indexes. The time is $O(mn)$. A packed bit array needs $mn$ bits.
   - **Without flags:** Call the smallest index of a cycle its leader. From each index, walk along the cycle until you return to the start or meet a smaller index. Move the cycle only if you came back to the start. One walk visits at most $mn$ indexes, so the total is at most $O((mn)^2)$. The measured walks were much shorter. For all shapes up to 40 by 40, the largest average was about 9.8 steps per cell. A 300 by 400 matrix took about 7.7 steps, and a 997 by 1,000 matrix took about 14.8. I have no proof that every large shape stays this low.

**Follow-ups:**

1. **The 60-second explanation:** "In a square, the shape does not change, and every cycle has length four, except the center. I can write down the four positions with a formula, so constant memory is easy. In a rectangle, the row length itself changes from $n$ to $m$. A list of rows would need new row lists, so in place only makes sense for one flat buffer. There the turn is still a permutation, but its cycles have uneven lengths, and I must find out where each one starts. I can pay with one bit per cell for linear time, or walk each cycle again to find its leader with constant memory and more time. Both versions jump around in memory, which is hard on the cache. I would allocate the new matrix unless memory is the real limit." The source gives the same advice: explain the cycles, and do not spend the round on coding them.
2. **Any multiple of 90 degrees:** Reduce `turns` modulo 4. Then return a copy, turn clockwise, turn by 180 degrees, or turn counter-clockwise. For 180 degrees, reverse the order of the rows and reverse each row. Python gives 0 to 3 for a negative number too. C++ and Java can give a negative remainder, so add 4 there.
3. **Mirrors:** A vertical line reverses each row, and a horizontal line reverses the order of the rows. Both keep the shape and can run in place. The diagonal mirrors swap $m$ and $n$, so a rectangle has the same in-place problem as the turn. A clockwise turn equals the main diagonal mirror followed by the vertical mirror, and the tests check this.
4. **A window:** Use the same ring code with the offsets `top` and `left` added to every index. The square version is the window that covers the whole matrix, so both share one helper. If the interviewer wants a window of $h$ by $w$ with $h \ne w$, ask what should happen, because the turned window covers different cells.
5. **A very large matrix:** The simple loop reads down a column while it writes along a row, so it can miss the cache on most reads. Cut the matrix into small square blocks that fit in the cache, and turn block by block. For a matrix on disk, load one block at a time and write it to its final place. Different blocks do not depend on each other, so they can run in parallel.

**Pitfalls:**

- **Wrong loop end:** If $k$ also takes the value `last`, each corner moves twice and the ring is wrong.
- **Wrong source row:** The formula is $(c, m - 1 - r)$ with the number of rows $m$. Using $n$ works for every square test and fails on a rectangle, so test the 2 by 3 example.
- **Rebinding the name:** In Python, `matrix = rotated_clockwise(matrix)` inside a function does not change the caller's matrix.
- **Shared rows:** `[[0] * n] * m` holds the same row object $m$ times, so one write shows up in every row.
- **Transpose twice:** Start the inner loop of the transpose at $r + 1$. If it starts at 0, each pair is swapped twice and nothing changes.
- **Moving a cycle twice:** In the flat version, a second pass over a finished cycle moves its values one step too far.

**How to say it in the interview:**

1. "The cell at row $r$ and column $c$ goes to row $c$ and column $m - 1 - r$. I will check that on the 2 by 3 example."
2. "With a new matrix, this is a direct copy for any shape, in $mn$ time."
3. "For a square I can do it in place. Four cells trade places, so I go ring by ring and save one value."
4. "I stop one cell before the corner, because the corner belongs to the next side."
5. "A rectangle changes its row length, so I would allocate a new matrix. With a flat buffer I could follow the cycles of the index map, and I can explain that trade-off."
6. "I will test one row, one column, a 1 by 1, an even square and an odd square."

**Time plan:** The source advises writing the in-place square from memory in under 8 minutes. Use the time that is left for the rectangle explanation and the follow-ups.
