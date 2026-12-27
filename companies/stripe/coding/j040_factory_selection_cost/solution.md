# Solution for j040: Factory selection at the lowest total cost

The source is a cut-off summary. Its own title calls the task a minimum-cost path across layers, and its tags are dynamic programming and graph. Both hints support the row-order reading used here.

**Clarifying questions:**

- Does the distance count in the first stage, or only once transit is added?
- Is transit the absolute difference of the two distances, and is it in the same unit as the build cost?
- Do goods visit the types in row order, or may I choose the order?
- Is the trip from the origin to the first factory charged?
- How long can one row be? This decides whether comparing every pair is acceptable.
- Do you want only the total, or also the chosen factories?

**Brute force:** Try every way to pick one candidate per row and price each plan. With $R$ rows of $k$ candidates, there are $k^R$ plans and each takes $O(R)$ time, so the total time is $O(R \cdot k^R)$.

**Optimal approach:** In Part 1 the rows do not affect each other, so the answer is the sum of the row minimums.

In Part 2 the next step depends only on the site chosen in the current row. Let $T_t[j]$ be the lowest cost of rows $0$ to $t$ when row $t$ uses candidate $j$. Then

$$T_t[j] = b_{t,j} + \min_i \left(T_{t-1}[i] + |d_{t,j} - d_{t-1,i}|\right).$$

The direct loop compares every pair of neighboring candidates. It takes $O(R k^2)$ time, and it is the right first version to write in a 45 minute screen.

The key insight for long rows is to split the absolute value by side. A source at distance $d \le x$ offers $(T - d) + x$, and a source at $d \ge x$ offers $(T + d) - x$. The part in parentheses does not depend on the target $x$. Sort both rows by distance and sweep left to right while keeping the smallest $T - d$ seen so far. Then sweep right to left with the smallest $T + d$. Each target takes the better of the two offers.

**Why it is optimal:** Take a best plan that ends at candidate $j$ of row $t$, and let $i$ be its choice in row $t-1$. Its first $t$ rows must cost exactly $T_{t-1}[i]$, because a cheaper prefix ending at $i$ could replace them without changing the last step. The recurrence tries every $i$, so it finds the minimum. The two sweeps cover every source, since each one lies at or left of $x$, or at or right of $x$.

For the running time, any correct algorithm must read every build cost in the worst case, because an unread candidate could be the only free one. That gives an $\Omega(N)$ lower bound for $N$ candidates in total. The sweeps are linear once the rows are sorted, so the method matches this bound when rows arrive sorted by distance. For unsorted rows it is within the logarithmic factor of the sort, and I do not claim that this factor is necessary.

**Complexity:** $N$ is the total number of candidates and $k$ is the longest row.

| Function | Time | Extra space |
| --- | --- | --- |
| `cheapest_build_total` | $O(N)$ | $O(1)$ |
| `min_total_cost` | $O(N \log k)$ | $O(k)$ |
| `min_cost_plan` | $O(N \log k)$ | $O(N)$ |
| `min_cost_with_origin` | $O(N \log k)$ | $O(k + R)$ |
| `min_cost_with_transit` | $O(\sum_t k_t k_{t+1})$ | $O(k)$ |
| `min_cost_any_order` | $O(N^2)$ | $O(N)$ |

**Variants:**

1. **Distance counts in Part 1:** Rows stay independent, so take the minimum of distance plus build cost in each row.
2. **Transit rate:** Multiply $d$ and $x$ by the rate in both sweeps. A rate of 0 gives the Part 1 answer, which is a useful check.
3. **Return the plan:** Compute the cost from each candidate to the end, working backward. Then walk forward and take the smallest index that reaches the minimum in each row. This walk gives the lexicographically smallest optimal plan. A forward table with parent pointers breaks ties from the last row first, so it can return a different plan.
4. **Trip from the origin:** Add a row that holds only `(0, 0)` at the front, and one at the back for the return trip. The main function then needs no change.
5. **Arbitrary transit prices:** The sweeps depend on the absolute difference. With arbitrary prices every pair can matter, so use the direct loop.
6. **Free visiting order:** All sites lie on one line. A trip that visits them must cover the span from the leftmost to the rightmost site, and visiting them from left to right costs exactly that span. The total is therefore the build costs plus the largest distance minus the smallest. Fix the left end of a window and extend the right end while keeping the cheapest candidate of each type inside. Each window gives a cost that some plan can reach or beat, and the best plan appears at its own window. The minimum over all windows is therefore exact. This takes $O(N^2)$ time, so question.md limits this variant to 3,000 candidates. A faster method moves the right end once and keeps the cost of every left end in a segment tree with range additions. A stack per type tells which left ends get a cheaper candidate. That method takes $O(N \log N)$ time, and the code does not include it.

**Follow-ups:**

1. **Why does the cheapest candidate per row fail?** It ignores where the site is. In Example 1 that choice costs 28, and the best plan costs 17. Always moving to the best next site fails too, because a cheap step can lead to an expensive later step.
2. **What changes with 100,000 candidates in a row?** Two such neighboring rows give $10^{10}$ pairs, which is too slow. The sort and two sweeps handle them in $O(k \log k)$ time. Candidates at the same distance can also be reduced to the cheapest one first.
3. **What must a stream keep?** The total needs only the previous row's distances and best totals, so memory is $O(k)$. Returning the plan needs stored choices for every row.
4. **Is the difference of distances right on a map?** It is right only when the sites lie on one road from the origin. Two sites at distance 5 in opposite directions are 10 apart, and the formula says 0. By the triangle inequality, the difference is a lower bound on the straight-line distance. Ask for coordinates or a price table, and use `min_cost_with_transit`.
5. **How would you handle many cost changes?** Each pair of neighboring rows is a matrix of step costs, and a run of rows combines with a min-plus product. A segment tree over the rows recomputes only $O(\log R)$ products per change, at $O(k^3)$ each. This beats a full rerun only when $k$ is small and $R$ is large. When changes hit late rows, storing the totals of every row and restarting from the changed row is simpler.
6. **How would you test it?** Compare small random grids with a full enumeration of plans. Add ties, equal distances, one row, an empty row and one very wide row. Also check that a rate of 0 matches Part 1.

**Pitfalls:**

- Do not keep only the cheapest total of the previous row. A slightly more expensive site can be much closer to the next one.
- Do not drop the side condition in the sweeps. Using $T - d + x$ for a source to the right of $x$ gives a cost that is too low.
- At least one sweep must include sources at exactly the same distance as the target. The code includes them in both, which is harmless. If both comparisons are strict, a shared site is missed.
- Sorting must not lose the original column index, because the build costs and the plan refer to it.
- An empty row has no valid choice. Returning infinity or skipping the row hides a data error.
- Dijkstra's algorithm also works on this layered graph when costs are not negative. The rows already give a valid processing order, so a heap adds work without a benefit.
- Using a floating-point infinity as the starting value mixes floats into integer sums. Python then raises `OverflowError` for very large distances. The code uses `None` for a side with no source.
- Recursion with memoization reaches Python's default limit of 1,000 frames on tall grids. The code here uses loops.

**How to say it in the interview:**

1. "I will first confirm the cost rule, the visiting order and whether the origin trip is charged."
2. "Without transit the rows are independent, so I sum the row minimums. I will code that and run it."
3. "With transit, the future depends only on the site I am at now. I will store the best total for each candidate of the current row."
4. "The direct version compares every pair of neighboring candidates, so it takes $O(R k^2)$ time. I will write it first and test it on a case where the cheapest picks lose."
5. "If rows are long, I split the absolute value by side and use two sweeps after sorting. That brings the time to $O(N \log k)$."
6. "I will finish with the empty row, equal distances and one-row cases, and then explain how to recover the plan."
