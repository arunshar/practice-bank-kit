# Solution for p006: Topological order of a directed graph

**Clarifying questions:**

- Does `[u, v]` mean that `u` comes first? Some course-schedule problems use the opposite direction.
- If several orders work, do you want any of them or a specific one?
- What should I return for a cycle, and does an empty graph need a different answer?
- Can the edge list hold repeats, self-loops or labels out of range?
- How large are the graph and its longest chain? The chain length decides whether recursion is safe.

**Brute force:** Try all $n!$ orderings in lexicographic order and return the first one that obeys every edge. Each check costs $O(V + E)$, so the total is $O(V! \cdot (V + E))$. A better simple version scans for the smallest vertex with no unplaced predecessor and repeats this $V$ times. With stored counts it costs $O(V^2 + E)$, which is about $10^{10}$ steps at the limit.

**Optimal approach:** This is Kahn's algorithm with a min-heap.

The key insight is that a vertex can go next exactly when all its predecessors are already placed. So I keep one number for each vertex, the count of incoming edges from unplaced vertices (its indegree).

1. Build successor lists and count the incoming edges of every vertex.
2. Put every vertex with count zero into a min-heap.
3. Pop the smallest vertex, append it to the answer, and subtract one from the count of each successor. Push a successor when its count reaches zero.
4. If all $n$ vertices came out, return the answer. Otherwise there is a cycle, so return `[]`.

For `n = 4` and edges `[[3,0],[2,1]]`, the heap starts as {2, 3}. Popping 2 frees 1, so the heap is {1, 3}. Popping 1 frees nothing. Popping 3 frees 0. The answer is `[2, 1, 3, 0]`.

Repeated edges need no special step here. Two copies of an edge add two to the count, and they later subtract two. Removing repeats with a set first is also correct, but it adds hashing.

**Why it is optimal:**

- **The order is the smallest:** Any valid order that extends the current prefix must continue with a vertex from the heap, because every other unplaced vertex still waits for a predecessor. In an acyclic graph each heap vertex can really go next, since the remaining graph is still acyclic and can be finished. So the smallest heap vertex is the best legal choice at every position.
- **The cycle test is right:** The first vertex of a cycle to be placed would need its predecessor on the cycle placed earlier, which is a contradiction. So a cycle leaves vertices behind. In the other direction, suppose vertices are left behind. Each has an unplaced predecessor, so walking backwards inside this finite set must repeat a vertex, and that gives a cycle.
- **Reading the input is required:** Take an acyclic input and an algorithm that skips one edge entry. Changing that entry to a self-loop changes the answer to `[]`, but the algorithm cannot notice. So a correct deterministic algorithm reads all $E$ entries. It also writes $V$ labels, which gives $\Omega(V + E)$.
- **The remaining gap:** Without the tie-break, a plain queue meets that bound. The heap adds $V \log V$ for the tie-break. I do not claim that this extra factor is a lower bound, because the labels are small integers and faster integer priority queues exist.

**Complexity:** Time is $O(E + V \log V)$. Each vertex enters and leaves the heap at most once, and each edge is handled once. Space is $O(V + E)$. These are worst-case bounds because the code uses no hashing. The version with sets has the same bound in expectation.

**Variants:**

- **Any order:** Replace the heap with a queue or a stack. Time falls to $O(V + E)$.
- **Check an order:** Store the position of each label while you check the length, the range and repeats. Then every edge must go from a smaller position to a larger one. Time is $O(V + E)$.
- **Name the cycle:** Remove vertices as above. Each vertex left over has a predecessor that is also left over, so store one and walk backwards until a vertex repeats. Reverse that part of the walk. The start may lie behind the cycle, so cut the walk at the first repeated vertex. Time is $O(V + E)$.
- **Parallel rounds:** Process the ready vertices one whole batch at a time. The number of rounds equals the number of vertices on the longest path. No schedule can use fewer rounds, because the vertices of that path must run one after another. The code sorts each batch for stable output, so its time is $O(E + V \log V)$.
- **Exactly one order:** The order is unique exactly when every round holds one vertex. If some round holds two vertices, neither depends on the other, and running the rounds in sequence allows both arrangements. If every round holds one vertex, each vertex has an edge from the vertex of the round before it, so a path fixes the whole order.
- **Small labels early:** This is a different goal from the lexicographically smallest order. Fill the positions from the back, and each time choose the largest label that has no unplaced successor. The code reverses the edges, uses a max-heap and reverses the result. On `[[3,0],[2,1]]` it gives `[3,0,2,1]`, and the base function gives `[2,1,3,0]`.

**Follow-ups:**

1. **Empty graph or cycle:** Both return `[]` under this contract. The caller can check whether `n` is zero. In production code I would raise an error that names the cycle, because a person who has to fix the graph needs that list.
2. **Depth-first search:** Use three colors and append each vertex when its search finishes, then reverse the list. An edge to a vertex that is still in progress shows a cycle. A recursive version fails in Python on a chain of $10^5$ vertices because the default recursion limit is 1000, so it needs an explicit stack. The plain version also does not give the lexicographically smallest order.
3. **Jobs with run times:** With unlimited workers, process vertices in topological order and set $\text{finish}(v) = \text{time}(v) + \max_{u \to v} \text{finish}(u)$, where the maximum is 0 for a vertex with no predecessor. The answer is the largest finish time, which is the length of the critical path. With a fixed number of workers the general problem is NP-hard, so schedulers use rules such as longest remaining path first.
4. **Worker threads:** Keep a ready queue that is safe for threads. A worker takes a job, runs it outside the lock, and then lowers the successor counts under a lock. The thread that lowers a count to zero adds that job to the queue, so each job is added once. Check for a cycle before starting, or the workers can wait forever. Also decide what happens to the descendants of a job that fails.
5. **Edges that arrive one at a time:** Before adding `u -> v`, search from `v`. If the search reaches `u`, the edge closes a cycle and I reject it. That costs $O(V + E)$ per edge. The Pearce-Kelly algorithm keeps a current order and searches only the vertices placed between `v` and `u`, and it does nothing when `u` is already ahead of `v`.
6. **Edges that do not fit in memory:** If the $V$ counts fit, keep them in memory and sort the edges on disk by source vertex. Then read one successor list each time a vertex is placed. If the counts do not fit either, partition the vertices across machines and run in rounds, where each machine sends count updates to the owners of the successors. The number of rounds is the longest path, so a long chain is slow.

**Pitfalls:**

- Removing repeats from the successor lists but not from the counts leaves some counts above zero forever. The code then reports a cycle that does not exist. Treat repeats the same way in both places.
- A plain queue gives a valid order, but it may not be the smallest one. The edge `[1, 0]` with `n = 3` shows this. The queue gives `[1, 2, 0]`, and the right answer is `[1, 0, 2]`.
- Returning a partial order for a cyclic graph is wrong. Compare the length with $n$ at the end.
- A label of -1 indexes the last vertex in Python and raises no error. Validate labels first.
- Vertices that touch no edge still belong in the answer.
- Reversing the direction of `[u, v]` passes many symmetric tests, so trace one small example aloud.

**How to say it in the interview:**

1. "I will confirm the edge direction, the tie rule, and what to return for a cycle."
2. "A vertex can go next once all its predecessors are placed, so I will track the number of unplaced predecessors."
3. "I keep the available vertices in a min-heap, because you asked for the smallest order. For any order, I would use a queue and get linear time."
4. "If fewer than n vertices come out, the rest are on a cycle or behind one, so I return an empty list."
5. "Let me trace the four-vertex example, then test a self-loop, a repeated edge and an empty graph."
6. "Time is E plus V log V, and space is V plus E. Next I could return the cycle itself or group the jobs into parallel rounds."
