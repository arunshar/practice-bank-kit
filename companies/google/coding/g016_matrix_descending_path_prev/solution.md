# g016 solution: 2D descending path with a look-back

**Clarifying questions:**

1. Do you want the longest walk or the number of walks? Is length counted in cells or in steps?
2. Can I move in four directions only, or are diagonals allowed?
3. Does "smaller than the current or previous cell" mean strictly smaller? Are equal values ever allowed?
4. What does the first step compare against, given that it has no previous cell?
5. May the walk visit the same cell twice if each step still follows the rule?
6. How large can the grid be, and can values be negative or very large?

**Brute force:**

Start a DFS at every cell and try every legal next step, carrying the previous value along. Record the deepest walk found. The number of walks can grow exponentially with the grid size, so the time is exponential in the worst case. The space is the recursion depth, which is $O(mn)$.

**Optimal approach:**

The rule depends on two cells, so the DP state is the pair (previous cell, current cell). The current cell alone is not enough, because the same cell can allow different next moves depending on where the walk came from. Each cell has at most four incoming directions, plus a special "start" state with no previous cell. That gives at most $5mn$ states.

Define $L(p, c)$ as the number of cells on the longest legal walk that has just moved from $p$ to $c$, counting $c$ itself. Then

$$L(p, c) = 1 + \max\big(0,\ \max_{n} L(c, n)\big),$$

where $n$ ranges over neighbors of $c$ with $v(n) < \max(v(p), v(c))$. For the start state, the condition is $v(n) < v(c)$. The answer is the largest $L(\text{start}, c)$ over all cells $c$.

The key insight is that this state graph has no cycles, so memoization is safe. The pair key $(\max(v(p), v(c)),\ v(c))$ strictly decreases in lexicographic order on every step. When $v(c) \ge v(p)$, the first part stays at $v(c)$ and the second part falls to $v(n) < v(c)$. When $v(c) < v(p)$, the first part falls from $v(p)$ to $\max(v(c), v(n))$, which is below $v(p)$. A strictly decreasing key cannot repeat, so no state repeats.

A walk can still revisit a cell. For example, in the row `5 3 4`, the walk 5, 3, 4, 3 returns to the 3, because 4 is smaller than the earlier 5. It never revisits a state, though, so the walk always ends.

`solution.py` evaluates the recurrence with an explicit post-order stack, so a long walk does not hit Python's recursion limit.

**Why it is optimal:**

Any correct algorithm must read every cell, because changing one unread value can change the answer. That gives a lower bound of $\Omega(mn)$. The DP visits each of the at most $5mn$ states once and checks at most four neighbors per state, so it runs in $O(mn)$ time. This matches the lower bound.

**Complexity:**

Time is $O(mn)$ for four directions. For eight directions it is still $O(mn)$, with at most $9mn$ states and eight neighbors per state. Space is $O(mn)$ for the memo table and the explicit stack.

**Variants:**

- **Classic rule (smaller than current only):** The look-back no longer matters, so the state shrinks to one cell. This is the standard decreasing-path DP with $mn$ states. The same code handles it with `rule="current"`.
- **Both rule (smaller than current and previous):** The recurrence keeps the pair state and changes only the step test to $v(n) < \min(v(p), v(c))$. Every step still goes strictly down from the current cell, so the graph stays acyclic. Use `rule="both"`.
- **Eight directions:** Only the neighbor list changes. The acyclic argument does not depend on adjacency. Use `diagonal=True`.
- **Count the walks:** Replace max with sum. Define $C(p, c) = 1 + \sum_n C(c, n)$ modulo $10^9 + 7$, which counts walks that start at state $(p, c)$, including the walk that stops there. The total is the sum of $C(\text{start}, c)$ over all cells. Use `count_descending_paths`.
- **Return the walk:** Run the same DP, then start from the best start state and repeatedly move to the child with the largest $L$. Use `longest_descending_path_cells`.

**Follow-ups:**

1. **Why the walk ends:** The key $(\max(v(p), v(c)), v(c))$ strictly decreases on every step, as shown above. A strictly decreasing sequence over a finite set of keys must stop. So the number of steps is at most the number of states, about $5mn$.
2. **The state:** The state is the ordered pair (previous cell, current cell). The current cell alone fails, because `5 3 4` lets you step from 3 to 4 only when you came from the 5. Storing the previous cell as a direction index (0 to 3, plus a start marker) keeps the table at five integers per cell.
3. **Large grids:** Recursion depth can reach the walk length, which can be in the millions, so use an explicit stack. Another option is to sort states by the decreasing key and fill the table bottom-up in increasing key order. That costs $O(mn \log(mn))$ for the sort and needs no stack. Store the memo as a flat array of size $5mn$, indexed by cell and incoming direction, in place of a dictionary. With 32-bit integers, a $2000 \times 2000$ grid needs about 80 MB.
4. **Look-back of `k` cells:** The rule becomes "next value smaller than the maximum of the last `k` values." The state must then hold the last `k` cells in order, because the oldest cell leaves the window on each step. The number of states grows to about $mn \cdot 4^{k-1}$, so the DP is practical only for small `k`. The same decreasing-key argument still shows that the state graph is acyclic.
5. **Simple paths only:** Forbidding repeated cells turns this into a longest simple path problem on a grid graph. Longest simple path is NP-hard on general graphs, and Hamiltonian path stays NP-complete even on grid graphs. The descent rule restricts the edges, so this hardness does not transfer automatically, but no simple polynomial DP is known for this form. A strong answer offers DFS with a visited set, pruning by an upper bound, and a bitmask DP over visited cells for very small grids.
6. **Non-strict comparisons:** With "smaller than or equal," two adjacent equal cells form a cycle, so the longest walk can be infinite. You would first find the strongly connected components of the state graph. Any component with a cycle makes the answer unbounded. Otherwise you run the same DP on the condensed graph, or you switch to simple paths.

**Pitfalls:**

- Memoizing on the current cell alone gives wrong answers. The memo then stores a value that depends on which neighbor reached the cell first, so the grid `[[5, 3], [1, 4]]` can come back with the wrong length.
- Applying the look-back on the first step is a bug, because the first step has no previous cell. Treat the previous value as missing, not as zero or minus infinity.
- Using a visited set to "prevent cycles" silently changes the problem. It blocks legal revisits such as 5, 3, 4, 3.
- Equal values must never allow a step. A grid of all 2s has the answer 1.
- Recursive DFS in Python crashes on a long strictly decreasing strip. The test suite includes a 3000-cell strip for this reason.
- An empty grid or a grid with an empty row must return 0 without indexing `grid[0][0]`.
- The count variant must take the modulus inside the DP, or the numbers grow very large.

**How to say it in the interview:**

1. "I will restate the rule as: the next value must be strictly smaller than the larger of the previous and current values. I will assume four directions, strict comparisons, and allowed revisits. Please correct me if any of these are wrong."
2. "A plain DFS from every cell works but is exponential. The rule looks one step back, so the DP state has to be the pair of previous cell and current cell, which gives at most five states per cell."
3. "Before I memoize, I need the state graph to be acyclic. The pair key, made of the larger of the two values and then the current value, strictly decreases on every step. So no state repeats, and the walk always ends, even though a cell can repeat."
4. "The recurrence is one plus the best child, and the answer is the best start state. I will write it with an explicit stack so a long walk does not overflow the recursion limit."
5. "This is $O(mn)$ time and space, which matches the cost of reading the grid. Then I will test it on `[[5, 3], [1, 4]]`, where the look-back raises the answer from 2 to 4, and on the all-equal grid."
6. "For extensions, counting walks swaps max for sum, eight directions change only the neighbor list, and a look-back of `k` cells makes the state grow exponentially in `k`."
