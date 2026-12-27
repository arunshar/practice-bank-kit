# a057 solution: Cover a dollar target with the fewest reward points

**Clarifying questions:**

- May the redeemed value be more than the target, or must it match exactly? This decides the algorithm.
- Are points whole? I assume that they are.
- How are fractional cents rounded, and is that done per program or on the total? I assume no rounding.
- What should I return on failure, and when several allocations tie? I return `None`, and any smallest allocation is fine.
- How do amounts arrive? I want decimal strings or integers, because floats carry rounding errors.
- Can a rate be zero, or can a name repeat? I reject both.

**Brute force:** Try every count from 0 to the balance in each program and keep the smallest total that covers the target. With balances $b_1, \dots, b_n$ this checks $\prod_i (b_i + 1)$ allocations and does $O(n)$ work on each one.

**Optimal approach:** Every point costs the same, namely one point. The only difference between points is their dollar value, so spend the most valuable points first.

1. Sort the programs by dollars per point, from high to low.
2. Go down the list while some of the target remains. In each program, take $\min(\text{balance}, \lceil \text{remaining} / \text{rate} \rceil)$ points.
3. Subtract the value of those points from the remaining target.
4. Succeed when the remaining target is zero or less. Fail when the programs run out first.

For the source input with a $168 target, airline has the best rate. It needs $\lceil 168 / 0.012 \rceil = 14000$ points and holds 36000, so the answer is 14000 points. For $500, all 36000 airline points give $432. The remaining $68 needs $\lceil 68 / 0.009 \rceil = 7556$ store points, so the total is 43556.

**Why it is optimal:**

- **Correctness:** Let $V(k)$ be the total value of the $k$ most valuable points. Take any allocation of $k$ points and swap a point for an unused point with a higher rate. The count stays the same and the value rises, so no allocation of $k$ points is worth more than $V(k)$. The method stops at the smallest $k$ with $V(k) \ge \text{target}$. Any allocation with fewer points is worth at most $V(k-1)$, which is less than the target.
- **Failure:** The method fails only after it has spent every point, so no allocation covers the target.
- **Running time:** Any correct algorithm must read every program in the worst case. If all the programs together are one point short, an unread program could supply that point. This gives a lower bound of $\Omega(n)$. Sorting costs $O(n \log n)$, so the code does not match that bound. A quickselect on rates, which keeps only the side that holds the stopping program, takes expected $O(n)$ time. The sort is simpler, and I would mention quickselect only if asked.

**Complexity:** The base problem takes $O(n \log n)$ time and $O(n)$ space for $n$ programs. The balances do not affect the number of steps. This counts one exact arithmetic operation as constant time.

**Variants:**

- **Overpayment allowed:** This is the base problem above.
- **Exact coverage required:** Spending the best points first can fail. With a target of $0.06, four points at $0.05 and four at $0.02, that order takes one $0.05 point and leaves $0.01, which nothing can pay. The right answer is three points at $0.02.
  - **Scaling:** Turn all amounts into integers with the least common multiple of their denominators, then divide by the greatest common divisor of the rates. If the target is not a multiple of that divisor, no exact sum exists.
  - **Dynamic program:** Let $D_i(v)$ be the fewest points worth exactly $v$ units with the first $i$ programs. With integer rate $r$ and balance $b$, $D_i(v) = \min_{0 \le q \le b} D_{i-1}(v - q r) + q$.
  - **Sliding window:** Amounts with the same remainder modulo $r$ form a chain. If $v$ is at step $s$ of its chain, the formula is $s$ plus the minimum of $D_{i-1}(\text{step } j) - j$ over $s - b \le j \le s$. A monotonic deque gives each minimum in amortized constant time.
  - **Cost:** With $T$ target units, this takes $O(nT)$ time. It also takes $O(nT)$ space, because the code stores each choice to rebuild the allocation. For the $168 source input the unit is $0.0005, so $T = 336000$. The constraints cap $nT$ at 10,000,000, because the 100,000 programs of the base problem would need far too much time and memory here.
  - **Limit:** The time grows with the target value and not only with the input length. If every balance is 1, asking whether an exact sum exists is the subset sum problem, which is NP-complete. No algorithm that is polynomial in the input length is known.

**Follow-ups:** The first two come from the source's notes, and the last two are mine.

1. **Rates change daily:** Keep rates out of the code and pass them in with each request, as the function does. Load one snapshot of all rates per request, so that a single plan never mixes two days. Store the snapshot version with the quote. At redemption time, check the version and the balances again, and recompute the plan if either has changed.
2. **Rounding down per program:** The method can then fail. Take a target of 1 cent, one point in A worth 0.9 cents, and two points in B worth 0.8 cents each. Spending A first uses one point worth 0 cents after rounding, and B then needs two points, so the total is 3. Using B alone gives 1.6 cents, which rounds down to 1 cent, for 2 points. The fix is a dynamic program over whole cents, where a program delivers $c$ cents at a cost of $\lceil c / r \rceil$ points if its balance allows that. If only the final total is rounded down and the target is in whole cents, nothing changes, because $\lfloor x \rfloor \ge t$ holds exactly when $x \ge t$.
3. **Many targets:** Sort once and store running totals of points and value. For each target, binary search for the first program where the running value reaches the target, then divide once for the last program. Setup takes $O(n \log n)$, and each total takes $O(\log n)$. Listing the whole allocation still takes time proportional to the programs used.
4. **Fixed blocks:** A block of 500 points now costs 500, so items no longer cost the same and the swap argument breaks. Suppose the target is $4. A redeems one 500-point block for $6, and B redeems up to five 100-point blocks for $1 each. A has the better rate and needs 500 points, but B covers the target with 400. This is a bounded knapsack covering problem, so use a dynamic program over money units and cap amounts at the target. If every program has the same block size, each block costs the same and the original method works again on blocks.

**Pitfalls:**

- **Floats:** In Python, `0.07 / 0.01` is `7.000000000000001`, so `ceil` gives 8 points where 7 are enough. Use `Fraction`, or scale to integers. Do not hide this with a small tolerance.
- **Rounding too early:** Use the ceiling only after dividing, and do not round the money left after each program.
- **Sorting by balance or by total value:** The sort key is the value of one point. A large balance does not make its points better.
- **Exact variant:** Enough total value does not mean that an exact sum exists.
- **Reusing points in the dynamic program:** An unbounded coin change loop ignores balances. The window must drop steps that are more than one balance away.
- **Partial result on failure:** Return failure and not the partly filled plan.

**How to say it in the interview:**

1. "First I want to settle two rules. May we overpay, and how are fractional cents handled? I will allow overpaying and keep exact values unless you prefer otherwise."
2. "Each point costs one point, so the only thing that matters is its dollar value. I spend the highest rate first."
3. "For the last program I take the ceiling of remaining over rate. On your input that is 168 over 0.012, so 14000 airline points."
4. "This is optimal because the best $k$ points are worth at least as much as any other $k$ points, and I stop at the smallest $k$ that covers the target."
5. "It takes $O(n \log n)$ time for the sort. I use exact fractions, because floats can add one extra point." Then dry-run the $500 case, where the best balance runs out, and one failure case.
6. "If you need exact coverage, this order can get stuck. I would scale to integer units and use a bounded knapsack, which takes $O(nT)$ time."
