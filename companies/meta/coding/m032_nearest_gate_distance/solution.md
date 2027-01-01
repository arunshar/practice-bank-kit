# m032 solution: Distance from every room to its nearest gate

The source page asks for one breadth-first search that starts from all gates together, and it calls this pattern typical for Meta. It also names the two related problems in variants 1 and 2. The proofs, the code and the other variants are my own work.

**Clarifying questions:**

- Do I change the grid in place, or return a new one? The source says to fill the cells, so I assume in place.
- Which moves count? I assume the four side neighbors.
- What should an unreachable room hold? I assume that it keeps its large value.
- Can the grid be empty, or have no gate at all? I assume that both can happen.

**Brute force:** Start a breadth-first search from every empty room and stop at the first gate. One search can visit all $mn$ cells of a grid with $m$ rows and $n$ columns. There can be about $mn$ rooms, so the time is $O((mn)^2)$. The extra memory is $O(mn)$ for the queue and the visited set.

A second slow version searches from each gate in turn and keeps the smaller distance in every room. It costs $O(G \cdot mn)$ in the worst case for $G$ gates. The source says that interviewers reject this version.

**Optimal approach:** I run one breadth-first search that starts from all gates at the same time.

The key insight is to reverse the question. A step can be walked in both directions, so the distance from a room to a gate equals the distance from that gate to the room. I put every gate in the queue with distance 0. The search then reaches all cells at distance 1, then all cells at distance 2, and so on. The first time it reaches a room, it comes from the nearest gate. I write the distance at that moment and never change it again.

It helps to imagine one extra node that connects to every gate. The method is then an ordinary breadth-first search from that single node.

The grid also records which cells were visited. A room that still holds the large value has not been reached, and any other value means that the cell is a wall, a gate or finished. So I need no separate visited set.

In the first example, the queue starts with the gates `(0, 1)` and `(2, 3)`. The first layer gives 1 to `(0, 0)`, `(0, 2)`, `(1, 3)` and `(2, 2)`. The second layer gives 2 to `(1, 0)`, `(0, 3)` and `(2, 1)`. The third layer gives 3 to `(2, 0)`.

**Why it is optimal:** Take a grid where every cell is an empty room, so nothing changes. Suppose an algorithm finishes without reading one cell. If that cell were a gate, the correct output would differ, and the algorithm could not notice. So every correct algorithm must read all $mn$ cells of this grid, and the time bound $O(mn)$ matches that. I do not claim that the memory use is the minimum.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `fill_gate_distances` | $O(mn)$ | $O(mn)$ for the queue in the worst case |
| `nearest_zero_distances`, `minutes_until_all_rotten` | $O(mn)$ | $O(mn)$ |
| `nearest_gates` | $O(mn)$ | $O(mn)$ |
| `open_gate` | $O(1 + K)$, where $K$ is the number of changed cells | $O(1 + K)$ |
| `cheapest_gate_costs` | $O(mn \log(mn))$ | $O(mn)$ |

Each cell enters the queue at most once and looks at no more than 4 neighbors. A grid full of gates puts all $mn$ cells in the queue at the start, so the memory bound is reached.

**Variants:**

1. **Nearest zero:** This is the same search with the zeros as sources. There are no walls, so a grid with at least one 0 leaves no cell without an answer. The distance is then the plain row difference plus column difference to the nearest 0. Two sweeps also work without a queue. The first goes from the top left and uses the upper and left neighbors, and the second goes back from the bottom right and uses the other two. They need no extra memory besides the result.
2. **Rotting oranges:** The rotten oranges are the sources, and one layer of the search is one minute. The code keeps the fresh cells in a set and the current layer in a list. It stops as soon as the set is empty. This avoids the usual error of one minute too many, which comes from counting a last layer that reaches nothing. If fresh cells are left when the layers run out, the answer is -1.
3. **Which gate:** I carry the gate's position along with the search. The gates enter the queue sorted by row and then column. By induction, the cells inside each layer also leave the queue sorted by their gate. So the first cell that reaches a room at the smallest distance carries the smallest gate, and this settles ties without a comparison.
4. **A new gate opens:** I set the cell to 0 and search outward only from it. I continue through a neighbor only when the new distance is strictly smaller than the stored one. Stopping early is safe. If a cell $u$ does not improve, the old gates serve it at least as well. Every cell whose path from the new gate goes through $u$ is then served at least as well by the old gates too.
5. **Slow rooms:** The costs differ, so layers no longer work, and I use Dijkstra's algorithm from all gates with a heap. The cost to leave a room does not depend on the direction. The first finished neighbor has the smallest total, so it gives the room its final value. Each room therefore enters the heap only once. If the cost depended on the pair of cells, I would need the usual rule that updates a value when a cheaper path appears.

**Follow-ups:**

1. **A search from every gate or room:** A search from every gate costs $O(G \cdot mn)$, and it is fine only when $G$ is a small constant. With $G$ close to $mn / 2$ it is quadratic in the number of cells. A search from every room costs $O((mn)^2)$ in the worst case. It is acceptable when only a few rooms need an answer, because each search stops at its first gate. For $10^6$ cells that all need an answer, the bound is about $10^{12}$ steps.
2. **Depth-first search:** A plain version that marks each cell once is wrong, because it can reach a room first by a long path. It becomes correct if it revisits a room whenever it finds a shorter distance. That version can visit cells many times, and a recursive one can exceed Python's default limit of 1000 calls on a long corridor.
3. **Diagonal steps:** If a diagonal step costs 1, I use 8 neighbors and nothing else changes. I would ask whether a diagonal step may pass between two walls that touch at a corner. If a diagonal step costs more than a straight one, I need Dijkstra's algorithm.
4. **A gate closes:** This is harder than opening one, because distances grow. I keep the result of `nearest_gates`. I clear every cell that belongs to the closed gate, including the gate itself. Then I search inward again from the finished cells on the border of that area. Those cells have different distances, so I insert them by distance, for example with a heap or with one bucket per distance. All other cells keep a gate that is still open at the same distance, so they stay correct. The simple alternative is to restore the original grid and fill it again in $O(mn)$.
5. **A grid that does not fit in memory:** I split the grid into tiles and give each tile to a worker. The workers advance one layer at a time and exchange the cells on their shared borders after each layer. The number of rounds equals the largest distance. To reduce the rounds, a worker can finish its whole tile before it exchanges borders, and then lower a distance later if a neighbor sends a smaller one.

**Pitfalls:**

- Marking a room when it leaves the queue lets the same room enter up to four times. That wastes time and memory, and it gives a wrong count in `open_gate`. I mark a room when it enters.
- The source describes its 4 by 4 example with the row difference plus the column difference. That shortcut holds only when no wall blocks the way. The top-right room of our own 4 by 4 example shows the difference.
- In the orange problem, adding a minute for the last layer, which reaches nothing, gives an answer that is 1 too large.
- Python accepts `grid[-1]`, so a missing lower bound check silently wraps to the opposite side of the grid.
- `list.pop(0)` takes linear time. A `deque` removes from the front in constant time.
- A wall is `-1`, which is smaller than every distance. A comparison such as "the stored value is larger" skips walls safely, but "the stored value is not equal" does not.

**Practice target:** The source suggests writing the search from memory in under 10 minutes, and practicing the base problem with variants 1 and 2 as a set of three.

**How to say it in the interview:**

1. "I will confirm the rules first: four directions, changes in place, and unreachable rooms keep the large value."
2. "A search from every room works, but it repeats a lot of work and is quadratic in the number of cells."
3. "Distances are the same in both directions, so I will search from the gates. I put all gates in one queue at distance 0."
4. "The search moves outward one layer at a time, so the first visit to a room gives its shortest distance. The grid itself tells me which rooms are not visited."
5. "Each cell enters the queue at most once, so the time and the memory are linear in the number of cells."
6. "The same search solves the nearest zero problem, where the zeros are the sources. It also solves the rotting oranges, where one layer is one minute."
7. "I will trace a small grid with two gates and one wall, and then check a grid with no gate and a room that is cut off."
