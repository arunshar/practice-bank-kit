# g107: solution

**Clarifying questions:**

- Does each row and column hold at most one flower, or exactly one?
- May two houses share one flower?
- May a flower sit next to no house at all?
- Should I return one placement, a boolean, or all placements?
- How large is $N$? Do diagonal cells count as neighbors?

**Brute force:** Give each row one of $N+1$ options (a column, or no flower). Then check the columns and the houses. This tries $(N+1)^N$ grids at $O(N^2)$ each. With "exactly one" you can try the $N!$ permutations.

**Optimal approach:** Fill the grid one row at a time and backtrack.

1. Keep a bit mask of used columns, so the column rule costs one test.
2. A house in row $r-1$ only sees rows $r-2$, $r-1$ and $r$. So row $r-1$ is final once you choose row $r$. Check it at once, and cut the branch if a house has zero or two flowers.
3. The no-sharing rule depends only on the grid. A cell that touches two or more houses is never plantable, so remove it before the search.

This backtracking is the answer to write first. The key insight for the faster version is that the rest of the search depends only on four things. They are the row, the used columns, and the flower columns of the last two rows. Two histories with the same four values have the same completions, so cache the result for each state.

**Why it is optimal:** For all placements, the output itself can be huge. A grid with no houses under "exactly one" has $N!$ answers, and writing them costs $\Omega(N^2 \cdot N!)$ cells. The cached search never enters a branch without an answer during enumeration, so it pays at most $O(N^2)$ extra walking per answer after the states are decided. For the yes/no version I do not claim a matching lower bound. I also have no proof that a polynomial algorithm does not exist. The cache is still a real gain over plain backtracking, since $2^N$ grows much more slowly than $N!$.

**Complexity:** Let $S$ be the number of answers.

| Method | Time (yes/no) | Extra space |
|---|---|---|
| Plain backtracking, exactly one | $O(N \cdot N!)$ | $O(N^2)$ |
| Cached search, exactly one | $O(2^N N^3)$ | $O(2^N N^2)$ |
| Cached search, at most one | $O(2^N N^4)$ | $O(2^N N^3)$ |

Under "exactly one" the row number equals the number of used columns, which removes a factor of $N$. Each row check is a few bit operations, counted here as $O(1)$. Listing all answers adds $O(S N^2)$.

**Variants:**

- **Exactly one:** Remove the "no flower" option. $N$ rows with distinct columns then fill every column.
- **No sharing:** Filter the plantable cells once, as in step 3.
- **Every flower must belong to a house:** The code does not cover this reading. You would require each plantable cell to touch exactly one house, which is a change to the same filter.

**Follow-ups:**

- **Return all valid grid states:** Do not stop at the first success. Record the column of each row, and draw the grid at every leaf. Say that the answer count can be $N!$, or larger under "at most". The cache still helps, because it tells you which branches hold at least one answer.
- **Only count the answers:** Store a count in the cache in place of a boolean, and add the counts of the children. The number of states stays the same.
- **Few houses and a large grid (exactly one):** Choose a neighbor cell for each house first. Then complete the remaining rows and columns with bipartite matching, using only cells that touch no house. I have not implemented this.

**Pitfalls:**

- Checking a house in row $r$ before row $r+1$ is chosen rejects valid grids.
- Forgetting to check the last row after the final choice accepts houses with no flower.
- Treating "exactly one adjacent flower" as "at least one" is wrong.
- Returning `[]` for "no answer" is ambiguous. The empty grid's answer is `[]`, so use `None`.
- One recursive call per row hits Python's default limit of 1000 on very large grids. The code caps $N$ at 500, and `find_placement` rebuilds its answer in a loop.

**How to say it in the interview:**

1. "Let me confirm the rules: at most or exactly one per row and column, and whether houses may share a flower."
2. "This looks like N-Queens without the diagonal rule, plus a local rule around each house."
3. "I will place row by row and keep a set of used columns."
4. "A house row becomes final after the next row is chosen, so I prune there, and I check the last row at the leaf."
5. "For all answers I keep searching after a success and save a copy at each leaf."
6. "If $N$ grows, I cache on the row, the used columns and the last two flower columns, which gives at most about $2^N N^2$ states in place of $N!$ paths under the exactly-one rule."
