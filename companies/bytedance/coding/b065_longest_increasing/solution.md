# Solution b065: Longest increasing subsequence, two solutions

**Clarifying questions:**

- Is the order strict, so that two equal values cannot both stay? I assume that it is.
- Do you want the length or the values? I return the length, and I can return the values with a small addition.
- Must the kept values be neighbors? I assume that they need not be.
- How long can the list be? With 2500 values both solutions are fine, and with 100,000 values only the fast one is.
- Can the list be empty? I return 0 for it.

**Brute force:** Try every subset of positions, keep those whose values strictly increase, and take the largest size. There are $2^n$ subsets and each check costs $O(n)$, so the time is $O(n \cdot 2^n)$. This works as a test oracle for about ten values.

**Optimal approach:** Read the values from left to right and keep a list called `tails`. The entry `tails[i]` is the smallest last value of any increasing subsequence of length $i + 1$ found so far.

1. For each value $x$, use binary search to find the first entry that is at least $x$.
2. If there is no such entry, append $x$. It extends the longest subsequence so far.
3. If there is one, replace it with $x$. A subsequence of that length can now end in $x$.
4. At the end, the length of `tails` is the answer.

The key insight is that only the last value of a subsequence matters for what comes later. Among subsequences of the same length, the one with the smallest last value can be extended by every value that extends the others. One number per length is therefore enough.

Here is a trace on `[4, 1, 6, 2, 3, 8, 5]`.

| Value read | `tails` after it | Action |
|---|---|---|
| 4 | `[4]` | append |
| 1 | `[1]` | replace 4 |
| 6 | `[1, 6]` | append |
| 2 | `[1, 2]` | replace 6 |
| 3 | `[1, 2, 3]` | append |
| 8 | `[1, 2, 3, 8]` | append |
| 5 | `[1, 2, 3, 5]` | replace 8 |

The answer is 4.

**Second solution, the $O(n^2)$ dynamic program:** Let `best[i]` be the length of the longest increasing subsequence that ends exactly at index $i$. The value before `nums[i]` in that subsequence is some earlier and smaller value, so

$$\text{best}[i] = 1 + \max\{\text{best}[j] : j < i,\ \text{nums}[j] < \text{nums}[i]\},$$

where the maximum over an empty set is 0. The answer is the largest entry of `best`, or 0 for an empty list. The last entry alone is not the answer, because a longest subsequence can end anywhere.

**Why it is optimal:** The fast solution is correct because it keeps the meaning of `tails` true after each value. Suppose that $x$ lands in slot $s$. Every entry before slot $s$ is smaller than $x$, so $x$ can end a subsequence of length $s + 1$. The entry in slot $s$ is not smaller than $x$, so no subsequence of length $s + 1$ can be extended by $x$. Slot $s$ is therefore the only entry that can improve.

The time also matches a lower bound, up to a constant factor, for algorithms that learn about the values only by comparing two of them. Here is the argument for $n$ distinct values.

1. Take one leaf of the decision tree, and let $k$ be the answer it gives. Say that index $i$ is above index $j$ when $i < j$ and the comparisons on this path prove `nums[i] > nums[j]`.
2. Suppose that $k + 1$ indices exist with no such relation between any two. Requiring their values to increase from left to right agrees with every comparison made, because a cycle would need a proven decrease between two of them. So some input at this leaf has an answer of at least $k + 1$. That is a contradiction.
3. By Dilworth's theorem, the indices therefore split into $k$ groups, and the values in each group are proven to decrease. An ordering is then fixed by naming the group of each rank, so at most $k^n$ orderings reach this leaf.
4. The share of orderings with an increasing subsequence of length $m$ is at most $\binom{n}{m} / m! \le (e^2 n / m^2)^m$. For $m = \lceil 2e\sqrt{n} \rceil$ this is at most $1/4$. At least $\frac{3}{4} n!$ orderings thus have an answer $k < m$.
5. The tree needs at least $\frac{3}{4} n! / m^n$ leaves. Its depth is at least the base 2 logarithm of that number, which is $\frac{1}{2} n \log_2 n - O(n)$.

The worst case is therefore $\Omega(n \log n)$ comparisons. An algorithm that uses the integer values in other ways, for example as array indices, is outside this bound.

**Complexity:** Let $L$ be the answer.

| Solution | Time | Extra memory |
|---|---|---|
| `tails` with binary search | $O(n \log (L + 1))$, which is at most $O(n \log n)$ | $O(L)$ |
| Dynamic program | $O(n^2)$ | $O(n)$ |

Both solutions use loops only, so Python's default recursion limit of 1000 is not a concern.

**Variants:**

1. **Return the values:** Store the index of each entry of `tails`. For each value, also store the index in the slot just before its own as its predecessor. Then walk back from the index in the last slot and reverse the result. The time stays $O(n \log n)$ and the memory is $O(n)$.
2. **Allow equal neighbors:** Search for the first entry that is strictly larger than $x$. In Python this changes `bisect_left` to `bisect_right`. The dynamic program changes `<` to `<=`.
3. **Length at each position:** The slot of a value plus one is exactly `best[i]`. The fast method therefore fills the whole table of the dynamic program in $O(n \log n)$ time.
4. **Count the longest ones:** Keep `ways[i]` next to `best[i]`. A strictly better predecessor replaces the count, and an equally good one adds to it. This costs $O(n^2)$ time. A Fenwick tree (an array that answers prefix queries in logarithmic time) over the value ranks can store pairs of length and count, and it lowers the time to $O(n \log n)$.
5. **Largest sum:** Use the same recurrence with sums, so `best_sum[i]` is `nums[i]` plus the largest positive sum that ends at an earlier smaller value. On `[1, 2, 40, 3, 4]` the longest choice has sum 10, and the largest sum is 43. The `tails` list does not carry over, because a larger last value can come with a larger sum. A Fenwick tree with prefix maximums gives $O(n \log n)$ time.
6. **Reach a target length:** Run the fast method and return `True` as soon as `tails` has $k$ entries. The list never grows beyond $k$, so the memory is $O(k)$ and each value costs $O(\log (k + 1))$ time. For $k = 3$ this keeps only two numbers before the third one ends the search.

**Follow-ups:**

1. **An $O(n^2)$ approach:** I define `best[i]` as the longest length that ends at $i$, and I scan all earlier indices for a smaller value. There are $n(n-1)/2$ pairs, so the time is $O(n^2)$. The code is `lis_length_dp`.
2. **Rewrite it as dynamic programming:** I state the four parts aloud. The state is `best[i]`, the recurrence is the formula above, the base value is 1, and the order is left to right because each entry needs only earlier ones. The answer is the maximum entry. If I had started from recursion, `best[i]` is the memoized result of the call for index $i$. The loop version also avoids deep recursion on long sorted lists.
3. **Is `tails` a longest subsequence?** Not in general. Only its length is reliable. For `[3, 5, 6, 2, 1]` it ends as `[1, 5, 6]`, but 1 comes last in the input. Variant 1 shows how to get real values.
4. **Why is `tails` sorted?** Take the best subsequence of length $i + 2$ and drop its last value. The rest has length $i + 1$ and ends in a smaller value, so `tails[i] < tails[i + 1]`. The update also keeps the order, because $x$ is larger than every entry before its slot and not larger than the entry it replaces.
5. **When is $O(n^2)$ better?** It is easy to adapt when the rule changes, such as for sums, counts, or a pair rule that is not a simple order. It is also fast enough for a few thousand values. I would choose the fast version for long inputs and streams.
6. **Values from 1 to $U$:** A strictly increasing subsequence has at most $U$ values, so `tails` has at most $U$ entries. The same code then runs in $O(n \log (\min(n, U) + 1))$ time and $O(\min(n, U))$ memory with no change.
7. **Testing:** I check both solutions against the subset brute force on small random lists with many ties. Then I compare them with each other on longer lists. I add the empty list, one value, all equal values, and sorted input in both directions.
8. **Dry run with repeated values:** I read `[3, 5, 5, 6, 2, 2, 1]` from left to right and say what each value does. A repeated value finds its own entry and replaces it with the same number, so the list does not grow.

| Index | Value read | `tails` after it | `best[i]` | Action |
|---|---|---|---|---|
| 0 | 3 | `[3]` | 1 | append |
| 1 | 5 | `[3, 5]` | 2 | append |
| 2 | 5 | `[3, 5]` | 2 | replace 5 with 5 |
| 3 | 6 | `[3, 5, 6]` | 3 | append |
| 4 | 2 | `[2, 5, 6]` | 1 | replace 3 |
| 5 | 2 | `[2, 5, 6]` | 1 | replace 2 with 2 |
| 6 | 1 | `[1, 5, 6]` | 1 | replace 2 |

   The answer is 3. The final list `[1, 5, 6]` is not a subsequence of the input, because 1 is the last value read. One real longest choice is `[3, 5, 6]`. In the table for the dynamic program, the second 5 cannot use the first 5, because the order is strict.

9. **Switching in under five minutes:** The two solutions share one idea, which is the best length that ends at each position. The $O(n^2)$ version computes it by scanning all earlier values. The fast version reads the same number as the slot of the value plus one. To switch from the fast code, I keep the loop over the values, replace `tails` with the table `best`, and replace the binary search with an inner loop over `j < i`. I practice writing both back to back with a timer.

**Pitfalls:**

- Using `bisect_right` in the strict problem counts equal values, so `[5, 5, 5]` wrongly gives 3.
- Returning `tails` as the subsequence is wrong, as follow-up 3 shows.
- Returning `best[-1]` misses subsequences that end earlier, such as in `[1, 2, 0]`.
- Calling `max` on an empty table raises an error in Python, so the empty list needs a default.
- Confusing a subsequence with a run of neighbors solves a different and easier problem.
- In the counting variant, a strictly better length must replace the count. Adding to it instead mixes shorter choices into the result.

**How to say it in the interview:**

1. "I will confirm that the order is strict, that the kept values need not be neighbors, and that you want the length."
2. "A direct solution is dynamic programming. The state is the best length that ends at each index, and it takes $O(n^2)$ time."
3. "I can do better because only the smallest last value for each length matters. That list is sorted, so I can use binary search and get $O(n \log n)$."
4. "I will code the fast version and trace it on a short list that has a replacement in it." Trace `[3, 5, 6, 2, 1]` and point out that `tails` is not the subsequence itself.
5. "Here is the $O(n^2)$ version too. The state is `best[i]`, each entry starts at 1, I fill it from left to right, and I return the maximum."
6. "I would test ties, an empty list, and sorted input in both directions, and I would compare the two versions on random lists."
