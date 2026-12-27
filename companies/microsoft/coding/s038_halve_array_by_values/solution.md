# s038 solution: Fewest distinct values whose removal halves the array

Let $n$ be the array length, $u$ the number of distinct values, and $T = \lceil n/2 \rceil$ the number of elements that must go.

**Clarifying questions:**

- Can the length be odd, and does half then round up? I assume yes, so $T = (n + 1) // 2$ in integer arithmetic.
- Is deleting exactly half enough? I assume yes.
- Can the array be empty? I return 0.
- Do you want the count or the values themselves? The base task wants the count.

**Brute force:** Try every subset of the distinct values, from small subsets to large ones. Return the size of the first subset that deletes at least $T$ elements. With the counts ready, this takes up to $O(2^u \cdot u)$ time. It is too slow beyond about 20 distinct values, but it is a good test oracle.

**Optimal approach:** Every picked value costs the same, which is one unit of the answer. The only difference between two values is how many elements they delete. So the best next pick is the value with the most copies.

1. Count the copies of each value with a hash map.
2. Sort the counts from largest to smallest.
3. Add counts until the total reaches $T$, and return how many were added.

For `[1, 1, 1, 2, 3, 4, 5]` the counts are 3, 1, 1, 1, 1 and $T = 4$. The running total goes 3, then 4, so the answer is 2.

**Why it is optimal:** Let $c_1 \ge c_2 \ge \dots \ge c_u$ be the sorted counts. Take any set of $m$ values and list its counts from largest to smallest. Its $i$-th count is at most $c_i$, because at least $i$ values have a count that large. So the set deletes at most $c_1 + \dots + c_m$ elements. The greedy method stops at the first $m$ whose sum reaches $T$. For every smaller size, even the largest possible sum is below $T$, so no smaller set works.

The running time also has a matching lower bound. Take an even $n \ge 4$ where one value fills exactly $n/2$ positions and all other elements are distinct. The answer is 1. If an algorithm skips one of those $n/2$ positions, that element could be a new distinct value, and the answer would then be 2. The algorithm cannot tell the two arrays apart. So every correct deterministic algorithm reads at least $n/2$ elements here, which gives $\Omega(n)$.

**Complexity:**

| Method | Time | Extra space |
|---|---|---|
| Sort the counts | $O(n + u \log u)$ | $O(u)$ |
| Group by count | $O(n)$ | $O(u)$ |

The hash map operations are expected $O(1)$ each.

**Variants:**

1. **Linear time (`min_values_to_halve_linear`):** The sort is the only step that can cost more than $O(n)$, so I remove it. Every count is a whole number from 1 to $n$, so I store how many values have each count. I then walk from the largest count down to 1. In a group with count $c$ and $r$ elements still to delete, I take $\min(\lceil r/c \rceil, \text{group size})$ values at once. The walk has at most $n$ steps. A hash map of groups keeps the space at $O(u)$. A plain list indexed by count would need as many slots as the largest count, which can be $n$.
2. **Return the values:** The same loop keeps the picked values. When two values tie on count, either one leads to a smallest set.
3. **Any target:** The proof never uses the fact that $T$ is half of $n$. Any target from 0 to $n$ works, and other targets raise `ValueError`.

**Follow-ups:**

1. **Why no smaller set works:** Any $m$ values delete at most the sum of the $m$ largest counts. When that sum is below $T$, every choice of $m$ values fails. This is the full proof, and it fits in two sentences.
2. **Odd length:** Half of 7 is 3.5, so 4 elements must go. I compute $(n + 1) // 2$, or I compare `2 * removed >= n`, which avoids rounding. If the interviewer rounds down, the third variant takes $n // 2$ as its target. Example 3 returns 2 with rounding up and 1 with rounding down.
3. **Checking the code:** I generate short random arrays from a small range of values, so that repeats are common. I compare the result with the subset brute force. I also test an even length, an odd length, one repeated value and all distinct values.
4. **Array too large for one machine:** Each machine counts its own part. The partial counts are then grouped by a hash of the value, so one reducer owns the total for each value. Each reducer sends out only a small table that says how many values have each count. The tables add up, and one machine walks the sum. If $d$ different counts exist, then $1 + 2 + \dots + d \le n$, so $d$ is at most about $\sqrt{2n}$. The final table is therefore small even when $u$ is huge.
5. **Answer after each arrival:** I keep the count of each value and the number of values with each count. An arrival moves one value from group $c$ to group $c + 1$, which is $O(1)$ work. A query walks the nonempty groups from high to low. There are $O(\sqrt{n})$ of them, and keeping them in a linked list ordered by count avoids a sort. A Fenwick tree over counts can answer in $O(\log N)$ per query, where $N$ is the largest possible count. It stores the number of values and the number of elements for each count.
6. **Different removal costs:** The greedy proof fails, because it needs every pick to cost the same. This is now a minimum-cost knapsack that must cover $T$ elements. With costs 10, 3 and 3 for counts 4, 2 and 2 and $T = 4$, the most frequent value costs 10, but the other two cost 6 together. A table over the number of deleted elements, capped at $T$, solves it in $O(u \cdot T)$ time and $O(T)$ space.

**Pitfalls:**

- Using `n // 2` for an odd length gives an answer that is too small on example 3.
- Using a strict comparison fails when a set deletes exactly half, as in example 1.
- Sorting the values themselves, when the counts are what matters, gives a wrong order.
- In the version without sorting, adding a whole group at once overshoots when only part of it is needed.

**How to say it in the interview:**

1. "I will confirm two rules first. Half of an odd length rounds up, and exactly half is enough."
2. "Trying every subset of the distinct values is correct but exponential. I will keep it as a test."
3. "Each pick costs one, so only the number of copies matters. I take the most frequent values first."
4. "This is optimal because any $m$ values delete at most the sum of the $m$ largest counts."
5. "I count, sort the counts and add them until I reach the target. That is $O(n + u \log u)$ time and $O(u)$ space."
6. "Counts never exceed $n$, so I can group values by count and drop the sort. That makes it $O(n)$. I will now test an odd length, one repeated value and all distinct values."
