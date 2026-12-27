# g065 solution: Shortest path nodes and escaping a pursuer

**Clarifying questions:**

- Is the graph undirected and unweighted, and can it have several components, self-loops or parallel edges?
- What should I return when the target cannot be reached? I plan to return `-1`.
- For follow-up 1, do you want the set of nodes, or the paths themselves? The number of shortest paths can be exponential, so I would return the set.
- For follow-up 2, does Bob move at the same speed as Alice, and may he stand still?
- What does "caught" mean? Is a simultaneous arrival at a node a catch, and does meeting in the middle of an edge count?
- Does Alice know where Bob starts when she picks her route, and is she safe the moment she steps onto the target?

**Brute force:**

For the base problem, a DFS that enumerates every simple path and keeps the shortest one costs $O(V!)$ in the worst case. For follow-up 1, enumerate all shortest paths and take the union of their nodes. For follow-up 2, enumerate all shortest paths and simulate Bob for each one by growing the set of nodes he can occupy at each time step. That costs $O(P \cdot V \cdot (V+E))$, where $P$ is the number of shortest paths and can be exponential (a ladder graph doubles $P$ per rung).

**Optimal approach:**

The base problem is one BFS from `start`. BFS visits nodes in order of hop count, so the first time it labels `target` gives the shortest distance $d_A(\text{target})$.

For follow-up 1, run a second BFS from `target` to get $d_T$. A node $v$ lies on some shortest path exactly when $d_A(v) + d_T(v) = d_A(\text{target})$. The forward direction holds because a shortest path through $v$ splits into a shortest piece before $v$ and a shortest piece after it. The reverse holds because gluing a shortest `start`-to-$v$ path to a shortest $v$-to-`target` path gives a walk of the optimal length, and that walk must be a simple shortest path.

For follow-up 2, run a third BFS from Bob to get $d_B$. Bob can stand on node $v$ at every time $t \ge d_B(v)$, because he can walk there and wait. Alice, on a shortest path, reaches $v$ at time exactly $d_A(v)$. Under the default rules she is caught at $v$ when $d_B(v) \le d_A(v)$. A meeting on an edge adds nothing new. If Bob and Alice cross the edge $(u, v)$ in opposite directions during step $t \to t+1$, Bob was at $v$ at time $t$, so $d_B(v) \le t < d_A(v)$, and the node rule already flags $v$.

The key insight is a collapse. Suppose Bob ties or beats Alice at some node $v$ on a shortest path. Then he can keep walking along that same path to the target and arrive at time at most $d_B(v) + d_T(v) \le d_A(v) + d_T(v) = d_A(\text{target})$. So Bob can always just wait at the target. Alice escapes exactly when

$$d_B(\text{target}) > d_A(\text{target}).$$

The answer needs only two BFS runs and one comparison. The code returns a concrete route too, by running a BFS over the shortest-path DAG (edges where $d_A$ rises by one) and entering only safe nodes. That general search is the version that handles the variants below.

**Why it is optimal:**

Any correct algorithm must read the whole input in the worst case. An adversary can hide the only short edge, or the only edge that brings Bob close, in any unread position, so $\Omega(V + E)$ is a lower bound. Each part of the solution runs a constant number of BFS passes, so it meets that bound. For follow-up 1 the output itself can have $V$ nodes, so linear time is also forced by the output size.

**Complexity:**

Every function runs in $O(V + E)$ time and uses $O(V + E)$ space for the adjacency lists and distance arrays. `count_shortest_paths` also uses $O(V + E)$ additions, although its integer result can grow to $O(V)$ bits, so each addition is not constant time on huge graphs.

**Variants:**

1. **Escape on any route:** Longer routes never help. Alice reaches the target no earlier than $d_A(\text{target})$, and Bob can already wait there from time $d_B(\text{target})$. If she is caught on every shortest path, then $d_B(\text{target}) \le d_A(\text{target})$ under the default rules, so every longer route is caught too. The code still implements a general earliest-arrival BFS (`can_escape_any_route`). It enters node $v$ at time $t$ only when $v$ is safe at time $t$. Safety only gets worse as time passes, so earliest arrival is always the best arrival.
2. **Ties go to Alice:** The node rule becomes $d_B(v) < d_A(v)$ for a catch. The same collapse argument applies with strict inequalities, so Alice escapes exactly when $d_B(\text{target}) \ge d_A(\text{target})$. The edge argument still works, because a head-on edge meeting forces a strict inequality at $v$.
3. **Return the route:** `escape_route` stores a parent pointer for each node in the DAG search and walks back from the target.
4. **Safe target:** A tie at the target is allowed, but a tie at an inner node still catches Alice. Now the collapse breaks. Bob may tie Alice at an inner node on one route and only tie her at the target on another, so different routes of equal length have different outcomes. Example 5 in `question.md` shows this case. The DAG search with per-node safety handles it in $O(V + E)$. The record's hint about "several equally short routes where only some are safe" matches this rule set, because under the default rules all shortest routes share the target and the answer is all-or-nothing.

**Follow-ups:**

1. **Nodes on shortest paths:** Use the two-BFS test $d_A(v) + d_T(v) = d_A(\text{target})$ described above. Do not try to list the paths, because a grid or ladder graph has exponentially many.
2. **Escaping Bob:** Compute $d_B$ and either compare at the target (default rules) or run the safe DAG search (safe-target rule). Mention the edge-meeting argument so the interviewer sees that the node check is complete.
3. **Weighted graph:** Replace each BFS with Dijkstra, which gives $O((V+E)\log V)$. The on-path test stays $d_A(v) + d_T(v) = d_A(\text{target})$. For the chase, Alice reaches $v$ at time $d_A(v)$ and Bob can be there from $d_B(v)$, so the same node test and the same collapse hold. Edge meetings now happen at fractional times, and the same argument still shows that a head-on meeting implies $d_B(v) < d_A(v)$.
4. **Directed graph:** Run the BFS from `target` on the reversed graph to get $d_T$. Bob's BFS runs on the forward graph. The collapse still works, because Bob walks Alice's own path forward from $v$.
5. **Bob is faster:** If Bob moves $k$ edges per step, he can be at $v$ from time $\lceil d_B(v)/k \rceil$. Replace $d_B(v)$ with that value in the node test. The collapse still holds. If $\lceil d_B(v)/k \rceil \le d_A(v)$, then $d_B(\text{target}) \le d_B(v) + d_T(v) \le k \cdot d_A(v) + d_T(v) \le k \cdot d_A(\text{target})$, so Bob also reaches the target in time. Alice escapes exactly when $\lceil d_B(\text{target})/k \rceil > d_A(\text{target})$. Ask whether Bob can catch her while he passes through a node in the middle of a step, because that rule changes the edge-meeting argument.
6. **Counting shortest paths:** In the BFS from `start`, set $\text{ways}(v) = \sum \text{ways}(u)$ over neighbors $u$ with $d_A(u) = d_A(v) - 1$. Interviewers sometimes ask for the answer modulo $10^9 + 7$.
7. **Alice does not know Bob's position:** Then Alice must pick a route that is safe against every possible Bob start in some allowed set. Compute a multi-source BFS from that set to get the minimum $d_B$ over all starts, and run the same test.

**Pitfalls:**

- Forgetting the unreachable case. Both $d_A(v)$ and $d_T(v)$ are infinite there, and integer sentinels such as `-1` break the sum test. Use `float('inf')` or check reachability first.
- Treating `start == target` as length `1`, or forgetting that Bob on the start catches Alice at time `0`.
- Letting Bob only "chase" Alice without waiting. Waiting is what makes the condition $d_B(v) \le d_A(v)$ correct.
- Mixing up strict and non-strict inequalities between the tie rules. Write the rule down before coding.
- Building the shortest-path DAG with the wrong test. An edge $(u, v)$ belongs to it only when $d_A(v) = d_A(u) + 1$, not when both endpoints are merely on a shortest path. Two on-path nodes at the same level can share an edge that is not on any shortest path.
- Using recursive DFS on a large graph in Python, which can hit the recursion limit.

**How to say it in the interview:**

1. "I will treat this as an unweighted shortest path, so one BFS from Alice gives the length, and I will return `-1` when the target is unreachable."
2. "For the set of nodes on shortest paths, I will run a second BFS from the target. A node is on a shortest path exactly when its two distances add up to the best distance."
3. "Before the chase, I want to pin down the rules. I will assume Bob moves at the same speed, can wait, and catches Alice on a tie or on an edge."
4. "With a third BFS from Bob, Alice is caught at a node when Bob can get there no later than she does. An edge meeting forces a strict inequality at the next node, so the node check covers it."
5. "If Bob can intercept anywhere on a shortest path, he can walk on to the target and wait. So the whole question reduces to comparing Bob's and Alice's distances to the target, which is linear time."
6. "If the target counts as safe on a tie, that shortcut breaks, so I would run a BFS over the shortest-path DAG that only enters safe nodes. That is still $O(V + E)$, and I can return the route with parent pointers."
