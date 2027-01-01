# g053 solution: Minimum new connections for a hop-limited network

**Clarifying questions:**

- Is ttl always given, or can it be missing (no limit)? Which values of ttl should I support?
- Can the link list contain duplicates, reversed duplicates or self-loops?
- Are labels exactly 1 to n, and can n be 0 or 1?
- Do you want only the count, or also the list of links to add?
- How large can n and the link list be? This decides whether an $O(n^2)$ step is acceptable.

The interviewer in the report gave no examples and mostly answered yes or no. Write the two small examples from question.md in the first three minutes and confirm them.

**Brute force:**

Try every subset of the missing links in order of size. For each subset, add the links and run a BFS from every machine to check that all distances are at most ttl. The first subset that passes gives the answer. With $M = n(n-1)/2 - m$ missing links, this costs $O(2^M \cdot n(n+m))$ time. It is correct for every ttl, and it is only usable for tiny n.

**Optimal approach:**

The reported question reduces to two closed forms, and the key step is to see them before writing graph code. The candidate in the report spent 30 of 45 minutes on a general design before finding them.

- **No limit:** Each new link can join at most two components into one. Starting from $c$ components, you need exactly $c - 1$ links to reach one component. Count the components with union-find (or BFS) over the distinct links.
- **ttl = 1:** Every pair must be adjacent, so the final graph is complete. It has $n(n-1)/2$ links. Subtract the number of distinct existing links after you drop self-loops and merge reversed duplicates.
- **ttl of n-1 or more:** Any connected graph on n nodes has a shortest path of at most n-1 hops between any two nodes. So this case equals the no-limit case, $c - 1$.

**Why it is optimal:**

- **No limit:** A graph with $c$ components needs at least $c - 1$ new links, because one link lowers the component count by at most one. Linking one representative of each component in a chain reaches that bound.
- **ttl = 1:** Every missing pair must become a link, because no other path has length 1. So the count of missing pairs is both a lower bound and achievable.
- Any method must read every link, which takes $\Omega(m)$ time. The $ttl = 1$ method matches this bound, and the no-limit method costs $O(n + m\,\alpha(n))$.

**Complexity:**

- **No limit:** Union-find with path compression and union by rank costs $O(n + m\,\alpha(n))$ time, where $\alpha$ is the inverse Ackermann function. Union-find needs $O(n)$ space. The reference code also stores the set of distinct links, so it uses $O(n + m)$ space.
- **ttl = 1:** Building the set of normalized links costs $O(m)$ time and $O(m)$ space. A sort plus unique pass also works in $O(m \log m)$ time with $O(1)$ extra space.

**Variants:**

- **No limit:** Use `min_links_unlimited(n, connections)`, which returns components minus 1.
- **ttl = 1:** Use `min_links_ttl_one(n, connections)`, which returns missing pairs of the complete graph.
- **General ttl from 2 to n-2:** This is the minimum diameter augmentation problem. Choosing the fewest edges to reach diameter at most D is known to be NP-hard in general, so no polynomial exact algorithm is expected. The code gives two tools. `min_new_links_exact` searches subsets by size with BFS checks and is exact for n up to about 8. `hub_upper_bound` picks the highest-degree machine and links it to every machine it does not touch, which yields diameter at most 2 with $n - 1 - \deg(\text{hub})$ links. That plan is always valid for ttl of 2 or more, but it can overshoot. For example, with n = 6, links [[1,3],[1,5],[2,3],[2,4],[2,5],[3,4],[4,6]] and ttl 2, the hub plan adds 2 links while the optimum adds 1.

**Follow-ups:**

1. **Duplicates and self-loops:** Normalize each link to `(min(u,v), max(u,v))`, skip `u == v`, and store links in a set. Without this step the ttl = 1 formula subtracts too much and can return a wrong or negative answer.
2. **Union-find from memory:** Keep `parent` and `rank` arrays. `find` walks to the root and then points every node on the path at the root. `union` attaches the lower-rank root under the higher-rank root and bumps the rank on a tie. Keep a `components` counter that drops by one on each successful union. Trace it on n = 4 with links (1,2), (2,3), which should end with 2 components.
3. **ttl of n-1 or more:** Return components minus 1, as argued above.
4. **Middle ttl:** Say that the problem is NP-hard in general and offer the exact search for small n, the hub plan as a fast 2-hop upper bound, and possibly an ILP or a greedy that adds the link which most reduces violating pairs. Do not promise a polynomial exact algorithm.
5. **Returning the links:** For no limit, collect one root per component and link consecutive roots. For ttl = 1, loop over all pairs and emit those not in the link set, which costs $O(n^2)$ and is unavoidable because the output itself has that size.

**Pitfalls:**

- Counting a reversed duplicate twice, which breaks the ttl = 1 formula.
- Counting self-loops as links.
- Forgetting n = 0 or n = 1, where the answer is 0.
- Off-by-one with 1-based labels when the union-find array has size n.
- Recursive `find` hitting Python's recursion limit on long chains. The bank uses an iterative find.
- Returning components instead of components minus 1.
- Integer overflow of $n(n-1)/2$ in languages with fixed-width integers. Python is safe.
- Spending the round on general ttl before confirming which ttl values the interviewer wants.

**How to say it in the interview:**

1. Restate the problem as "make the graph's diameter at most ttl," then write the two small examples and confirm them with the interviewer.
2. Ask which ttl values matter and whether the input can hold duplicates or self-loops.
3. Give the closed forms: components minus 1 with no limit, and $n(n-1)/2$ minus distinct links for ttl = 1. Explain each lower bound in one sentence.
4. Code union-find with path compression and union by rank, plus the edge normalization step.
5. Dry-run both examples by hand, since the Doc cannot execute code, and state the complexity.
6. If time remains, explain that middle ttl values are NP-hard in general and offer the hub plan and the small-n exact search.
