# u132: Fewest water cells to connect two islands, solution

**Clarifying questions:**

- Do diagonal neighbors count as joined? I assume no. The first source example needs this, because its two land cells touch only at a corner and count as two islands.
- Are there exactly two islands? The statement promises it, and my code checks it.
- Do you want the number of cells or the cells themselves? The statement asks for the number, and variant 1 returns the cells.
- May I change the grid to mark visited cells? I leave it unchanged and keep a separate table.

**Brute force:** Compare every land cell of one island with every land cell of the other. For two cells, the fewest steps between them is the row difference plus the column difference, and the water between them is one less. The closest pair gives the answer, because a shortest path between the closest pair crosses no other land. This takes $O(n^4)$ time in the worst case, since each island can hold a number of cells proportional to $n^2$.

**Optimal approach:** I work in two phases.

1. **Find the islands:** Scan the grid for land, and collect all cells of each island with a flood fill. Check that there are two.
2. **Grow the first island:** Put all of its cells into one queue at distance 0, and run a breadth-first search through the water. The first layer of water has distance 1, the next one has distance 2, and so on. When a cell at distance $d$ has a neighbor on the second island, the answer is $d$.

The key insight is that the search may start from many cells at once. A breadth-first search visits cells in order of their distance to the nearest start. So the first contact with the second island gives the smallest number of water cells, and it does not matter which coast the path leaves from.

Each cell is marked when it enters the queue. The code stores the cell that it was reached from, and following these links back gives the water cells of the path.

This is the trace of the second source example. The first island is the cell (0, 1), and the second one is (2, 2).

| Layer | Water cells reached | Contact with the second island |
|---|---|---|
| 1 | (1, 1), (0, 0), (0, 2) | none |
| 2 | (2, 1), (1, 0), (1, 2) | (2, 1) touches (2, 2) |

The contact is made from layer 2, so the answer is 2.

**Why it is optimal:** The result is the smallest possible for the following reason. Any set of turned cells that joins the islands contains a path of turned cells from one island to the other, and such a path has at least as many cells as the shortest one. The shortest path of water cells also joins them by itself.

The time is also the best possible up to a constant factor. Take a grid in which each island is a comb. The first comb has its back in the left column, and the second one has its back in the right column. Their teeth are long rows that alternate, with two rows of water between neighboring teeth and two water cells at each tip. The answer is 2. Now take any water cell in a gap that has one tooth above it and the next tooth below it, and turn it into land. It joins the nearer tooth, there are still two islands, and the answer becomes 1. A correct deterministic method must therefore read all of these water cells. Their number grows in proportion to $n^2$, so the worst case takes $\Omega(n^2)$ time. The test file checks this claim on a small comb grid.

**Complexity:** For a grid of $n$ rows and $n$ columns, the time is $O(n^2)$. The flood fill and the search each visit a cell at most once, and each cell has at most four neighbors. The code uses hash sets and dictionaries, so this is an expected time. The extra space is $O(n^2)$ for the islands, the links and the queue. For a rectangle of $R$ rows and $C$ columns, replace $n^2$ with $RC$.

**Variants:**

1. **Show the cells:** `connecting_cells` stores for each reached water cell the cell that it came from. At the contact, I walk back until I reach the first island, and then I reverse the list. The base function returns the length of this list. The extra cost is at most the length of the path.
2. **Two or more islands:** `fewest_flips_any_pair` puts the cells of all islands into the queue at distance 0. Each reached water cell stores the island that it belongs to and its distance. When two neighboring cells belong to different islands, the sum of their distances is the number of water cells on a path between those islands. I keep the smallest sum over all such contacts. To see that the best pair is found, take a shortest path of $w$ water cells between the closest two islands. The owner changes somewhere along it. At that place, the stored distances are at most the distances along the path to its two ends, so their sum is at most $w$. The time and the space are $O(RC)$.

**Follow-ups:**

1. **A search from every land cell:** An island can hold a number of cells proportional to $n^2$, and one search costs $O(n^2)$, so this takes $O(n^4)$ time. The separate searches also visit the same water again and again. With all cells of the island in the queue at distance 0, one search answers the question "how far is the nearest land of this island" for every water cell.
2. **Diagonal neighbors:** The islands themselves can change, because cells that touch at a corner now join. The first example would hold one island and would no longer be a valid input. I use eight neighbors in both phases. The second example then needs one cell, which is (1, 1) or (1, 2).
3. **Prices for water cells:** Use Dijkstra's algorithm in place of the plain queue. Start with all cells of the first island at cost 0, and add the price of each water cell that the path enters. The heap makes the time $O(n^2 \log n)$. The prices must not be negative. If every price is 0 or 1, a deque with both ends brings the time back to $O(n^2)$.
4. **Fewer water cells:** Grow both islands in turns, one layer at a time, until the two areas touch. For two small islands in open water with a gap of about $d$, one search covers about $2d^2$ cells. Two searches of radius $d/2$ cover about $d^2$ cells together, which is half as many. Finding the islands still reads the grid, so the bound stays $O(n^2)$.
5. **All islands become one:** The same method is not enough. This is a version of the Steiner tree problem in a grid, which is NP-hard. A good practical answer joins the closest groups again and again, as in Kruskal's algorithm. This connects everything in the end, but it can use more cells than needed, because one well-placed cell can help several islands at once.

**Pitfalls:**

- Starting from only one cell of the first island gives an answer that is too large when another part of the coast is closer.
- The number of water cells is one less than the number of steps to the second island. Trace example 1 by hand, where the answer is 1.
- Mark a cell when it enters the queue. If you mark it when it leaves the queue, several copies of it can wait there at once.
- A depth-first search is fine for finding an island and wrong for measuring the distance.
- A recursive flood fill can need thousands of nested calls on a $100 \times 100$ grid, and Python's default limit is 1000. Use a list or a queue.
- In variant 2, do not stop at the first contact. In the single row `[1, 0, 0, 0, 1, 0, 0, 1]`, this code meets a contact with sum 3 before the one with sum 2.

**How to say it in the interview:**

1. "I assume that only cells with a common side are joined. The first example confirms it."
2. "First I find one island completely with a flood fill. Then I need the shortest way through the water to the other one."
3. "I put every cell of the first island into the queue at distance 0. The search then spreads from the whole coast at once, layer by layer."
4. "The first time I touch land that is not part of the first island, the current layer number is the answer." Then write the code.
5. "A search from each land cell would repeat the same work and cost $n^4$. This version visits each cell at most once in each phase, so it costs $n^2$."
6. "I will trace the three by three example. Layer 1 touches nothing new, layer 2 touches the second island, and the answer is 2."
