# s045: Spiral matrix traversal, counterclockwise and fill follow-ups, solution

**Clarifying questions:**

- Can the matrix be empty, or can the rows be empty? I return an empty list in both cases.
- Do all rows have the same length? The problem says that the matrix is rectangular, so I raise `ValueError` when they do not.
- Where does the counterclockwise walk start? I assume the top-left cell and the left column first. The top-right cell is the other natural start.
- Which values does the fill use, and in which direction? I assume `1` to `n * n`, clockwise from the top-left cell.

**Brute force:** Walk one cell at a time and keep a `visited` array of the same shape. When the next cell is outside the matrix or already visited, turn right. The time is $O(mn)$ and the extra space is $O(mn)$. Use a loop here, because a recursive walk has a call depth of $mn$ and Python's default recursion limit is 1000.

**Optimal approach:** The key insight is that the unread cells form a rectangle each time a side is finished. A rectangle needs only four numbers, so `top`, `bottom`, `left` and `right` replace the whole `visited` array.

The invariant is that the unread cells are exactly the rows `top..bottom` and the columns `left..right`. The loop runs while `top <= bottom` and `left <= right`, and each pass does four things:

1. Read the top row from left to right, and then add 1 to `top`.
2. Read the right column from top to bottom, and then subtract 1 from `right`.
3. If `top <= bottom`, read the bottom row from right to left, and then subtract 1 from `bottom`.
4. If `left <= right`, read the left column from bottom to top, and then add 1 to `left`.

Steps 3 and 4 need their own checks. The loop condition was tested before steps 1 and 2, and those steps may have used the last row or the last column.

This is the trace of the $3 \times 3$ example. The boundaries are shown after each step.

| Pass | Step | Values read | `top` | `bottom` | `left` | `right` |
|---|---|---|---|---|---|---|
| 1 | top row | 1, 2, 3 | 1 | 2 | 0 | 2 |
| 1 | right column | 6, 9 | 1 | 2 | 0 | 1 |
| 1 | bottom row | 8, 7 | 1 | 1 | 0 | 1 |
| 1 | left column | 4 | 1 | 1 | 1 | 1 |
| 2 | top row | 5 | 2 | 1 | 1 | 1 |
| 2 | right column | none, because the row range is empty | 2 | 1 | 1 | 0 |
| 2 | bottom row | skipped, because `top > bottom` | 2 | 1 | 1 | 0 |
| 2 | left column | skipped, because `left > right` | 2 | 1 | 1 | 0 |

**Why it is optimal:** The output holds $mn$ values, and writing each value takes at least one step. The time is therefore $\Omega(mn)$, and the solution matches this bound. The extra space is a fixed number of integers, so no method can improve it by more than a constant factor.

The method is also correct. Each side reads exactly one full row or column of the unread rectangle and then removes it. No cell is read twice, and the loop ends only when the rectangle is empty.

**Complexity:** The time is $O(mn)$ for a read and $O(n^2)$ for a fill. The extra space is $O(1)$ besides the output. The shape check adds $O(m)$ time.

**Variants:** The source reports none, so these three are practice additions.

- **Top-right start:** This walk is the clockwise walk seen in a mirror. I take the clockwise positions and replace column $c$ with $n - 1 - c$. The cost is $O(mn)$ time and $O(1)$ extra space.
- **Lazy positions:** The straight legs of the walk have lengths $n, m-1, n-1, m-2, n-2, \dots$. After each leg, the block loses one row or one column, and the next leg is as long as the side that it will read. The next leg has length zero exactly when the block is empty, so this version needs no extra boundary check. The generator stores two leg lengths, one position and one direction.
- **Rebuild a rectangle:** I walk the clockwise positions of an $m \times n$ matrix and write the values in order. This is the fill follow-up for any shape and any values.

**Follow-ups:** The source reports the first two, and the third comes from its preparation advice.

1. **How do you walk counterclockwise?** I keep the four boundaries and change the order of the sides to left column, bottom row, right column, top row. The two checks swap places too. The right column now needs `left <= right`, and the top row needs `top <= bottom`. This walk also equals the clockwise walk of the transposed matrix, which gives me an independent test.
2. **How do you fill an $n \times n$ matrix?** I use the clockwise loop unchanged, but I write a counter into each cell and add 1 to it. The time is $O(n^2)$, which is needed because every cell must be written. The rows must be separate lists, so I avoid `[[0] * n] * n`.
3. **Where can duplicates occur?** Corners and the last row or column are the two risky places, and the square fill avoids the second one.
   - **Corners:** A corner belongs to two sides. Moving a boundary right after its side is read gives each corner to one side only.
   - **The last row or column:** Without the bottom check, the $1 \times 2$ matrix `[[1, 2]]` gives `[1, 2, 1]`. Without the left check, the $3 \times 1$ matrix `[[1], [2], [3]]` gives `[1, 2, 3, 2]`. A $2 \times 1$ matrix does not show the second bug, so I test at least three rows.
   - **The square fill:** The two checks are redundant here. A square block of side 1 becomes empty in both directions after the top and right sides, so the later ranges are empty. A block of side 2 or more still has a row and a column left at each check. I keep the checks, because a rectangular fill would overwrite cells without them.
4. **How much extra space do you use?** I use four integers for a read, and one more for the fill counter. That is $O(1)$ besides the output.
5. **How do you test without expected lists?** I use a different brute force that removes the top row, turns the rest a quarter turn left, and repeats. I compare it with the clockwise code on every shape up to $8 \times 8$ and on random matrices. For the counterclockwise code, I run it on the transposed matrix. For the fill, I read the result back and expect $1, 2, \dots, n^2$.

**Pitfalls:**

- Leaving out the check before the third or the fourth side repeats values when one row or one column is left.
- Copying the clockwise checks into the counterclockwise code without swapping them brings the same bug back.
- A test on a $3 \times 3$ matrix alone does not find a missing check, because every block is square. The $1 \times 5$ and $5 \times 1$ cases find it.
- `len(matrix[0])` fails on a matrix with no rows, so handle that case first.
- Unsigned integers in C++ are risky here. When `bottom` is 0, subtracting 1 gives a very large number, so use signed integers.
- `[[0] * n] * n` repeats one row object `n` times, so each write changes every row.

**How to say it in the interview:**

1. "I will confirm the edge cases first: an empty matrix, a single row, a single column, and whether the shape is rectangular."
2. "A simple version walks and turns right at a wall or a visited cell. It costs $O(mn)$ time and $O(mn)$ extra space."
3. "The unread cells are a rectangle after every side, so four boundaries can replace the visited array. I read one side and then move its boundary inward."
4. "I check the boundaries again before the bottom and the left side, because the last row or column may already be used. I will trace $1 \times 5$, $5 \times 1$ and $3 \times 3$ to show it."
5. "For counterclockwise I change the order of the sides and swap the two checks. I will confirm the start corner with you before I write it."
6. "For the fill I keep the same loop and write a counter where I used to read. All versions take time proportional to the number of cells, and they use constant extra space besides the output."
