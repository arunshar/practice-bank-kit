# g019 solution: Players whose rankings can be determined from match results

**Clarifying questions:**

- Are IDs 1 to N, and can a result repeat? I assume yes to both, and repeats change nothing.
- Is the input guaranteed free of cycles? The record says yes, so I would ask whether I should still detect a cycle.
- With N = 1, is the lone player determinable? I assume yes, because the condition holds vacuously.
- Do you want only the count and the IDs, or also each player's exact rank?
- How large can N and M get? With N <= 500, a cubic or bitset closure fits easily.

**Brute force:**

Build the boolean reachability matrix with Floyd-Warshall. Set reach[i][j] for every result, then for each middle player k set reach[i][j] when reach[i][k] and reach[k][j] both hold. A player p is determinable when reach[p][q] or reach[q][p] holds for every q other than p. This costs $O(N^3)$ time and $O(N^2)$ space, which is about $1.25 \times 10^8$ steps at N = 500. That is fine in C++ but slow in plain Python.

A second simple option runs a DFS or BFS from every player. It costs $O(N(N+M))$ time. Run it on the graph to count the players each node beats, and run it on the reversed graph to count the players that beat each node.

**Optimal approach:**

The key fact is that p is comparable to q in exactly one direction, because the graph has no cycles. So p is determinable exactly when $|\text{beats}(p)| + |\text{beatenBy}(p)| = N - 1$, where both sets come from the transitive closure.

I store each set as a bitset, using a Python integer where bit j means player j. I take a topological order with Kahn's algorithm. Walking that order from the end, each player's beats set is the OR of each direct loser's bit and that loser's beats set. Walking the order from the front fills beatenBy in the same way. Then I count bits for every player and keep those whose two counts sum to N - 1.

Each edge triggers one OR of N-bit words, so the closure costs $O((N+M) \cdot N / w)$ word operations, where w is the machine word size. At N = 500 that is about 125,000 edges times 8 words, which is tiny.

A Floyd-Warshall on bitsets is a fine alternative. For each k and each i, if i beats k then OR row k into row i. That costs $O(N^2 \cdot N / w)$, needs no topological order, and also works when cycles exist. Both versions are in solution.py.

**Why it is optimal:**

The output depends on the full comparability relation, and a dense input already has $M = \Theta(N^2)$ edges that must each be read. So $\Omega(N + M)$ is a hard lower bound. The general transitive closure problem is as hard as boolean matrix multiplication, so no known combinatorial method beats the bitset bound by more than log factors. With N = 500, the bitset closure runs in milliseconds and is the practical optimum.

**Complexity:**

- Time is $O(N + M)$ for the topological sort plus $O((N + M) \cdot N / w)$ for the closure and $O(N^2 / w)$ for bit counting.
- Space is $O(N^2 / w)$ for the two bitset arrays plus $O(N + M)$ for the adjacency lists.
- The plain DFS-from-every-node version is $O(N(N + M))$ time and $O(N + M)$ extra space.

**Variants:**

- **Variant A (exact rank):** A determinable player's rank is $1 + |\text{beatenBy}(p)|$. The closure already holds that count, so the cost does not change. See determinable_ranks.
- **Variant B (full order or not):** The full order is fixed exactly when every player is determinable. That is the same as the topological order being unique, which Kahn's algorithm can also check by seeing whether the queue ever holds two nodes at once. See full_ranking.
- **Variant C (contradiction check):** Kahn's algorithm finishes with fewer than N nodes when a cycle exists, and a self-match is an immediate contradiction. See has_contradiction. A Floyd bitset closure can also detect a cycle by checking whether some player ends up with its own bit set, but `determinable_floyd_bitset` does not make that check.

**Follow-ups:**

1. **Floyd-Warshall against a search from every node:** Floyd-Warshall is $O(N^3)$ regardless of M and has the simplest code. Searching from every node is $O(N(N + M))$, which wins when the graph is sparse. For N = 500 both pass, so I would write the bitset version because it is short and fast in any language.
2. **Bitsets:** A bitset turns the inner loop over j into one OR of $N / 64$ words, so it gives about a 64 times speedup over the boolean matrix. In C++ I would use std::bitset<500>, and in Python an integer does the same job.
3. **Results arriving one at a time:** I keep both closures. A new result (a, b) means every player in $\{a\} \cup \text{beatenBy}(a)$ now beats every player in $\{b\} \cup \text{beats}(b)$. I OR the loser set into each winner row and the winner set into each loser row, which is $O(N)$ bitset operations per result. The result also creates a cycle exactly when a is already in beats(b). A running count of determinable players would only need a recount of the touched players. `IncrementalRanking` takes the simpler route, and its `determinable` method recounts all N players on each call.
4. **N = 100,000 with sparse results:** A full closure needs $N^2$ bits, which is 1.25 GB, so I would avoid it. First note that the determinable players must all lie on one path through every topological level. If any level of Kahn's algorithm holds two or more nodes that never get compared, those nodes fail. A practical method computes the longest path length into and out of each node. A determinable node must lie on every longest path of the DAG, because otherwise it could be inserted into that path to make it longer. So a node passes this filter only when its longest-in plus longest-out length equals the overall longest path, and the filter prunes most candidates. Then I verify each candidate with a forward and a backward reachability count, which costs $O(N + M)$ each. I would say that the worst case is still quadratic and that I would ask for the expected candidate count.
5. **Related problems:** Course Schedule IV asks reachability queries on the same kind of DAG, and it uses the same closure. Number of Provinces counts connected components with union-find or DFS. Union-find does not work here, because comparability depends on edge direction and is not an equivalence relation.

**Pitfalls:**

- Counting only direct matches misses the inferred ones. The closure is the whole point.
- Union-find gives a wrong answer, because two players in the same component can still be incomparable.
- Off-by-one errors appear when the IDs are 1-based and the bitsets are 0-based.
- The second output line must be present and empty when K = 0.
- N = 1 must return the lone player.
- Duplicate results must not inflate an in-degree in a way that breaks Kahn's algorithm. I deduplicate the edges, although Kahn also works with duplicates if every copy is counted.
- In the Floyd-Warshall loop, k must be the outer loop. Putting k inside gives an incomplete closure.

**How to say it in the interview:**

1. I restate the rule as a graph. Players are nodes, each result is an edge from winner to loser, and inferred wins are reachability.
2. I say that p is determinable when the players it reaches plus the players that reach it total N - 1. The acyclic guarantee means no player is counted twice.
3. I give the brute force first. Floyd-Warshall at $O(N^3)$, or a DFS from every node at $O(N(N + M))$, both pass N = 500.
4. I upgrade to bitsets. I take a topological order and OR each loser's set into its winner in reverse order, then do the same forward for beatenBy.
5. I walk the second example by hand, then cover the edge cases: N = 1, no results, duplicates, and a cycle if the guarantee is dropped.
6. I close with the follow-ups. I mention the incremental update at $O(N)$ bitset operations per result and the memory problem at N = 100,000.

**Note on the source example:** The single reported example (the chain 1 to 5 plus the edge 1 to 3) is correct, and the code reproduces it. Examples 2 to 4 in question.md were added for practice and were checked against a brute force.
