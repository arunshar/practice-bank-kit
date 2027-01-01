# g064 solution: Shortest graph route that avoids broken nodes

Notation for the four-part version: $V$ is the number of servers, $E$ is the number of links, and $b$ is the number of broken or failed ids in the input. Notation for the minimum-node version: $n$ nodes, $m$ edges and $b$ listed broken ids.

**Clarifying questions:**

- Does distance count links or servers? (The four-part version counts links. The minimum-node version counts nodes, with both ends included.)
- Is the network a dictionary with arbitrary ids, or are the ids dense from `0` to `n-1`?
- What should I return when `start` or `end` does not exist or is broken?
- Does a healthy server count as reachable from itself?
- For the radius, do the servers that go down take down more servers? (No.) Is the radius measured before or after servers go down? (Before.)
- Can more than one server fail at once, and do they share one radius?

**Brute force:** Run a depth-first search that tries every simple route from the start, skips broken servers and keeps the shortest route that reaches the end. The number of simple routes can grow exponentially, and in a complete graph the time is bounded by $O(V!)$. A depth-first search that marks servers once and never unmarks them is fast, but it can return a route that is not the shortest.

**Optimal approach:** All links cost the same, so breadth-first search (BFS) from the start finds shortest distances. BFS keeps a queue and a dictionary `dist`. It sets `dist[start] = 0`, and it sets `dist[y] = dist[x] + 1` the first time it reaches `y` from `x`. One private function `_search` does this work, and each part changes only its inputs or its return value. Say these three answers out loud at each new part.

| Part | Which servers may be visited | When the search can stop | What is returned |
|---|---|---|---|
| 1 | every server | when `end` is first reached | its distance, or `-1` |
| 2 | every healthy server | when `end` is first reached | `True` or `False` |
| 3 | every healthy server | when the queue is empty | the `dist` dictionary |
| 4, first search | every server, from the failed ones | when a server at distance `radius` leaves the queue | the set of servers that go down |
| 4, second search | every server that did not go down | when the queue is empty | the `dist` dictionary |

**Part 1:** Start from `{start: 0}` and stop as soon as `end` gets a distance. If the queue empties first, return `-1`.

**Part 2:** Put the broken ids in a set and never enter a server in that set. The start gets a distance only when it exists and is healthy. So a broken server is never reported as reachable from itself, and the code needs no `start == end` shortcut. If you do write that shortcut, place the existence and health checks above it.

**Part 3:** Run the same search with no target and return the whole dictionary. Broken and unreachable servers never enter it. A missing or broken start gives an empty dictionary with no extra code.

**Part 4:** Run one search from all failed servers at once, with distance 0 for each, over the original network. Stop when a server at distance `radius` leaves the queue, because every server still in the queue is at least that far away. The servers that have a distance are the ones that go down. Then run part 3 with that set as the broken set. Servers that go down only through the radius are never used as new sources, so the damage cannot spread further.

**Why it is optimal:** BFS handles servers in order of their distance, so the first distance that a server gets is its smallest. In the worst case, any correct method has to read a constant share of the network. Take two halves of equal size. Each half is connected, no link joins them, the start is in one half and the end is in the other. Suppose a method answers `-1` and has left some list unread in each half. Then the two unread lists could hide a link that joins the halves, and the answer would be wrong. So it must have read every list in at least one half. BFS reads each list at most once, which matches this up to a constant factor.

**Complexity:** All bounds count one dictionary or set operation as $O(1)$, which holds on average for integer ids.

| Function | Time | Extra space |
|---|---|---|
| Part 1 | $O(V + E)$ | $O(V)$ |
| Parts 2, 3 and 4 | $O(V + E + b)$ | $O(V + b)$ |
| Minimum-node route | $O(n + m + b)$ | $O(n)$ beyond the adjacency list |

Part 4 runs two searches, which only doubles the constant.

**Variants:**

- **Minimum-node route (reported):** This is part 1 and part 2 together, with a count of nodes in place of links. Set `dist[start] = 1`, skip broken nodes, and return `dist[dest]` as soon as it is set. Check the two broken ends before the `start == dest` case. See `shortest_route_avoiding`.
- **Return the route:** Store a `parent` array during BFS. After BFS reaches the destination, walk the parents back to the start and reverse the list. The cost stays $O(n + m + b)$. See `shortest_route_path`.
- **Read the practice format:** Read all tokens in order with `split()`. An empty broken line adds no tokens, so it needs no special code. See `solve_from_text`.

**Follow-ups:**

1. **Add failed servers:** Pass the broken set to the same search and skip its members when you scan neighbors. Part 2 reports only whether a route exists. The same search also gives the distance, which is the entry for `end` in the result of part 3.
2. **Distances to all servers:** Drop the target, so the search ends when the queue is empty, and return the dictionary. This is part 3.
3. **Failures within a radius:** Use the two searches of part 4. One search from all failed servers gives each server its distance to the nearest failure, so several failures cost no more than one. A separate search per failed server would also be correct, and it would cost up to $O(b(V + E))$.
4. **Broken nodes become passable:** Ask for the exact rule first.
   - **Reading A, no limit on broken nodes:** Run the same BFS with an empty broken set. The cost is $O(n + m)$.
   - **Reading B, fewest broken nodes first, then shortest:** Give each step the cost pair (1 if the next node is broken else 0, 1). Compare pairs in order and run Dijkstra on them, which gives $O(n + b + m \log m)$. A linear-time answer also exists. Process the nodes in layers by broken count. The seeds of layer `j + 1` are created while layer `j` is scanned in order of length, so they arrive already sorted by length. Merging that sorted seed list with an ordinary BFS queue keeps the length tie-break exact. Dijkstra on pairs is easier to write correctly in an interview, so I coded that one.
   - **Reading C, at most `k` broken nodes:** Expand the state to (node, broken nodes used so far) and run BFS on that state graph. It has $n(k+1)$ states, so the cost is $O((k+1)(n + m) + b)$. The code keeps, for each node, the smallest broken count seen so far. BFS order means that a later visit to the same node is never shorter, so it only helps when it used strictly fewer broken nodes. This is the same idea as the grid problem where you may remove up to `k` obstacles.
5. **Many queries on the same network:** When the broken set is fixed, label each connected component of healthy servers once. Then part 2 answers in $O(1)$, because two servers reach each other exactly when their labels match. Exact distances still need one BFS per start, or one stored BFS result per server when the network is small.

**Very large networks:** A search from both ends usually reaches far fewer servers, because each side covers only about half the distance. The worst case stays $O(V + E)$.

**Pitfalls:**

- If `if start == end: return True` sits above the health check, the code says that a broken server can reach itself.
- The ids `start` and `end` may not be in the network. In Python, `connections[start]` then raises `KeyError`.
- The servers that the radius takes down are not new failed servers. If you treat them as sources, the damage spreads past the radius.
- The radius needs distances in the full network. If you delete servers first and measure later, the distances are wrong.
- It is easy to stop one step early or late at the radius. Test radius 0 and a start at exactly the radius.
- The four-part version counts links and the other version counts nodes. Mixing them up gives an answer that is off by one.
- Mark a server as visited when it enters the queue. If you mark it when it leaves, the same server can enter the queue many times.
- Recursive DFS fails on a line of $10^5$ servers, because Python's default recursion limit stops it. DFS also does not give shortest routes.
- In reading C, a plain visited set per node is wrong. A node that was first reached with more broken nodes must be visited again when a later route arrives with fewer.

**Practice advice from the source:**

- Write one BFS and extend it through all four parts, so you never start again from a blank function.
- At each new part, answer the three questions in the table above before you code.
- Go through the pitfalls on `start`, `end` and the radius, and test each part on a small graph where a failed server sits on the only path.

**Report notes:** In the Sep 2026 report, the candidate said BFS or DFS both work and coded DFS, and the interviewer helped fix a small bug near the end. A DFS that tries every route is correct but exponential, so BFS is the safer answer to give. The source compared the task to the binary-matrix shortest path and the open-the-lock puzzle.

**How to say it in the interview:**

1. "All links cost the same, so BFS gives the fewest hops. I will return the distance in links, and `-1` when there is no route."
2. "For part 2, only healthy servers may be visited. I check that both ends exist and are healthy before anything else."
3. "For part 3, I remove the early stop and return the whole distance dictionary. The start maps to 0."
4. "For part 4, I first search from the failed server to find everything within the radius on the original network. Then I run part 3 with that set as the broken set."
5. "Every part is $O(V + E)$ time plus the size of the broken list, because each server enters a queue at most once per search."
6. "I will test a line with a failed server in the middle, a broken start, a start that does not exist, and radius 0."
