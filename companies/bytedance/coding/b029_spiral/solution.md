# b029: Clockwise spiral read of a matrix with memory limits, solution

**Clarifying questions:**

- Can the matrix be empty, or can the rows be empty? I return an empty list in both cases.
- Do all rows have the same length? I assume that they do, and I raise `ValueError` when they do not.
- Can the matrix have more rows than columns, or only one row or one column? I assume that any shape is possible.
- Does the output count as extra space? The report says that it does not.
- May I change the input, even if I restore it later? I assume that I may not, which also satisfies the second follow-up.

**Brute force:** Walk one cell at a time and keep a `visited` array of the same shape. When the next cell is outside the matrix or already visited, turn right. The time is $O(mn)$ and the extra space is $O(mn)$. This matches the first answer in the report, which used DFS with a `visited` array. `spiral_order_visited` uses a loop, because a recursive walk has a call depth of $mn$. Python's default recursion limit is 1000, so a recursive version already fails on a $32 \times 32$ matrix.

**Optimal approach:** The key insight is that the unread cells form a rectangle each time a side is finished. A rectangle needs only four numbers, so `top`, `bottom`, `left` and `right` replace the whole `visited` array.

The invariant is that the unread cells are exactly the rows `top..bottom` and the columns `left..right`. Each pass of the loop does four things:

1. Read the top row from left to right, and then add 1 to `top`.
2. Read the right column from top to bottom, and then subtract 1 from `right`.
3. If `top <= bottom`, read the bottom row from right to left, and then subtract 1 from `bottom`.
4. If `left <= right`, read the left column from bottom to top, and then add 1 to `left`.

Steps 3 and 4 need their own checks. The loop condition was tested before steps 1 and 2, and those steps may have used the last row or the last column.

This is the trace of the $3 \times 4$ example. The boundaries are shown after each step.

| Pass | Step | Values read | `top` | `bottom` | `left` | `right` |
|---|---|---|---|---|---|---|
| 1 | top row | 1, 2, 3, 4 | 1 | 2 | 0 | 3 |
| 1 | right column | 8, 12 | 1 | 2 | 0 | 2 |
| 1 | bottom row | 11, 10, 9 | 1 | 1 | 0 | 2 |
| 1 | left column | 5 | 1 | 1 | 1 | 2 |
| 2 | top row | 6, 7 | 2 | 1 | 1 | 2 |
| 2 | right column | none | 2 | 1 | 1 | 1 |
| 2 | bottom row | skipped, because `top > bottom` | 2 | 1 | 1 | 1 |
| 2 | left column | none, because the row range is empty | 2 | 1 | 2 | 1 |

**Why it is optimal:** The output holds $mn$ values, and writing each value takes at least one step. The time is therefore $\Omega(mn)$, and the solution matches this bound. The extra space is a fixed number of integers, so no method can improve it by more than a constant factor.

The method is also correct. Each side removes one full row or one full column from the unread rectangle, and it reads exactly the cells of that row or column. No cell is read twice, and the loop ends only when the rectangle is empty.

**Complexity:** The time is $O(mn)$. The extra space is $O(1)$ besides the output. The shape check adds $O(m)$ time and no growing storage.

**Variants:** The source reports none, so these four are practice additions.

- **Layer offsets:** Ring number $t$ has its corners at row $t$, row $m-1-t$, column $t$ and column $n-1-t$. There are $\lceil \min(m,n)/2 \rceil$ rings. In a normal ring, each side stops one cell before its corner, so the four sides have $w-1$, $h-1$, $w-1$ and $h-1$ cells for a ring of height $h$ and width $w$. A ring with one row or one column is a separate case. The cost is $O(mn)$ time and $O(1)$ extra space, because only the offset is stored.
- **Lazy positions:** The straight legs of the walk have lengths $n, m-1, n-1, m-2, n-2, \dots$. After each leg, the block loses one row or one column, and the next leg is as long as the side that it will read. The next leg has length zero exactly when the block is empty, so this version needs no extra boundary check. The generator stores two leg lengths, one position and one direction.
- **Random access:** The block inside the first $t$ rings has $(m-2t)(n-2t)$ cells, so ring $t$ starts at index $mn-(m-2t)(n-2t)$. This start grows with $t$, so a binary search finds the ring in $O(\log \min(m,n))$ time. The rest is a subtraction for each side. For the reverse task, the ring of a cell is its smallest distance to a wall, $\min(r, c, m-1-r, n-1-c)$, and the answer takes $O(1)$ time.
- **Other walks:** The counter-clockwise walk is the clockwise walk of the transposed matrix. I walk positions for swapped dimensions and swap each pair, so I never build the transposed matrix. To rebuild a matrix, I walk the same positions and write the values.

**Follow-ups:** The source reports the first two. The last three are prepared answers to likely questions.

1. **How do you remove the `visited` array?** The visited cells always surround a rectangle of unread cells. Four integers describe that rectangle, so the array holds no information that I need. I keep the four boundaries and move one inward after each side.
2. **What if the input must stay unchanged?** The boundary method only reads the matrix, so it already meets this rule. A marker value would break the rule, and it could also equal a real value. Restoring the cells afterwards still needs the old values, and another thread could see the markers in the meantime.
3. **Why can the last two sides repeat cells?** After the top and right sides, the block may have no rows or no columns left. For a $1 \times 2$ matrix, a bottom pass without the check reads the first cell again. For a $3 \times 1$ matrix, a left pass without the check reads the middle cell again. A $2 \times 1$ matrix does not show the second bug, so I test three rows.
4. **What if the matrix is on disk row by row?** The top and bottom sides are sequential reads, but each cell of a left or right side sits in a different row and may cost one disk read. I prefer to scan the file once in row order. For each cell I compute its spiral index in $O(1)$ time with the formula from variant 3. Then I write the value to that slot, or I run an external sort on `(index, value)` pairs when random writes are slow.
5. **How do you use several threads?** The start index of every ring is known in advance. I allocate the output of size $mn$, and each thread copies some rings into their own slices. The slices do not overlap, so no lock is needed. Outer rings are larger, so I balance the threads by cell count. Memory speed may limit the gain, so I would measure it first.

**Pitfalls:**

- Leaving out `if top <= bottom` or `if left <= right` repeats cells when one row or one column is left.
- Moving a boundary at the wrong time reads a corner twice. Move it right after its side is read.
- In the layer method, the four short sides read nothing when the ring is a single cell, because each side stops one cell early. The single-row case must catch this ring.
- `len(matrix[0])` fails on a matrix with no rows, so handle that case first.
- Unsigned integers in C++ are risky here. When `bottom` is 0, subtracting 1 gives a very large number, so use signed integers.
- `result.extend(matrix[top][left:right + 1])` is short, but the slice makes a temporary list of up to $n$ values. Use an index loop when the interviewer asks for strict $O(1)$ extra space.

**How to say it in the interview:**

1. "I will confirm the edge cases first: an empty matrix, a single row, a single column, and whether the output counts as extra space."
2. "A simple version walks and turns right at a wall or a visited cell. It costs $O(mn)$ time and $O(mn)$ extra space for the visited array."
3. "The unread cells are always a rectangle, so four boundaries can replace that array. This gives $O(1)$ extra space, and I never write to the input."
4. "I read the top, right, bottom and left sides, and I move one boundary inward after each side. I check the boundaries again before the bottom and the left side, because one row or one column may be all that was left."
5. "I will trace a $3 \times 4$ matrix by hand, and then $1 \times n$, $m \times 1$ and $1 \times 1$."
6. "The time is $O(mn)$, which is needed just to write the output. I can also write the version with one offset per ring if you want a second method."
