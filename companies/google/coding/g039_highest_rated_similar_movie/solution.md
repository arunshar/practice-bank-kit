# g039 solution: Highest-rated similar movie

**Clarifying questions:**

- Is the query about one movie's group, or do you want an answer for every movie?
- Is similarity transitive, so that chains of pairs count?
- Can the query movie itself be returned when it has the top rating?
- How do we break ties on rating?
- Will there be many queries, and can new similarity pairs arrive between queries?
- How large are k and the number of pairs? Deep chains rule out recursive DFS in Python.

**Brute force:**
For each query, repeatedly scan all pairs and add any movie that touches the reached set, until nothing changes. Then pick the best reached movie. Each pass costs $O(E)$ and up to $O(V)$ passes may run, so one query costs $O(VE)$.

**Optimal approach:**
Build an adjacency list once and run BFS (or iterative DFS) from the query. While visiting each new movie, compare it to the best seen so far with the key $(-\text{rating}, \text{id})$. The key insight is that the similar set is exactly the connected component, so one traversal visits every candidate once. For many queries, label each component once and store its best two movies. The second best is needed because the best movie may be the query itself.

**Why it is optimal:**
Any correct algorithm must read every pair at least once, because a single unread pair could connect the query to a higher-rated movie. It must also check every movie in the component, since any of them could hold the top rating. So $\Omega(V + E)$ is a lower bound for one query, and BFS meets it. For $Q$ queries on a static graph, the precomputation costs $O(V + E)$ once, and each query then costs $O(1)$, which cannot be beaten.

**Complexity:**

- One query by BFS: $O(V + E)$ time and $O(V + E)$ space.
- Precomputed component index: $O(V + E + V \log V)$ build in this code (it sorts members), or $O(V + E)$ with a linear top-two scan. Each query is $O(1)$.
- Union-find with top two per root: $O(\alpha(V))$ amortized per pair and per query, and $O(V)$ space.

**Variants:**

1. **Baseline:** BFS as above. `highest_rated_similar`.
2. **Top k with a heap:** During BFS, keep a min-heap of size k keyed on (rating, negated id). Push while the heap is small, and replace the root when a better movie appears. Time is $O(V + E + V \log k)$ and the extra space is $O(k)$. `top_k_similar`.
3. **Union-find:** Each root stores the best two movies of its set. A union merges the two short lists and keeps the best two. A query finds the root and returns the first stored movie that is not the query. This handles new pairs online. `SimilarMovieIndex`. For top k with online unions, store the best k+1 per root, so a merge costs $O(k)$.
4. **Direct similarity only:** Scan the pairs that touch the query and take the best neighbor. Time is $O(E)$, or $O(\deg(q))$ with an adjacency list. `highest_rated_direct_neighbor`.

**Follow-ups:**

1. **Optimize beyond DFS:** One query cannot beat $O(V + E)$, so say that first. The real gain comes from repeated queries. Precompute components with union-find or one DFS sweep, store the top two per component, and answer each query in $O(1)$. If pairs keep arriving, union-find keeps the answer current with near-constant cost per pair.
2. **"How would you do it with DP?":** The DP view is that every movie in one component has the same subproblem, namely "best movie in my component." You solve that subproblem once per component and reuse it for every member, which is memoization over components. A second DP framing works on a DAG: if similarity were directed and acyclic, the best reachable rating satisfies $best(u) = \max(rating(u), \max_{v \in out(u)} best(v))$, filled in reverse topological order. With cycles, you first collapse strongly connected components and then run the same recurrence on the condensation DAG. `StaticComponentIndex` implements the undirected memoized form.
3. **When precomputation pays off:** A single BFS costs $O(V + E)$ per query, so $Q$ queries cost $O(Q(V + E))$. Precomputing costs $O(V + E)$ once plus $O(Q)$ for queries. With this code, precomputation wins after a few queries on a static graph, because each call to `highest_rated_similar` rebuilds the adjacency list in $O(V + E)$. If the adjacency list were built only once, each BFS would visit only one component. Precomputation would then pay off when queries keep hitting large components. It also loses when the graph changes faster than queries arrive and you cannot use union-find, such as when pairs are deleted.

**Pitfalls:**

- A common bug returns the query movie itself when it has the top rating. Keep the best two per component to avoid this.
- Recursive DFS on a long chain hits Python's recursion limit. Use BFS or an explicit stack.
- Isolated movies never appear in the pair list, so size the graph from the ratings list.
- Self-pairs and duplicate pairs must not break anything.
- Ties need a stated rule. Without one, the tests and the interviewer may disagree.
- In the top-k heap, the root must be the worst kept item. Using (rating, -id) makes the smaller-id tie rule work with Python's min-heap.
- A union-find merge must update the stored top two at the new root, and the old root's list must not be reused.

**How to say it in the interview:**

1. Restate the problem and ask the clarifying questions, then fix transitivity, self-exclusion and the tie rule out loud.
2. Point out that the similar set is a connected component, and write BFS with a running best in about ten minutes.
3. Give the $\Omega(V + E)$ argument for one query, so the interviewer knows further gains must come from repeated queries.
4. Extend to top k with a size-k min-heap and state $O(V + E + V \log k)$.
5. Move to union-find with the best two per root for many queries and online pairs, and explain why two values are needed.
6. Frame the DP question as memoizing "best in my component," and mention the DAG recurrence on the condensation if similarity were directed.
