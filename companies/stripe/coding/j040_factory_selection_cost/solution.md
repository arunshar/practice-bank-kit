# Solution for j040: Factory selection at the lowest total cost

**Clarifying questions:**

- Is transit the absolute difference of the two positions, and is it in the same unit as the build cost?
- Can positions be negative, and may two factories share a position?
- How many factories can one stage have? This decides whether comparing every pair is acceptable.
- Is reaching the first factory free?
- In Part 4, may I leave out the first or the last stage?
- What should I return for no stages, and for a stage without factories?
- Do you want only the total, or also the chosen factories?

**Brute force:** Try every way to pick one factory per stage and price each plan. With $n$ stages of $m$ factories there are $m^n$ plans.

Backtracking does this stage by stage and carries the cost so far and the last position. It can stop early with the line `if cost >= best: return`. The cut is safe because no later cost is negative. The same cut works in a plain triple loop for Part 2. The worst case stays at $O(m^n)$ plans, but the code is short and clearly correct. The source accepts it as a first version of Part 3, and the tests use it as an oracle.

**Optimal approach:** I build the parts in order and keep each one readable.

*Part 1.* The stages do not affect each other, so the answer is the sum of the minimum build cost of each stage.

*Part 2.* There are exactly 3 stages, so I fix the middle factory. The best first factory and the best last factory then do not depend on each other. This takes $O(m^2)$ time and needs no general method:

```python
def three_stages(stages):
    first, middle, last = stages
    def best_link(neighbors, here):
        return min(cost + abs(position - here) for cost, position in neighbors)
    return min(cost + best_link(first, here) + best_link(last, here) for cost, here in middle)
```

*Part 3.* The next step depends only on the factory chosen in the current stage. Let $T_t[j]$ be the lowest cost of stages $0$ to $t$ when stage $t$ uses factory $j$. Here $b$ is a build cost and $x$ is a position. Then

$$T_t[j] = b_{t,j} + \min_i \left(T_{t-1}[i] + |x_{t,j} - x_{t-1,i}|\right).$$

The direct loop compares every pair of factories in neighboring stages. It takes $O(n m^2)$ time, and it is the right version to write first in a 45 minute screen:

```python
def simple_cost(stages):
    if not stages:
        return 0
    totals = [cost for cost, _ in stages[0]]
    for before, after in zip(stages, stages[1:]):
        totals = [cost + min(total + abs(here - there) for total, (_, there) in zip(totals, before))
                  for cost, here in after]
    return min(totals)
```

I ran both snippets against `find_minimum_cost` on 3,000 random inputs, and they agreed.

For wide stages, split the absolute value by side. A source at position $p \le x$ offers $(T - p) + x$, and a source at $p \ge x$ offers $(T + p) - x$. The part in parentheses does not depend on the target $x$. Sort both stages by position and sweep left to right while keeping the smallest $T - p$ seen so far. Then sweep right to left with the smallest $T + p$. Each target takes the better of the two offers. `find_minimum_cost` uses these sweeps.

*Part 4.* Keep two tables for each stage. One holds the best cost with no stage left out. The other holds the best cost with exactly one earlier stage left out. The second table at stage $t$ has two sources:

- Stage $t-1$ is the one left out. The link then comes from stage $t-2$ in the first table.
- An earlier stage was left out. The link then comes from stage $t-1$ in the second table.

At the end, the answer is the better of two values. One is the second table at the last stage. The other is the first table at the stage before the last, because the last stage may be the one left out. This is one forward pass.

The source suggests another way, which `cost_per_skip` uses. A forward pass gives the best cost up to each factory, and a backward pass gives the best cost from each factory to the end. For each skipped stage $s$, join the forward costs of stage $s-1$ with the backward costs of stage $s+1$ and pay one transit across the gap. The first stage needs only the backward result, and the last stage needs only the forward result.

**Why it is optimal:** Take a best plan that ends at factory $j$ of stage $t$, and let $i$ be its choice in stage $t-1$. Its first $t$ stages must cost exactly $T_{t-1}[i]$, because a cheaper prefix ending at $i$ could replace them without changing the last step. The recurrence tries every $i$, so it finds the minimum. The two sweeps cover every source, since each one lies at or left of $x$, or at or right of $x$. In Part 4, every plan with one stage left out falls into exactly one of the two cases of the second table or leaves out the last stage.

For the running time, any correct algorithm must read every build cost in the worst case, because an unread factory could be the only free one. That gives an $\Omega(N)$ lower bound for $N$ factories in total. Part 1 meets this bound. The sweeps are linear once the stages are sorted, so Part 3 also meets it when stages arrive sorted by position. For unsorted stages it is within the logarithmic factor of the sort, and I do not claim that this factor is necessary.

**Complexity:** $N$ is the total number of factories, $n$ is the number of stages and $m$ is the size of the largest stage.

| Function | Time | Extra space |
| --- | --- | --- |
| `cheapest_build_total` | $O(N)$ | $O(1)$ |
| `find_minimum_cost` | $O(N \log m)$ | $O(m)$ |
| `find_minimum_cost_skip_one` | $O(N \log m)$ | $O(m)$ |
| `cost_per_skip` | $O(N \log m)$ | $O(N)$ |
| `min_cost_plan` | $O(N \log m)$ | $O(N)$ |
| `min_cost_with_origin` | $O(N \log m)$ | $O(m + n)$ |
| `min_cost_with_transit` | $O(\sum_t m_t m_{t+1})$ | $O(m)$ |
| `min_cost_any_order` | $O(N^2)$ | $O(N)$ |

Here $m_t$ is the size of stage $t$. A rerun of the simple version for each skipped stage would take $O(n^2 m^2)$ time. Joining a forward and a backward pass with the pairwise loop takes $O(n m^2)$, and the sweeps bring that to $O(N \log m)$.

**Variants:**

1. **Price every skip:** This is the forward and backward method above. Its minimum is the Part 4 answer, and the position of the minimum tells which stage to leave out.
2. **Transit rate:** Multiply $p$ and $x$ by the rate in both sweeps. A rate of 0 gives the Part 1 answer, which is a useful check.
3. **Return the plan:** Compute the cost from each factory to the end, working backward. Then walk forward and take the smallest index that reaches the minimum in each stage. This walk gives the lexicographically smallest optimal plan. A forward table with parent pointers breaks ties from the last stage first, so it can return a different plan.
4. **Trip from the origin:** Add a stage that holds only the free factory at position 0 at the front, and one at the back for the return trip. The main function then needs no change.
5. **Arbitrary transit prices:** The sweeps depend on the absolute difference. With arbitrary prices every pair can matter, so use the direct loop.
6. **Free order of stages:** All factories lie on one line. A trip that visits the chosen ones must cover the span from the leftmost to the rightmost, and visiting them from left to right costs exactly that span. The total is therefore the build costs plus the largest position minus the smallest. Fix the left end of a window and extend the right end while keeping the cheapest factory of each stage inside. Each window gives a cost that some plan can reach or beat, and the best plan appears at its own window. The minimum over all windows is therefore exact. This takes $O(N^2)$ time, so question.md limits this variant to 3,000 factories.

**Follow-ups:**

1. **Can Part 1 be faster?** It cannot be faster than linear, because an unread factory could be the cheapest one in its stage. Sorting each stage would take $O(m \log m)$ time and gain nothing.
2. **How do you avoid the reruns in Part 4?** Either use the two tables in one forward pass, or join a forward and a backward pass across each gap. Both replace $n$ runs with a constant number of passes. I prefer the two tables when only the total is needed, because they keep $O(m)$ numbers.
3. **What changes with 100,000 factories in a stage?** Two such neighboring stages give $10^{10}$ pairs, which is too slow. The sort and two sweeps handle them in $O(m \log m)$ time. Factories at the same position can also be reduced to the cheapest one first.
4. **Why does the cheapest factory per stage fail?** It ignores where the factory is. In Example 4 that choice costs 28, and the best plan costs 17. Always moving to the best next factory fails too, because a cheap step can lead to an expensive later step.
5. **What must a stream keep?** The total needs only the positions and best totals of the previous stage, so memory is $O(m)$. Part 4 needs the last two stages. Returning the plan needs stored choices for every stage.
6. **Is the difference of positions right on a map?** It is right only when the factories lie on one line. For points in the plane I would ask for coordinates or a price table, and use `min_cost_with_transit`.
7. **How would you handle many cost changes?** Each pair of neighboring stages is a matrix of step costs, and a run of stages combines with a min-plus product. A segment tree over the stages recomputes only $O(\log n)$ products per change, at $O(m^3)$ each. This beats a full rerun only when $m$ is small and $n$ is large. When changes hit late stages, storing the totals of every stage and restarting from the changed stage is simpler.
8. **How would you test it?** Compare small random inputs with the backtracking version. For Part 4, remove each stage in turn and price the shorter list. Add ties, equal positions, one stage, two stages, an empty stage and one very wide stage. Also check that a rate of 0 matches Part 1.

**Pitfalls:**

- The pair is `[build_cost, position]`, with the cost first. Give both values names when you unpack them.
- Do not write the general solution in Part 2. The prompt fixes 3 stages, and the interviewer watches whether you follow it.
- There is no rule that neighboring stages must use different indices. In Example 2 the best plan uses index 2 in every stage.
- Do not keep only the cheapest total of the previous stage. A slightly more expensive factory can be much closer to the next one.
- In Part 4, do not forget that the first or the last stage may be the one left out. Leave out exactly one stage, even when the full plan would be cheaper.
- Do not drop the side condition in the sweeps. Using $T - p + x$ for a source to the right of $x$ gives a cost that is too low.
- At least one sweep must include sources at exactly the same position as the target. The code includes them in both, which is harmless. If both comparisons are strict, a shared position is missed.
- Using a floating-point infinity as the starting value mixes floats into integer sums. Python then raises `OverflowError` for very large positions. The code uses `None` for a side with no source.
- Recursion with memoization reaches Python's default limit of 1,000 frames on long inputs. The code here uses loops.

**How to say it in the interview:**

1. "I will first confirm the pair order, the transit rule and what an empty input returns."
2. "Without transit the stages are independent, so I sum the minimum build cost of each stage. I will code that and run it."
3. "With exactly three stages, I fix the middle factory and take the best link on each side. I will keep this simple, because you told me the depth is 3."
4. "For any number of stages, the future depends only on the factory I am at now. I store the best total for each factory of the current stage. I am switching from a fixed loop to dynamic programming here."
5. "The direct version compares every pair of neighboring factories, so it takes $O(n m^2)$ time. I will use clear names and test it on the example before I think about speed."
6. "For Part 4, I carry a second table for plans that already left out one stage. That avoids one full run per skipped stage."
7. "If stages are wide, I split the absolute value by side and use two sweeps after sorting. That brings the time to $O(N \log m)$."
