# p099: Solution

**Clarifying questions:**

- Which element is the median when $n$ is even? The source says the lower of the two middle ones.
- Are the count queries strict? Yes, both exclude elements equal to `x`.
- What is the value range? It is $[-10^9, 10^9]$. A search needs a starting range.
- May values repeat? Yes.
- What does a query cost? I assume the calls are what we count, because the array is hidden.

**Brute force:** Ask `countLess(v)` and `countGreater(v)` for every integer `v` in the range. Stop at the first `v` where `countLess(v) < k` and `total() - countGreater(v) >= k`. This costs up to $O(M)$ calls, where $M = 2 \cdot 10^9 + 1$.

**Optimal approach:** Binary search over values, not over positions.

Let $c(x) = n - \text{countGreater}(x)$. This is the number of elements that are at most $x$. It never decreases when $x$ grows. The $k$-th smallest element is the smallest $x$ with $c(x) \ge k$.

The key insight is that this smallest $x$ is always a real element. $c$ only increases at values that appear in the array. So the first $x$ where $c(x)$ reaches $k$ is one of those values.

Start with `low` $= -10^9$ and `high` $= 10^9$. Take the midpoint. If $c(\text{mid}) \ge k$, set `high = mid`. Otherwise set `low = mid + 1`. The answer stays inside `[low, high]`, and the loop ends when one value is left.

**Why it is optimal:** In the worst case, any correct method needs at least $\lceil \log_2 M \rceil$ count calls.

1. Let the hidden array be $n$ copies of one unknown value $v$ in the range.
2. Each count call then returns either $0$ or $n$. So each call gives a yes or no answer.
3. An adversary keeps a set of values of $v$ that match all answers so far. It picks each answer so that the larger half of the set survives.
4. After $q$ calls, at least $M / 2^q$ values remain. The method cannot name the median while two values remain.
5. So $q \ge \lceil \log_2 M \rceil$, which is $31$ here.

The search above makes at most $31$ calls to `countGreater`, plus one call to `total`. It meets the bound.

**Complexity:** The search makes $O(\log M)$ oracle calls and uses $O(1)$ extra memory. In `find_median` the helpers scan the list, so the running time there is $O(n \log M)$. The scans stand in for a service that we do not control. With the whole array in hand, you would not use this method.

**Variants:**

1. **Any rank:** `find_kth_smallest` is the same search with the given `k`. It spends two extra calls to check that the answer is inside the bounds.
2. **Unknown range:** `find_median_unbounded` first asks about $0$. Then it probes $\pm 1, \pm 2, \pm 4, \dots$ until the answer is bracketed, and binary searches inside the bracket. It makes $O(\log(|m| + 2))$ calls, where $m$ is the answer.
3. **Average of the middles:** `find_average_median` finds the lower middle. If at least $n // 2 + 1$ elements are at most that value, the upper middle is the same value. Otherwise it searches again above it.
4. **Split array:** `find_median_across_shards` adds the counts of all parts. With $s$ parts it makes $O(s \log M)$ calls. A median of the part medians is not correct in general. For parts `[1, 2, 3]`, `[4]` and `[5]`, the part medians are `2`, `4` and `5`. Their median is `4`, but the true median is `3`.

**Follow-ups:**

1. **How many calls?** The range holds $2 \cdot 10^9 + 1$ values, and $2^{30} < 2 \cdot 10^9 + 1 \le 2^{31}$. So the search makes at most $31$ count calls and one `total` call.
2. **Can anything make fewer?** Not in the worst case. The adversary argument above shows it. A method can be faster on some inputs. For example, it can stop early when `countLess(mid) < k` and $c(\text{mid}) \ge k$. That test costs a second call per step, so it can double the worst case.
3. **Only `countLess` and `total`?** For integers, the number of elements at most $x$ equals `countLess(x + 1)`. So replace $c(x)$ with `countLess(x + 1)`. The call count stays the same.
4. **Real numbers?** `x + 1` no longer works as a neighbor, and halving a real interval need not reach an exact element. You can stop at a chosen tolerance. For IEEE doubles you can binary search the ordered bit patterns, which takes about $64$ steps. Both strict queries help here, because `countLess(x) < k <= total() - countGreater(x)` proves that `x` is the answer.
5. **Java or C++?** `low + high` stays inside 32 bits for these limits, but it can overflow for the full `int` range. The difference `high - low` can also overflow there. Use 64-bit integers. C++ division also rounds toward zero, so use `std::midpoint` or a shift with care for negative values.

**Pitfalls:**

- Returning `mid` as soon as $c(\text{mid}) \ge k$. That `mid` may not be in the array.
- Writing `high = mid - 1`, which can drop the answer.
- Writing `low = mid` with a floor midpoint, which loops forever when `high = low + 1`.
- Using `countLess(mid) >= k`. It finds the smallest `x` with at least `k` elements below it, which is one more than the answer.
- Taking `k = n // 2`. That gives rank 0 when $n = 1$.
- Sorting or indexing `nums`, which breaks the rule of the question.

**How to say it in the interview:**

1. "I cannot see positions, so I will search over values from $-10^9$ to $10^9$."
2. "The count of elements at most `x` is `total() - countGreater(x)`, and it never decreases."
3. "The median is the smallest `x` where that count reaches `(n + 1) // 2`."
4. "That `x` is in the array, because the count only jumps at array values."
5. "This takes about 31 queries. An all-equal array shows that no method can do better in the worst case."
6. "Let me trace `[5, 5, 5, 1, 9]` with `k = 3`. The count is 1 below 5 and 4 at 5, so the search returns 5."
