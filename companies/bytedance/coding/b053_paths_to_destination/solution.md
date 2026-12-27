# b053: Solution

**Clarifying questions:**

- Does a walk stop only at a vertex with no outgoing edge, or does it also stop when it first reaches the destination?
- Can the graph hold self-loops, repeated edges, or parts that the source cannot reach?
- Can the source equal the destination?
- Are the labels exactly 0 to $n - 1$, and how large are $n$ and $m$?
- Do you want only true or false, or also a walk that proves a false answer?

**Brute force:** Follow every walk from the source one step at a time. Return false when a walk stops at the wrong vertex. A walk with $n$ edges visits $n + 1$ vertices, so it repeats one, and that repeat is a cycle. If each vertex has at most $d \ge 2$ outgoing edges, there are at most $d^n$ walks of length $n$, so the time is $O(d^n)$ when steps are read directly from adjacency lists.

A simpler polynomial method keeps only the set of vertices that a walk can be at after $k$ steps. Move the whole set forward up to $n$ times. The answer is false if the set ever holds a wrong dead end, or if it is not empty after $n$ steps. This costs $O(n \cdot (n + m))$ time.

**Optimal approach:** Run one depth-first search from the source and give each vertex one of three states.

- **Unseen:** The search has not reached the vertex.
- **On the path:** The vertex is on the walk that the search is following now.
- **Done:** Every walk from the vertex is known to stop at the destination.

The steps are short.

1. Return false if the destination has an outgoing edge.
2. Start the path with the source.
3. Look at the last vertex of the path. If it has no outgoing edge and is not the destination, return false.
4. Otherwise take its next unexplored edge. An edge to a vertex on the path closes a cycle, so return false. An edge to an unseen vertex extends the path. An edge to a done vertex needs no work.
5. When a vertex has no unexplored edge left, mark it done and remove it from the path.
6. Return true when the path is empty.

The key insight is that a walk can fail in only two ways. It can stop at the wrong vertex, or it can run forever. A walk that runs forever in a finite graph must repeat a vertex, so it needs a cycle that the source can reach. The search therefore looks for a reachable wrong dead end and a reachable cycle.

**Why it is correct:** Both kinds of false answer come with a real walk from the source, because the path holds one. For the true answer, look at the order in which vertices become done. A vertex becomes done only after each of its next vertices is done, or when it is the destination with no outgoing edge. By induction on that order, every walk from a done vertex stops at the destination. The source is done when the path is empty.

**Dry run:** Take the source example with edges 0 to 1, 0 to 2, 1 to 3 and 2 to 3. The path grows as 0, then 0 1, then 0 1 3. Vertex 3 is the destination, so 3 and then 1 become done. The search takes the edge from 0 to 2, and the edge from 2 reaches 3, which is already done. Then 2 and 0 become done, the path is empty, and the answer is true.

**Why it is optimal:** Any correct method must read every edge in the worst case. Take an input with a true answer in which the source reaches every vertex, such as a chain. Suppose that the method skips the edge $(u, v)$. Replace it with the self-loop $(u, u)$. The source still reaches $u$, because a shortest walk to $u$ does not use an edge that leaves $u$. The correct answer is now false, but the method still says true. The time is therefore $\Omega(m)$. Vertices without edges do not force more work, so I claim only the $\Omega(m)$ bound. The array version takes $O(n + m)$ time, which matches when $n$ is $O(m)$. A hash map that stores only the named vertices would take $O(m)$ expected time, plus constant work when there are no edges.

**Complexity:** Building the lists takes $O(n + m)$ time. Each vertex joins the path at most once, and each edge is explored at most once. The total is $O(n + m)$ time and $O(n + m)$ space. The search itself uses $O(n)$ of that space.

**Variants:**

- **Stop at the first visit:** An edge that leaves the destination can never be used, so remove those edges and solve the base problem. A cycle through the destination no longer matters. For edges 0 to 1 and 1 to 0 with source 0 and destination 1, the base answer is false and this answer is true. The time is $O(n + m)$.
- **All sources at once:** Work backward from the destination. Call a vertex good when all its walks stop at the destination. The destination is good if it has no outgoing edge. Keep a count of outgoing edges that are not yet known to lead to good vertices. When a vertex becomes good, lower the count of each vertex that points to it. A count that reaches zero makes that vertex good. A vertex on a cycle waits for another vertex on the same cycle, so it never becomes good. This is Kahn's algorithm on the reversed graph, and it takes $O(n + m)$ time for all sources together.

**Follow-ups:**

1. **Return a proof:** The path already is the proof. For a wrong dead end, return the path. For a cycle, return the path plus the repeated vertex. The walk has at most $n + 1$ vertices, and the time is still $O(n + m)$.
2. **Three states:** A visited set cannot separate a vertex on the current path from a finished one. In the source example, vertex 3 is reached twice through different branches. A search that treats each repeat as a cycle gives false there. A search that ignores each repeat misses real cycles. The two states "on the path" and "done" separate these cases.
3. **The third condition:** The first two conditions already imply it. If no cycle is reachable, every walk stops, and at least one walk exists. The first condition says that it stops at the destination, so the destination has no outgoing edge. The early check is only a shortcut that is easy to read. `find_bad_walk` leaves it out, and the tests confirm that both functions agree.
4. **Exponentially many walks:** A row of $k$ diamonds has $2^k$ different walks. What can happen after a vertex does not depend on how the walk got there. The search therefore checks each vertex once, and the done state stores the result. This is memoization.
5. **No depth-first search:** Use the backward method from the second variant and check whether the source is good. Another way is to find the vertices that the source can reach with breadth-first search, check their dead ends, and then run Kahn's algorithm on that part to detect a cycle. Both take $O(n + m)$ time.
6. **Edges added over time:** A new edge can matter only when the source already reaches its tail, because no walk gets to the edge otherwise. The answer can change in both directions. An edge that leaves a wrong dead end can turn false into true. An edge that closes a cycle can turn true into false. I would keep the set of reachable vertices, skip edges with an unreachable tail, and run the linear check again for the others.

**Pitfalls:**

- Checking only that the destination is reachable solves a different problem. Every walk must end there, so one good walk is not enough.
- Running cycle detection on the whole graph gives false for cycles that the source cannot reach.
- The source can itself be a wrong dead end. A check that runs only on neighbors misses this case.
- A recursive search fails on a long chain, because Python's default recursion limit is 1000 and $n$ can be $10^4$. The code uses an explicit stack, and a test runs a chain of 50,000 vertices.
- A plain stack that pops a vertex and pushes all its neighbors loses the "on the path" state. The code keeps a vertex on the stack until its last edge is explored.
- A label of -1 silently reads the last entry of a Python list, so the code checks every label first.

**How to say it in the interview:**

1. "A walk stops only at a vertex with no outgoing edge. I want to check that, and ask whether self-loops and repeated edges can appear."
2. "A walk can fail in two ways. It stops at the wrong vertex, or it goes around a cycle forever. I only care about the part that the source can reach."
3. "I will run a depth-first search with three states: unseen, on the current path, and done. Done means that every walk from this vertex ends at the destination."
4. "An edge back to the current path is a cycle, so I return false. A vertex with no outgoing edge must be the destination. I use an explicit stack, because a chain of ten thousand vertices is too deep for Python recursion."
5. "Let me trace the diamond. Vertex 3 is met twice, but it is done the second time, so it is not a cycle."
6. "Each vertex and edge is handled once, so the time and space are $O(n + m)$. If you also want a proof of a false answer, the current path is that proof."
