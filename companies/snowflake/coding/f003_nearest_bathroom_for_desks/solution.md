# f003 solution: Nearest bathroom from each desk on a grid

The source page recommends the grid search from all bathrooms, the one-pass scan and the assignment table. The explanations, proofs and code here are mine, except that the walls-and-gates part is adapted from an earlier bank entry.

**Clarifying questions:**

- What should I return: a grid, a list or a mapping from desk to distance? I assume a mapping.
- Are there walls, and can people walk through desks? I assume no walls and free walking.
- Can there be several bathrooms, or none? I assume both, with `-1` for none.
- Do only the four side moves count? I assume so.
- Can the grid be empty or have no desks? I assume so, and the result is then empty.

**Brute force:** Run one breadth-first search from each desk and stop at the first bathroom. With $R$ rows, $C$ columns and $D$ desks, the time is $O(D \cdot RC)$ and the extra memory is $O(RC)$. Without walls, I could also compare every desk with all $K$ bathrooms by the formula $|r_1 - r_2| + |c_1 - c_2|$, which takes $O(RC + DK)$ time. The source says that interviewers push for the faster method when a candidate starts with a search per desk.

**Optimal approach:** I run one breadth-first search that starts from all bathrooms at the same time.

The key insight is to reverse the question. A step can be walked in both directions, so the distance from a desk to a bathroom equals the distance from that bathroom to the desk. I put every bathroom in the queue with distance 0. The search then reaches all cells at distance 1, then all cells at distance 2, and so on. The first time it reaches a desk, it comes from a nearest bathroom, so that distance is final.

It helps to imagine one extra node that connects to every bathroom. The method is then an ordinary breadth-first search from that single node.

In the first example, the queue starts with `(0, 0)` and `(2, 3)`. The first layer gives 1 to `(0, 1)`, `(1, 0)`, `(1, 3)` and `(2, 2)`. The second layer reaches all three desks, so each one gets 2.

**Why it is optimal:** Take a grid that holds only desks, so every answer is `-1`. Suppose an algorithm finishes without reading one cell. If that cell were a bathroom, the correct output would differ, and the algorithm could not notice. So every correct algorithm must read all $RC$ cells of this grid, and the $O(RC)$ time matches that bound. I do not claim that the queue uses the least memory. Variant 9 uses less when there are no walls.

**Complexity:** Here $n$ is the length of the line, $P$ is the number of people and $Q$ is the number of cakes.

| Function | Time | Extra memory |
|---|---|---|
| `desk_distances`, `desk_distances_with_obstacles` | $O(RC)$ | $O(RC)$ |
| `overwrite_with_distances` | $O(RC)$ | $O(1)$ |
| `fill_gate_distances`, `shortest_path` | $O(RC)$ | $O(RC)$ |
| `closest_person_cake` | $O(n)$ | $O(1)$ |
| `nearest_opposite_distances`, `nearest_target_distances` | $O(n)$ | $O(n)$, which is the size of the output |
| `NearestTargetStream` | $O(1)$ per value, averaged over the stream | $O(1)$ state, plus the answers that one call returns |
| `nearest_cake_from` | $O(n)$ | $O(1)$ |
| `best_assignment`, `assigned_cake` | $O(n + PQ)$ | $O(n + PQ)$ |
| `closest_pairs_first` | $O(n \log n)$ | $O(n)$ |

The time for `nearest_cake_from` includes the check of all values. Without that check, the search itself touches only the cells up to the nearest cake.

**Variants:**

1. **Closest person and cake:** I scan once and remember the latest person index and the latest cake index. At each person or cake, I compare its index with the latest one of the other kind. Induction shows that this is correct. After index $k$, the stored minimum is the best over all pairs inside the first $k + 1$ cells. A new pair must use the new cell, and its nearest partner on the left is the latest one of the other kind.
2. **Nearest opposite:** I compute the distances to the nearest person and to the nearest cake, and then choose the one that fits each cell. A pass that only looks to the left is not enough here, because the nearest opposite may lie on the right.
3. **Nearest target character:** The first pass goes left to right and measures the distance to the latest target on the left. The second pass goes right to left and keeps the smaller distance.
4. **Point to point:** This is an ordinary breadth-first search from one cell. I search from the target, so each stored link points one step closer to the target. I can then read the path forward from the start without reversing it.
5. **Nearest cake from one index:** I look at distance 0, then 1, then 2, on both sides. The first cake that I meet is the nearest. Python accepts index `-1`, so the check on the left bound matters.
6. **Closest pairs first:** The closest remaining pair always stands next to each other among the remaining people and cakes. To see this, suppose other people or cakes remain between a person and a cake. The kinds must change somewhere between the two ends, and that change is a strictly closer pair. So I keep only adjacent pairs in a heap. When a pair leaves, its two outer neighbors become adjacent, and I add that pair when the kinds differ. A linked list gives the neighbors, and I skip heap entries whose member has already left.
7. **Walls and gates:** This is the same search as the base problem. The large value also means "not visited", so no separate table is needed.
8. **Obstacles:** The search does not enter `#` cells. When desks block, a desk still receives its distance, but the search does not continue from it.
9. **Distances in the same grid:** Two sweeps replace the queue. The first goes down and right, and takes the smaller of the values above and to the left plus 1. The second goes up and left, and does the same with the values below and to the right. Suppose the nearest bathroom is above and to the right of a cell. The first sweep carries its distance down the bathroom's column to the row of the cell. The second sweep then carries it left along that row. The other three directions work in a similar way. Every value also belongs to a real walk, so no value is too small. This needs a floor without walls, because a wall can force a path that turns many times.

**Follow-ups:**

1. **Global assignment:** Sort the people and the cakes by index. Some best assignment never crosses. For people $p_1 < p_2$ and cakes $c_1 < c_2$, the pairs $(p_1, c_1)$ and $(p_2, c_2)$ cost no more than the crossed pairs, so I can uncross any two pairs without raising the total.

   Let $dp[i][j]$ be the smallest total for the first $i$ people with the first $j$ cakes. Cake $j$ is either skipped or given to person $i$:

   $$dp[i][j] = \min(dp[i][j-1],\; dp[i-1][j-1] + |p_i - c_j|)$$

   The base is $dp[0][j] = 0$, and $dp[i][j]$ is infinite when $i > j$. I walk back from the last person to recover the cakes. I skip a cake whenever that costs nothing, so each person gets the smallest possible cake. This gives the stated tie rule. Take two best assignments that do not cross, and give each person the smaller of the two cakes. Giving the larger ones forms a second valid assignment. The two new totals add up to the two old totals, so both new ones are also best. One assignment is therefore smallest for every person at once.

   Closest pairs first is not correct for this goal. With people `[0, 3]` and cakes `[2, 5]`, it takes `(3, 2)` for 1 and is left with `(0, 5)` for 5. The total is 6, while the best total is 4. If only the total is needed, one row of the table is enough. The full table is needed to recover the cakes in this version.
2. **Streaming input:** I first ask whether answers may be revised.
   - **No revision:** Let $L$ be the latest target and let $t$ be the number of values received so far. The earliest possible new target is at index $t$. So the answer $i - L$ is final exactly when $i - L \le t - i$. If this fails, a target at index $t$ would give a smaller answer, so no correct method can report it earlier. My class stores only $L$, $t$ and the next index to report. Before the first target, every answer has to wait, so the delay has no limit.
   - **Revision allowed:** I send $i - L$ at once. When a target arrives at $T$, I send corrections only for the positions closer to $T$ than to $L$.
   - **Fixed delay:** If the delay limit is $d$ values, I report the best answer within what I have seen. The contract must then say that a target more than $d$ positions later is ignored.
3. **Cost of a search per desk:** It costs $O(D \cdot RC)$, which can reach $O((RC)^2)$. For $10^6$ cells that bound is about $10^{12}$ steps. The search from all bathrooms visits each cell once. A separate search is still reasonable for one desk.
4. **Search order:** Breadth-first search finishes all cells at distance $k$ before any cell at distance $k + 1$. So the first arrival at a cell uses the fewest steps. A depth-first search that marks each cell once can reach the target by a long way around first. It is correct only if it revisits cells when it finds a shorter distance, and then it can repeat a lot of work.
5. **Threads:** The threads can expand one layer together. Each thread writes to its own next list, and the lists are joined before the next layer starts. Two threads may reach the same cell, so the check and the write must be one atomic step, for example compare-and-swap. Both would write the same distance, so only the duplicate entry is a problem. In standard CPython, the global interpreter lock keeps pure Python threads from speeding this up, so I would use processes on tiles or another language. The finished result is read-only and needs no lock. `push` on the stream needs a lock, and the order of the values must be decided before the call.
6. **Diagonal steps:** I use eight neighbors when a diagonal step costs 1. When it costs more than a straight step, layers no longer match distances, and I use Dijkstra's algorithm from all bathrooms.
7. **Matching on the grid:** The method for the line does not carry over, because cells on a grid have no single order that makes crossing pairs safe to swap. I compute the desk-to-bathroom distances and solve a minimum-cost bipartite matching, for example with the Hungarian algorithm. For $D$ desks and $K \ge D$ bathrooms, a standard version takes $O(D^2 K)$ time.

**Pitfalls:**

- I mark a cell when it enters the queue. If I mark it when it leaves, the same cell can enter several times.
- Python accepts negative indices, so a missing lower bound check wraps to the opposite side.
- `list.pop(0)` takes linear time. A `deque` removes from the front in constant time.
- `0` is a valid index, so a test such as `if last_cake:` fails when the cake is at index 0.
- An empty grid has no first row, so `len(grid[0])` fails without a check.
- A search per cake or closest pairs first can look right on small cases and still miss the smallest total. I check the table against all permutations on 4 people and 5 cakes.

**How to say it in the interview:**

1. "No signature was given, so let me fix one. I return a mapping from each desk to its distance, with -1 when there is no bathroom. I assume four directions, no walls and free walking through desks."
2. "A search from each desk works, but it repeats work and costs the number of desks times the number of cells."
3. "Distances are the same in both directions, so I search from all bathrooms at once. The first visit to a desk gives its shortest distance."
4. "Each cell enters the queue at most once, so the time and memory are linear in the number of cells."
5. "I will test two bathrooms, a desk behind another desk, no bathroom, no desks and an empty grid."
6. "For the matching follow-up, I first ask whether you want the closest pair each time or the smallest total. For the smallest total, I sort both sides and fill a table, because pairs on a line never need to cross."
