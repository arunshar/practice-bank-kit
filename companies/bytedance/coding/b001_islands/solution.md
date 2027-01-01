# b001 solution: count islands on a grid

**Clarifying questions:**

- Are the cells integers or characters? I accept both.
- Do diagonal cells connect? The question says that they do not.
- May I change the input? If not, I need a separate visited structure.
- How large can the grid be, and does it fit in memory?
- Can the grid be empty or ragged? I return 0 for an empty grid and reject a ragged one.

**Brute force:** Give each land cell its own label. Scan the grid again and again, and lower each label to the smallest label among its neighbors, until a scan changes nothing. The number of labels left is the answer. A long winding island can need many scans, and there are at most $mn$ useful scans, so the bound is $O((mn)^2)$ time and $O(mn)$ space. The tests use this method as their check.

**Optimal approach:** Scan the cells in row-major order. When the scan meets a land cell that no search has reached, add 1 to the count and run a BFS that marks the whole island. The key insight is that one search reaches exactly one island. Each island therefore adds 1 at its first scanned cell and is skipped at all its other cells.

The code copies the grid into one byte per cell and clears a byte when the cell enters the queue. The copy serves as the visited structure, and the caller's grid stays unchanged.

**Why it is optimal:** Suppose that a correct algorithm skips some cell when it runs on an all-water grid. It answers 0. Change that one cell to land, and the algorithm sees the same input and still answers 0, but the right answer is 1. So a correct algorithm must read all $mn$ cells of that grid, and the time bound $\Omega(mn)$ holds in the worst case. The BFS takes $O(mn)$, which matches it.

**Complexity:**

- **Time:** The cost is $O(mn)$. Each cell enters the queue at most once and checks four neighbors.
- **Space:** The mask takes $mn$ bytes, and the queue takes $O(mn)$ in the worst case. On an all-land grid searched from the corner, each BFS level is one diagonal of at most $\min(m, n)$ cells. A maze can produce wider levels, so I quote the $O(mn)$ bound.

**Variants:**

1. **Read-only grid:** The base code already does this. The in-place version writes water over each visited cell and needs no mask. It checks every cell before the first write, and it keeps only one id per row, which takes $O(m)$ space. Its stack can still take $O(mn)$ in the worst case. It also destroys the caller's data, so I ask before I use it.
2. **Matching shapes:** The first cell that the scan meets is the leftmost cell of the island's top row. I store every cell as an offset from it, sort the offsets, and use the tuple as a hash key. An island of $k$ cells adds $O(k \log k)$. Column offsets can be negative, because lower rows may extend to the left. To accept turns, I build all eight rotations and mirror images and keep the smallest tuple.
   - The sort can be dropped for shift-only matching. The search starts at the same relative cell and tries directions in a fixed order, so equal shapes give equal offset sequences. The key then costs $O(k)$.
3. **Grid larger than memory:** Each block reports the number of components that touch none of its sides, the number that touch a side, and the labels along its four sides. A union-find then joins labels that face each other across a block edge. The answer is the sum of all block counts minus the number of successful joins.
   - Square blocks of side $b$ need $O(b^2)$ memory each, and all the border labels together need $O(mn / b)$. When that is still too large, I merge groups of blocks and keep only the outer border of each group.
   - When rows arrive in order on one machine, a simpler method keeps only the labels of the previous row. It needs $O(n)$ memory and one pass.
4. **Water flow:** Searching from every cell costs $O((mn)^2)$ in the worst case. I reverse the direction and start one BFS from all border cells together, and it climbs only to strictly higher neighbors. A cell is reached exactly when a strictly falling path leads from it to the border. The time and space are $O(mn)$.
5. **From 1D to 2D:** The array version keeps the current run length and resets it to 0 at water, which takes $O(n)$ time and $O(1)$ space. In a grid, a run becomes a connected region, so the counter is replaced by a search that returns the number of cells.
6. **Perimeter:** Each land cell has four sides, and each pair of adjacent land cells hides two of them. The total is $4 \cdot \text{land} - 2 \cdot \text{pairs}$. One scan that looks only up and left counts each pair once. For one number per island, I first collect the cells of the island, and then I count the sides that have no cell of that island across them. Counting on the visited mask during the search would be wrong, because a land cell that the search has already cleared looks like water there.
7. **Largest area:** I count the cells while each search runs and keep the maximum. The count and the maximum come from the same traversal.

**Follow-ups:**

1. **BFS or DFS:** Both are correct and take $O(mn)$ time. I avoid recursive DFS because one winding island can make the depth equal to its size. Python stops at a depth of 1000 by default, and Java can overflow its thread stack. All the code here uses an explicit queue or stack.
2. **When to mark:** I mark a cell when it enters the queue. If I mark it when it leaves the queue, several neighbors can add the same cell first. The count can still be right when the pop step checks the mark, but the queue holds many copies on dense grids.
3. **Read-only cost:** The read-only version needs $O(mn)$ extra memory for the visited structure. A set of coordinate pairs works, but each entry is a Python tuple, so one byte per cell is much smaller. The in-place version saves that memory and changes the input, which is unsafe when another caller still uses the grid.
4. **What a block reports:** It reports a local component label for each cell on its four sides, the number of labels, and the number of interior components. Two side cells that connect only through the middle of the block must share a label, or the merge would count one island twice. Blocks do not depend on each other, so workers can process them in parallel and a failed block can be run again. A pair of blocks can touch in several places, so I subtract 1 only when the union joins two separate sets.
5. **Area and perimeter across blocks:** For the area, each block also sends the size of every side-touching component and the largest interior size. The union adds the sizes. For the perimeter, each block computes its local value as if water surrounded it, and the merge subtracts 2 for every facing pair of land cells. That includes pairs that are already in the same set.
6. **Land added over time:** I keep a union-find over the cells. A new land cell adds 1 to the count, and each successful union with one of its four land neighbors subtracts 1. Each addition takes $O(\alpha(mn))$ amortized time with path halving and union by size. Removing land is harder, because union-find cannot split a set.
7. **Only 15 minutes:** I write the read-only BFS first, trace one small grid by hand, and state the time and space. Then I name the follow-up that I would do next. A finished base answer is worth more than a half-written variant.

**Pitfalls:**

- In Python, index `-1` reads the last row or column. Without the lower bounds check, opposite edges join silently.
- In Python, `[[1, 0]] * 3` holds the same row object three times. An in-place write to one row then changes all three, so the count can be wrong. The code rejects such a grid.
- The test `if cell:` treats the string `"0"` as land, because a non-empty string is true.
- The comparison `cell == 1` misses the string `"1"`.
- The origin of a shape is its first cell in row-major order. The corner of the bounding box also works, but one program must not mix the two.
- Water needs strictly lower cells. If the reverse search uses `>=`, flat areas are wrongly included.
- The union-find merge must subtract only for successful unions. A ring cut by a block edge touches itself twice.

**How to say it in the interview:**

1. "I will confirm the rules first: four directions, and I should not change the input."
2. "This is counting connected components. I scan the grid, and each unvisited land cell starts one new island."
3. "A BFS marks that whole island, and I mark each cell when I push it, so it enters the queue only once."
4. I write the code, and I say each bounds check aloud while I write it.
5. "I will trace a small grid with two cells that touch at a corner, and I expect 2."
6. "The time is $O(mn)$, and no method can beat that in the worst case, because every cell of an all-water grid must be read. The space is $O(mn)$. I can also write in place, or split the map into blocks if it does not fit in memory."
