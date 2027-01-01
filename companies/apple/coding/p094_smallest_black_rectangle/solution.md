# Solution p094: Smallest rectangle around the black pixels (LC 302)

**Clarifying questions:**

- Is there exactly one connected region? The fast method depends on it.
- Do diagonal steps connect cells? The answer does not change the method, because the projections stay unbroken in both cases.
- Is the known cell always black? If so, I can use it as the inner end of every search.
- Is the grid in memory, with cheap access to any cell?

**Brute force:** Read every cell and keep the smallest and largest row and column of a black cell. This takes $O(mn)$ time and $O(1)$ memory. A search from the known cell reads only the region and its border, but the region can fill the grid.

**Optimal approach:** Call a column black if it holds at least one black cell. The black columns form one unbroken run. To see this, take a path of black cells from the leftmost black column to the rightmost one. Each step changes the column by at most one, so the path visits every column between them. The same argument works for rows.

The known column lies inside this run. Going left from it, the columns are black up to the edge and white after it. That order allows a binary search.

1. Search columns `0` to `col` for the first black column. This is the left edge.
2. Search columns `col + 1` to `n` for the first white column. This is one past the right edge.
3. Do the same on rows for the top and bottom edges.
4. Return `(bottom - top) * (right - left)`.

**Complexity:** One column test reads up to $m$ cells, and one row test reads up to $n$ cells. The total time is $O(m \log n + n \log m)$, with $O(1)$ extra memory. The saving is smaller on a long grid with two rows, because the single row test can already read $n$ cells, which is half of the grid. The tests on a grid of 2000 by 2000 check that the code reads less than 3 percent of the cells.

**Variants:**

- **Concurrent image (mine):** `LiveImage` keeps the number of black cells in each row and each column. A lock protects these counts. Painting a cell can only push an edge outward, so it costs $O(1)$. Erasing a cell can empty an edge row or column, and then the edge moves inward to the next one that is not empty. That costs $O(m + n)$ in the worst case.
- **Reads in that class:** The writer builds the new box as one tuple and then replaces a single reference. A reader takes that reference without the lock, so it never sees two edges from different moments. Readers do not block writers. In a language without this guarantee, use an atomic reference or a volatile field.

**Follow-ups:** All three are mine, because the report gives none.

1. **What if there are two regions?** The black columns can then have a gap, and the binary search may stop at the gap. The result can be too small. I would use the full scan, or run the search once per region with one known cell each.
2. **What if no black cell is given?** Finding the first black cell can require reading every cell, because a single black cell can be anywhere. The worst case is then $O(mn)$, and the simple scan is the right answer.
3. **What if the image is on disk by rows?** A row test is one sequential read. A column test touches $m$ different rows, so it needs up to $m$ separate reads. I could store a second copy by columns, or keep a small summary with one bit per row and per column.

**Pitfalls:**

- The two searches on an axis look for opposite things. The first looks for black and the second looks for white.
- Starting the second search at `col` is also correct, but starting it at `0` is wrong, because column 0 may be white.
- The right and bottom edges are exclusive, so no `+ 1` is needed in the area.
- Python accepts negative indexes, so a position of `-1` must be rejected by hand.
- A recursive flood fill fails on a large region, because Python stops at about 1000 nested calls.

**How to say it in the interview:**

1. "I can scan every cell in O(mn). I will use that as my check."
2. "The region is connected, so the columns that contain black form one unbroken run, and the known cell is inside it."
3. "So I binary search each of the four edges. A test on a column reads m cells, and a test on a row reads n cells."
4. "I will write one search helper that takes the test as a function, so the four calls stay short."
5. "If the input may have several regions, this method is not safe, and I would return to the scan."
