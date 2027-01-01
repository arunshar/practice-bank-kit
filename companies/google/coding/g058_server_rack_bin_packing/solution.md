# g058 solution: fewest racks under two capacity limits

**Clarifying questions:**

- Is a load exactly equal to B or P allowed? (Assume yes.)
- What should I return if one server cannot fit an empty rack? (The prompt says -1.)
- Do you want only the count, or also the assignment?
- Is n really at most 20? The bound tells me exponential search over subsets is expected.
- Are all racks identical, and is there only one rack type?
- Can I see one more worked example? The report says the interviewer was quiet, so asking early for an example protects you.

**Brute force:**

Try every way to split the n servers into groups, which is a set partition, and keep the smallest split where every group fits. The number of partitions is the Bell number $B_n$, and $B_{20} \approx 5 \times 10^{13}$, so this is far too slow. A second brute force builds a table fit[S] for all $2^n$ subsets and then runs dp[S] = 1 + min over fitting subsets T of S. Enumerating all submasks of all masks costs $O(3^n)$, which is about $3.5 \times 10^9$ at n = 20. That is borderline in C++ and too slow in Python.

**Optimal approach:**

The search is a bitmask DP over the set of servers already placed. The key idea is to fill racks one at a time. Every rack is closed except the last one, which is the "open" rack. Closed racks never matter again, so a state only needs three things: the set of placed servers (mask), the number of racks used, and the load of the open rack.

Two dominance rules shrink the state space.

1. For a fixed mask, only the smallest rack count matters. A packing with r racks can always open a new empty rack, and that matches anything an r + 1 rack packing can do next.
2. For that smallest count, keep only the open-rack loads that are not beaten in both resources. A load (b1, p1) beats (b2, p2) when b1 <= b2 and p1 <= p2, because a smaller load accepts every server the larger one accepts. The surviving loads form a Pareto frontier.

From each state, try every unplaced server j. If j fits in the open rack, the rack count stays the same and the load grows. Alternatively, close the open rack and start a new one holding only j, which adds one rack. The answer is the rack count at the full mask. Storing a parent pointer with each frontier entry gives the assignment.

In one dimension the frontier has a single point, which is the minimum load. That gives the well-known $O(2^n \cdot n)$ DP with dp[mask] = (racks, load), compared lexicographically.

A second exact method fits topic backtracking and recursion well. Compute the volume lower bound $L = \max(\lceil \sum bw / B \rceil, \lceil \sum power / P \rceil)$. Then for k = L, L + 1, and so on, use backtracking to test whether the servers fit into k racks. Place the hardest servers first, and skip any rack whose load equals a rack already tried, because identical racks are interchangeable. In practice the first k that works is usually L or L + 1, so this runs fast even though its worst case is exponential.

**Why it is optimal:**

The DP is exact because every packing can be produced by placing servers rack by rack, and the two dominance rules only drop states that another kept state can match or beat. So the DP never discards the optimal packing. The problem is NP-hard, since two-dimensional vector bin packing contains one-dimensional bin packing as the case P = infinity. No polynomial algorithm is expected, which is why n is capped at 20. An exponential method over subsets is the right tier, and $O(2^n)$ states is the natural floor for a DP that tracks which servers are placed.

**Complexity:**

- Frontier DP: $O(2^n \cdot n \cdot F^2)$ time and $O(2^n \cdot F)$ space, where F is the largest frontier size. Up to F loads in a state are extended, and each new load is compared with up to F loads already kept. F is usually small, but in the worst case it can grow large. In a review run on one random n = 20 input (demands from 1 to 10, caps of 20 and 20), pure Python took about 35 seconds, and the time depends on the input. A C++ version should be far faster, but I have not measured it. In an interview, name C++ or Java as the target language for this DP.
- 1D DP: $O(2^n \cdot n)$ time and $O(2^n)$ space.
- Submask DP: $O(3^n)$ time and $O(2^n)$ space.
- Iterative deepening backtracking: exponential in the worst case. On my random n = 20 inputs it finished in milliseconds because the lower bound was tight.

**Variants:**

1. **Return the assignment:** Each frontier entry stores (parent mask, parent entry, opened a new rack). Walk back from the full mask, and cut a new rack each time the step opened one. `pack_servers` and `pack_multi` do this.
2. **One resource only:** Use dp[mask] = min (racks, load) in lexicographic order. This is exact in 1D because a smaller load is always at least as good. See `min_racks_1d`.
3. **More resources:** The frontier DP works unchanged with d-dimensional load vectors. The frontier can grow faster with d, so the backtracking solver with a lower bound becomes more attractive. See `min_racks_multi`.
4. **Large n:** Exact search is out. Use First Fit Decreasing: sort servers by their largest normalized demand, max(bw/B, power/P), and put each into the first rack where it fits. Report the volume lower bound next to the heuristic count, so the gap is visible. For a proof of optimality at moderate n, use an integer linear program or column generation. See `first_fit_decreasing` and `lower_bound`.

**Follow-ups:**

1. **Why the 1D trick fails in 2D:** Loads in 2D have no total order. Load (9, 1) is better for a server that needs lots of power, and (1, 9) is better for one that needs lots of bandwidth. Keeping one "best" load per mask can throw away the load that the rest of the packing needs. A randomized search found a concrete failure. With caps B = 17 and P = 20 and servers (6,3), (3,8), (1,12), (8,5), (4,2), (2,8), the single-load DP that compares (racks, bw, power) in order returns 3. The true answer is 2, using racks {(6,3), (1,12), (8,5)} with load (15, 20) and {(3,8), (4,2), (2,8)} with load (9, 18). Keeping the whole frontier fixes it, and the test file checks this case.
2. **Lower bound:** The volume bound $L$ above is cheap and often tight. A stronger bound counts "big" servers. No two servers that each use more than half of B (or more than half of P) can share a rack, so the number of such servers is also a lower bound. In the backtracking search, add up the free capacity of only those racks that can still take at least one remaining server. Prune the branch when the remaining demand for some resource exceeds that sum. Do not add the bound for the remaining servers to the racks already opened, because those servers may still fit into the opened racks.
3. **Several rack types:** Change the DP value from rack count to total cost. Let the open rack carry its type, and when you open a new rack, try each type and add its cost. Dominance now compares cost and load together, and only between states whose open racks have the same type. One state discards another when its cost is no higher and its load is no larger in every resource. Keeping only the cheapest cost per mask is no longer safe, because a slightly dearer state with more free space can lead to a cheaper final answer.
4. **Online arrivals:** Use First Fit or Best Fit, which chooses the rack whose remaining capacity is tightest. In 1D, First Fit uses at most about 1.7 times the optimal count. In d dimensions the guarantees weaken and grow with d. A common practical trick is to choose the rack that keeps the resources balanced, for example by minimizing the gap between used bandwidth and used power fractions.
5. **Checking correctness without a counterexample:** Write a tiny set-partition brute force for n <= 8 and compare it against the DP on random inputs. Also test the hand examples, the -1 case, a load exactly at capacity, and identical servers. The test file does exactly this.

**Pitfalls:**

- Forgetting the -1 check, which makes the DP loop or return n.
- Using a strict `<` instead of `<=` at the capacity limit.
- Applying the 1D (racks, load) DP to two resources. It passes many tests but is wrong in general.
- Integer overflow in C++ when summing loads near $10^9$. Use 64-bit integers.
- Assuming First Fit Decreasing is optimal. It is a heuristic and can use extra racks.
- Breaking rack symmetry incorrectly in backtracking. Skipping racks with equal loads is safe, but forcing a server into a particular rack is not.
- Treating "fits in the open rack" as forced. Sometimes a server must go to a later rack, so the DP must also allow closing a rack early.

**How to say it in the interview:**

1. "This is two-dimensional bin packing, which is NP-hard, so with n <= 20 I will use exponential search over subsets."
2. "First I check that every server fits an empty rack, and otherwise I return -1."
3. "A simple exact baseline is dp over masks with submask enumeration, which is $O(3^n)$. I can do better by filling racks one at a time."
4. "The state is the placed set plus the open rack's load. For each mask I keep the fewest racks, and for that count I keep only the loads that are not beaten in both resources."
5. "In 1D this collapses to the classic (racks, load) DP in $O(2^n n)$. In 2D a single load is not enough, and I can show a small case where that breaks."
6. "To test it, I compare against a set-partition brute force on small random inputs, and I can add iterative deepening with a volume lower bound as a fast practical alternative."
