# l006: Meeting point on a line with the smallest total distance (solution)

**Clarifying questions:**

- Must the meeting point be one of the given positions, or may it be any real number? The lower median is a given position, so it satisfies both readings.
- Which point should I return when several are optimal? This entry returns the smallest one.
- Are the positions integers, and can they repeat, be negative or arrive unsorted?
- Do you want only the point, or the total as well?
- For the router follow-up, must each router stand on an integer position, and is the cost the squared distance? The source says yes to both.
- In two dimensions, do people walk along the grid or in a straight line? These are different problems.

**Brute force:** Some given position is always optimal, as the proof below shows. So we can try each of the $n$ positions and sum the distances. This takes $O(n^2)$ time and $O(1)$ extra space.

**Optimal approach:** Return the median. Imagine standing at a point with $L$ people strictly to the left and $R$ people strictly to the right, and nobody at the point itself. A small step to the right adds one step for each of the $L$ people and saves one step for each of the $R$ people. The step helps exactly when $R > L$. The total therefore falls until the two sides balance, and the balance point is the median.

I name the median at once. The total is convex, so a ternary search over the coordinate also closes in on a minimum. But every probe costs $O(n)$ time, so the search takes $O(n \log U)$ for a range of size $U$. The source counts this search against the candidate. I read that as a sign that it misses the structure of the problem.

The code finds the element of 0-based rank $\lfloor (n-1)/2 \rfloor$ with quickselect, and then sums the distances in one pass. Sorting is also a fine first answer, and it takes one line.

**The spoken proof by a small shift:** The source expects this version, and it should take less than 60 seconds.

1. Stand at $x$ and move right by a small $\delta > 0$ that does not pass another person. Everyone to the left of $x$, and everyone exactly at $x$, walks $\delta$ more. Everyone to the right walks $\delta$ less.
2. The total changes by $\delta \times (\text{people at or left of } x) - \delta \times (\text{people right of } x)$. Moving left is the mirror image.
3. At a median, at least half of the people are at or left of $x$, and at least half are at or right of $x$. Neither move can lower the total.
4. The total is a sum of convex functions, so it is convex, and a point that no small move improves is a global minimum.

The source states step 2 with only the people strictly to the left. The people who stand at $x$ also count, and leaving them out gives the wrong sign for a list such as `[3, 3, 3, 100]`. At 3 there are 0 people strictly left and 1 right, yet 3 is optimal.

**Why it is optimal:** Sort the positions as $x_1 \le x_2 \le \dots \le x_n$, and let $f(p) = \sum_i |x_i - p|$.

1. Pair the smallest with the largest, the second smallest with the second largest, and so on. When $n$ is odd, the middle element stays alone.
2. For a pair $a \le b$, the triangle inequality gives $|a - p| + |b - p| \ge b - a$. Equality holds exactly when $a \le p \le b$.
3. For a lone middle element $m$, we have $|m - p| \ge 0$, with equality exactly when $p = m$.
4. Adding these up gives a lower bound that does not depend on $p$: $f(p) \ge \sum_{i \le \lfloor n/2 \rfloor} (x_{n+1-i} - x_i)$.
5. The pairs form nested intervals, so a point in the innermost one lies in all of them. A median lies there, so it reaches the bound and no point does better.

The equality conditions also describe every optimal point. For odd $n$, the only optimum is the middle element. For even $n$, the optima are exactly the points of $[x_{n/2}, x_{n/2+1}]$. In both cases the smallest optimum is the lower median, which is a given position.

**Second proof (slopes):** Each $|x_i - p|$ is convex in $p$, so $f$ is convex. Between positions, the slope of $f$ is (people on the left) minus (people on the right). The slope changes from at most 0 to at least 0 at the median, and for a convex function that point is a global minimum.

**Complexity:** Quickselect with a random pivot takes expected $O(n)$ time and $O(n)$ extra space in this version. Its worst case is $O(n^2)$, but only with a very unlucky series of pivots. The three-way split keeps repeated values from causing trouble. Sorting takes $O(n \log n)$ time in the worst case.

No correct algorithm can skip a position. If position $x_i$ is not read, moving it far away changes the right total while the algorithm returns the same output. The point alone needs linear time too. An algorithm that reads fewer than half of the positions can be wrong, because the unread majority can all stand together anywhere and fix the median there. So $\Omega(n)$ time is needed, and expected $O(n)$ matches it.

**Variants:**

1. **K routers, squared distance:** This is k-means in one dimension with integer centers, and quickselect no longer helps. It can be solved exactly.
   - Fix the routers. The houses nearest to each one form a consecutive block in sorted order, because the boundary between two neighboring routers is their midpoint. So we only need to split the sorted list into at most $k$ blocks and place one router per block.
   - For one block with $m$ houses and mean $\mu$, the cost at $c$ is $\sum_i (x_i - \mu)^2 + m(c - \mu)^2$. It grows with $|c - \mu|$, so the best integer is the one nearest to the mean. When the mean is halfway between two integers, both cost the same.
   - Let $D_j(i)$ be the best total for the first $i$ houses with at most $j$ blocks. Then $D_j(i) = \min_{t < i} D_{j-1}(t) + c(t, i)$, where $c(t, i)$ is the cost of houses $t+1$ to $i$. Prefix sums of $x$ and $x^2$ give $c$ in $O(1)$, because $\sum (x - c)^2 = \sum x^2 - 2c\sum x + mc^2$.
   - The direct table takes $O(n^2 k)$ time, which is the answer that the source expects. The code uses divide and conquer and takes $O(kn \log n)$ time after sorting. It solves the middle prefix first, and that best cut limits the search on both sides. The stored cuts take $O(kn)$ space.
   - If time is short, I say the two facts that earn credit first: the houses are sorted, and each router owns one consecutive block with a convex cost.
2. **One point, squared distance:** The answer is the mean $\mu$. Expanding the square gives $\sum_i (x_i - p)^2 = \sum_i (x_i - \mu)^2 + n(p - \mu)^2$, because the cross term $2(\mu - p)\sum_i (x_i - \mu)$ is 0. The second term is 0 only at $p = \mu$, so the mean is the unique optimum. The minimum total is $\sum x_i^2 - (\sum x_i)^2 / n$. One far-away person moves the mean a lot, but it need not move the median at all.
3. **k points anywhere, squared distance:** The program of variant 1 works with the mean of each block as its point. The times are the same.
4. **k points, absolute distance:** The same program works with the median of each block. The price of a block is the sum of its largest half minus the sum of its smallest half.

**Why divide and conquer is valid:** The leftmost best cut must not move left when the prefix grows. One argument covers all three costs. Let $w(s, e)$ be the cost of the block from sorted person $s$ to sorted person $e$. Take $a \le b \le c \le d$.

- **Claim:** $w(a, c) + w(b, d) \le w(a, d) + w(b, c)$.
- **Setup:** Let $p$ be the best point for the block $a..d$, and let $q$ be the best point for $b..c$. We can choose $q$ inside $[x_b, x_c]$. This also holds for routers, because the houses are integers.
- **Case $p \le q$:** Use $p$ for $a..c$ and $q$ for $b..d$. Compared with the right side of the claim, only the people $c+1..d$ change, and they move from $p$ to $q$. They stand at or right of $x_c \ge q \ge p$, so $q$ is at least as close for them, and the sum does not grow.
- **Case $p > q$:** Use $q$ for $a..c$ and $p$ for $b..d$. Only the people $a..b-1$ change, and they move from $p$ to $q$. They stand at or left of $x_b \le q < p$, so the sum does not grow.
- **Result:** Suppose cut $s$ is strictly worse than a later cut $t$ for the prefix $i$. The claim says that appending one person raises the cost of the longer block at least as much as the cost of the shorter one. Cut $s$ is then still strictly worse at $i + 1$, so the leftmost best cut never moves left.

**Follow-ups:**

1. **Proof:** Give the spoken proof by a small shift first. The pairing proof is the backup, and it also describes every optimal point.
2. **The average:** The average minimizes the sum of squared distances, as variant 2 shows. It is not the minimizer here. In the source example `[1, 2, 3, 1000]`, the average is 251.5 and gives a total of 1497, while the median gives 1000. One far-away person pulls the average, and plain distance does not reward that.
3. **Linear time:** Use quickselect for expected $O(n)$ time. I use a random pivot and a three-way split into smaller, equal and larger values, which handles repeated values well. This split is known as the Dutch national flag partition. With three pointers it runs in place in $O(1)$ extra space, but it reorders the list, so I would work on a copy when the caller needs the old order. The median-of-medians rule makes $O(n)$ the worst case, but it is slower in practice. If the positions are small integers in a range of size $U$, a counting array takes $O(n + U)$ time. In C++ or NumPy I would mention `std::nth_element` and `numpy.partition`.
4. **Squared distance with K routers:** Use variant 1. The base problem has a closed answer, but here the groups are unknown, and the total is not convex in the k points taken together. For example, with positions 0 and 10 and $k = 2$, the point lists $(0, 10)$ and $(10, 0)$ both cost 0, while their average $(5, 5)$ costs 50. Lloyd's algorithm can stop at a local optimum. The sorted structure of the line is what makes the exact dynamic program possible. In the plane that structure is gone, and exact k-means is known to be NP-hard when $k$ is part of the input.
5. **Two dimensions:** Grid distance splits into $|x_i - p| + |y_i - q|$, so take the median of each coordinate on its own, in expected $O(n)$ time. That point may not be the location of any person. Straight-line distance does not split. Its optimum is the geometric median, which has no simple formula in general. The function is convex, so Weiszfeld's iteration works. It replaces the current point by the average of the given points, each weighted by one over its distance. One round takes $O(n)$ time, and the number of rounds depends on the precision that is needed.
   - The iteration divides by zero when it lands on a given point. The code starts at the best given point, where $h$ people stand, and adds up the unit vectors toward everyone else. If that pull has length at most $h$, the point is optimal. Otherwise the code takes a shortened step that lowers the total. Every later total is lower than the total at any given point, so the iteration does not land on one again. Finding that start costs $O(n^2)$ time, so the whole call takes $O(n^2 + rn)$ time for $r$ rounds. For a large input I would start at the average of the points and use the same shortened step whenever the iteration lands on a given point.
   - Squared straight-line distance does split, and the mean of each coordinate is optimal.
6. **Stream:** Keep the smaller half in a max-heap and the larger half in a min-heap, plus the sum of each half. The smaller half has the same size as the larger one or one more element, so its top $m$ is the lower median. The total is $(m|A| - \text{sum}(A)) + (\text{sum}(B) - m|B|)$. An arrival takes $O(\log n)$ time, a query takes $O(1)$ time, and storage is $O(n)$. For squared distance, a stream needs only the count, $\sum x$ and $\sum x^2$.
7. **Weights:** Use the weighted median. Sort by position and return the first position where the running weight reaches at least half of the total weight. The slope argument is unchanged, with weights in place of head counts. Weights must be nonnegative with a positive sum, because a negative weight breaks convexity.
8. **Very large data:** An exact answer over many machines can use binary search on the value. In each round, a coordinator sends a guess $v$, and each machine returns its count of positions at most $v$. This takes about $\log_2 U$ rounds for integers in a range of size $U$, and one more round sums the distances. For a stream that is too long to store, keep a quantile sketch and accept a small rank error.
   - A rank error is easy to defend. Suppose the returned point $p$ is off by at most $\varepsilon n$ ranks from the median $m$, with $\varepsilon < 1/2$. The slope between $m$ and $p$ is at most $2\varepsilon n$ in size, so the extra total is at most $2\varepsilon n|p - m|$.
   - At least $(1/2 - \varepsilon)n$ people are at $p$ or beyond it, so $f(m) \ge (1/2 - \varepsilon)n|p - m|$. The relative error is therefore at most $4\varepsilon / (1 - 2\varepsilon)$, which is about 4 percent for $\varepsilon = 0.01$.

**Pitfalls:**

- The source names one red flag as the most common. The candidate sorts, picks the middle and cannot say why the mean is wrong. Give the reason before the code.
- For `[1, 2, 9]`, the mean 4 gives a total of 10, while the median 2 gives 8.
- For an even count, `sorted(xs)[n // 2]` is the upper median. It is optimal, but it is not the smallest optimum.
- A quickselect with a two-way split can become quadratic when many positions are equal.
- Saying "the derivative is zero at the median" is not a proof, because $f$ has corners. Use the pairing proof, or slopes on each side together with convexity.
- In the stream, update the sums whenever an element moves between the two heaps.
- In the router problem, rounding the mean of each block is right, but rounding must happen inside the block cost. Solving for real points first and rounding them afterwards can choose the wrong blocks. For houses `[3, 3, 3, 5, 6, 9]` and two routers, that shortcut costs 9, and the routers 4 and 9 cost 8.
- In the k-point program, floating-point prefix sums of $x^2$ lose digits for large positions. The code uses exact fractions. A production version could subtract a central value first and then use floats.
- When k is larger than the number of different positions, the extra points are not needed. The code caps the number of layers at $n$ and removes repeated points.

**Source check:** The source example is `[1, 2, 3, 1000]` with the total 1000, and the code returns `(2, 1000)` and the interval from 2 to 3. The hardness result for k-means in the plane is a known result stated from memory, and it is not proved here.

**How to say it in the interview:**

1. "I will confirm two points first. May the meeting point be any real number, and which point do you want when there is a tie?"
2. "Say I take a small step to the right. Everyone on my left walks more, and everyone on my right walks less. The total stops falling when the two sides balance, so I expect the median."
3. "Here is the proof. At a median, at least half of the people are at or behind me for a step in either direction, so no small step helps. The total is convex, so no large move helps either."
4. "The mean would be right for squared distance. For plain distance, one far-away person should not pull the meeting point."
5. "I will write the sorted version in $O(n \log n)$ time. Quickselect with a three-way split lowers that to expected $O(n)$, and every position must be read, so that is the best order of growth."
6. "I will trace `[1, 2, 3, 1000]`. The lower median is 2 and the total is 1000. The point 3 also gives 1000, and so does everything between them."
7. "With K routers and squared distance, the structure changes. I sort the houses, give each router one consecutive block, place it at the integer nearest to the block's mean, and use dynamic programming over the cuts. For a stream I keep two heaps with their sums."
