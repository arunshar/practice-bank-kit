# b035 solution: delete a block of k elements so that even and odd sums match

**Clarifying questions:**

1. Are the indices zero-based? I assume that they are.
2. What is the legal range of `k`? I assume `1 <= k <= n` and raise an error otherwise.
3. May I delete the whole array? I assume yes, and the empty remainder is balanced with sums 0 and 0.
4. What should I return when no block works? I assume -1.
5. Can values be negative, and how large can the sums get? The method accepts negative values. In C++ I would use 64-bit sums when the bounds require them.

**Brute force:** Try every start `l` from 0 to `n - k`. Build the remaining array, add up its even and odd positions, and return the first `l` where the sums match. There are $n-k+1$ starts and each one costs $O(n)$, so the time is $O(n(n-k+1))$. The worst case is $O(n^2)$, and the space is $O(n)$ for the copy.

**Optimal approach:** The brute force recomputes sums that barely change. An alternating prefix sum removes that work.

Let $B[0]=0$. Let $B[t+1]=B[t]+\text{nums}[t]$ when $t$ is even and $B[t+1]=B[t]-\text{nums}[t]$ when $t$ is odd. Then $B[t]$ is the even-index sum minus the odd-index sum over the first $t$ elements. A balanced array is one whose alternating sum is 0.

The key insight is about parity. Suppose the block starts at $l$ and ends just before $r=l+k$.

- Elements before $l$ do not move, so they contribute $B[l]$.
- Elements from $r$ onward move left by exactly $k$ positions. Their original contribution is $B[n]-B[r]$.
- An even shift keeps every suffix parity. An odd shift swaps even and odd for the whole suffix, so its contribution changes sign.

The block is therefore valid exactly when

$$B[l]+(-1)^k\,(B[n]-B[l+k])=0.$$

This test takes $O(1)$ time per start. Scanning `l` from left to right makes the first hit the smallest start.

Here is a trace with odd `k`. For `nums = [2, 7, 1, 3, 6, 4]` and `k = 3`, the prefix is `B = [0, 2, -5, -4, -7, -1, -5]`.

- Start 0 gives $0-(-5-(-4))=1$, so it fails.
- Start 1 gives $2-(-5-(-7))=0$, so the answer is 1.

**Why it is optimal:** Take any $k<n$ and an array of zeros. The correct answer is 0, because deleting the block at start 0 leaves only zeros. Suppose a deterministic algorithm answers 0 without reading some index $j \ge k$. Change that value to 1. The rest after deleting at start 0 now has sums that differ by 1, so start 0 is wrong, but the algorithm still answers 0. So a correct algorithm must read all $n-k$ of those elements on this input. This is $\Omega(n)$ whenever $k \le cn$ for a fixed $c<1$, so the linear scan is optimal in that range. When `k` is close to `n`, the constant-space version below takes $O(n-k+1)$ time, which matches the bound up to a constant factor for every $k<n$.

**Complexity:** The base solution takes $O(n)$ time and $O(n)$ extra space for `B`. The constant-space version takes $O(n-k+1)$ time and $O(1)$ extra space. These counts treat each integer addition as one step.

**Variants:**

- **Single deletion, k = 1:** The shift is odd, so the test becomes $B[l]=B[n]-B[l+1]$. The classic form counts the valid positions, so it counts the hits and does not stop at the first one. `count_balanced_blocks(nums)` does this in $O(n)$ time.

**Follow-ups:** The source reports none, so these are my own practice questions.

1. **O(1) extra space:** Only two numbers are needed for each start: the prefix $P=B[l]$ and the suffix $S=B[n]-B[l+k]$. Compute the first $S$ from the elements at indices `k` to `n - 1`. When the block slides by one, `nums[l]` joins $P$ and `nums[l + k]` leaves $S$, each with the sign of its original index. The function `smallest_balanced_block_constant_space` also skips the elements that lie inside every possible block, and a test checks which indices it reads.
2. **All starts or a count:** Keep the same scan and do not stop early. `balanced_block_starts` returns the list. The time stays $O(n)$, and a count alone needs $O(1)$ extra space with the sliding version.
3. **Shortest block with free k:** Split the condition by the parity of the length.
   - An even length needs $B[r]=B[l]+B[n]$, and `r` has the same parity as `l`.
   - An odd length needs $B[r]=B[n]-B[l]$, and `r` has the other parity.
   - Scan `l` from right to left. Keep one hash map per parity that stores the nearest `r > l` for each value of $B[r]$. Two lookups per start give the shortest block that begins there.
   - The expected time is $O(n)$ and the space is $O(n)$. A nonempty array has an answer because full deletion is balanced.
4. **Stream with fixed k:** The total $B[n]$ keeps changing, so move it to one side. With $s=(-1)^k$, the condition is $B[l]-s\,B[l+k]=-s\,B[n]$. The left side is final once element `l + k - 1` has arrived. Store the first `l` for each left-side value in a hash map, and look up $-s\,B[n]$ to answer. Each step takes expected $O(1)$ time. The window holds `k + 1` prefix values and the map can hold $n-k+1$ keys, so the memory is $O(n)$ in the worst case.
5. **Many values of k on one array:** `B` does not depend on `k`, so build it once in $O(n)$ time. Each query then scans its $n-k+1$ starts. If the same `k` repeats, cache its answer.

**Practice plan:** The source suggests that you state the bounds and the no-solution value, and then write the code in 20 minutes. It suggests 10 more minutes to compare it with a brute-force version on small arrays. Cover `k = 1`, even and odd `k`, a block at each end, an array with more than one valid start, and an array with none. Include `k = n` only when the agreed rules permit it.

**Pitfalls:**

- Flipping the suffix sign for every `k` is wrong. The sign flips only when `k` is odd.
- The last start is `n - k`. A loop that stops at `n - k - 1` misses a block at the right end.
- In the sliding version, the sign of `nums[l + k]` comes from its original index `l + k`. Using the parity of `l` breaks odd `k`.
- The value of $B$ must cover elements before `l`, so `B` needs `n + 1` entries and `B[0] = 0`.
- State the rules for `k = n` and for no valid block before coding, because the report leaves both open.
- Exact comparison with 0 is safe for integers. Floating-point input would need an agreed tolerance.

**How to say it in the interview:**

1. "First I want to agree on the range of k, on full deletion, and on the value for no answer. I will use zero-based indices, allow k from 1 to n, and return -1."
2. "The brute force deletes each block and recomputes both sums. It takes quadratic time in the worst case."
3. "I track the even sum minus the odd sum as one alternating prefix B. An array is balanced when this number is zero."
4. "After a deletion the prefix stays in place and the suffix moves left by k. Its sign flips only when k is odd. So I check B[l] plus or minus the suffix, which takes constant time."
5. "I scan from the left and return the first hit. I will trace one even k and one odd k, and then a block at the right end."
6. "This takes linear time and linear space. If you want constant space, I can slide the prefix sum and the suffix sum with the block."
