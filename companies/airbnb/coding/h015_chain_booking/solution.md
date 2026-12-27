# h015 solution: Chain booking with the most cascading reservations

This is the bomb detonation problem (LeetCode 2101) with listings in place of bombs. The source gives one input and no output. This bank worked the answer 2 out by hand, and the code agrees.

**Clarifying questions:**

- Does a listing at a distance of exactly `r` count? The source notes say yes.
- Is the distance Euclidean? The source notes say yes.
- Does the listing I pick count in the answer? I assume yes.
- Are the numbers whole, and can a radius be 0? I accept whole numbers and a radius of 0, and I reject a negative radius.
- Can two listings share a point? I treat them as two listings.
- How many listings are there? This decides whether the simple version is enough.
- Do you want only the count, or also the listing to pick?

**Brute force:** For each start, keep a set of booked listings and scan all pairs again until a full scan adds nothing. One scan costs $O(V^2)$, and up to $V$ scans can be needed. All $V$ starts together cost $O(V^4)$ time. The tests use this version as the reference.

**Optimal approach:** Draw an arrow from A to B when B lies within the radius of A. A chain from a start books exactly the listings that you can reach by following arrows. The question becomes: which node of a directed graph reaches the most nodes?

1. Build the arrows once by checking every ordered pair. Compare $dx^2 + dy^2 \le r_A^2$, so there is no square root and no rounding.
2. Run a BFS from each start with a fresh visited set. The size of that set is the chain size.
3. Return the largest size.

The arrows are one-way, because each listing uses its own radius. A can book B while B cannot book A.

A cheap shortcut helps here. If an earlier start already books listing B, then B books nothing that the earlier start does not book. So B can be skipped as a start. `best_first_booking` uses this rule.

**Why it is optimal:** The method is correct because of two facts. Every node that BFS visits has a path of arrows from the start, so the chain books it. Every booked listing has such a path too, and BFS follows all arrows out of each visited node, so it misses none. Taking the maximum over all starts covers every allowed pick.

I do not claim that the running time is the best one possible. Any method must read all $V$ listings, because an unread listing could change the answer. That gives only an $\Omega(V)$ bound. The simple version is the one the source accepts for small inputs, and follow-up 1 makes the search part faster.

**Complexity:** Let $E$ be the number of arrows, which is at most $V(V-1)$. Building the arrows takes $O(V^2)$ time. The searches take $O(V(V+E))$ time, which is $O(V^3)$ when most listings reach each other directly. The space is $O(V+E)$.

**Variants:**

- **Say which listing to pick:** `best_first_booking` keeps the visited set of the best start. It goes through the starts in ascending order and replaces the best only on a strictly larger size, so the smallest position wins a tie. The skip rule does not break this. A skipped start is never better than an earlier start that books it. The worst case stays $O(V(V+E))$, because each start may be reached only by later ones.

**Follow-ups:**

1. **Make it faster:** Listings that can all reach each other have the same final set. Such a group is a strongly connected component (SCC). `max_chain_bookings_fast` works in three steps.
   - Find the components with two iterative searches (Kosaraju). This takes $O(V+E)$ time.
   - Shrink each component to one node. The result has no cycles, so it is a DAG.
   - Go through the DAG from the last component back to the first. The set of a component is its own members joined with the sets of its children.

   The sets must be joined as sets. In example 4, listing 0 has two children with 2 listings each, and both contain listing 3. Adding counts gives $1 + 2 + 2 = 5$, but the answer is 4. I store each set as one big integer with a bit per listing, and an OR joins two sets. With $E_c$ arrows between components and a machine word of $w$ bits, the time is $O(V^2 + (V + E_c) \cdot V / w)$. The sets need at most $V^2$ bits, which is about 0.5 MB for 2,000 listings.

   There is a second way when only the maximum matters. The best start always lies in a component with no arrow coming in from outside, because any other component is contained in the set of one that reaches it. One BFS per such component is enough. With $S$ of them, the search part costs $O(S(V+E))$ and needs no bitsets.
2. **Merging into groups:** Union-find is wrong here, because it treats an arrow as two-way. Take `[[0, 0, 5], [5, 0, 0], [10, 0, 5]]`. Both outer listings reach the middle one, so merging gives a group of 3. The true answer is 2, because the middle listing reaches nobody. Union-find would work if all radii were equal, since then every arrow has a partner in the other direction.
3. **Fewest picks to book everything:** Count the components with no arrow coming in from another component. Each of them needs its own pick, because nothing outside can book it. One pick in each is also enough, because every component is reached from one of them.
4. **Two picks, or `k` picks:** Only the components with no incoming arrow matter as starts. For two picks, OR the sets of every pair and take the largest result, which costs $O(S^2 \cdot V / w)$. For general directed graphs and `k` as part of the input, the problem contains maximum coverage, which is NP-hard. A greedy choice that adds the most new listings each time gets at least $1 - 1/e$ of the best result, about 63 percent.
5. **A new listing appears:** Keep the reach set of every listing. Compute the arrows into and out of the new listing in $O(V)$ time. Its own set is itself joined with the sets of the listings it books directly. Then every old listing whose set holds a listing that directly books the new one also gains the new set. This costs $O(V^2 / w)$ in the worst case. Removing a listing is harder, because sets can shrink, so I would recompute.
6. **100,000 listings with small radii:** The pair check becomes the problem, because it makes about $10^{10}$ comparisons. I would put the listings into grid cells whose side is the largest radius. Each listing then looks only at its own cell and the 8 cells around it. If a few radii are very large, one grid size fits badly, and a k-d tree with a radius search is a better choice. Full bitsets would need about 1.25 GB, so I would use the version with one BFS per component that has no incoming arrow. Its cost still depends on how many such components there are and how far each one reaches.

**Pitfalls:**

- A missing visited set makes a cycle run forever or counts a listing twice. The source calls this the most common bug.
- Sharing one visited set across all starts gives sizes that are too small. The sharing is safe only for deciding which starts to skip.
- Using `r` of the target, or requiring both radii, builds the wrong arrows.
- Using `<` in place of `<=` drops a listing that sits exactly on the edge of the circle.
- `math.sqrt` can round for large coordinates. Squared integers are exact in Python. In Java or C++, use 64-bit integers.
- Squaring a negative radius hides the sign, so the input check must come first.
- A recursive DFS fails on a chain of about 1,000 listings, because of Python's default recursion limit. The code uses loops.
- A negative `start` would silently pick a listing from the end of the list, so `chain_size` raises `ValueError`.

**How to say it in the interview:** The source's practice target is less than 25 minutes, tests included.

1. "I will confirm the rules first. The distance is Euclidean, exactly `r` counts, and the listing I pick counts too."
2. "I see this as a directed graph. A points to B when B is inside the radius of A, and this can be true in one direction only."
3. "The answer is the largest number of nodes that one node can reach. I will build the arrows once and run a BFS from each node with its own visited set."
4. "I compare squared distances, so everything stays in whole numbers. The cost is $V^2$ to build and $V(V+E)$ to search, which is fine for small inputs."
5. "There is no test harness, so I will write tests for your example, a listing exactly on the edge, a cycle, a one-way pair, a shared listing, and the empty list."
6. "To make it faster, I would shrink the strongly connected components and join reach sets on the DAG. I must join sets and not add counts, because two branches can share a listing."
