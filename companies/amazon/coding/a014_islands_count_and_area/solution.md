# a014 solution: Number of islands with area and streaming follow-ups

The source sketches a stack-based search for the count, and it names row labels with union-find for the stream. The code, the proofs and the extra tests are my own work. Let $m$ be the number of rows and $n$ the number of columns.

**Clarifying questions:**

1. Do corner touches connect land, or only up, down, left and right?
2. Are the cells characters or integers, and are all rows the same length?
3. May I change the grid to mark visited cells?
4. Can the grid be empty, and what is the largest area when there is no land?
5. For the stream, is the row width fixed and known at the start?
6. For the stream, do you want the answer after every row or only at the end? Can the stream stop in the middle of an island?

**Brute force:** Give every land cell its own label. Then sweep the whole grid again and again, and copy the smaller label between neighbors until nothing changes. The number of distinct labels is the answer. A label moves at least one step per sweep, so a long winding island can need $O(mn)$ sweeps. The time is $O(m^2n^2)$ and the space is $O(mn)$.

**Optimal approach:** Scan the cells in order. When the scan meets land that no earlier search reached, add one to the count and search the whole island from that cell. The search marks each cell it reaches.

The key insight is that one search reaches exactly one full island. Later cells of that island are already marked, so the scan skips them. The count therefore goes up once per island.

1. Keep a `seen` table, so the input stays unchanged.
2. Mark a cell when it goes onto the stack. If you mark it when it comes off, the same cell can enter the stack several times.
3. Count the cells that come off the stack. That number is the area of the island, so the largest area needs no second pass.

On Example 1, the searches start at row 0 column 0, row 2 column 2 and row 3 column 3. Their areas are 4, 1 and 2, so the result is `(3, 4)`.

**Why it is optimal:** A correct deterministic algorithm must read every cell of an all-water grid, where the count is 0. Suppose that it skips one cell. That cell could be land, and the count would then be 1. The algorithm would see the same data in both cases and give the same output, so it would be wrong on one of them. This gives a lower bound of $\Omega(mn)$ time, and the search matches it.

**Complexity:** The time is $O(mn)$, because each cell enters the stack at most once and has at most four neighbors. The space is $O(mn)$ for the `seen` table and the stack.

**Variants:**

1. **Largest area:** `largest_island_area` returns the second value of the same search. The time and space do not change.
2. **Count and area together:** `count_and_largest_area` holds the search, and the other two functions call it.
3. **Rows as a stream:** `IslandStream` keeps the island number of each column in the last row, the area of each of those islands, the total count and the largest area. Follow-up 2 explains the update. One row costs $O(n\,\alpha(n))$ time, where $\alpha$ is the inverse Ackermann function and is at most 4 for any realistic size. The space is $O(n)$ numbers.
4. **Text input:** `count_islands_from_text` checks the sizes and the rows, and then calls the base function.

**Follow-ups:**

1. **Area without a second pass:** Count each cell as it comes off the stack, and compare the total with the best area when the search ends. The answer starts at 0, which covers a map with no land.
2. **Stream of rows:** A new row can touch only the row directly above it. Older rows matter only through one fact, which is whether two cells in the last row belong to the same island. So I keep one label per column and drop everything else. For each new row:
   - Each run of land in the row starts as a new island, so the count goes up by one per run.
   - If a land cell has land above it, I join the two islands with union-find. When they were different islands, the count goes down by one and the areas add up. When they were already the same island, nothing changes. A ring that closes needs this check.
   - I then renumber the islands that touch the new row, starting from 0, and forget the others. A forgotten island can never grow again, and its area is already in the running maximum. Without this step, the union-find table would grow with the number of rows.

   On Example 3, the first two rows have two runs each. The second row adds 2 and joins twice, so the count stays 2. The last row adds 1 and joins twice, so the count becomes $2 + 1 - 2 = 1$. The area becomes $2 + 2 + 3 = 7$.
3. **Changing the grid:** If the interviewer allows it, I overwrite reached land with `0` and drop the `seen` table. The stack can still use $O(mn)$ space in the worst case. The caller loses the map, so I ask first. In Python the rows must be lists for this, because strings cannot change. If I may not change the grid, I keep the `seen` table.
4. **Stream that ends in the middle of an island:** Nothing changes in this design. The count and the area are correct after every row, so no closing step exists. The question matters for designs that count an island only when it is finished. Those designs need one more step at the end for the islands that still touch the last row.
5. **Loop and recursion:** The recursive version below is short, but its depth can equal the size of the island. A $300 \times 300$ map that is all land has 90,000 cells, and Python's default limit is 1000 frames. I ran this code under Python 3.14. It gave the right answer on Example 1 and on an all-land $30 \times 30$ map, and it raised `RecursionError` on an all-land $40 \times 40$ map. Raising the limit is risky, so I use an explicit stack. A breadth-first version replaces the stack with a `collections.deque` and calls `popleft()` where the code calls `pop()`.

   ```python
   def count_recursive(grid):
       rows, cols = len(grid), len(grid[0])
       seen = set()

       def sink(r, c):
           if not (0 <= r < rows and 0 <= c < cols):
               return
           if grid[r][c] != "1" or (r, c) in seen:
               return
           seen.add((r, c))
           sink(r + 1, c)
           sink(r - 1, c)
           sink(r, c + 1)
           sink(r, c - 1)

       count = 0
       for r in range(rows):
           for c in range(cols):
               if grid[r][c] == "1" and (r, c) not in seen:
                   count += 1
                   sink(r, c)
       return count
   ```

6. **Least memory for a stream:** A deterministic solution that answers after every row needs a number of bits that grows linearly with $n$. Consider first rows that have water in every odd column and any choice in the even columns, counting from 0. There are $2^{\lceil n/2 \rceil}$ such rows. Take two different ones, $a$ and $b$. If they have different counts, the stored states must differ, because the state gives the count. If their counts are equal, pick an even column where only $a$ has land. Send a second row with land only in that column. The count stays the same after $a$ and rises by one after $b$, so the states must differ again. All $2^{\lceil n/2 \rceil}$ rows need different states, so some state takes at least $\lceil n/2 \rceil$ bits. My version stores $O(n)$ numbers, which is $O(n \log(mn))$ bits. It is within a logarithmic factor of this bound.

**Pitfalls:**

1. Comparing a cell with the integer 1 when the grid holds characters. The test is then false for every cell, and the answer is 0.
2. Marking a cell when it leaves the stack. The same cell is then counted more than once in the area.
3. Lowering the stream count on every vertical contact. Only a join of two different islands lowers it.
4. Using a stored label directly after a join. Look up its root first, because the label may have been merged.
5. Finding the largest area from the current islands only. A finished island may still be the largest.
6. Keeping old labels forever in the stream version. The memory then grows with the number of rows, which the follow-up forbids.
7. Letting a negative row or column index through. Python would then read from the other end of the grid without an error.

**How to say it in the interview:**

1. "I will confirm that only up, down, left and right connect, and ask whether I may change the grid."
2. "Each island is a connected component. I scan the cells, and each time I meet unmarked land I count one island and mark all of it."
3. "I use an explicit stack, because an all-land 300 by 300 grid would exceed Python's recursion limit. The time and space are both $O(mn)$."
4. "Each search visits every cell of its island once, so I count cells there and get the largest area in the same pass."
5. "For the stream, only the last row can touch new land. I keep its labels and areas, add one island per run, and subtract one for each join of two different islands."
6. "I trace the U shape by hand. The count goes 2, 2, 1 and the largest area goes 1, 2, 7. Then I check a ring, which must not subtract twice."
