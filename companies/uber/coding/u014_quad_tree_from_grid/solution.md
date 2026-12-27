# u014 solution: Construct a quad tree from a binary grid

This is the well-known LeetCode problem 427. The source examples agree with the code.

**Clarifying questions:**

- Is n always a power of 2? This is the key question, because it means that every square halves cleanly down to single cells.
- What should `val` hold on an internal node? The source uses false.
- Are the cells only 0 and 1, or can they be any integers?
- Is the node class given, or do I define it?

**Brute force:** Start at the whole grid and scan every cell of the region. When all cells match, return a leaf. Otherwise recurse into the four quarters. The regions on one level are disjoint, so a full scan of one level reads at most $n^2$ cells. There are $\log_2 n + 1$ levels, so the time is $O(n^2 \log n)$. A checkerboard reaches this bound when each scan reads its whole region, because no region larger than one cell is uniform. Stopping a scan at the first mismatch helps a lot on such a grid, but it does not improve the bound that this argument gives.

**Optimal approach:** Build the children first, and let them answer the uniformity question. A square is uniform exactly when its four quarters are all uniform and share one value. After the recursion, that means all four children are leaves with equal `val`. In that case return one of these leaves, because it now stands for the larger square. Otherwise create an internal node above the four children. Each cell is read once, at the bottom of the recursion.

**Why it is optimal:** Take a grid of all zeros. Suppose a correct algorithm returns one leaf without reading some cell. Changing that cell to 1 does not change anything the algorithm saw, so it would return the same leaf, which is now wrong. Every correct algorithm therefore reads all $n^2$ cells of this grid, and $O(n^2)$ time matches that bound.

**Complexity:** The time satisfies $T(n) = 4T(n/2) + O(1)$, which gives $O(n^2)$. The tree has at most $n^2 + n^2/4 + \dots + 1 = (4n^2 - 1)/3$ nodes. The recursion depth is $\log_2 n + 1$, which is 7 for n = 64, so Python's recursion limit is not a concern. The extra space beyond the output is $O(\log n)$, because merged leaves are released as the recursion returns.

**Variants:**

- **Any integers, and your own node class:** The same code works, because it compares values for equality and never adds them. A leaf stores the integer. An internal node stores None. A single prefix sum is not enough here: the region 1, 3, 2, 2 has the same sum as four 2s, but it is not uniform. The tests include this case.

**Follow-ups:**

1. **Reverse construction:** Recurse with the top row, left column and size of the region. For a leaf, paint the whole region with `val`. For an internal node, pass each quarter to its child. Leaf regions do not overlap, so painting costs $O(n^2)$ in total, and the output itself has $n^2$ cells. The side must be an input, because the tree alone does not say how large the grid was.
2. **Repeated scans:** There are two good answers. Building from the bottom up never scans a region at all. A top-down version can use a two-dimensional prefix sum, which costs $O(n^2)$ time and space to prepare. A binary region of side s is uniform when its sum is 0 or $s^2$, and each check takes $O(1)$. The bottom-up version is shorter and also handles any integers, so I prefer it.
3. **Side length:** When n is a power of 2, each region halves exactly until it is one cell. For another n, I would agree on a rule with the interviewer. One rule pads the grid to the next power of 2 with a special value. The padded side is less than 2n, so the cost stays $O(n^2)$. Another rule splits into unequal halves and allows empty children.
4. **Point update:** Walk down from the root to the cell, which takes $O(\log n)$ steps. When the walk meets a leaf that covers more than one cell and has a different value, split it into four leaves with the old value and continue. Set the cell, then walk back up and merge any four equal leaves. The total time is $O(\log n)$.
5. **Larger data:** Read the cells in Z-order, which visits the four quarters of every square one after another. Keep a stack of finished subtrees with their sizes. When the top four have the same size, merge them by the same rule. The stack holds at most three pending subtrees per level, so the working memory is $O(\log n)$ entries, and finished internal nodes can be written to disk. When the file is stored row by row, first cut it into square tiles that fit in memory, build one subtree per tile, and merge the tile roots.

**Pitfalls:**

- Compare `isLeaf` as well as `val` before merging. An internal node has val false, so a check on `val` alone would merge it with leaves that hold 0.
- Keep the child order fixed: top-left, top-right, bottom-left, bottom-right. Swapping the middle two is an easy mistake, and a symmetric example such as Example 1 does not reveal it.
- Do not copy subgrids. Pass the top row, left column and size.
- Return a real boolean for `val` in the binary version. Python treats 0 and False as equal, but a judge that prints JSON does not.
- In the reverse direction, reject an internal node on a single cell. Otherwise the size becomes 0 and the recursion can write nothing without any error.

**How to say it in the interview:**

1. "First I want to confirm that n is a power of 2, and what an internal node should store in val."
2. "The direct method scans each region and splits it when it is mixed. That can read each cell once per level, so it is n squared log n."
3. "I can avoid the scans. A square is uniform exactly when its four quarters are leaves with the same value, so I build the children first and merge them."
4. "Each cell is read once, so the time is n squared, and the recursion is only log n deep."
5. "I will test one cell, a uniform grid, a grid with a single 1, and a checkerboard. The single 1 checks that I look at isLeaf before I merge."
6. "The same code handles any integers. For the reverse direction I paint each leaf's square, and I need the side as an input."
