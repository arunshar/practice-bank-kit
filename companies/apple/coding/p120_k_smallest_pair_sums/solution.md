# p120: K pairs with the smallest sums from two sorted arrays

Let $m$ be the length of `nums1` and $n$ the length of `nums2`. In all costs, $k$ is first capped at the number of pairs $mn$.

**Clarifying questions:**

- Must the result be in ascending order of the sum? I assume yes.
- How do I break ties? I take the smaller `u` first. Any rule may be fine.
- Do equal values at different positions make different pairs? Yes, example 2 shows it.
- Can `k` be larger than the number of pairs? I return all pairs then.
- How do `k` and the array lengths compare? Here `k` is at most $10^4$ and there can be $10^{10}$ pairs, so the work should depend on `k`.

**Brute force:** Build all $mn$ pairs, sort them by sum and keep the first $k$. This takes $O(mn \log(mn))$ time and $O(mn)$ space. With $10^{10}$ pairs it cannot run. A first improvement is to cut both arrays to their first $k$ elements, because a later element is never needed. That still leaves up to $10^8$ pairs.

**Optimal approach:** Picture a table in which row $i$ holds the sums of `nums1[i]` with `nums2[0]`, `nums2[1]` and so on. Every row rises from left to right, and every column rises from top to bottom. The task is to merge sorted rows and to stop after $k$ values.

1. Put the top left sum into a min-heap as the tuple (sum, i, j).
2. Pop the smallest tuple and output its pair.
3. Push the next entry of the same row, if there is one.
4. If the popped entry was the first of its row, also push the first entry of the next row.
5. Stop after $k$ pops, or when the heap is empty.

The key insight is that a row can wait until the row above it has started. Each table entry has exactly one parent: its left neighbor, or the entry above it when it is the first of its row. So each pair enters the heap at most once, and the code needs no set of visited pairs.

**Why it is correct:** Take any pair that has not been popped, and follow its parents until one is in the heap. Such a parent exists, because the chain ends at the top left entry. Neither the sum nor the row number grows on the way to the parent. So the smallest tuple in the heap comes before the tuple of every remaining pair. This also gives the tie rule, because the tuple compares the sum first and then $i$, and `u` does not fall as $i$ grows.

**Why it is optimal:** The output holds $k$ pairs, so every method needs $\Omega(k)$ time. The heap method is above that by at most a factor of $\log \min(k, m)$. I do not claim that this factor is needed when the output must be sorted. Follow-up 3 removes it when the order does not matter.

**Complexity:** $R$ is the difference between the largest and the smallest sum, and $d$ is the number of arrays. I write $\log x$ for $\log_2(x + 2)$, so that the factor is never 0.

| Function | Time | Extra space besides the result |
|---|---|---|
| `k_smallest_pairs` | $O(k \log \min(k, m))$ | $O(\min(k, m))$ |
| `pairs_by_sum`, for the first $t$ pairs | $O(t \log \min(t, m))$ | $O(\min(t, m))$ |
| `kth_smallest_sum` | $O((m + n) \log R)$ | $O(1)$ |
| `k_smallest_sums` | $O(d \, k \log k)$ | $O(k)$ |

The heap holds at most one entry per row. Before pop number $t$ it holds at most $t$ entries, because each pop adds at most one. At the source's limits that means $10^4$ pops on a heap of at most $10^4$ entries.

**Variants:**

1. **No fixed k:** The same loop becomes a generator that yields each pair. It does the pushes only when the caller asks for the next pair. `k_smallest_pairs` simply takes the first $k$ items of it.
2. **Only the kth sum:** Search over the answer. Let $c(x)$ be the number of pairs with a sum of at most $x$. The answer is the smallest integer $x$ with $c(x) \ge k$. The count rises only at values that are real sums, so the search ends on a real sum. One count takes $O(m + n)$ time with two pointers, because the border in `nums2` only moves left while `u` grows. The sums span at most $4 \times 10^9$, so about 32 rounds are enough.
3. **More arrays:** Combine the arrays one at a time, and keep only the $k$ smallest partial sums after each step. This is safe. Suppose that a partial choice is outside the $k$ smallest. Then $k$ other partial choices are at most as large, and the same remaining elements can follow each of them.

**Follow-ups:**

1. **Without a heap:** The pair at positions $(i, j)$, counted from 0, has $(i+1)(j+1) - 1$ other pairs above and to the left of it. None of them has a larger sum, and under my tie rule all of them come first. So only pairs with $(i+1)(j+1) \le k$ can be in the answer. For $k = 10^4$ there are at most 93,668 such pairs. I can list them, sort them and keep the first $k$. This takes $O(k \log^2 k)$ time, and it is short and easy to get right.
2. **k close to all pairs:** The heap then costs about as much as sorting everything. If only the kth sum matters, I use variant 2, because its rounds do not depend on $k$. If I need the list in any order, I first find the kth sum $t$ with variant 2. Then I collect all pairs with a sum below $t$, and I fill up with pairs of sum exactly $t$.
3. **Any order:** The one-parent rule turns the table into a tree in which no child is smaller than its parent, and each entry has at most two children. Frederickson's algorithm selects the $k$ smallest entries of such a tree in $O(k)$ time. It is long and hard to code, so I would name it and keep the heap.
4. **Index pairs or different values:** The heap entry already holds both positions, so I return those. For pairs with different values, I remove repeated values from each array first. That reads both arrays in full, unless I skip repeats while I move through a row.
5. **Products with negative values:** A negative factor reverses its row, so that row must be read from the right end. The first entries of the rows are also no longer in order, so I would put the first entry of every row into the heap at the start.
6. **Number range:** The sums lie between $-2 \times 10^9$ and $2 \times 10^9$, which fits in a signed 32-bit integer. A comparator that subtracts two sums can reach $4 \times 10^9$ and overflow. I would use 64-bit sums or a compare function.

**Pitfalls:**

- Pushing both the right and the lower neighbor after every pop puts the same pair into the heap twice. That version needs a visited set.
- Two pointers that both only move forward do not work, because the next pair can go back to an earlier row.
- Pushing the first entry of all $10^5$ rows is correct, but it does work for rows that are never used when $k$ is small.
- Forgetting the case in which `k` is larger than the number of pairs empties the heap and then fails on the next pop.
- In Python, comparing tuples of (sum, pair) is fine, but the tie rule then depends on what the tuple holds. Say the rule aloud.

**How to say it in the interview:**

1. "I want to confirm the output order, the tie rule and what happens when `k` is too large."
2. "All pairs could be $10^{10}$, so I want work that depends on `k` only."
3. "I see the sums as a table with sorted rows and sorted columns. I merge the rows with a min-heap."
4. "I open the next row only when the first entry of the current row leaves. So no pair enters twice, and I need no visited set."
5. "I trace [1, 7, 11] and [2, 4, 6]. The heap pops 3, 5 and 7, which are all in the first row."
6. "The time is $O(k \log \min(k, m))$. I test ties, repeated values, a single element, and a `k` that is too large."
