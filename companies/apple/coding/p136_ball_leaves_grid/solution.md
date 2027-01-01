# p136: Solution

The task, the first two examples and the limits come from the source. The variants and the follow-ups are mine.

**Clarifying questions:**

- Does a path end when the ball leaves, or can the ball come back?
- Are two exits from a corner cell two different paths? The first example says yes, because the corner of a 2 by 2 grid has two exits on the first move.
- May the ball visit a cell again?
- Does "at most" include paths that leave early?
- How large can the move limit be? The best method depends on it.

**Brute force:** Try all four directions in every step with a recursive function. This takes $O(4^K)$ time for a limit of $K$ moves. For $K = 50$ that is about $10^{30}$ calls. Many different paths reach the same cell after the same number of moves, so the function repeats the same work.

**Optimal approach:** Count paths by cell and not one at a time. Let `ways[r][c]` be the number of paths that are on cell $(r, c)$ after $k$ moves and have not left the grid. At the start, the first cell has 1 and every other cell has 0.

Repeat this step $K$ times.

1. Take each cell with a count above 0.
2. For each of the four directions, look at the neighbor.
3. If the neighbor is inside, add the count to that neighbor in a new grid.
4. If the neighbor is outside, add the count to the answer. Those paths end here.

The key insight is that the past of a path does not matter. Only the current cell and the number of used moves decide what can happen next.

This is the trace for the 2 by 2 grid with 2 moves from the corner $(0, 0)$.

| Move | Paths that leave | Counts that stay inside |
|---|---|---|
| 1 | 2 | 1 at $(0, 1)$ and 1 at $(1, 0)$ |
| 2 | 2 + 2 = 4 | 2 at $(0, 0)$ and 2 at $(1, 1)$ |

The answer is 2 + 4 = 6.

**Why it is optimal:** Each pair of a cell and a move number is handled once, with four simple updates. For the largest input of the source, that is $50 \cdot 50 \cdot 50 = 125{,}000$ pairs and at most 500,000 updates. I do not claim a lower bound. Variant 3 shows that another method is faster when the grid is tiny and the move limit is huge.

**Complexity:** The time is $O(mnK + mn)$ and the memory is $O(mn)$ for two grids.

**Variants:**

| Function | Time | Extra memory |
|---|---|---|
| `count_exit_paths` | $O(mn(K + 1))$ | $O(mn)$ |
| `count_exit_paths_everywhere` | $O(mn(K + 1))$ | $O(mn)$ |
| `count_exit_paths_with_walls` | $O(mn(K + 1))$ expected | $O(mn)$ |
| `count_exit_paths_huge_limit` | $O(S^3 (1 + \log K))$ with $S = mn + 1$ | $O(S^2)$ |

- **Every first cell:** Turn the question around. Let `best[r][c]` be the answer for a ball that begins at $(r, c)$ with the moves allowed so far. With one more move, the new value is the sum over the four directions. A neighbor inside gives its old value, and a neighbor outside gives 1. One run fills the whole table, so there is no need to run the base function $mn$ times.
- **Walls:** Drop every move onto a wall. The code keeps the counts in a dictionary, so it stores only the cells that hold at least one path. A ball in a closed room never leaves, and the answer is 0.
- **Huge move limit:** One move is a linear step, so it can be written as a matrix. Give each cell one state, and add one state called "outside" that leads only to itself. The answer is the "outside" entry after $K$ steps. Square the matrix again and again, and apply it to the vector for each binary digit of $K$ that is 1. For 16 cells and $K = 10^{18}$, this needs 59 squarings of a 17 by 17 matrix.

**Follow-ups:**

1. **Exactly the last allowed move:** Keep the number of exits from the final round only. It is also the answer for $K$ minus the answer for $K - 1$, modulo $10^9 + 7$.
2. **Chance of leaving:** Let $e_j$ be the exact number of paths that leave on move $j$. Each of them has the chance $4^{-j}$, so the result is $\sum_{j=1}^{K} e_j / 4^j$. Dividing the total count by $4^K$ is wrong, because short paths are more likely than long ones. The code can run the same step with fractions, and then each move carries one quarter of the chance of the cell.
3. **Modulus in every step:** The method uses only additions, and $(a + b) \bmod p$ depends only on $a \bmod p$ and $b \bmod p$. The reduced numbers must not be compared or divided as if they were the real counts.
4. **Recursive solution:** The plain version takes $O(4^K)$ time. To make it faster, store the result for each triple of row, column and moves left. There are at most $mn(K + 1)$ triples, so the time is $O(mn(K + 1))$. It also needs $O(mn(K + 1))$ memory, and its depth is at most $K$ plus a constant.
5. **Less memory:** The code above needs two grids. Color the cells like a chess board. Every move changes the color, so after $k$ moves all paths are on one color. One grid can therefore hold both layers. Fill the cells of the other color from their neighbors, add the exits of the old cells to the answer, and then clear the old cells. This halves the memory and keeps the same bound.

**Pitfalls:**

- Updating the same grid in place mixes paths of $k$ moves with paths of $k + 1$ moves.
- A corner has two exits, and a cell in a grid with one row has at least two. Counting one exit per edge cell is wrong.
- Adding the exits only after the last round misses the paths that left earlier.
- With `maxMove` equal to 0 the answer is 0, even at the edge.
- Mixing up `m` and `n` passes the tests on square grids, so test a 1 by 3 grid.
- In C++ or Java, the sum of two reduced numbers fits in a signed 32-bit integer only barely, because $2(10^9 + 6)$ is below $2^{31}$. The sum of four does not fit, so use a 64-bit type.

**How to say it in the interview:**

1. "A path ends when the ball leaves, and two exits from a corner count as two paths. I want to confirm both."
2. "Trying all paths is exponential, but paths on the same cell after the same number of moves have the same future."
3. "So I keep one count per cell and push it to the four neighbors in each round."
4. "A push that leaves the grid goes into the answer. I reduce the numbers in every step."
5. "I will trace the 2 by 2 example. It gives 2 after the first move and 6 after the second."
6. "The time is rows times columns times moves, and I need only two grids. If the move limit were huge and the grid tiny, I would use fast matrix powers."
