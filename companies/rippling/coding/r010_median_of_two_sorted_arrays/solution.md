# r010 solution: Median of two sorted arrays

**Clarifying questions:**

1. Are both lists sorted in non-decreasing order, and may I trust that? Checking it would cost $O(m + n)$.
2. Can one list be empty? Can both be empty? I assume that one can be empty and that both cannot.
3. For an even total, do you want the exact average of the two middle values as a float? I assume yes. The source does not say, so settle this before you code.
4. Do equal values count separately? I assume that each copy counts.
5. How large can the lists and the values be? The size does not change the method, but the value range matters for the average in C++ or Java.

**Brute force:** Join the two lists, sort them and read the middle. This takes $O((m + n) \log(m + n))$ time and $O(m + n)$ space. A better baseline walks both lists with two pointers, as in the merge step of merge sort, and stops at the middle. It takes $O(m + n)$ time and $O(1)$ extra space. Both are correct, but both miss the required bound.

**Optimal approach:** Let `a` be the shorter list with $m$ values, and let `b` be the longer one with $n$ values. The median cuts the combined list into a left side and a right side. The left side holds $half = \lfloor (m + n + 1) / 2 \rfloor$ values.

The key insight is that one number describes the whole cut. If the left side takes the first $i$ values of `a`, it must take the first $j = half - i$ values of `b`. So we only search for $i$, and $i$ lies between 0 and $m$.

A cut is correct when every value on the left is at most every value on the right. Each list is already sorted, so only two cross checks remain:

- `a[i-1] <= b[j]`
- `b[j-1] <= a[i]`

A check that refers to a value outside its list holds automatically, because that side of the list is empty.

We look for the smallest $i$ such that `i == m` or `a[i] >= b[half - i - 1]`. This is a standard search for the first true value. When $i$ grows, `a[i]` does not go down and `b[half - i - 1]` does not go up. Once the test is true, it therefore stays true.

The smallest such $i$ passes both checks:

- The test itself is the second check, `b[j-1] <= a[i]`.
- If $i > 0$, the test was false at $i - 1$. This means `a[i-1] < b[half - i]`, which is `a[i-1] < b[j]`, so the first check holds too.

The lower middle value is the larger of `a[i-1]` and `b[j-1]`. For an odd total it is the median. For an even total, the upper middle value is the smaller of `a[i]` and `b[j]`, and the median is the average of the two.

Here is a dry run for `a = [1,3,8]` and `b = [2,4,5,9]`, with $half = 4$:

| lo | hi | i | a[i] | b[half - i - 1] | decision |
|---|---|---|---|---|---|
| 0 | 3 | 1 | 3 | 5 | 3 is smaller, so `lo = 2` |
| 2 | 3 | 2 | 8 | 4 | 8 is not smaller, so `hi = 2` |

The cut is $i = 2$ and $j = 2$. The left side is `[1,3]` and `[2,4]`, its largest value is 4, and the total is odd. The median is 4.0.

The source gives the same direction in one line, which is to search for the right cut of the shorter list. A common version tests both cross checks in every step. The code here makes one comparison in each step and checks nothing twice, which leaves fewer boundary cases.

**Why it is optimal:** Take the model where an algorithm learns about the values only by comparing two of them, and let $1 \le m \le n$ with all values distinct. Pick any index $t$ from 0 to $m - 1$. The value `a[t]` is the lower middle value when exactly $half - 1 - t$ values of `b` are smaller than it. This count lies between 0 and $n$, because $m \le half \le n + 1$, so such an input exists for every $t$.

- For an odd total, the answer can be any of these $m$ elements, and each one needs its own leaf in the decision tree.
- For an even total, the answer is the average of a pair of elements. One pair contains at most two elements of `a`, so at least $m / 2$ different pairs occur, and each pair needs its own leaf.

A comparison of distinct values has two outcomes, so a tree with depth $d$ has at most $2^d$ leaves. The depth is therefore at least $\log_2(m / 2)$, which is $\Omega(\log m)$. The search matches this up to a constant factor. It also meets the required $O(\log(m + n))$, because $\min(m, n) \le m + n$. The argument covers the comparison model only.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `find_median_sorted_arrays` | $O(\log(\min(m, n)))$ | $O(1)$ |
| `kth_smallest_of_two` | $O(\log(\min(m, n, k)))$ | $O(1)$ |
| `median_of_many` | $O(q \log L \log R)$ | $O(q)$ |

Here $q$ is the number of lists (empty ones count too), $L$ is the longest length, and $R$ is the largest value minus the smallest value plus one. Read each logarithm in the table as at least 1, because a list of length 1 still costs one step. When the shorter list is empty, the base function takes constant time. The base search takes at most $\lfloor \log_2 m \rfloor + 1$ steps for $m \ge 1$, which is at most 10 steps for $m = 1000$. All functions use loops, so Python's recursion limit does not matter.

**Variants:** Both variants are mine.

1. **The k-th smallest value of two sorted lists:** Put exactly $k$ values on the left side. The median used a special $k$ for which every $i$ from 0 to $m$ was legal. A general $k$ needs limits. The left side cannot take more than $k$ values from `a`, so $i \le \min(k, m)$. It cannot take more than $n$ values from `b`, so $i \ge \max(0, k - n)$. The answer is the largest value on the left side.
2. **The median of many sorted integer lists:** A single cut position no longer describes the cut, so search over the value. For a guess $v$, count the values that are at most $v$ with one binary search in each list. The smallest $v$ whose count reaches $k$ is the k-th smallest value. An even total needs two such searches. The method needs integers, because it halves a range of integer values.

**Follow-ups:** All of these are mine.

1. **Very different lengths:** What is the running time for ten values and a billion values, and does the argument order matter? The search runs over the shorter list, so ten values need at most four steps. The code swaps the lists when needed, so the argument order does not matter. The shorter list gives the smaller search range, and it keeps every index legal. When $m \le n$, every $i$ from 0 to $m$ gives a $j$ between 0 and $n$. Suppose instead that `a = [1,2,3,4]` and `b = [5]`, so $half = 3$. The step $i = 3$ would read `b[-1]`, and Python would return the last value without an error. The other fix is to limit $i$ to the range from $\max(0, half - n)$ to $\min(half, m)$, as in variant 1. That range has at most $\min(m, n)$ steps between its ends, so the time bound also holds without the swap.
2. **Few values read:** You read only a few values, so how do you know that the answer is right? It is enough to check the values next to the cut, because each list is sorted. The value `a[i-1]` is the largest one that the left side takes from `a`, and `b[j]` is the smallest one that `b` leaves on the right. If `a[i-1] <= b[j]`, the same holds for every such pair. The other check works the same way. The pairs inside one list are already in order.
3. **Equal values:** How do equal values affect your code? Equal values may go on either side of the cut, and the two middle values stay the same. My test uses a strict `<` to move right, so the search stops at the smallest valid $i$. With `<=` it would stop at the largest valid $i$, and the median would not change.
4. **Two machines:** The two lists are on two different machines. How much data has to move? Each search step needs one value from each list, so the total is $O(\log(\min(m, n)))$ values and about as many round trips. For $m = 1000$ this is at most 10 steps. If the network delay is high and the shorter list is small, I would send the whole shorter list in one message, because one round trip can be faster than ten.
5. **Stream:** The values arrive as a stream. What changes? The lists are no longer complete and sorted, so the cut search does not apply. I would keep a max-heap for the lower half and a min-heap for the upper half, and keep their sizes within one of each other. Each insert costs $O(\log N)$ after $N$ values, and reading the median costs $O(1)$. The memory is $O(N)$.
6. **Numeric problems:** Which numeric problems can the average cause in C++ or Java? With the limits that this bank assumes, the sum of two values is at most $2 \cdot 10^6$ in size, so it fits in 32 bits. With values across the whole 32-bit range, the sum can overflow, so I would convert to `double` before I add. The division must also use a floating-point type, because integer division drops the half. A `double` holds every 32-bit integer exactly, but it does not hold every 64-bit integer.

**Pitfalls:**

- Searching the longer list without limits on $i$ gives a negative index, and Python accepts it silently.
- Using `(m + n) // 2` for the left side changes where the odd median is. With `(m + n + 1) // 2` it is on the left side.
- Reading `a[i-1]`, `b[j-1]`, `a[i]` or `b[j]` without a check fails when a list gives everything or nothing to one side.
- Reading the right side for an odd total can go past both lists. With `[]` and `[7]` the right side is empty, so return before that step.
- Slicing the lists in a recursive version copies values, and the copies cost linear time.
- Using `//` for the average rounds down, so `2` and `3` would give 2.

**How to say it in the interview:**

1. "I can merge up to the middle in linear time. You asked for logarithmic time, so I will search for the cut instead of building the merged list."
2. "The left side must hold half of the values. If it takes `i` values from the shorter list, the other list gives `half - i`. There is only one unknown."
3. "The cut is right when the last value on each left side is at most the first value on the opposite right side. I search for the smallest `i` with `a[i] >= b[j-1]`, and this test goes from false to true only once."
4. "I search the shorter list, so `j` stays inside the longer one and the time is $O(\log(\min(m, n)))$."
5. "Then I write the four edge cases, where a list has nothing on one side. An odd total returns the left maximum, and an even total averages it with the right minimum."
6. "I will trace `[1,3]` with `[2]`, then `[1,2]` with `[3,4]` where one list comes first, and then an empty list with one value." Rippling coding rounds are reported to run the code, so write these three as real tests and run them.
