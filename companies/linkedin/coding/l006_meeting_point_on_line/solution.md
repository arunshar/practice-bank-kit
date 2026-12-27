# l006: Meeting point on a line with the smallest total distance (solution)

**Clarifying questions:**

- Must the meeting point be one of the given positions, or may it be any real number? The lower median is a given position, so it satisfies both readings.
- Which point should I return when several are optimal? This entry returns the smallest one.
- Are the positions integers, and can they repeat, be negative or arrive unsorted?
- Do you want only the point, or the total as well?
- For the L2 follow-up, do you mean squared distance on the line, or straight-line distance in the plane? These are different problems.

**Brute force:** Some given position is always optimal, as the proof below shows. So we can try each of the $n$ positions and sum the distances. This takes $O(n^2)$ time and $O(1)$ extra space.

**Optimal approach:** Return the median. Imagine standing at a point with $L$ people strictly to the left and $R$ people strictly to the right, and nobody at the point itself. A small step to the right adds one step for each of the $L$ people and saves one step for each of the $R$ people. The step helps exactly when $R > L$. The total therefore falls until the two sides balance, and the balance point is the median.

The code finds the element of 0-based rank $\lfloor (n-1)/2 \rfloor$ with quickselect, and then sums the distances in one pass. Sorting is also a fine first answer, and it takes one line.

**Why it is optimal:** Sort the positions as $x_1 \le x_2 \le \dots \le x_n$, and let $f(p) = \sum_i |x_i - p|$.

1. Pair the smallest with the largest, the second smallest with the second largest, and so on. When $n$ is odd, the middle element stays alone.
2. For a pair $a \le b$, the triangle inequality gives $|a - p| + |b - p| \ge b - a$. Equality holds exactly when $a \le p \le b$.
3. For a lone middle element $m$, we have $|m - p| \ge 0$, with equality exactly when $p = m$.
4. Adding these up gives a lower bound that does not depend on $p$: $f(p) \ge \sum_{i \le \lfloor n/2 \rfloor} (x_{n+1-i} - x_i)$.
5. The pairs form nested intervals, so a point in the innermost one lies in all of them. A median lies there, so it reaches the bound and no point does better.

The equality conditions also describe every optimal point. For odd $n$, the only optimum is the middle element. For even $n$, the optima are exactly the points of $[x_{n/2}, x_{n/2+1}]$. In both cases the smallest optimum is the lower median, which is a given position.

**Second proof (slopes):** Each $|x_i - p|$ is convex in $p$, so $f$ is convex. Between positions, the slope of $f$ is (people on the left) minus (people on the right). The slope changes from at most 0 to at least 0 at the median, and for a convex function that point is a global minimum.

**Complexity:** Quickselect with a random pivot takes expected $O(n)$ time and $O(n)$ extra space in this version. Its worst case is $O(n^2)$, but only with a very unlucky series of pivots. The three-way split keeps repeated values from causing trouble. Sorting takes $O(n \log n)$ time in the worst case.

No correct algorithm can skip a position. If position $x_i$ is not read, moving it far away changes the right answer while the algorithm returns the same output. So $\Omega(n)$ time is needed, and expected $O(n)$ matches it.

**Variants:**

1. **One point, squared distance:** The answer is the mean $\mu$. Expanding the square gives $\sum_i (x_i - p)^2 = \sum_i (x_i - \mu)^2 + n(p - \mu)^2$, because the cross term $2(\mu - p)\sum_i (x_i - \mu)$ is 0. The second term is 0 only at $p = \mu$, so the mean is the unique optimum. The minimum total is $\sum x_i^2 - (\sum x_i)^2 / n$. One far-away person moves the mean a lot, but it need not move the median at all.
2. **k points, squared distance:** This is k-means in one dimension, and it can be solved exactly.
   - Fix the chosen points. The people nearest to each one form a consecutive block in sorted order, because the boundary between two neighboring points is their midpoint. So we only need to split the sorted list into at most $k$ blocks and use the mean of each block.
   - Let $D_j(i)$ be the best total for the first $i$ people with at most $j$ blocks. Then $D_j(i) = \min_{t < i} D_{j-1}(t) + c(t, i)$, where $c(t, i)$ is the total for people $t+1$ to $i$. Prefix sums of $x$ and $x^2$ give $c$ in $O(1)$.
   - The direct table takes $O(kn^2)$ time. The code uses divide and conquer and takes $O(kn \log n)$ time after sorting. It solves the middle prefix first, and that best cut limits the search on both sides. The stored cuts take $O(kn)$ space.
3. **k points, absolute distance:** The same program works with the median of each block. The price of a block is the sum of its largest half minus the sum of its smallest half.

**Why divide and conquer is valid:** The leftmost best cut must not move left when the prefix grows.

- Suppose a block has $m$ people and we append a person at $x$, to the right of them all. For squared distance the price rises by $\frac{m}{m+1}(x - \mu)^2$. For absolute distance it rises by $x$ minus the upper median of the old block.
- Now let the old block also include more people on its left. For squares, $m$ grows and $\mu$ does not increase. For absolute distance, the upper median does not increase. So the rise is at least as large as before.
- This means that a longer block is at least as expensive to extend. Let $t^*$ be the leftmost best cut for prefix $i$. Any cut to the left of $t^*$ is strictly worse at $i$, and its price rises at least as fast as the price of $t^*$. It is therefore still strictly worse at $i + 1$, so the leftmost best cut never moves left.

**Follow-ups:**

1. **Proof:** Give the pairing proof above. It takes five sentences on a whiteboard, and it also describes every optimal point.
2. **Squared distance with k positions:** Use variant 2. The base problem has a closed answer, but here the groups are unknown, and the total is not convex in the k points taken together. For example, with positions 0 and 10 and $k = 2$, the point lists $(0, 10)$ and $(10, 0)$ both cost 0, while their average $(5, 5)$ costs 50. Lloyd's algorithm can stop at a local optimum. The sorted structure of the line is what makes the exact dynamic program possible. In the plane that structure is gone, and exact k-means is known to be NP-hard when $k$ is part of the input.
3. **Stream:** Keep the smaller half in a max-heap and the larger half in a min-heap, plus the sum of each half. The smaller half has the same size as the larger one or one more element, so its top $m$ is the lower median. The total is $(m|A| - \text{sum}(A)) + (\text{sum}(B) - m|B|)$. An arrival takes $O(\log n)$ time, a query takes $O(1)$ time, and storage is $O(n)$. For squared distance, a stream needs only the count, $\sum x$ and $\sum x^2$.
4. **Faster:** Use quickselect for expected $O(n)$ time. The median-of-medians rule makes $O(n)$ the worst case, but it is slower in practice. If the positions are small integers in a range of size $U$, a counting array takes $O(n + U)$ time.
5. **Weights:** Use the weighted median. Sort by position and return the first position where the running weight reaches at least half of the total weight. The slope argument is unchanged, with weights in place of head counts. Weights must be nonnegative with a positive sum, because a negative weight breaks convexity.
6. **Two dimensions:** Manhattan distance splits into $|x_i - p| + |y_i - q|$, so take the median of each coordinate on its own. That point may not be the location of any person. Squared straight-line distance also splits, and the mean of each coordinate is optimal. Plain straight-line distance does not split. Its optimum is the geometric median, which has no simple formula in general. The function is still convex, so an iterative method such as Weiszfeld's algorithm works, with care when an iterate lands on a given position.
7. **Very large data:** An exact answer over many machines can use binary search on the value. In each round, a coordinator sends a guess $v$, and each machine returns its count of positions at most $v$. This takes about $\log_2 U$ rounds for integers in a range of size $U$, and one more round sums the distances. For a stream that is too long to store, keep a quantile sketch and accept a small rank error.
   - A rank error is easy to defend. Suppose the returned point $p$ is off by at most $\varepsilon n$ ranks from the median $m$, with $\varepsilon < 1/2$. The slope between $m$ and $p$ is at most $2\varepsilon n$ in size, so the extra total is at most $2\varepsilon n|p - m|$.
   - At least $(1/2 - \varepsilon)n$ people are at $p$ or beyond it, so $f(m) \ge (1/2 - \varepsilon)n|p - m|$. The relative error is therefore at most $4\varepsilon / (1 - 2\varepsilon)$, which is about 4 percent for $\varepsilon = 0.01$.

**Pitfalls:**

- The mean is the answer for squared distance only. For `[1, 2, 9]`, the mean 4 gives a total of 10, while the median 2 gives 8.
- For an even count, `sorted(xs)[n // 2]` is the upper median. It is optimal, but it is not the smallest optimum.
- A quickselect with a two-way split can become quadratic when many positions are equal.
- Saying "the derivative is zero at the median" is not a proof, because $f$ has corners. Use the pairing proof, or slopes on each side together with convexity.
- In the stream, update the sums whenever an element moves between the two heaps.
- In the k-point program, floating-point prefix sums of $x^2$ lose digits for large positions. The code uses exact fractions. A production version could subtract a central value first and then use floats.
- When k is larger than the number of different positions, the extra points are not needed. The code caps the number of layers at $n$ and removes repeated points.

**Source check:** The source has no worked examples, so there was nothing to reconcile. Its tags name math, quickselect, sorting and math reasoning, which fits this solution. The hardness result for k-means in the plane is a known result stated from memory, and it is not proved here.

**How to say it in the interview:**

1. "I will confirm two points first. May the meeting point be any real number, and which point do you want when there is a tie?"
2. "Say I take a small step to the right. Everyone on my left walks more, and everyone on my right walks less. The total stops falling when the two sides balance, so I expect the median."
3. "Here is the proof. I pair the smallest position with the largest and continue inward. Each pair costs at least its own gap, and it costs exactly that when I stand between the two. The median stands between every pair, so it reaches the lower bound."
4. "I will write the sorted version in $O(n \log n)$ time. Quickselect lowers that to expected $O(n)$, and every position must be read, so that is the best order of growth."
5. "I will trace `[10, 1, 4, 7]`. The lower median is 4 and the total is 12. The point 7 also gives 12, and so does everything between them."
6. "For squared distance the answer becomes the mean. With k points I split the sorted list into blocks and use dynamic programming. For a stream I keep two heaps with their sums."
