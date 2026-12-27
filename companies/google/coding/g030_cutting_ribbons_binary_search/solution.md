# g030 solution: Cutting Ribbons, the Largest Equal Piece Length

**Clarifying questions:**

1. Are the board lengths integers, and must the piece length be an integer too? The answer decides between the integer search and the real-valued search.
2. What is the range of the lengths and of K? A large K means the piece count needs a 64-bit integer in Java or C++.
3. Can the list be empty, and can a board have length 0? I return 0 for an empty list and let a zero board contribute nothing.
4. What should I return when no positive length works? The report says 0.
5. Can K be 0? I treat K below 1 as invalid input and raise an error.
6. Are scraps free to throw away? I assume they are, so waste carries no cost.

**Brute force:**

Try every integer length from max(boards) down to 1 and return the first one whose piece count reaches K. Each count costs $O(n)$, so the total is $O(n \cdot M)$ time and $O(1)$ extra space, where $M = \max(\text{boards})$. With $M = 10^9$ this is far too slow.

Sorting or greedy ideas do not help here. The interviewer in the report let the candidate drop such an idea before giving the key hint.

**Optimal approach:**

The interviewer's hint asked what changes once a candidate length is given. With a fixed length L, the question becomes easy. You count $\sum_i \lfloor w_i / L \rfloor$ in one pass and compare it with K.

That yes-or-no test is monotone in L. A longer piece never gives more pieces from any board, so $\text{count}(L)$ never increases as L grows. The feasible lengths therefore form a prefix $1, 2, \dots, L^*$ of the integers, and every longer length fails.

A monotone yes-or-no test over a sorted range is exactly what binary search finds. I search $L$ over $[1, \max(\text{boards})]$ and keep a variable `best` that starts at 0. When the middle value is feasible, I record it and move right. When it fails, I move left. When the loop ends, `best` holds the largest feasible length, or 0 if length 1 already failed.

This pattern is called binary search on the answer. The search runs over the space of possible answers and never over the input indices.

**Why it is optimal:**

Any correct algorithm must read every board, because changing one unread board can change the answer. That gives a lower bound of $\Omega(n)$. The binary search adds only a $\log M$ factor on top of that linear scan.

In the comparison model, the answer can be any of about M values, so an algorithm that learns one bit per feasibility test needs $\log_2 M$ tests. Each test that looks at all boards costs $\Theta(n)$. So $O(n \log M)$ matches the natural decision-based bound. A faster exact method exists in theory, by selecting the K-th largest value among $\{w_i / j\}$, but it is far more complex and rarely expected in a 45-minute round.

**Complexity:**

Time is $O(n \log M)$, where $n$ is the number of boards and $M = \max(\text{boards})$. Extra space is $O(1)$.

The $\log$ factor comes from the numeric range of the answer. It does not come from the input size, so writing $O(n \log n)$ would be wrong. With $n = 10^5$ and $M = 10^9$, the search makes about 30 passes of $10^5$ steps each, so about $3 \times 10^6$ operations.

**Variants:**

1. **Integer lengths:** This is `max_piece_length` in `solution.py`. It searches the closed integer range $[1, \max]$ with `lo <= hi` and the `best` variable.
2. **Real-valued lengths:** The feasibility test is the same with real division. The search keeps the invariant that `lo` is always feasible and `hi` is always infeasible. It starts `lo` at $\max(\text{boards}) / K$, because the longest board alone gives K pieces of that length. If float rounding pushes that start just past the answer, the code steps it down one float at a time until the count reaches K. It sets `hi` above $\min(\max(\text{boards}), \text{total}/K)$, which no feasible length can exceed.
   - **Fixed-iteration rule:** `max_piece_length_real` runs 100 bisection steps. Each step halves the gap, so the gap ends near $2^{-100}$ times the start, which is below double precision. The code also stops early when the midpoint equals an end, because floating point cannot split the interval any further.
   - **Epsilon rule:** `max_piece_length_real_eps` stops when `hi - lo <= eps`. It needs about $\log_2(\text{range} / \varepsilon)$ steps, so its time is $O(n \log(M / \varepsilon))$. It returns `lo`, which is feasible and within epsilon below the true answer. Because `lo` starts at a positive feasible length, the result stays positive even when the true answer is smaller than epsilon.
   - **Exact answer:** `max_piece_length_exact` returns a `Fraction`. The count at length L equals the number of pairs $(i, j)$ with $w_i / j \ge L$. So the exact answer is the K-th largest value in the multiset $\{w_i / j : j \ge 1\}$. A max-heap with one next candidate per board pops these values in order in $O((n + K) \log n)$ time. This is useful as an oracle and when K is small.

**Follow-ups:**

1. **Why the upper end is max(boards) and not sum(boards):** A piece must come from a single board, so no piece can be longer than the longest board. Any length above max(boards) gives zero pieces. The sum would be the right bound only if scraps from different boards could be joined, which the rules forbid. Using sum(boards) still gives a correct answer, because the extra values all fail, but it widens the range and adds a few useless steps. A tighter bound is $\min(\max(\text{boards}), \lfloor \text{sum}/K \rfloor)$, because K pieces of length L need at least $K \cdot L$ total length.
2. **Real-valued lengths and how the search ends:** Keep `lo` feasible and `hi` infeasible, and return `lo`. With a fixed number of iterations, the error after $t$ steps is at most $(\text{hi}_0 - \text{lo}_0) / 2^t$, so 60 to 100 steps reach full double precision for any normal input. This rule always terminates, even if epsilon would be smaller than the float spacing. With an epsilon rule, the loop stops when the gap falls below epsilon. It must still guard against an epsilon smaller than the float spacing near the answer, or it can loop forever because the midpoint rounds to an end. A relative epsilon, such as $\varepsilon \cdot \max(1, \text{hi})$, avoids that problem for large values.
3. **Why the complexity is O(n log M) and not O(n log n):** The binary search narrows a range of numeric values, so the number of steps is $\log_2$ of that range. The input size does not appear in the step count at all. Each step scans all $n$ boards once. If M is fixed at $10^9$, the search always takes about 30 steps, whether there are 10 boards or $10^6$ boards. For the real variant the step count is $\log_2(M / \varepsilon)$ or the fixed iteration count.

**Pitfalls:**

1. Starting the search at length 0 causes a division by zero. Search only positive lengths and keep 0 as the "nothing works" result.
2. Forgetting to return 0 when length 1 fails. Initializing `best = 0` handles this without a special case.
3. Using `mid = (lo + hi) / 2` in a language with fixed-width integers can overflow. Write `lo + (hi - lo) / 2` in Java or C++.
4. The piece count can exceed $2^{31}$, for example $10^5$ boards of length $10^9$ at length 1. Use a 64-bit counter, or stop counting once the count reaches K.
5. Mixing loop shapes causes infinite loops. With `lo <= hi`, always move to `mid + 1` or `mid - 1`. With `lo < hi` and an upper-biased midpoint, use `lo = mid` and `hi = mid - 1`.
6. Searching for the first infeasible value and forgetting to subtract one gives an answer that is off by one.
7. In the real variant, testing `count == K` in place of `count >= K` breaks monotonicity and can return a wrong length.
8. In the real variant, returning `hi` or the midpoint can overshoot the true answer. Return `lo`, which is always feasible.
9. In the real variant, starting `lo` at 0.0 can return 0.0 for a positive total. With one board of length 1 and $K = 2 \cdot 10^9$, the answer $5 \cdot 10^{-10}$ is below the default epsilon of $10^{-9}$, so the epsilon rule stops before any midpoint is feasible. Starting `lo` at $\max(\text{boards}) / K$ avoids this.

No reference example in the source needed correction. The source gave no numeric examples, so the examples in `question.md` were built for this bank and are checked by the tests.

**How to say it in the interview:**

1. "I will restate the problem. I need one common integer length L so that the boards give at least K whole pieces, and I want the largest such L, or 0 if none exists."
2. "If you hand me a length L, I can check it in one pass by summing floor of each board over L. That check is monotone, because a longer piece never gives more pieces."
3. "A monotone check over a range of numbers means I can binary search on the answer. The range is 1 to the longest board, because no piece can be longer than a single board."
4. "I keep a best value that starts at 0. A feasible middle moves me right and updates best, and an infeasible middle moves me left."
5. "The cost is O(n log M), where M is the largest length, because the search narrows a value range and each step scans all n boards. Extra space is constant."
6. "For real lengths I keep lo feasible and hi infeasible and bisect. I stop after a fixed number of steps or when the gap is below epsilon, and I return lo so I never overshoot."
