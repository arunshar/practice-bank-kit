# f053 solution: 01 Matrix: distance to the nearest zero

The listing tags this problem with grid, breadth-first search and dynamic programming. The rest of this page is my own work.

**Clarifying questions:**

- Which moves count? I assume the four side neighbors.
- Can I walk through ones? I assume yes, because nothing blocks a path in the base problem.
- Do I return a new matrix, or may I change the input? I assume a new matrix.
- Is there always a zero? I assume yes, and I raise an error when there is none.

**Brute force:** For each cell, compare it with every zero and keep the smallest value of $|r - a| + |c - b|$. This formula is correct because no cell blocks a path. With $m$ rows, $n$ columns and $Z$ zeros the time is $O(mn(1 + Z))$, which is $O((mn)^2)$ in the worst case. The list of zeros takes $O(Z)$ extra memory. The tests use this method as the reference.

**Optimal approach:** I run one breadth-first search that starts from all zeros at the same time.

The key insight is to reverse the question. A step can be walked in both directions, so the distance from a cell to a zero equals the distance from that zero to the cell. I put every zero in the queue with distance 0. The search then reaches all cells at distance 1, then all cells at distance 2, and so on. The first visit to a cell comes along a shortest path from its nearest zero. I write the distance at that moment and never change it again.

It helps to imagine one extra node that connects to every zero. The method is then an ordinary breadth-first search from that single node.

In the second example, the queue starts with the five zeros. The first layer gives 1 to `(1, 1)`, `(2, 0)` and `(2, 2)`. The second layer gives 2 to `(2, 1)`, and then the queue runs empty.

**Why it is optimal:** The result has $mn$ entries, and any algorithm must write each one. So the time is at least proportional to $mn$, and the search matches this bound. The memory of the search is not the minimum, because variant 1 needs only $O(1)$ extra memory for the same distances.

**Complexity:**

| Function | Time | Extra memory beyond the result |
|---|---|---|
| `nearest_zero_distances` | $O(mn)$ | $O(mn)$ for the queue in the worst case |
| `overwrite_with_distances` | $O(mn)$ | $O(1)$ |
| `nearest_zero_positions` | $O(mn)$ | $O(mn)$ |
| `nearest_zero_distances_diagonal` | $O(mn)$ | $O(mn)$ |
| `nearest_zero_distances_with_walls` | $O(mn)$ | $O(mn)$ |
| `add_zero` | $O(K)$, where $K$ is the number of changed cells, or $O(1)$ when none change | $O(K)$ |

Each cell enters the queue at most once and looks at 4 or 8 neighbors. A matrix full of zeros puts all $mn$ cells in the queue at the start, so the memory bound is reached.

**Variants:**

1. **Tight memory:** I use dynamic programming in two passes over the matrix.
   - The first pass goes from the top left to the bottom right. Each one becomes 1 plus the smaller of the values above and to the left.
   - The second pass goes from the bottom right to the top left. It lowers a cell to 1 plus the value below or to the right when that is smaller.
   - No value is ever too small, because each one is the length of a real path or a placeholder of at least $m + n$. The largest real distance is $m + n - 2$.
   - No final value is too large. If the nearest zero is above and to the left, the first pass already finds it. If it is $a$ rows up and $b$ columns to the right, the first pass gives at most $a$ to the cell $b$ columns to the right, and the second pass carries this value left. If it is $a$ rows down and $b$ columns to the left, the first pass gives at most $b$ to the cell $a$ rows down, and the second pass carries this value up. If it is below and to the right, the second pass finds it alone.
2. **Which zero:** I carry the position of the zero along with the search. The zeros enter the queue sorted by row and then column. By induction, the cells inside each layer also leave the queue sorted by their zero. So the first cell that reaches a neighbor carries the smallest zero among the nearest ones, and this settles ties without a comparison.
3. **Eight directions:** I run the same search with eight moves. The distance equals $\max(|r - a|, |c - b|)$ for the best zero $(a, b)$, and the tests check it that way.
4. **Walls:** I run the same search and skip the walls. A cell that the search never reaches keeps `None`. The distance formula from the brute force no longer holds, because a path may have to go around a wall.
5. **A cell becomes zero:** I set the cell to 0 and search outward only from it. I continue through a neighbor only when the new distance is strictly smaller than the stored one. Stopping early is safe. If a cell does not improve, the old zeros serve it at least as well. Every cell whose path from the new zero goes through it is then served at least as well by the old zeros too.

**Follow-ups:**

1. **A search from every cell:** It costs $O((mn)^2)$ in the worst case, for example when the only zero is in a corner. For $10^4$ cells the bound is about $10^8$ steps, and for $10^6$ cells it is about $10^{12}$. It is acceptable when only a few cells need an answer, because each search stops at its first zero.
2. **Depth-first search:** A plain version that marks each cell once is wrong, because it can reach a cell first by a long path. It becomes correct if it visits a cell again whenever it finds a shorter distance, but then it can repeat a lot of work. A recursive version can also pass Python's default limit of 1000 calls.
3. **Walls and the two methods:** The breadth-first search still works. The two passes do not, because their proof needs a shortest path that turns only once. A path around walls can turn many times. For example, a spiral corridor can need many more passes before the values stop changing.
4. **A zero becomes a one:** This is harder than adding a zero, because distances grow. I keep the result of `nearest_zero_positions` and clear every cell that belongs to the removed zero. Then I search inward again from the finished cells on the border of that area. Those cells have different distances, so I insert them in order of distance, for example with a heap. All other cells keep a zero that still exists at the same distance. If the removed zero was the last one, there is no valid answer. The simple alternative is to solve the whole matrix again in $O(mn)$.
5. **A matrix on disk:** I use the two passes, because each one needs only the current row and the one before it. The first pass reads rows from top to bottom and writes its values to a new file. The second pass reads that file from the last row to the first. The memory is $O(n)$, and the disk access is sequential. The result comes out in reverse row order, so I write each row at its fixed offset.
6. **Straight-line distance:** Counting steps no longer works, because the nearest zero in a straight line can differ from the nearest one in steps. The squared distance splits into a row part and a column part. I first find the nearest zero inside each column in two passes. Then, for each row, I take the minimum over columns $c'$ of $(c - c')^2 + g(c')^2$, where $g(c')$ is the column distance. That minimum is a lower envelope of parabolas, and one scan with a stack computes it. The total time is still $O(mn)$. This is known as the exact Euclidean distance transform.

**Pitfalls:**

- Marking a cell when it leaves the queue lets the same cell enter several times. I mark a cell when it enters.
- A single pass from the top left misses zeros below and to the right. For example, the first cell of `[[1, 0]]` then keeps the placeholder.
- Python accepts `mat[-1]`, so a missing lower bound check silently wraps to the opposite side of the matrix.
- `list.pop(0)` takes linear time. A `deque` removes from the front in constant time.
- The ones in the input look like the distance 1. A search that uses the input as its own visited marker mixes them up, so I use a separate result filled with `None`.

**How to say it in the interview:**

1. "I will confirm the rules first: four directions, ones do not block, and there is at least one zero."
2. "Comparing every cell with every zero works, but it is quadratic in the number of cells."
3. "Distances are the same in both directions, so I will search from the zeros. I put all zeros in one queue at distance 0."
4. "The search moves outward one layer at a time, so the first visit to a cell gives its shortest distance. Each cell enters once, so time and memory are linear."
5. "I will trace the three by three example, and then check a single row and a matrix with one zero in a corner."
6. "If memory matters, two passes over the matrix give the same distances with constant extra space, but only while there are no walls."
