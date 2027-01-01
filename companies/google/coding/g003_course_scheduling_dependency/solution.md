# g003 solution: Course scheduling and dependency variants

**Clarifying questions:**

- Does a pair `(c, p)` mean `p` before `c`, or the reverse? I will draw both readings on the board and confirm.
- Are there courses with no pairs at all? They must still appear in the output.
- What should I return when a cycle makes an order impossible? An empty list, `None`, or an exception?
- For the nested-list output, what does an inner list mean? A semester of courses taken together is the usual answer. Is there a cap on courses per semester?
- For damaged nodes, which way do edges point, and does damage spread to dependents? What are the path endpoints, and is the cost the number of edges or something else?
- For the merge problem, can the same number occur twice in one input, and can there be more than two inputs? Do I return only a boolean or also the merged order?

**Brute force:**

Try every permutation of the `n` courses and check each pair against the positions. That costs $O(n! \cdot (n + E))$ time. For the merge problem, try every permutation of the distinct values and check that both arrays are subsequences, which has the same factorial cost. These brute forces are only useful as test oracles.

**Optimal approach:**

Every variant reduces to Kahn's algorithm on a directed graph. The key insight is simple. A node with in-degree zero has no unmet requirement, so it can go next. Removing it lowers the in-degree of its out-neighbors, and some of them become ready.

1. Build an adjacency list and an in-degree array. For courses, add the edge `p -> c` for each pair `(c, p)`.
2. Put every node with in-degree zero in a queue. Pop a node, append it to the output, and lower the in-degree of each out-neighbor. Push any neighbor whose in-degree hits zero.
3. If the output holds fewer than `n` nodes, the leftover nodes sit on or behind a cycle, so return the failure value.
4. Validate with an independent checker. Build `pos[c]`, the index of each course in the output, and confirm `pos[p] < pos[c]` for every pair.

**Why it is optimal:**

Any correct algorithm must read every course and every pair, because one unread pair could create a cycle. That gives a lower bound of $\Omega(V + E)$. Kahn's algorithm touches each node once and each edge once, so it meets the bound.

**Complexity:**

Time is $O(V + E)$ for the order, the damage spread and the clean path. Part 2 also reads its list of damaged ids, which adds the length of that list. The levels cost $O(E + V \log V)$ in the worst case, because `find_order_levels` sorts every semester. They cost $O(V + E)$ if the order inside a semester does not matter. Space is $O(V + E)$ for the adjacency list, the in-degrees and the queue. The merge and the uniqueness check run in $O(L)$ time and space, where $L$ is the total length of the sequences, because the number of edges is less than $L$ unless $L = 0$. The smallest merge costs $O(L + D \log D)$ time for $D$ distinct values, because each value enters and leaves the heap once. These bounds count one dictionary operation as $O(1)$, which holds on average.

**Variants:**

- **Nested-list output:** Process the queue one layer at a time. Every node that is ready at the start of a round forms one inner list. Layer `k` then holds the courses whose longest prerequisite chain has length `k`, so this gives the fewest semesters. If the interviewer adds a cap of `K` courses per semester, the problem changes. For general `K` it is NP-hard (it is related to precedence-constrained scheduling), so ask whether a greedy answer is acceptable.
- **Damaged nodes:** First run a BFS from all damaged nodes together to mark every reachable node as unusable. That is the downstream spread, and it costs $O(V + E)$. Every out-neighbor of a removed node is also removed, so the surviving subgraph keeps all its in-edges. Run Kahn's algorithm on the survivors for a processing order, or run a BFS from the source through usable nodes for the shortest clean path. A hash table from node to dependents makes each removal cheap, which matches what the reported candidate described.
- **Merge two sequences:** Map each distinct value to a node, and add an edge for each adjacent pair inside an array. Adjacent pairs are enough, because the order inside one array is transitive. Run Kahn's algorithm. The merge is possible exactly when the graph has no cycle. The same code handles `k` arrays. Explain this model before you code, because one page warns that interviewers need a moment to follow an unusual one. One sentence is enough: "each number is a node, and each neighboring pair in a sequence is an arrow that says what comes first."

**Follow-ups:**

- **Nested list:** Ask the grouping rule first. With "earliest semester" grouping, the layered Kahn's algorithm above is correct and optimal. If the grouping means "connected components", use union-find or a BFS on the undirected version instead. These are different contracts, and the interviewer wants to see that you noticed.
- **Fewest damaged nodes crossed:** Give each node a weight of 1 when it is damaged and 0 otherwise, and charge the weight when the path enters the node. Every weight is 0 or 1, so a 0-1 BFS with a deque finds the minimum in $O(V + E)$. Push to the front for a weight of 0 and to the back for a weight of 1. Dijkstra also works in $O((V + E)\log V)$. If the graph is a DAG, a DP in topological order works too. Count the source when it is damaged.
- **More than two arrays and repeats:** The graph approach takes any number of arrays at no extra cost. A repeated value inside one array, such as `[1, 2, 1]`, says 1 comes before 2 and 2 comes before 1. That is a cycle, so the answer is false under the stated assumption.
- **Unique merge and the single line:** The merge is unique exactly when every step has one ready value and the output is complete. If two values are ready at the same time, neither must come before the other, so either can go next and two orders exist. If only one value is ready at each step, every choice is forced. The single line to change is the loop header. Replace `while ready:` with `while len(ready) == 1:`. The loop then stops early when two values are ready, and it also stops when a cycle leaves none ready. In both cases the output is shorter than the number of distinct values, so the old length check at the end now answers the new question. For `1, 2, 15, 8` and `2, 4, 7, 8`, both 15 and 4 are ready after 2, so the merge is not unique. See `has_unique_merge`.
- **Lexicographically smallest merge:** Replace the queue with a min-heap ordered by the numbers themselves. At each step the next number must be a ready one, and choosing the smallest ready number gives the smallest possible value at this position. The choice never blocks a later step, because removing a ready node from a graph without cycles leaves a graph without cycles. So the greedy choice is correct at every position. For the page's example the steps give `[1, 2, 4, 7, 15, 8]`. Here 8 has to wait for 15, so 15 comes before 8. See `smallest_merge`.
- **Walk through `[[1, 2], [1, 2]]`:** The distinct values are 1 and 2. Both sequences give the same pair, and the code stores it once, so there is one edge $1 \to 2$. The in-degrees are 0 for value 1 and 1 for value 2.

| Step | Ready before | Taken | In-degree of 2 after | Output |
|---|---|---|---|---|
| 1 | `[1]` | 1 | 0, so 2 becomes ready | `[1]` |
| 2 | `[2]` | 2 | 0 | `[1, 2]` |

The queue is now empty and the output holds both distinct values, so the answer is `[1, 2]`. One value was ready at each step, so this merge is also unique. The repeated pair exposes a common bug, so check your own code for it. If the code stores neighbors in a set but raises the in-degree for every pair it reads, value 2 starts with in-degree 2 and is lowered only once. It never becomes ready, and the code reports a conflict that does not exist. Either count the pair once in both places, or count it twice in both places.

**Pitfalls:**

- Reversing the edge direction gives a reversed order that looks plausible. Test with a chain to catch it.
- Forgetting isolated courses gives an output shorter than `n`, which then looks like a cycle.
- A DFS cycle check with only a visited set misses the difference between "on the current path" and "already finished". Use three colors if you choose DFS.
- In the merge, two arrays that share no value still merge. Values that appear only once still need nodes.
- Duplicate pairs raise the in-degree twice and also lower it twice, so they are safe in Kahn's algorithm. Deduplicating edges with a set is also fine.
- Recursive DFS on a chain of 100,000 courses overflows Python's default recursion limit. Kahn's algorithm is iterative, so it does not.
- The source examples look correct. The false example is a two-node cycle between 1 and 4, which the code detects.

**How to say it in the interview:**

1. "Each course is a node, and each prerequisite is an edge from the prerequisite to the course. A valid order exists exactly when this graph has no cycle."
2. "I will use Kahn's algorithm. Nodes with in-degree zero go in a queue. Each pop lowers its neighbors' in-degrees, and an output shorter than n means a cycle."
3. "This is O(V + E) time and space, which is optimal because I must read every edge."
4. "I will test a chain, independent branches, an isolated course and a cycle. I also have a checker that compares positions for every pair."
5. "For the nested list, I need the grouping rule. If it is semesters, I process the queue in layers."
6. "The merge problem is the same engine. Each number is a node and each neighboring pair is an edge, so the sequences merge exactly when the graph has no cycle."
7. "To check that the merge is unique, I change the loop condition so that it runs only while exactly one number is ready. For the smallest merge, I swap the queue for a min-heap."
