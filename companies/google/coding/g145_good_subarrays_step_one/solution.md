# g145: solution

**Clarifying questions:**

- Must one block move in a single direction? Yes. `[6, 7, 6]` rises and then falls, so it is not good.
- Does a single element count, and does it count once? Yes to both.
- Do equal blocks at different positions count separately? I assume yes.
- How large are $N$ and the values? This decides the integer type in Java or C++.

**Brute force:** Fix a start index and extend the end one step at a time. Keep the running sum and the direction, and stop when the step breaks the rule. This takes $O(N^2)$ time in the worst case, when the whole array is one run. It uses $O(1)$ extra space.

**Optimal approach:** Group the good subarrays by the index where they end. For each index $i$, find what all the good subarrays that end at $i$ add up to. Then add these amounts.

Keep two numbers for the rising blocks that end at $i$:

- $u_i$ is how many there are, with the single element included.
- $U_i$ is the sum of all their element sums.

If $arr[i] - arr[i-1] = 1$, each rising block that ends at $i-1$ grows by one element, and the single element $[arr[i]]$ is new. So $u_i = u_{i-1} + 1$ and $U_i = U_{i-1} + u_i \cdot arr[i]$. Otherwise only the single element remains, so $u_i = 1$ and $U_i = arr[i]$.

Keep $d_i$ and $D_i$ for the falling blocks in the same way, with a step of $-1$. The single element is in both groups, so index $i$ adds $U_i + D_i - arr[i]$.

Here is the trace for example 1:

| $i$ | $arr[i]$ | $u_i$ | $U_i$ | $d_i$ | $D_i$ | added | total |
|---|---|---|---|---|---|---|---|
| 0 | 3 | 1 | 3 | 1 | 3 | 3 | 3 |
| 1 | 5 | 1 | 5 | 1 | 5 | 5 | 8 |
| 2 | 6 | 2 | 17 | 1 | 6 | 17 | 25 |
| 3 | 7 | 3 | 38 | 1 | 7 | 38 | 63 |
| 4 | 6 | 1 | 6 | 2 | 19 | 19 | 82 |

**Why it is optimal:** Take an array of zeros, where the answer is 0. Suppose a method never reads index $i$. If that value is 5 and all the others are 0, no step equals 1 or $-1$, so the answer is 5. The method cannot tell the two arrays apart, so it must read every index. That takes $\Omega(N)$ time, and the method above takes $O(N)$.

**Complexity:** The time is $O(N)$ and the extra space is $O(1)$. This counts one addition or multiplication as one step.

**A second linear method:** A run of length $L$ with first value $f$ and last value $l$ has the total $(f + l) \cdot L(L+1)(L+2) / 12$. Two facts give this formula. The subarrays of a run hold $L(L+1)(L+2)/6$ elements in all. Mirror images pair up, so the average element is $(f+l)/2$. Split the array into the longest runs, add their totals, and subtract each turning point once. A turning point is the last element of one run and the first element of the next run, so it was counted as a single element in both. For `[1, 2, 3]` the formula gives $4 \cdot 3 \cdot 4 \cdot 5 / 12 = 20$.

**Variants:**

1. **Count them:** Index $i$ ends $u_i + d_i - 1$ good subarrays. Keep only the two counts. The cost stays $O(N)$ time and $O(1)$ space.
2. **Another step size:** Run the same method for `+step` and for `-step`, then subtract the sum of the array for the repeated single elements. For step 0 the two rules are the same, so run only one pass. Subtracting after two passes would count each longer block of equal values twice.

**Follow-ups:**

1. **Explain it before you code:** "Index $i$ adds the sums of all good blocks that end at $i$. If the last step was $+1$, every rising block that ended at $i-1$ also continues to $i$. So the new amount is the old amount, plus the current value once for each block." Say this before you write the loop.
2. **Values arrive one at a time:** The method never looks back further than one value. Keep the previous value, the four numbers and the total. Each new value costs $O(1)$ time, and the memory is $O(1)$.
3. **Many slices:** Store the running totals in an array `before`, so that `before[i]` is the answer for the first $i$ values. Also store for each index how far the good block that starts there can reach.
   - Let `last` be the smaller of `right` and the reach of `left`. Every block inside `left..last` is good, so the closed formula gives their total.
   - A good block that ends after `last` cannot start before `last`, because the direction breaks there. So the rest is `before[right + 1] - before[last + 1]`.
   - The setup takes $O(N)$ time and space, and each query takes $O(1)$ time.
   - A plain difference of `before` values is wrong when a run crosses `left`, because it includes blocks that start outside the slice.
4. **Size of the answer:** For $N = 10^5$ the subarrays of one run hold about $1.67 \times 10^{14}$ elements. With values near $10^9$ the total is about $1.67 \times 10^{23}$. A signed 64-bit integer stops near $9.2 \times 10^{18}$, so Java needs `BigInteger` and C++ needs a wider type. Ask whether the answer is wanted modulo some number. Python integers grow as needed.

**Pitfalls:**

- **Counting single elements twice:** Without the $- arr[i]$ term, `[4]` gives 8.
- **Resetting to 0:** When a run breaks, the count goes back to 1, because the single element is still good. The two counts are never 0. The note in the source is loose on this point.
- **Keeping both directions alive:** After a step of $+1$ the falling count must go back to 1. Otherwise `[6, 7, 6]` is counted as good.
- **Multiplying by the old count:** Update the count first, then add `count * value`. The two-element array `[1, 2]` must give 6, so it is a quick check.
- **Using the absolute difference:** Testing only for a step of size 1 mixes the two directions.

**How to say it in the interview:**

1. "A good block moves in one direction by exactly one each time, and a single element is always good."
2. "I will group the blocks by where they end, and ask what each index adds."
3. "For rising blocks I keep how many end here and what they add up to. A step of plus one extends all of them, and any other step resets to the single element."
4. "I do the same for falling blocks and subtract the value once, because the single element is in both groups."
5. "I will check `[1, 2]`, which must give 6, and then `[1, 2, 3]` and `[3, 2, 1]`, which must both give 20."
6. "This is one pass with four numbers, so it takes linear time and constant space. In C++ I would ask about overflow."
