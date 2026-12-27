# q017 solution: Can the goal cell be reached on a grid with obstacles

The listing says that depth-first search (DFS) or breadth-first search (BFS) solves the problem, and that the interviewer expects a complexity discussion.

**Clarifying questions:**

- May I move in 4 directions or in 8? I assume 4.
- How are obstacles marked? I use 1 for an obstacle and 0 for a free cell.
- Can the start or the goal be blocked, and can they be the same cell? A blocked end gives `False`. A free cell reaches itself.
- Do you need only yes or no, or also the route or its length? This decides between DFS and BFS.
- May I change the input grid? I assume not.
- How large is the grid, and will there be many queries on it?

**Brute force:** Try every path that does not repeat a cell, and undo each step when it fails. This is correct, but it can explore the same cell through many different paths. On an open $k \times k$ grid, the paths that only go right or down already number $\binom{2k-2}{k-1}$, which grows exponentially in $k$. A slower but polynomial option sweeps the whole grid and marks each free cell that touches a marked cell. Each useful sweep marks at least one cell, so there are at most $mn$ sweeps and the time is $O((mn)^2)$. The tests use a method of this second kind as an independent check.

**Optimal approach:** Treat each free cell as a node, with an edge between free neighbors. The question is then whether two nodes lie in the same connected part of the graph.

The key insight is that a cell never needs a second visit. What you can reach from a cell does not depend on how you got there. So I mark a cell the first time I see it and never add it again.

I run DFS with my own stack:

1. Check that both cells are inside the grid, and return `False` if either one is blocked.
2. Push the start and mark it.
3. Pop a cell and look at its 4 neighbors. Skip obstacles and marked cells.
4. If a neighbor is the goal, return `True`. Otherwise mark it and push it.
5. If the stack runs empty, return `False`.

The code copies the grid into one flat array with a blocked border. The border replaces the bounds checks, and the copy also stores the marks. In an interview, a nested grid with a visited set and an explicit bounds check is just as good.

**Why it is optimal:** The search is correct for two reasons. It enters only free neighbors of cells it already reached, so every marked cell is reachable. Suppose a reachable goal were missed. Follow a route from the start to the goal, and take the first cell on it that was not marked. The cell before it was marked and later popped, so this cell was checked and marked too. That is a contradiction.

The time also matches a lower bound in the worst case. Take a grid whose free cells form one winding corridor. Full rows alternate with rows that have one gap, so the corridor can hold at least $mn/2$ cells. Put the start and the goal at its two ends. Every corridor cell lies on the only route. If a correct algorithm skipped one of them, blocking that cell would change the answer without the algorithm noticing. So the worst case needs $\Omega(mn)$ reads.

**Complexity:** The time is $O(mn)$. Each cell enters the stack at most once, and each one checks 4 neighbors. The space is $O(mn)$ for the marks and the stack.

**Variants:**

- **Eight directions:** Add the four corner offsets. Each cell checks 8 neighbors, so the bounds stay the same.
- **Return a route:** I use BFS here, because it reaches cells in order of their distance and therefore finds a shortest route. Each cell stores the cell it was reached from. The code searches from the goal back to the start, so the stored links already point forward along the route. This works because every move can be reversed. The time and space are $O(mn)$.
- **Many queries while obstacles disappear:** Union-find keeps one group per connected part. Building it joins each free cell with its free neighbors. A query compares two group representatives. Opening a cell joins it with at most 4 neighbors, or 8 with corner moves. With union by size and path halving, a sequence of operations costs $O(\alpha(mn))$ amortized time each, where $\alpha$ is the inverse Ackermann function. That value is below 5 for any grid that fits in memory. The build takes $O(mn \, \alpha(mn))$ time.

**Follow-ups:**

1. **Complexity:** The time is $O(mn)$ because marking lets each cell enter once, and the number of edges is at most $2mn$. The marks take $O(mn)$ space in every case. The waiting cells differ between the two methods. On a fully open grid, a BFS queue holds at most two neighboring distance levels, which is $O(m+n)$ cells. The DFS stack can be much larger there. When the search of `can_reach` covers a whole open grid of 200 by 200 cells from a corner, I measured a peak of about 19,900 waiting cells, which is half the grid. The worst-case bound is $O(mn)$ for both.
2. **Shortest route:** Yes, I would switch to BFS. DFS returns the first route it finds, and that route can be much longer than needed. For a yes or no answer, both methods are equally correct.
3. **Less memory:** If I may change the grid, I write the marks into it, which removes the separate visited structure. The stack or queue remains. If I may not change it, I can use one bit per cell for the marks. I would also tell the interviewer that writing into a shared grid is unsafe when other code reads it.
4. **Long winding route:** A recursive DFS can go as deep as the number of free cells on the route. Python's default recursion limit is 1000, so it would fail on a grid of modest size. My stack is a normal list, so it does not have this limit. For one query between far cells, I can also search from both ends and stop when the two searches meet. This often visits fewer cells, but the worst case stays $O(mn)$.
5. **Many queries on a fixed grid:** I label every connected part once in $O(mn)$ time. Each query then compares two labels in $O(1)$ time. If obstacles can also disappear, I use the union-find class.
6. **Cells become blocked again:** Union-find cannot split a group, so it does not support this directly. The simple answer is to relabel after a closing, which costs $O(mn)$. If all changes are known in advance, I can process them in reverse, because a closing then looks like an opening. Online structures for fully dynamic connectivity exist, but I would not code one in a phone screen.
7. **Costs per cell:** Reachability does not change, because costs do not affect which cells are connected. If the question becomes the cheapest route and the costs are not negative, I use Dijkstra's algorithm in $O(mn \log(mn))$ time.

**Pitfalls:**

- Marking a cell when it is popped, and not when it is pushed, lets the same cell enter the stack several times.
- Unmarking cells on the way back turns the search into the exponential brute force.
- A blocked start is easy to forget. The code checks both ends before it searches.
- The case where the start equals the goal needs its own check when the goal test happens on neighbors.
- A negative index silently reads from the end of a Python list. A missing lower bounds check would let a path wrap around the grid.
- Mixing up `(row, column)` and `(x, y)` hides on square grids, so I test a grid that is not square.
- `list.pop(0)` takes linear time. A BFS should use `collections.deque`.

**How to say it in the interview:**

1. "I will confirm the rules first. I assume 4 directions, a blocked end gives `False`, and a free cell reaches itself."
2. "The free cells form a graph, so this asks whether two nodes are connected. DFS and BFS both answer it."
3. "I only need yes or no, so I will use DFS with my own stack. That avoids Python's recursion limit. If you want the shortest route, I will switch to BFS."
4. "I mark a cell when I push it, so each cell enters once." Then write the code.
5. "The time is $O(mn)$, and so is the space. A single winding corridor shows that no method can skip reading the grid in the worst case."
6. "I will trace a wall with a gap, a sealed wall, a blocked start, and a start that equals the goal. For many queries on one grid, I would store connected groups."
