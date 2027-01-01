# u004 solution: Count islands after each land addition

The source gives the union-find idea and short reference code. The code, the proofs and the tests here are written for this bank. Let $k$ be the number of positions.

**Clarifying questions:**

1. Do only up, down, left and right connect cells, or do diagonals count too?
2. Can a position repeat, and do I still report a count for it?
3. How large is $m \cdot n$ compared with $k$? May I build the grid?
4. Are all positions inside the map, or should I reject bad ones?
5. Do I get the whole list at once, or one position at a time?

**Brute force:** After each position, search all the land again and count the islands. One search over a set of land cells costs $O(k)$, so the total is $O(k^2)$ time and $O(k)$ space. With $k = 2 \cdot 10^5$ that is about $4 \cdot 10^{10}$ steps. A version that scans the full grid each time costs $O(k \cdot m \cdot n)$, which is worse.

**Optimal approach:** Land is only added, so islands only grow and join. They never split. Union-find (also called disjoint set union) supports exactly these two operations.

The key insight is that one new cell changes the count by a small local rule. The new cell is one new island. Each neighbor that belongs to a different island then joins with it and removes one island. If the new cell touches $d$ different islands, the count changes by $1 - d$, where $d$ is between 0 and 4.

1. Give each cell the id `r * n + c`.
2. Keep a dictionary of parents that holds only land cells. It also tells whether a cell is already land.
3. If the cell is already land, report the current count and stop.
4. Otherwise add the cell and raise the count by one.
5. For each of the four neighbors that is inside the map and is land, call union. Lower the count by one only when union joined two different groups.
6. Report the count.

Example 2 shows the rule. Before the last step there are 3 islands. The cell `(1,1)` touches all three, so the count becomes $3 + 1 - 3 = 1$.

**Why it is optimal:** Any correct deterministic algorithm must read all $k$ positions on some inputs. Take a $1 \times 3$ map with $k \ge 2$, where every position is `(0,0)`. Every count is then 1. Change any single position to `(0,2)`, and at least one count becomes 2, because both cells are land by the end. An algorithm that skips a position cannot tell these two inputs apart, so it gives the same output for both and is wrong on one. This gives a lower bound of $\Omega(k)$ time. Union-find is above it only by the factor $\alpha(k)$, the inverse Ackermann function, which is at most 4 for any realistic $k$. I do not claim that this small factor is necessary for grids.

**Complexity:** The time is $O(k\,\alpha(k))$, counting each dictionary operation as $O(1)$ expected. Each new cell causes at most 4 unions. The space is $O(k)$, and it does not depend on $m \cdot n$. The bound on one single call is $O(\log k)$ because union by size keeps the trees shallow, and the $\alpha(k)$ cost is an average over all calls.

**Variants:**

1. **Largest island:** Union by size already stores the size of each group at its root. After the unions, read the size of the group that holds the new cell and update a running maximum. Only that group grew, and no group ever shrinks, so the maximum stays correct. The complexity does not change.
2. **Text input:** `solve_text` reads all the numbers and ignores the line breaks, so it accepts both layouts. It checks that exactly $k$ pairs follow. Reading the text adds time and space linear in its length.
3. **One call at a time:** `IslandMap` holds the state, and `num_islands2` is a loop over `add_land`. The algorithm never looks at later positions, so it works for a live stream.
4. **Finished grid:** `num_islands` adds each land cell of the grid in turn and reads the final count. This takes $O(mn\,\alpha(mn))$ time. A depth-first or breadth-first search takes $O(mn)$ and is simpler, so use the search unless the interviewer asks for union-find.
5. **Rotting oranges:** This variant asks for time and not for components, so it needs breadth-first search. `minutes_until_all_rotten` is a full answer on its own, so here are its parts.
   - **Direct method:** Rescan the whole grid once per minute, and write the changes into a copy. At least one orange rots in each counted minute, and at least one is rotten at the start, so at most $mn - 1$ minutes count. The worst case is $O((mn)^2)$ time. With the source limit of $10 \times 10$ that is at most 100 scans of 100 cells, so it would pass. I would still write the faster method.
   - **Better method:** Put every rotten orange into the first layer together, and keep the fresh cells in a set. In each minute, every orange of the current layer looks at its four neighbors. Each fresh neighbor leaves the set and joins the next layer. Stop when no fresh orange is left or when the layer is empty. The source notes describe the same search with a queue and a count of the fresh oranges. That form must mark each new rotten orange in the grid or in a copy, and the set makes this unnecessary.
   - **Result:** Return `-1` when fresh oranges remain, and the number of minutes otherwise.
   - **Why it is correct:** An orange that rots in minute $t + 1$ was still fresh after minute $t$, so none of its neighbors was rotten before minute $t$. Some neighbor therefore rotted exactly in minute $t$, or was rotten at the start when $t = 0$. That neighbor is in the current layer, so the older layers can be ignored.
   - **First source example:** `(0,1)` and `(1,0)` rot in minute 1, `(0,2)` and `(1,1)` in minute 2, `(2,1)` in minute 3 and `(2,2)` in minute 4. The answer is 4.
   - **Second source example:** Four minutes change something, but the orange at `(2,0)` has only empty cells next to it. It stays fresh, so the answer is `-1`.
   - **Complexity:** Each cell enters a layer at most once and checks four neighbors. The time is $O(mn)$, counting each set operation as $O(1)$ expected, and the space is $O(mn)$. Every cell can matter: when all oranges are rotten the answer is 0, and changing any one of them to fresh changes the answer. A correct deterministic algorithm must therefore read all $mn$ cells of that grid, so the time is optimal up to a constant factor.

**Follow-ups:**

1. **Grid too large for memory:** The code already handles this. It stores only land cells in a dictionary, so the memory is $O(k)$. A $10^5 \times 10^5$ map has $10^{10}$ cells, but $2 \cdot 10^5$ positions create at most $2 \cdot 10^5$ entries. If $m \cdot n$ is small, two flat arrays of length $m \cdot n$ are faster than dictionaries.
2. **Own test cases:** I would write these before I am asked.
   - The same cell twice gives the same count twice.
   - `(0,2)` and `(1,0)` on a $3 \times 3$ map give `[1, 2]`. Their ids are 2 and 3, so this catches a missing bounds check.
   - A center cell that joins four islands changes the count from 4 to 1.
   - A ring of 8 cells keeps the count at 1 when it closes. The last cell touches the same island twice and must lower the count only once.
   - Two diagonal cells stay separate.
   - Far corners start as separate islands and join later.
   - A $1 \times 1$ map and an empty list also need a test.
3. **Largest island after each addition:** Variant 1 gives the method. I would say aloud that the maximum may belong to an older island, so I compare with the running value and do not replace it.
4. **Land does not fit on one machine:** I would first ask whether the answers are needed live.
   - **Offline answers:** Give each cell the time of its first addition. Connect two neighboring land cells with an edge whose weight is the later of their two times. The count after time $t$ equals the number of cells added by $t$ minus the number of edges with weight at most $t$ in a minimum spanning forest. This holds because the forest edges up to $t$ connect the same cells as all edges up to $t$, and each forest edge joins two groups. Split the map into tiles, and let each machine compute the forest of its own tile. An edge that a tile drops is a heaviest edge on some cycle, so the full forest does not need it. Then merge the kept edges with the edges that cross tile borders, in one or more rounds. The merge can sort the edges on disk.
   - **Live answers:** Shard the parent table by tile. Most unions stay inside one shard. A union across a border needs the root from another shard, so it costs network calls. Keep a second small union-find over the tile-level groups that touch a border to lower that cost.
5. **Land can turn back into water:** Plain union-find cannot split a group. If all operations are known in advance and they are only removals, process them in reverse, because a removal in reverse is an addition. For a mix of additions and removals that is known in advance, use a segment tree over time with a union-find that can roll back. That union-find uses union by size without path compression. It costs $O(k \log^2 k)$. For a live mix, use a fully dynamic connectivity structure, or search the affected island again when the updates are rare.
6. **Diagonal cells connect:** Add the four diagonal steps to the list of steps. The rest stays the same. One new cell can still touch at most 4 different islands, because two side-by-side neighbors in the surrounding ring of 8 cells already belong to one island.

**Pitfalls:**

1. Lowering the count for every land neighbor. Lower it only when union joined two different groups.
2. Checking the flattened id without checking the column. The end of one row then touches the start of the next row.
3. Skipping the output for a repeated position. The result must have one entry per position.
4. Resetting the parent of a cell that is already land. This breaks the group that it belongs to.
5. Building an $m \times n$ array. At $10^{10}$ cells this fails before the first position.
6. Writing `find` with recursion and without union by size or rank. A long chain can then pass Python's default limit of 1000 frames.
7. Reading the size at the new cell and not at its root. Only the root holds the correct size.
8. In the oranges variant, running one more layer after the last orange rots. The answer is then 1 too high, and a grid with nothing fresh returns 1 when it holds a rotten orange. The check for fresh oranges in the loop condition prevents this.
9. In the oranges variant, returning 0 when no orange is rotten. Look at the fresh oranges first: `[[0,0]]` gives 0, but `[[1,1]]` gives `-1`.
10. In the oranges variant, writing new rot into the same grid that the scan reads. The rot then moves several cells in one minute. On the first source example, a row-by-row scan of this kind returns 1, and the right answer is 4.

**How to say it in the interview:**

1. "I will confirm that only four directions connect, that positions can repeat, and whether the full grid fits in memory."
2. "Searching again after every addition costs $O(k^2)$. Land is only added, so islands only join, and union-find fits that."
3. "A new cell adds one island. Each neighbor in a different island removes one. The count changes by one minus the number of different islands that it touches."
4. "I keep the parents in a dictionary keyed by `r * n + c`, so the memory depends on the additions and not on the map."
5. "I trace the example and get 1, 1, 2, 3. Then I add the center cell and get 1. I also test a repeat, a ring and the row-end case."
6. "The time is $O(k\,\alpha(k))$ and the space is $O(k)$. For the largest island, I read the size at the root after the unions and keep a running maximum."
7. For the oranges variant: "The minute in which an orange rots equals the length of its shortest walk to a rotten orange, where every step stays on cells that hold oranges. So I start one breadth-first search from all rotten oranges together, and one layer is one minute. I keep the set of fresh oranges, so I know when to stop and when to return `-1`. I then trace both examples, and I test a grid with nothing fresh and a grid with nothing rotten."
