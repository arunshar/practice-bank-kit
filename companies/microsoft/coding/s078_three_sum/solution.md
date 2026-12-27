# s078: solution

**Clarifying questions:**

- Do you want the values or the positions? I assume the values.
- Should I report a set of values once when several positions produce it? I assume yes.
- May I use the same position twice? I assume no, so `[0, 0, 4]` has no answer.
- Does the output order matter? I return a sorted order, which any checker can accept after its own sort.
- May I change the input, and how long can it be? I sort a copy, and I plan for about 3000 values.

**Brute force:** Try every choice of three positions, sort the three values, and keep them in a set when they sum to zero. There are $\binom{n}{3}$ choices, so this takes $O(n^3)$ time. The set removes repeats. At $n = 3000$ this is about 4.5 billion choices, which is too slow.

**Optimal approach:** Sort a copy of the list. Fix the smallest value of the triple, and call it $a$. The task is now to find two values to its right that sum to $-a$.

Put one pointer, `low`, just after $a$ and the other pointer, `high`, at the end. Look at the total of the three values.

- If the total is below zero, `low` moves right. The value at `low` already had the largest partner available, so no remaining pair that uses it can reach zero.
- If the total is above zero, `high` moves left. The value at `high` already had the smallest partner available, so every remaining pair that uses it is too large.
- If the total is zero, record the triple and move both pointers inward.

The key insight is that sorted order lets one comparison rule out a whole value. Each step removes one position, so one scan is linear.

Sorting also makes repeats easy to skip. Equal values sit next to each other, so I skip a smallest value that equals the one before it. After a match, I skip further copies of the middle value. The first two values fix the third, so no triple can appear twice. The loop stops when the smallest value is positive, because three positive values cannot sum to zero.

**Why it is optimal:** The output alone can have quadratic size. Take the list $-m, \ldots, m$, which has $n = 2m + 1$ values. Every pair $1 \le a < b \le m/2$ gives a different triple $(-(a+b),\, a,\, b)$. That makes about $m^2/8$ triples, which is $\Omega(n^2)$. Any algorithm that writes out every triple therefore needs $\Omega(n^2)$ time in the worst case, and this one matches that bound.

**Complexity:** Sorting takes $O(n \log n)$ time. The outer loop runs at most $n$ times, and each scan takes $O(n)$, so the total is $O(n^2)$ time. The sorted copy takes $O(n)$ space. The output can take $O(n^2)$ space on top of that.

**Variants:**

1. **Closest sum:** The same scan works with `target` in place of zero. Compare each total with the best one so far, and return at once on an exact match. I compare the pair (distance, sum), so the smaller sum wins a tie. The cost is $O(n^2)$ time and $O(n)$ space for the copy.
2. **Count positions:** Repeats now count, so I do not skip equal smallest values. When a pair matches and its two values differ, multiply the number of copies on each side. When the two values are equal, everything between the pointers is equal, so a block of $c$ values adds $c(c-1)/2$. The cost stays $O(n^2)$, even when the answer is cubic, as it is for a list of zeros.
3. **Any group size and any target:** Fix values one at a time until two remain, and then run the pair scan. For a fixed $k \ge 3$ the cost is $O(n^{k-1})$ time. I drop a branch when the smallest or the largest possible remaining sum cannot reach the target. The code uses its own stack, so a large `k` does not hit Python's recursion limit. It pushes larger values first, so the answers come out in order and need no final sort.

**Follow-ups:**

1. **What are the costs?** The sort costs $O(n \log n)$, and the $n$ linear scans cost $O(n^2)$. The scans dominate. The skip loops do not add a factor, because they move the same pointer that the scan moves. Extra space is $O(n)$ for the copy.
2. **Can any algorithm do better?** Not in the worst case when the function must list every triple, because the output can hold $\Omega(n^2)$ triples. The yes-or-no version is different. Known algorithms for it beat $n^2$ only by logarithmic factors, and the 3SUM conjecture says that no algorithm runs in $O(n^{2-\varepsilon})$ time for any fixed $\varepsilon > 0$. That is a conjecture and has no proof. When the values lie in a small range $[-U, U]$, a fast Fourier transform can count matches in about $O(n + U \log U)$ time.
3. **How do you guarantee no repeats?** Each smallest value is used once, because equal neighbors are skipped. For one smallest value, each middle value is used at most once. Two reported triples therefore differ in the first or the second value.
4. **What if I may not sort or copy?** Fix one position and scan the later positions with a hash set of the values seen so far. Look up the value that would complete the sum. Store each answer as a sorted triple in a result set, which removes repeats. This takes $O(n^2)$ expected time. It uses $O(n)$ space for the seen values, plus the result set. It leaves the input alone, but it is often slower in practice because of hashing.
5. **What if the list does not fit in memory?** First reduce the list to distinct values with a count capped at 3, because more copies never change the answer. If that still does not fit, split the values into sorted ranges. Process one triple of ranges at a time, and skip a triple of ranges when its smallest and largest possible sums do not include zero. Separate workers can take separate range triples. The total work remains quadratic, so I would ask whether the caller needs every triple.
6. **How would you test it?** I would compare it with the cubic brute force on many small random lists that have a narrow value range, because narrow ranges create repeats. I would add all zeros, exactly three values, lists with one sign, and repeated smallest and middle values. I would also check that the input does not change.

**Pitfalls:**

- Moving both ends of the list inward together and scanning the middle misses answers. In `[-5, -1, 0, 1]` the only triple is `(-1, 0, 1)`, and it needs the left end to move while the right end stays.
- Skipping a value because it equals the next value, before using it, loses triples such as `(-1, -1, 2)`. Compare with the previous value.
- Stopping the outer loop at `smallest >= 0` loses `(0, 0, 0)`.
- Writing `low <= high` uses one position twice.
- Returning `-1` for an empty list breaks the return type. An empty list is the right answer.
- In C++ or Java, three large 32-bit values can overflow. Use a 64-bit sum when the limits allow it.

**How to say it in the interview:**

1. "I will confirm the rules first: three different positions, each set of values once, and any order."
2. "The brute force tries all triples in cubic time. I can remove one factor of $n$."
3. "I sort a copy, fix the smallest value, and look for two values to its right that sum to its negative."
4. "Two pointers do that in one pass. If the total is too small, the low value cannot work with anything left, so I drop it. The other side is symmetric."
5. "Equal values are neighbors after the sort, so I skip a repeated smallest value and a repeated middle value. I will trace `[2, -4, 2, 2]` to show that."
6. "The time is $O(n^2)$ and the extra space is $O(n)$. The output can hold about $n^2$ triples, so listing them all cannot be faster in the worst case."
