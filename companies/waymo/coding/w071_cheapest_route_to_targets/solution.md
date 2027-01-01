# w071: Solution

**Clarifying questions:**

- Do you want the distance to each target or only the smallest one?
- Do the edges have a direction?
- Can weights be zero, negative or not whole numbers?
- What should I return for a target that cannot be reached?
- Can the start be a target, and can a target repeat?
- How large is the graph, and is there one query or many?

**Brute force:** List every route that repeats no node and keep the shortest one for each target. Repeated nodes never help, because no weight is negative. The number of such routes can grow exponentially, so this works only for tiny graphs.

**Optimal approach:** Use Dijkstra's algorithm. It fixes the distance of one node after another, from near to far.

1. Group the edges by their first node.
2. Put the start into a min-heap with distance 0, and store 0 as its best known distance.
3. Take the entry with the smallest distance. If a shorter distance is already stored for this node, the entry is old, so skip it.
4. Otherwise the distance is final. If the node is a target, record the distance. Stop when no target is missing.
5. For each outgoing edge, add its weight. If the sum is smaller than the stored distance of the neighbor, store it and push a new entry.

In the code, the steps 1 to 5 form one generator that yields nodes in order of distance. Each variant reads from it and stops when it has enough.

**Why the distance is final:** Suppose that a node leaves the heap with distance $x$. Every other entry has a distance of at least $x$. Any route that is not fixed yet has to pass through one of these entries, and the rest of the route cannot make it shorter because no weight is negative. So no later route to this node is shorter than $x$.

**Why it is optimal:** A correct method may have to read every edge, because an unread edge could be a shortcut. The heap adds a logarithmic factor to that. Methods with a better bound exist. A Fibonacci heap gives $O(E + V \log V)$, but it is slower in practice and rarely expected in an interview. I do not claim that the binary heap is the best possible method.

**Complexity:** Let $V$ be the number of nodes, $E$ the number of edges and $q$ the number of entries in `targets`.

| Function | Time | Extra space |
|---|---|---|
| `distances_to_targets` | $O(q + V + E \log (E + 1))$ expected | $O(q + V + E)$ |
| variants 1 and 2 | the same in the worst case | the same |
| `network_delay_time` | $O(V + E \log (E + 1))$ expected | $O(V + E)$ |
| `distances_with_negative_weights` | $O(q + VE + V)$ expected | $O(q + V + E)$ |

Each edge pushes at most one entry, so the heap has at most $E + 1$ entries. Without repeated edges, $\log E$ is at most $2 \log V$, and the heap bound takes the familiar form $O((V + E) \log V)$. The early stop saves heap work, but grouping the edges still reads all of them. When the graph is stored once for many queries, the early stop saves most of the time for a near target.

**Variants:**

1. **Nearest target:** Nodes leave the heap in order of distance. The first target that leaves it is therefore a nearest one, and the search ends there.
2. **Show the route:** Store for each node the node that gave it its best distance. Follow these links back from the target and reverse the list.
3. **Signal to all nodes:** The answer is the distance of the node that leaves the heap last. Count the nodes that were reached, and return `-1` when the count is less than $n$.
4. **Negative weights:** Use Bellman-Ford. In each round, follow the edges of all nodes that changed in the round before. Without a negative cycle, a shortest route has at most $V - 1$ edges, so round $V$ changes nothing. If something does change in round $V$, the start reaches a cycle with a negative length.
   - At that moment, each such cycle has at least one node that has just changed. If none of its nodes had changed, every edge of the cycle would already satisfy $d(v) \le d(u) + w$. Adding these up around the cycle gives $0 \le$ the length of the cycle, and that contradicts a negative length.
   - So the code starts from the nodes that changed and marks everything that they can reach. These are exactly the nodes without a smallest distance.

**Follow-ups:**

1. *Stopping early.* I stop when the target leaves the heap. Stopping when it is first pushed is wrong, because a shorter route can still appear. In the example, `A` is pushed with 4 and later gets 3. For several targets, I count the different targets that are still missing and stop at zero.
2. *Choice of the method.*

   | Situation | Method | Time |
   |---|---|---|
   | All edges have the same length | Breadth-first search | $O(V + E)$ |
   | Lengths are 0 or 1 | Breadth-first search with a double-ended queue | $O(V + E)$ |
   | No length is negative | Dijkstra | $O((V + E) \log V)$ |
   | Some lengths are negative | Bellman-Ford | $O(VE)$ |
   | All pairs in a small dense graph | Floyd-Warshall | $O(V^3)$ |

3. *Negative weights.* The argument for a final distance fails, because a longer start of a route can become shorter later. Take the edges `S -> A` with 2, `S -> B` with 3 and `B -> A` with -2. `A` leaves the heap first with distance 2, but its true distance is 1. If a target lies behind a cycle with a negative length, no smallest distance exists, so I have to check for that.
4. *Two-way roads.* I add each edge a second time with its ends swapped. One negative two-way road would then be a negative cycle by itself.
5. *Nearest station for every car.* One search per car repeats work. I reverse all edges and put all stations into the heap at distance 0. One run then gives every node its distance to the nearest station. I can also carry the name of the station along.
6. *A huge map with many queries.* I store the grouped edges once. For a single target, I search from both ends or use A* with a lower bound such as the straight-line distance divided by the highest speed. Road networks change rarely in shape, so services also prepare shortcuts in advance, as in contraction hierarchies. I would measure the simple version first.
7. *Changing travel times.* Dijkstra still works when the weight depends on the time of arrival at an edge, as long as leaving later never means arriving earlier. I pass the present time into the weight function. Without that rule, waiting could pay off, and the method can give a wrong answer.

**Preparation notes from the source:**

- Write the heap version from an empty file in less than 12 minutes, and repeat this until it needs no thought.
- Practice the interface of the LeetCode task as well, with its input triples and its `-1`.
- Practice the version for several targets, which counts the targets that are still missing and stops early. The source calls it a common follow-up.
- Draw one update step on the board before you write code. The source says that most rejections on this question come from mistakes around the old heap entries.

**Pitfalls:**

- Without the check for old entries, the edges of a node are followed several times. The result can still be right, but the time bound is lost.
- Marking a node as finished when it is pushed gives wrong distances.
- Python compares the next part of the tuple when two distances are equal. Nodes of different types, such as `"a"` and `1`, then raise `TypeError`. A running number in the entry avoids this.
- Counting targets in a list with repeats can wait for a target that was already found. Count the different ones.
- A start that is itself a target has distance 0. A version that checks only neighbors misses it.
- `-1` as a mark for "not reachable" cannot be told apart from a real distance once weights may be negative.

**How to say it in the interview:**

1. "First, do you want the distance to every target or only to the nearest one? And do the edges have a direction?"
2. "No weight is negative, so I use Dijkstra with a heap. If all weights were equal, breadth-first search would be enough."
3. "The heap may hold old entries. I skip an entry when its distance is larger than the stored one."
4. "When a node leaves the heap, its distance is final. So I may stop after the last missing target."
5. "I will trace the small example. `A` first gets 4 over the direct edge, and then 3 through `B`."
6. "With negative weights I switch to Bellman-Ford and use one extra round to find a negative cycle."
