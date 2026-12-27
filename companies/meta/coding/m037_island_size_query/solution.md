# m037: Solution

**Clarifying questions:**

- Do diagonal cells connect? The source leaves this open. I assume four directions and keep the rule as a parameter.
- Does the grid change between queries? I assume that it does not, and the growing grid is a separate variant.
- How large is the grid, and how many queries arrive? The answer decides whether work done before the first query pays off.
- What should a size of 0 or a negative size return? I return `False`.
- May I change the input grid? I assume that I may not.

**Brute force:** Each query walks the whole grid, measures every island and compares its size with the request. With $R$ rows, $C$ columns and $q$ queries, the time is $O(q \cdot R \cdot C)$, and each query needs $O(R \cdot C)$ extra space for the visited marks. All queries repeat the same walk.

**Optimal approach:** The island sizes depend only on the grid, so one walk can answer every query.

1. Scan the cells. When a scan reaches unvisited land, start a depth-first search from that cell with an explicit stack.
2. Mark a cell as visited when it goes onto the stack. Each cell is then pushed and counted once.
3. When the stack is empty, the island is complete. Record its final size at that point.
4. Store the sizes in a hash table. `isSizeExist(size)` is one lookup.

A plain set is enough for the base question. The code uses a `Counter`, which maps each size to its number of islands, because the count variant then needs no extra work.

**Why it is optimal:** Consider a grid that is all water and the query `isSizeExist(1)`. The correct answer is `False`. If an algorithm skips one cell, changing that cell to land makes the correct answer `True`, but the algorithm sees the same input and still says `False`. Any correct deterministic algorithm must therefore read all $R \cdot C$ cells of this grid, so $\Omega(R \cdot C)$ is a lower bound. Each query also needs at least constant time to give its answer. The total expected time $O(R \cdot C + q)$ matches both bounds.

**Complexity:**

- Construction takes $O(R \cdot C)$ expected time. Each cell checks 4 or 8 neighbors. Sorting the distinct sizes for the range variant fits inside this bound, as the next point shows.
- The stored answers need $O(\sqrt{R \cdot C})$ space. If there are $k$ distinct sizes, their sum is at least $1 + 2 + \dots + k = k(k+1)/2$, and it cannot exceed $R \cdot C$. So $k \le \sqrt{2RC}$.
- The visited marks and the stack need $O(R \cdot C)$ space during construction, and they are freed afterwards.
- `isSizeExist` and `count_of_size` take $O(1)$ expected time.

**Variants:**

- **Diagonal neighbors:** Add the four corner steps to the neighbor list. Nothing else changes.
- **Count:** Read the number of islands from the `Counter`. A missing size gives 0, and the read stores no new key.
- **Range:** Keep the distinct sizes in sorted order. Binary search finds the smallest size that is at least `low`, and the answer is `True` when that size is at most `high`. A query takes $O(\log k)$ time.
- **Land that appears over time:** Use union-find with union by size. A new land cell starts as an island of size 1 and merges with each different neighboring island. Every merged island loses one count at its old size, and the final island gains one count at its new size. A key is deleted when its count reaches 0, so the lookup stays correct. Each `add_land` call takes amortized $O(\alpha(R \cdot C))$ expected time, where $\alpha$ is the inverse Ackermann function. The space is $O(R \cdot C)$.

**Follow-ups:**

1. **A million-cell island:** A recursive search can go as deep as the island is large. Python's default recursion limit is 1000, so it would raise `RecursionError`. My version keeps its own stack on the heap, and the tests run it on one island of 40,000 cells.
2. **Only one query:** I would scan in the same way and return as soon as a completed island matches. The worst case is still $O(R \cdot C)$, but nothing needs to be stored except the visited marks. I can also skip a request that is below 1 or above $R \cdot C$.
3. **Recording too early:** While I count an island of size 3, the running count passes through 1 and 2. If I store those values, a query for 2 says `True` although no island has that size. I store the size only after the stack is empty.
4. **Memory for the answers:** At most about $\sqrt{2RC}$ distinct sizes can exist, because distinct sizes add up to at least $k(k+1)/2$ cells. A grid with $10^8$ cells has at most 14,141 distinct sizes.
5. **Rows arrive one at a time:** I keep the island labels of the previous row and a union-find over the islands that touch it, with their running sizes. The new row joins or extends those islands. An island is finished when none of its cells lies in the new row, and only then do I record its size. After each row I renumber the active labels, so the working memory is $O(C)$ plus the $O(\sqrt{R \cdot C})$ recorded sizes.
6. **Land can also disappear:** Removing a cell can split an island, and plain union-find cannot undo an old merge. The simple answer is to search again from the neighbors of the removed cell, which costs time in proportion to that island. If all changes are known in advance, I can use a segment tree over time with a union-find that supports rollback. I would ask how often removals happen before I choose.
7. **Many threads and a replaced grid:** A finished `IslandSizes` object does not change after construction, so threads can read it without a lock. For a new grid I build a new object and then swap one shared reference. A caller that needs several consistent answers takes the reference once and uses it for all of them. `GrowingIslands` does change, so it needs a lock.

**Pitfalls:**

- Marking a cell when it leaves the stack lets the same cell enter twice, and the size comes out too large.
- Python accepts negative indices. Without a check that `row` and `col` are at least 0, the grid wraps around its edges.
- In a flat array, the last cell of one row sits beside the first cell of the next row. Check the row and column separately, before you compute the flat index.
- In the growing variant, two neighbors can belong to the same island. Compare the roots again before every merge, or the size is counted twice.
- In Python, `2.0` and `True` match the integer keys 2 and 1. The code rejects both types.

**How to say it in the interview:**

1. "I will confirm two rules first. Do diagonals connect, and does the grid stay fixed between queries?"
2. "The simple way searches the grid again for every query. That repeats the same work, because the sizes depend only on the grid."
3. "I will measure all islands once in the constructor and keep their sizes in a hash set. Each query is then one lookup."
4. "I write the search as its own helper with an explicit stack. I mark cells when I push them, and I record a size only when the island is complete."
5. "Construction is $O(R \cdot C)$, and a query is expected $O(1)$. Every cell must be read in the worst case, so the construction time cannot be improved asymptotically."
6. "I will test two islands of equal size, one single cell, a grid with no land, and a size that is absent, such as 2 when the only island has 3 cells."

The source gives no examples, so there was no source example to check.
