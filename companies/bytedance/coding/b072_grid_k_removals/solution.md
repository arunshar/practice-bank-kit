# b072 solution: Grid shortest path with k obstacle removals

**Clarifying questions:**

- Does the length count steps or cells? I count steps.
- Are moves limited to four directions? I assume yes.
- Can the start or the target be an obstacle? I allow it, and removing it uses one unit of `k`.
- Is `k` a maximum or an exact count? I treat it as a maximum.
- Should I return the length or the route itself? I return the length first and add the route if asked.
- How large are the grid and `k`? The sizes decide whether a state per cell and budget is affordable.

**Brute force:** List every simple path from the start to the target, drop each path with more than $k$ obstacles, and keep the shortest one. A simple path has at most $mn$ cells and at most 3 choices after its first step, so the count is bounded by $O(3^{mn})$. The other direct method removes every set of at most $k$ obstacles and runs a BFS each time. With $w$ obstacles it costs $O\left(mn \sum_{i=0}^{k} \binom{w}{i}\right)$.

**Optimal approach:**

The base question is a plain breadth-first search (BFS). All steps cost 1, so BFS reaches cells in order of distance. The first time it takes the target from the queue, it has the answer.

The extended question needs a richer state. Two visits to the same cell can differ, because one walker may still have removals left and the other may have none. The state is therefore `(row, col, removals left)`. Entering a free cell keeps the budget, and entering an obstacle lowers it by one.

The key insight is that most of these states can be skipped. BFS sees visits to a cell in order of steps. A later visit has taken at least as many steps, so it helps only when it has strictly more removals left. One number per cell, `most_left[r][c]`, is enough to decide this.

A shortcut handles large budgets. A route that only moves right and down has $m + n - 1$ cells, so it has $m + n - 3$ cells besides the two corners. If $k$ covers those cells plus any blocked corner, the answer is the Manhattan distance $m + n - 2$.

Example 3 with `k = 1` shows why the budget belongs in the state. The walker can break column 3 and reach column 4 early with no budget left, but then the solid wall in column 5 stops it. The slower free route arrives at the same cell with one removal left, and it finishes in 12 steps. A search that marks each cell as visited once returns `-1` here.

**Why it is optimal:**

- **BFS is correct on the state graph:** Every step has cost 1, so BFS over all states finds the fewest steps to any state at the target.
- **The pruning is safe:** Suppose visit A reaches a cell no later than visit B and has at least as many removals left. Any way to finish from B also works from A, with the same added steps and the same removals. B can be dropped without changing the answer.
- **Revisits do no harm:** The search charges again if a route enters the same obstacle twice. A shortest route never repeats a cell, because cutting out the loop gives a shorter route that uses no more budget.
- **The shortcut is exact:** Each step changes the row or the column by one, so no route is shorter than $m + n - 2$. The budget test shows that one such route is affordable.
- **Lower bound for the base question:** Take a grid whose free cells form one winding corridor with $\Theta(mn)$ cells. Blocking any one corridor cell changes the answer to `-1`. A correct algorithm must therefore read every corridor cell, so it needs $\Omega(mn)$ time, and BFS matches this bound.
- **The factor of k:** I do not claim a matching lower bound for the extended question. I only claim the upper bound below.

**Complexity:** Let the grid be $m \times n$.

- **Base question:** It takes $O(mn)$ time and $O(mn)$ space.
- **Extended question:** `most_left` for a cell rises strictly from one accepted visit to the next, so each cell is accepted at most $k + 1$ times. The shortcut ends the search when $k \ge m + n - 1$. The time and the worst-case queue space are both $O(mn \cdot \min(k + 1, m + n))$. The pruning table itself needs only $O(mn)$ space.
- **Recursion:** No function is recursive, so Python's default recursion limit of 1000 does not matter.

**Variants:**

1. **Return the route:** Store a parent for each accepted state and walk back from the target. The key must include the removals left. A parent stored per cell can be overwritten by a later visit with a different budget, and the rebuilt route can then break the limit. The parent map holds up to $O(mn \cdot \min(k + 1, m + n))$ states, and the time bound stays the same. This function does not use the shortcut, but a huge $k$ is still safe. The first visit to a cell uses a shortest way there, so it has used at most $m + n - 1$ removals, and each later accepted visit has used fewer.
2. **Fewest removals:** The cost is now 0 for a free cell and 1 for an obstacle, and the number of steps does not matter. A 0-1 BFS puts cost-0 moves at the front of a deque and cost-1 moves at the back. The deque stays sorted by cost, so the search takes $O(mn)$ time. The extended question has an answer exactly when this value is at most $k$.

**Follow-ups:**

1. **Allow up to k removals:** This is the extended question above. I would say the state change first, then the pruning rule, and then the time bound.
2. **Very large k:** The shortcut returns $m + n - 2$ at once when the budget covers a right-and-down route. This also caps the useful part of $k$ near $m + n$, so a huge $k$ does not slow the search.
3. **Shortest length for every budget from 0 to k:** Run one search that tracks removals used, and turn the shortcut off. Do not stop at the first arrival at the target. Each accepted arrival at the target takes at least as many steps as the one before and uses strictly fewer removals. An arrival with $s$ steps and $u$ removals answers every budget from $u$ upward that has no answer yet. The time bound is one search with budget $k$, which is $O(mn(k + 1))$.
4. **Different positive costs to enter cells:** BFS order no longer matches cost, so I use Dijkstra with a heap keyed by cost. The pruning rule still works if I apply it when a state leaves the heap, because states leave in order of cost. With $S = mn(k + 1)$ states, the time is $O(S \log S)$.
5. **Faster search in practice:** A* with the Manhattan distance to the target is a good fit, because that estimate never exceeds the true remaining steps. For one cell the estimate is fixed, so visits to that cell leave the heap in order of steps. The pruning is therefore safe at the time of removal from the heap. The worst case does not improve, and the heap adds a log factor.

**Pitfalls:**

- Marking a cell as visited once, without its budget, gives wrong answers. Example 3 catches this bug.
- Using `>=` instead of `>` in the pruning test adds the same state again and again, so an unreachable target can make the search run forever.
- A blocked start or target is easy to forget, both in the starting budget and in the shortcut.
- The shortcut constant is easy to get wrong by one. A solid 3 by 4 grid needs exactly 6 removals.
- Python accepts index `-1` and reads the last row or column, so the lower bound check must be explicit.
- Marking states when they leave the queue, and not when they enter it, puts many duplicates in the queue.

**How to say it in the interview:**

1. "I will count steps, use four directions, and treat a blocked start or target as one removal. Please tell me if you want something else."
2. "With no removals this is plain BFS in $O(mn)$, because every step costs the same."
3. "With removals, the cell alone is not enough, because two visits can have different budgets. My state is the row, the column and the removals left."
4. "BFS gives visits in order of steps, so I keep only a later visit that has strictly more removals left. One number per cell stores that."
5. "If the budget covers a right-and-down route, I return the Manhattan distance. The total time is $O(mn \cdot \min(k + 1, m + n))$."
6. "I will trace a small grid where breaking the first wall is a trap, and then test a single cell, a blocked start and a solid grid."

**Notes on the source:** The source had only a summary and no examples, so there was no example to check. For the follow-up, it names the state (row, column, removals left) that this solution uses. The tests compare the code with a search over all simple paths on small grids. They also compare it with an unpruned BFS on larger grids.
