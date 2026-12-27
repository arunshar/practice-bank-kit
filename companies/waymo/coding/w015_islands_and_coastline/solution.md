# w015: solution

**Clarifying questions:**

- Does corner contact join two land cells? The statement says no.
- Does the border of the map count as coastline? The statement says yes.
- Does the shore of an inland lake count? The rule counts any side that faces water, so I say yes and confirm it.
- Do you want one total, or one length per island? The base problem wants one total.
- How large is the map? With up to $10^6$ cells, a recursive search can pass Python's default recursion limit of 1000.

**The source's sample answer is wrong:** The source prints `2 14` for this map.

```
1100
1001
0011
```

The left island is the cells (0,0), (0,1) and (1,0). Three cells have $3 \cdot 4 = 12$ sides. The cells share two sides, and each shared side removes 2, so the coastline is $12 - 4 = 8$. The right island is the cells (1,3), (2,2) and (2,3). It also has three cells and two shared sides, so its coastline is 8 and not 6. The total is 16. The method that the source gives also returns 16 on this map when you run it. If an interviewer shows you such a sample, count the sides aloud and ask, and do not change the code to match it.

**Brute force:** Give every land cell its own label. Sweep the map again and again, and let each cell copy the smallest label among its land neighbors until nothing changes. The number of different labels is the number of islands. One sweep costs $O(mn)$, and a winding island can need $O(mn)$ sweeps, so the worst case is $O((mn)^2)$. The tests use this method as the check.

**Optimal approach:** Scan the map. Each time you meet land that has no visit mark, you have found a new island, so add 1 and search outward from that cell. The search visits every cell of the island.

The key insight is that the same search can measure the coastline. When it looks at the four neighbors of a cell, each neighbor falls into one of three cases:

1. The neighbor is water or lies off the map, so this side adds 1 to the coastline.
2. The neighbor is land with no mark, so mark it and add it to the stack.
3. The neighbor is land with a mark, so do nothing.

Every land cell leaves the stack exactly once, so each of its four sides is checked exactly once from the land side. No coastline side is missed or counted twice.

The code adds a frame of water around the map and stores it as one flat byte array. A border side then looks like any other side that faces water, and the search needs no bounds checks. A stack and a queue both work here, because the visiting order does not affect either number.

**Why it is optimal:** Take a map that is all water, for which the answer is `0 0`. Suppose that a deterministic algorithm answers without reading some cell. Changing that cell to land changes the correct answer to `1 4`, but the algorithm sees the same input and still says `0 0`. So a correct algorithm must read all $mn$ cells of this map, and the worst-case time is $\Omega(mn)$. The search takes $O(mn)$, which matches the bound.

**Complexity:** The time is $O(mn)$, because each land cell checks four neighbors once. The space is $O(mn)$ for the marks and the stack. A cell is marked when it is pushed, so the stack holds each cell at most once.

**Variants:**

- **Variant 1, one length per island:** `island_coastlines` keeps a separate counter for each search. The scan runs in reading order, so the islands come out in the requested order. The base function returns the length and the sum of this list.
- **Variant 2, no lake shores:** `sea_coastline` searches the water and not the land. It starts in a sea frame around the map, spreads over connected water, and adds 1 each time a sea cell touches land. The search never enters a lake, so lake shores add nothing. The time and space are $O(mn)$.
- **Variant 3, rows from a stream:** `count_islands_and_coastline_from_rows` keeps the island labels of one row. Each new run of land adds 1 to the island count. Each time a vertical contact joins two different groups, the count drops by 1. A union-find structure (a forest of parent links that tells whether two labels are in the same group) tracks the joins, and it is rebuilt for each row, so it holds $O(n)$ labels. The coastline uses the formula in follow-up 3. The space is $O(n)$, apart from the two counters. The time is $O(mn \log n)$ as a safe bound for union-find with path halving, and it is close to linear in practice.

**Follow-ups:**

1. **Should lake shores count?** The written rule counts them, so the base code does. If only the sea matters, search the water from outside the map as in Variant 2. You must also ask whether water passes through a corner gap. I assume that it does not. If it does, the water search needs all eight neighbors, but coastline sides are still counted across the four sides only.
2. **What if corner contact joins land?** The search spreads to eight neighbors, so the island count can fall. The coastline is still counted across the four sides, and its total does not change, because it depends only on which cells are land.
3. **What if only the coastline is needed?** No search is needed. Let $L$ be the number of land cells and $S$ the number of pairs of land cells that share a side. The coastline is $4L - 2S$, because each shared side was counted once from each of its two cells. One scan that looks right and down takes $O(mn)$ time and $O(1)$ extra space.
4. **What if water turns into land one cell at a time?** Keep a union-find over the cells. For a new land cell with $k$ land neighbors, the coastline changes by $4 - 2k$. The island count goes up by 1 and then drops by 1 for each join of two different groups. A second request for the same cell must do nothing. With union by size and path compression, each update takes $O(\alpha(mn))$ amortized time, where $\alpha$ is the inverse Ackermann function and stays below 5 for any practical size. Turning land back into water is harder, because union-find cannot split a group. If all updates are known in advance, you can process them offline. Otherwise you can search the affected island again.
5. **What if the map is split into tiles?** Each machine labels its own tile, counts its islands, and computes $4L - 2S$ for its own cells. It sends those numbers and the labels on the tile border. A final step walks along each shared border. For each pair of touching land cells it subtracts 2 from the coastline and joins the two labels, and each successful join lowers the island count by 1. Only the border cells travel between machines.

**Pitfalls:**

- A recursive search fails on a long island in Python. Use an explicit stack or queue.
- Do not turn visited land into `0` in the only copy of the map. The next cell would then see water there and count a false coastline side.
- Mark a cell when you push it. If you mark it only when you pop it, one cell can enter the stack several times. Its sides are then counted several times, unless you skip marked cells after the pop.
- In Python, the index `-1` reads the last row or column without an error. Check bounds or use a frame.
- Compare with the character `"1"`. The integer `1` never equals it, and the string `"0"` is true in an `if`.
- Do not trust a printed sample over the written rule. Count one small island by hand first.

**How to say it in the interview:**

1. "I want to confirm three rules. Only sides connect land, the map border counts as coastline, and the shore of a lake counts too."
2. "I will scan the map, and each unvisited land cell starts a new island. A search from that cell marks the whole island."
3. "During the search I look at four sides of each cell. A side that faces water or the border adds 1, so one pass gives both numbers."
4. "I use an explicit stack, because a single island can hold a million cells and recursion would fail."
5. "Let me check the sample by hand. Each L shape has 12 sides and loses 4 for two shared sides, so it has 8 and the total is 16. The sample says 14, so can we look at that together?"
6. "The time is $O(mn)$, and I cannot do better in the worst case, because one unread cell could be a new island. For a huge map I would read row by row and keep only one row of labels."
