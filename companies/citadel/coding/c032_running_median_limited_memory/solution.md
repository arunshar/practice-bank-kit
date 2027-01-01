# c032: Solution

**Clarifying questions:**

- Which value is the median when the count is even: the lower one, the upper one or the average?
- Must the answer be exact? If it can be approximate, is the error in rank or in value?
- What are the values? Real numbers and integers from 0 to $M$ have different answers.
- Is the length of the stream known in advance? Can the input order be adversarial?
- How often is the median read compared with how often a value arrives?
- Does the median cover all history, or only a recent window?

**Brute force:** Keep every value and sort when the median is requested. An insert costs $O(1)$, a query costs $O(n \log n)$, and the space is $O(n)$. Two heaps make this faster. A max-heap holds the smaller half and a min-heap holds the larger half, so an insert costs $O(\log n)$ and a query costs $O(1)$. The space is still $O(n)$, so the heaps do not solve the memory problem. `ExactMedian` is this version.

**Optimal approach:** The three parts have three different answers.

1. **Arbitrary reals, exact:** Bounded memory cannot work. Take two streams of $n$ values whose sorted lists first differ at position $j$ (0-based). Add copies of the largest allowed value to move the middle right, or copies of the smallest one to move it left. Fewer than $n$ copies make position $j$ the single middle, and then the two medians differ. An exact algorithm must therefore be in different states after the two streams.
2. **Approximate:** Keep a Greenwald-Khanna summary. It is a sorted list of a few stream values, and each one carries bounds on its true rank. Entry $i$ stores a value $v_i$, a gap $g_i$ and a slack $\Delta_i$. The true rank of $v_i$ lies between $r_i = g_1 + \dots + g_i$ and $r_i + \Delta_i$. The key insight is that the median does not need every rank to be known. It is enough that no entry has $g_i + \Delta_i$ above about $2\varepsilon n$. This limit grows with $n$, so old neighbors can be merged as the stream gets longer.
3. **Integers from 0 to $M$:** Keep one counter for each possible value. The order of arrival does not affect the median, so the counts hold all the needed information. The lower median is the smallest $k$ with $\text{count}[0] + \dots + \text{count}[k] \ge \lfloor (n+1)/2 \rfloor$. A Fenwick tree over the counts finds $k$ in $O(\log M)$ steps.

The operations of the summary in part 2 are short:

- **Insert:** Place $v$ before the first entry that is larger. Its gap is 1. Its slack is $g + \Delta - 1$ of that next entry, or 0 when $v$ is a new minimum or maximum.
- **Compress:** Every $\lfloor 1/(2\varepsilon) \rfloor$ inserts, walk from right to left. Merge entry $i$ into its right neighbor when $g_i + g_{i+1} + \Delta_{i+1} \le \max(1, \lfloor 2\varepsilon n \rfloor)$. The neighbor's gap grows by $g_i$. The minimum and the maximum stay.
- **Query:** Let the target rank be $t = \lfloor (n+1)/2 \rfloor$. Return the entry with the smallest $\max(t - r_i,\ r_i + \Delta_i - t)$.

**Why it is optimal:**

**Part 1, lower bound:** The argument above shows that an exact algorithm needs a different state for each multiset of $n$ values. If the values come from $K$ possible numbers, there are $\binom{K+n-1}{n} \ge (K/n)^n$ multisets. The memory must be at least $n \log_2 (K/n)$ bits. When $K$ is much larger than $n$, as with real numbers, this is linear in $n$. True real numbers give infinitely many multisets, so no finite number of states is enough. `separating_suffix` builds the added values, and the tests check that the medians differ.

The size of the suffix is easy to verify. For $2j + 1 \ge n$, add $2j + 1 - n$ high values. The new length is $2j + 1$, and its single middle position is $j$. Otherwise add $n - 1 - 2j$ low values. The new length is $2n - 1 - 2j$, its middle is $n - 1 - j$, and the old position $j$ has moved exactly there. Both lengths are odd, so the result holds for every median rule.

**Part 2, correctness:** Let $L = \max(1, \lfloor 2\varepsilon n \rfloor)$, and suppose $g_i + \Delta_i \le L$ for all entries.

- Insert keeps the invariant, because the new entry has $1 + \Delta$ equal to the old $g + \Delta$ of its successor. Compress checks the limit before it merges. The limit never shrinks when $n$ grows.
- Take the first entry whose upper bound $r_i + \Delta_i$ exceeds $t + L/2$. It is not the first entry, whose rank is exactly 1. The entry before it has an upper bound of at most $t + L/2$. Its lower bound is $r_i - g_i = (r_i + \Delta_i) - (g_i + \Delta_i) > t + L/2 - L = t - L/2$. Its rank is therefore within $L/2$ of $t$.
- If no such entry exists, the maximum works. Its rank is $n$, which is at least $t$ and at most $t + L/2$.
- Ranks are integers. When $L = 1$ the error is 0. Otherwise it is at most $\lfloor \varepsilon n \rfloor$.

**Part 2, size:** Greenwald and Khanna proved a bound of $O(\frac{1}{\varepsilon} \log (\varepsilon n))$ entries for their version. A later result by Cormode and Veselý gives a matching lower bound for deterministic algorithms that only compare values. I quote both results here and do not prove them. The original compress step also groups entries into bands by slack. This code uses the simpler greedy merge without bands, so its error guarantee is proved above but its worst-case size is only measured. I ran five input orders with $\varepsilon = 0.01$ and $n = 10^6$. Four of them peaked at 146 stored values. The worst order, which arrives from both ends toward the middle, peaked at 757. That order peaked at 423 for $n = 10^4$ and 588 for $n = 10^5$, which looks like logarithmic growth. Repeated values can also cost space. A sixth stream of $10^6$ random integers from 0 to 4 peaked at 619, because equal values are stored as separate entries.

**Part 3, lower bound:** The state argument also applies here. There are $\binom{n+M}{M} \ge \left(\frac{n+M}{M}\right)^M$ multisets, so at least $M \log_2 \frac{n+M}{M}$ bits are needed. The counters use $(M+1)\lceil \log_2 (n+1) \rceil$ bits. For $n \ge M^2$ the two differ by at most a small constant factor, so the counters are close to the best possible. When $n$ is much smaller than $M$, storing the values themselves is cheaper.

**Complexity:** Here $s$ is the number of stored entries.

| Class | Insert | Query | Space |
|---|---|---|---|
| `ExactMedian` | $O(\log n)$ | $O(1)$ | $O(n)$ |
| `ApproximateMedian` | $O(\log s)$ search plus an $O(s)$ list shift, and amortized $O(\varepsilon s)$ for compress | $O(s)$ | $s$ entries, $O(\frac{1}{\varepsilon}\log(\varepsilon n))$ for the banded version |
| `BoundedIntegerMedian` | $O(\log M)$ | $O(\log M)$ | $O(M)$ |

`separating_suffix` takes $O(n \log n)$ time for the sorting.

**Variants:**

- **Arbitrary reals, exact:** Say that it cannot be done in bounded memory, give the two-stream argument, and offer the heaps if $O(n)$ space is acceptable. There is one caveat about the model. A machine that could hold a real number with unlimited precision could hide the whole stream in one cell, so the argument counts bits or states.
- **Approximate:** State the error first. The source uses ranks between $(0.5 - \varepsilon)n$ and $(0.5 + \varepsilon)n$. This bank measures from the lower median's rank and rounds the allowance down. The two definitions differ by at most half a rank in the center and by the rounding.
- **Bounded integers, exact:** Plain counters give an $O(1)$ insert and an $O(M)$ query. The Fenwick tree makes both $O(\log M)$. Plain counters are the better choice when values arrive much more often than queries.

**Follow-ups:**

1. **Rank error or value error:** Rank error does not depend on the scale of the data, and it also makes sense for heavy tails. It can hide a large value gap when the data has two far clusters. Value error suits data with a known range. For reals in $[0, 1]$, cut the range into $B$ equal cells and count per cell with `BoundedIntegerMedian(B - 1)`. The value 1 must go into the last cell, number $B - 1$, because rounding $1 \cdot B$ down gives $B$, which is out of range. Rounding down to a cell with this cap keeps the order, so the cell of the lower median is the median cell. The center of that cell is within $1/(2B)$ of the true lower median. This needs $B$ counters for any stream length, and the tests check the bound with $B = 64$.
2. **Randomness:** Keep a uniform random sample of $m$ values with reservoir sampling and return the sample median. By Hoeffding's inequality, $m \ge \frac{1}{2\varepsilon^2}\ln\frac{2}{\delta}$ samples give a rank error of about $\varepsilon n$ with probability at least $1 - \delta$ at one fixed time. For $\varepsilon = 0.01$ and $\delta = 0.01$ that is about 26,500 samples, and the number does not depend on $n$. The KLL sketch is also random and needs far fewer values, $O(\frac{1}{\varepsilon}\log\log\frac{1}{\delta})$ by its published bound for one stream. A t-digest works well in practice, but it has no worst-case rank guarantee.
3. **Many machines:** Exact counters add up cell by cell. KLL has a version that can be merged in any order and keeps its guarantee, so I would pick it here. Its published size is a little larger, $O(\frac{1}{\varepsilon}(\log\log\frac{1}{\delta})^2)$. Greenwald-Khanna summaries can be combined once at a central node, but repeated merging lets the size or the error grow. Averaging the medians of the machines is wrong. The parts `[0, 0, 9]` and `[9, 9, 9]` have medians 0 and 9, and the lower median of all six values is 9.
4. **Sliding window:** Old values must now leave, and a summary cannot remove a value that it has already merged away. For integers, keep the last $W$ values in a queue and decrease the counter of the value that leaves. For reals, split the window into blocks and keep one summary per block. Drop a whole block when it expires. The error then has one part from the summaries and one part from the block that is only partly inside the window.
5. **Second pass:** In the first pass, use the summary to find two stream values that surely lie on both sides of the median. In the second pass, count the values below the interval and store only the values inside it. The interval holds $O(\varepsilon n)$ ranks. With $\varepsilon$ near $1/\sqrt{n}$, both passes need about $\sqrt{n}$ values up to a log factor. Many copies of one value can be stored as one value with a count.
6. **Huge integer range:** Store counts in a dictionary or a balanced tree keyed by value, so that space follows the number of distinct values. If that is also too large, use the approximate version. With a second pass available, count by the high bits first and then refine only the bucket that holds the median.

**Pitfalls:**

- The even-count rule must be agreed on first. With the lower rule the prefix `5, 1` gives 1, and with the upper rule it gives 5.
- "Two heaps" is a fast answer to a different question. It does not reduce memory.
- A negative value would silently change the wrong counter, so the range check comes before the index.
- A NaN breaks every comparison, and one NaN corrupts the heaps or the sorted list. Reject it at the door.
- The merge limit must be rounded down. With $\varepsilon = 0.13$ and $n = 6$, the value $2\varepsilon n$ is 1.56. Rounding it up to 2 allows a merge, and the answer can then miss the exact median although $\varepsilon n < 1$.
- The slack of a new value is 0 only at the two ends. A value that lands right after the minimum can still have an uncertain rank.
- An average of two large floats can overflow, and an average of two large integers can lose digits. The code uses `Fraction`.
- The mean, or a running guess that moves up and down by a fixed step, has no rank guarantee for an adversarial order.

**How to say it in the interview:**

1. "Let me fix the definition first. I will use the lower median for even counts, and I want to know whether exact means exact."
2. "Two heaps are exact and fast, but they keep all $n$ values, so they miss the point of the question."
3. "For arbitrary reals, exact and small is not possible. If two histories differ at sorted position $j$, I can pad both with zeros or ones until $j$ is the middle. The medians then differ, so the states had to differ."
4. "If you accept a rank error of $\varepsilon n$, I keep a sorted summary with rank bounds and merge neighbors while their joint uncertainty stays under $2\varepsilon n$. For one percent error my version held a few hundred values on a million inputs."
5. "If the values are integers up to $M$, counters are enough. The space is $O(M)$, and a Fenwick tree gives $O(\log M)$ updates and queries."
6. "If you can tell me the real use, I can choose. A known range suggests a grid with a value error, and many machines suggest a mergeable sketch such as KLL."

The candidate's report says that this interview put more weight on communication than on technical skill alone, so the spoken argument in step 3 deserves the most practice.
