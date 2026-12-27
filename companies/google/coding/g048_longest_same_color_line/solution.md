# g048 solution: Longest same-color straight line in a grid

**Clarifying questions:**

- Which directions count? I will confirm horizontal, vertical and both diagonals.
- Is the grid always rectangular, and what should an empty grid return?
- Do lines wrap around the edges? I will assume they do not.
- Do you want only the length, or also the cells of the line?
- How large can the grid get, and does it fit in memory at once?

**Brute force:** Start at every cell and walk in each of the four directions while the color matches. Record the longest walk. Each walk can take up to $\max(R, C)$ steps, so the time is $O(R \cdot C \cdot \max(R, C))$ and the extra space is $O(1)$. This version is a good correctness reference for tests.

**Optimal approach:** Use a dynamic program with four values per cell. For each direction, `run[d][r][c]` is the length of the same-color run that ends at cell $(r, c)$ and arrives from direction $d$. The predecessor for horizontal is $(r, c-1)$, for vertical $(r-1, c)$, for down-right $(r-1, c-1)$, and for down-left $(r-1, c+1)$. If the predecessor exists and has the same color, the run is the predecessor's run plus one. Otherwise the run is 1. The answer is the maximum value over all cells and all four directions.

The key insight is that every straight line has one last cell in scan order. When the scan reaches that cell, its predecessor has already been processed, so the full length is known in constant time. Every predecessor lies in the current row or the row above, so the code keeps only the previous row of run lengths.

**Why it is optimal:** Any correct algorithm must read every cell. If it skips a cell, an adversary can change that cell's color so that it either completes or breaks a longest line, and the answer changes. That gives a lower bound of $\Omega(R \cdot C)$ time, which the DP matches. The DP also needs only $O(C)$ extra space, and a streaming algorithm cannot do much better, because a vertical or diagonal run in any column can continue in the next row.

**Complexity:** Time is $O(R \cdot C)$ with four constant-time checks per cell. Extra space is $O(C)$ when only the previous row is kept, or $O(R \cdot C)$ when the full tables are kept.

**Variants:**

- **Endpoints:** Keep the full run tables, or store the end cell and direction of the best run as you go. The start cell is `end - (length - 1) * (dr, dc)`. The code `longest_line_with_endpoints` does this. You can keep $O(C)$ space by saving only the best end cell, its direction and its length, because the start follows from those three values.
- **Per color or one color:** Keep a dictionary from color to its best run, and update it with every run value. For a single color, read one entry from that dictionary. The cost stays $O(R \cdot C)$ time.
- **Streaming rows:** The base DP already reads one row at a time and keeps only the previous row, so it runs unchanged on a generator. The code `longest_line_streaming` shows this.
- **Connected region:** This is a different problem. Use BFS or DFS, or union-find, to label same-color components. Count the cells in each component with 4 or 8 neighbors. The cost is $O(R \cdot C)$ time and space. The straight-line DP cannot answer it, because a region can turn.

**Follow-ups:**

1. **Space:** All predecessors sit in the current row or the previous row. Keep three arrays for the previous row (vertical, down-right, down-left) plus one running counter for horizontal. That uses $O(C)$ space.
2. **Coordinates and ties:** Track the end cell and direction of the best run. Update only on a strictly larger value, so the first line found in row-major order wins. State this rule out loud, because the interviewer may expect any valid line.
3. **Testing:** Compare the DP against the brute force on many small random grids with two or three colors. A small color count creates long runs and many ties. Add fixed cases for one row, one column, a checkerboard and a line on each diagonal.
4. **Empty grid:** Return 0 for no rows or for rows of length zero. Any non-empty grid returns at least 1.
5. **Region contrast:** In the example, the longest straight R line has 4 cells. The R cells form one 4-connected region of 9 cells, so the two questions give different answers on the same grid.

**Pitfalls:**

- A common bug is forgetting the down-left diagonal. Its predecessor is $(r-1, c+1)$, so the check must stay inside the right edge.
- Some candidates read index $c-1$ or $c+1$ without a bounds check. In Python, index $-1$ silently wraps to the last column and gives a wrong answer.
- Some code starts a run at 0 when a cell has no matching predecessor. Every cell starts a run of length 1.
- The code must not return 1 for an empty grid or crash on `grid[0]` when the grid has no rows.
- Reusing one list for both the previous row and the current row overwrites values that are still needed.

**How to say it in the interview:**

1. Restate the problem and confirm the four directions, no wraparound, and 0 for an empty grid.
2. Describe the brute force scan from every cell, give its $O(R \cdot C \cdot \max(R, C))$ cost, and say you will use it to test.
3. Explain that each line ends at one cell, so a run in each direction extends its predecessor's run by one when colors match.
4. Write the four-direction DP, then cut space to $O(C)$ by keeping only the previous row.
5. Walk the example to show the diagonal of four R cells, and run edge cases for one row, one column and an empty grid.
6. Offer the extensions: endpoints, per-color answers, streaming, and why a connected-region search needs BFS.

**Note on the reference example:** The source example gives 4, and the code agrees. The line is the main diagonal from (0, 0) to (3, 3).
