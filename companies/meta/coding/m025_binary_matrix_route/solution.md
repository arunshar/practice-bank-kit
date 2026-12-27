# m025: Solution

**Clarifying questions:**

1. Do you want a shortest route, or is any route enough?
2. May I move in eight directions or only in four? May a diagonal move pass between two blocked cells?
3. Does the length count cells or moves?
4. What should I return when an end is blocked, when the matrix is empty, or when no route exists?
5. How large is the matrix, and may I change it?
6. If several shortest routes exist, may I print any of them?

**Brute force:** Try every route that never repeats a cell, and keep the shortest. With $n$ open cells and at most 7 fresh neighbors after the first move, this takes up to about $8 \cdot 7^{n-2}$ routes, so the bound is exponential. The recursion needs $O(n)$ memory.

**Optimal approach:** Use breadth-first search (BFS) from the start, and store one parent for each cell.

The key insight is that BFS reaches cells in order of distance. The cell that first discovers a neighbor is therefore the step before it on some shortest route. That one fact per cell is enough to rebuild the whole route, so the queue only needs to hold single cells.

1. Return early if the matrix is empty or if either end is blocked.
2. Put the start in the queue and give it the parent `None`.
3. Take a cell from the queue. Stop if it is the goal.
4. For each open neighbor without a parent, record the current cell as its parent and add the neighbor to the queue.
5. Follow the parents from the goal back to the start, and reverse the list.

The parent map also serves as the visited set. If only the length is needed, process the queue one level at a time and count the levels.

**Why it is optimal:**

- **The route is shortest:** Every move costs 1. The queue holds cells in order of distance, and it only ever contains cells from two neighboring levels, $d$ and $d+1$. A cell at true distance $d+1$ touches a cell at distance $d$, so it is discovered no later than when that cell is processed. By induction, every cell gets its true distance, and its parent is exactly one step closer to the start.
- **Lower bound on time:** Take a square matrix with side $n$, where $n$ leaves remainder 1 when divided by 4. Fill every second row with a corridor, and join the rows at alternating ends. Almost half of the cells are inner corridor cells, and blocking any one of them cuts the only connection. An algorithm that skips such a cell gives the same answer whether it is open or blocked, so it is wrong on one of the two matrices. Every correct deterministic algorithm therefore reads $\Omega(n^2)$ cells in the worst case, and BFS matches this.

**Complexity:** Let the matrix have $R$ rows and $C$ columns, and let $L$ be the number of cells on the route. The number of directions is a constant.

| Function | Time | Extra memory |
| --- | --- | --- |
| `shortest_path_length` | $O(RC)$ | $O(RC)$ |
| `shortest_route` | $O(RC)$ | $O(RC)$ |
| `any_route` | $O(RC)$ | $O(RC)$ |
| `shortest_route_low_memory` | $O(RC)$ | $RC$ bytes, plus the frontier and the route |
| `format_route` | $O(L)$ for coordinates of bounded size | $O(L)$ |

**Variants:**

1. **Four directions:** Only the list of moves changes. The matrix `[[0,1],[1,0]]` has length 2 with eight directions and no route with four.
2. **Count moves:** Start the counter at 0. The failure value stays -1, so do not subtract 1 from it.
3. **Depth-first choice:** `any_route` uses an explicit stack, because a route of 5000 cells would exceed Python's default recursion limit of 1000. It marks a cell when the cell is popped, which gives a true depth-first order. It is correct for reachability and gives no promise about length. If the interviewer picks this search and still wants the shortest route, say that it would have to compare all simple routes, which is the brute force above.
4. **Tight memory:** `shortest_route_low_memory` stores one byte per cell, which is the number of the move that first reached the cell. Undoing these moves from the goal gives the route. On an open 300 by 300 matrix, I measured a peak of about 0.14 MB with `tracemalloc`. The dictionary version peaked at about 14.2 MB on the same matrix. The frontier is extra, and mazes with many branches can make it large.

**Follow-ups:**

1. **Print the route without a path in every entry:** Keep one parent per cell and rebuild the route once, at the end. The rebuild takes $O(L)$ time. If memory is still tight, store the move number in place of the parent's coordinates, as in variant 4.
2. **Why one search guarantees a shortest route:** BFS finishes every cell at distance $d$ before any cell at distance $d+1$. Depth-first search follows one branch to its end, so it can reach the goal by a detour first. On an open matrix with 2 rows and 3 columns, `any_route` returns `(0,0) -> (1,1) -> (0,2) -> (0,1) -> (1,2)`. That route has 5 cells, and the shortest has 3.
3. **Cost of a path in every entry:** If cells are marked when they are queued, at most $RC$ entries wait at once, and each path has at most $RC$ cells. This bounds the memory by $O((RC)^2)$. The cost depends on the matrix:
   - With eight directions on an open $n \times n$ matrix, the last frontier has about $2n$ cells with paths of length $n$. The memory is $\Theta(n^2)$, the same order as the parents. The copying alone still takes $\Theta(n^3)$ time.
   - Suppose a corridor of $\Theta(n^2)$ cells fills the top half and leads into an open bottom half. The frontier there grows to $\Theta(n)$ cells, and each one carries the long corridor. The memory becomes $\Theta(n^3)$, while the parents still take $\Theta(n^2)$.
4. **Below one byte per cell:** Two bits are enough. Store "not reached" or the distance modulo 3. Moves work in both directions, so the distances of two touching cells differ by at most 1. While walking back from a cell at distance $d$, any reached neighbor whose stored value equals $(d-1) \bmod 3$ is truly at distance $d-1$. If the caller lets me change the matrix, I can also write the marks into it.
5. **Cells with a cost:** BFS order is no longer correct, so use Dijkstra's algorithm with a heap. It needs costs that are not negative and takes $O(RC \log(RC))$ time. The parent idea stays, but a parent is updated whenever a cheaper way is found.
6. **Very large matrix with known ends:** I would try one of two methods. Neither improves the worst case.
   - **Search from both ends:** Expand one full level at a time, and stop at the first contact between the two sides. If the sides have finished radius $a$ and $b$ without contact, the distance is at least $a+b+1$. A contact during the next level gives a route of at most that length, so it is shortest. Keep one parent map per side and join the two halves.
   - **A\* search:** Use the larger of the row and column distances as the estimate with eight directions, and their sum with four. Neither estimate exceeds the true distance.
7. **No diagonal squeeze:** Before a diagonal move from $(r, c)$ to $(r', c')$, look at the cells $(r, c')$ and $(r', c)$. Reject the move if both are blocked. The rest of the code stays the same.

**Pitfalls:**

- Marking a cell when it leaves the queue lets the same cell enter the queue several times. Mark it when it is added.
- Python accepts index -1, so a missing lower bound check reads the opposite edge without an error.
- The start can be blocked, and in a single-cell matrix the start is also the goal.
- An empty matrix fails on `grid[0]` unless you check it first.
- The walk back produces the route in reverse order.
- Mixing up cells and moves gives an answer that is wrong by one.
- `list.pop(0)` takes linear time in the length of the list. Use `collections.deque`.

**How to say it in the interview:**

1. "I want to confirm the rules. I assume eight directions, a length that counts cells, and -1 when there is no route."
2. "BFS explores by distance, so its first arrival at the goal is shortest. Depth-first search uses a stack and finds some route, but it may find a long one first. I suggest BFS, unless you prefer the other."
3. "I will write the length version first and check it before the follow-up. I mark each cell when I add it to the queue, so the time is linear in the number of cells."
4. "To print the route, I store one parent per cell. The queue still holds single cells, and I walk back from the goal once and reverse."
5. "Let me trace a 2 by 2 matrix by hand. Then I will check an empty matrix, a single cell, a blocked goal and a case with no route."
6. "If memory matters, one byte per cell can hold the move that reached it. Two bits also work with the distance modulo 3."
