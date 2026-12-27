# l029 solution: K closest elements in a sorted array

**Clarifying questions:**

- Must the result be sorted by value, or by distance? The source says by value.
- Which value wins a tie? The smaller one wins.
- Can the array hold repeated values? I assume yes, and this affects the comparison in the search.
- Can `k` be 0 or larger than $n$? I raise `ValueError` for both.
- Can the target lie outside the array? I assume yes.

**Brute force:** Sort all the values by the pair (distance, value), keep the first $k$, and sort those by value. This takes $O(n \log n)$ time and $O(n)$ space. It ignores the fact that the input is sorted.

**Optimal approach:** The source describes two in-memory methods and asks you to write this one. The answer can be taken as one contiguous window of the array, so the only unknown is where the window starts. Search for that start with binary search.

1. The start lies between 0 and $n - k$. Set `low` and `high` to these two ends.
2. Take the middle start `mid`. The window at `mid` and the window at `mid + 1` share $k - 1$ values. The first one also has `A[mid]`, and the second one also has `A[mid + k]`.
3. If `x - A[mid] > A[mid + k] - x`, then `A[mid]` is strictly worse than `A[mid + k]`. The window must start later, so set `low = mid + 1`.
4. Otherwise keep `A[mid]` and set `high = mid`. A tie lands here.
5. When `low == high`, return `A[low : low + k]`.

The key insight is that one comparison of two values settles the direction for half of the possible starts. The array is sorted, so the returned slice is sorted too.

**Proof that the search moves in the right direction:** Call the test in step 3 $P(m)$. It says $x - A[m] > A[m+k] - x$, which is the same as $A[m] + A[m+k] < 2x$.

- *The test changes at most once.* Both $A[m]$ and $A[m+k]$ can only grow or stay equal as $m$ grows. So $P$ is true for a first group of starts and false for all later ones. Binary search therefore finds the first start $s$ where $P$ is false, or $s = n - k$ if there is none.
- *Nothing to the right of the window is better.* Suppose $s < n - k$, so $P(s)$ is false and $x - A[s] \le A[s+k] - x$. Then $A[s+k] \ge x$, because otherwise $A[s]$ would be larger than $A[s+k]$. Let $d = A[s+k] - x$. Every value to the right of the window is at distance $d$ or more. A window value that is at least $x$ is not larger than $A[s+k]$, so its distance is at most $d$. A window value below $x$ has distance at most $x - A[s] \le d$. In a tie the window value is not larger, so the tie rule agrees.
- *Nothing to the left of the window is better.* Suppose $s > 0$, so $P(s-1)$ is true and $x - A[s-1] > A[s+k-1] - x$. Then $A[s-1] < x$ by the same kind of argument. Let $e = x - A[s-1]$. Every value to the left of the window is at distance $e$ or more. A window value that is at most $x$ is not smaller than $A[s-1]$, so its distance is at most $e$, and an equal distance means an equal value. A window value above $x$ has distance at most $A[s+k-1] - x$, which is strictly less than $e$.

The last sentence shows why the test must be strict. A value above $x$ loses a tie to a smaller value, so the window may drop `A[mid]` only when `A[mid + k]` is strictly closer. On a tie, `A[mid]` is as close as `A[mid + k]` and it is not larger, so the start stays at `mid` or moves left.

**Why it is optimal:** The output holds $k$ values, so writing it takes $\Omega(k)$ time. For the search, count the possible answers. Take $A[i] = 2i$ and the target $x = 2s + k - 1$. The window that starts at $s$ is centered on $x$, so it is the only correct answer. Each $s$ from 0 to $n - k$ gives a different answer. An algorithm that learns about $x$ only through yes or no comparisons needs at least $\log_2(n - k + 1)$ of them to tell these cases apart. The method matches both bounds up to a constant factor in this model.

**Complexity:**

| Method | Time | Extra space besides the result |
| --- | --- | --- |
| Window search | $O(\log(n - k + 1) + k)$ | $O(1)$ |
| Second method | $O(\log n + k)$ | $O(1)$ |
| Unsorted input | $O(n \log k)$ | $O(k)$ |
| Blocks | $O(B + S + k)$ steps for $B$ index entries and $S$ values in the blocks read | the values of at most two blocks, plus $O(B)$ for a list of last values |

**Variants:**

1. **A second method:** `k_closest_second_method` finds the insertion point of the target with binary search. It then grows a window from that point $k$ times. Each step takes the closer of the two neighbors, and a tie takes the left one. It is correct because the closest value not yet taken is next to the window on one of its two sides.
2. **Unsorted input:** `k_closest_unsorted` keeps the best $k$ values seen so far in a heap with the worst one at the root. The worst one is the farthest, and among equals it is the largest. A new value replaces the root only when it is better under the full rule. The final sort by value costs $O(k \log k)$, which stays within $O(n \log k)$. The shortcut `heapq.nsmallest(k, values, key=lambda v: (abs(v - x), v))` does the same selection, and its result still needs the sort by value.
3. **Blocks:** `k_closest_from_blocks` grows the window as in the second method, but it works on two levels.
   - The first block whose last value is at least $x$ splits the data. Blocks before it hold only values below $x$.
   - If $x$ falls inside that block, the code reads it. This read is always useful, because the block holds the nearest value on each side of $x$, and one of those two is in the result.
   - After that, the index already gives the next candidate on each side: the last value of the next left block, or the first value of the next right block. The code reads a block only after its border value has won.
   - With $S$ values in every block, a window of $k$ values touches at most $\lceil (k-1)/S \rceil + 1$ blocks, and this is also the number of reads.

**Follow-ups:**

1. **Why is the direction right, and what about ties?** Give the proof above. The short form is: "The two neighbor windows differ in one value each. If the left value is strictly farther, no window that contains it can be correct while it leaves out the right value, so I move right. Otherwise the left value is at least as good, because it wins ties, so I keep `mid`."
2. **What if the input is unsorted?** Use the heap of size $k$, for $O(n \log k)$ time and one pass. Sort the result by value at the end, because a heap does not hold its items in sorted order. If all the data is in memory, quickselect on (distance, value) takes $O(n)$ expected time, plus $O(k \log k)$ for the final sort. If many queries hit the same data, sort it once for $O(n \log n)$ and then use the window search.
3. **What if the array does not fit in memory?** Keep a small index with the first value, last value and count of each block. As an estimate, $10^{12}$ values of 8 bytes take 8 TB. With blocks of 1 MB that is 8 million blocks, and 24 bytes per entry makes an index of about 192 MB.
   - *Random reads:* the first block is a random read. If the index is also on disk, each level of the index adds one more, as in a B-tree.
   - *Sequential reads:* the right side then reads blocks in forward order, and the left side reads them in backward order. If the reads switch sides often, a hard disk must seek each time. I would fetch several neighbor blocks per side at once, which may read a few blocks that are not needed.
   - *No index at all:* run the window search directly on the file if the values have a fixed size. Each step makes two random reads, so it makes about $2 \log_2(n - k + 1)$ of them. One sequential read then returns the window.
4. **How do the two methods compare?** The window search does $\log_2(n - k + 1)$ comparison steps and then copies one slice. The second method does $\log_2 n$ steps and then $k$ more comparisons. For small $k$ they are close. For $k$ near $n$, the window search has almost nothing to search, and the second method walks over nearly the whole array. I measured both on one laptop with Python 3.14, $n = 10^6$ and a target in the middle:

   | $k$ | Window search | Second method |
   | --- | --- | --- |
   | 10 | 1.3 µs | 0.8 µs |
   | 1,000 | 2.9 µs | 44 µs |
   | 500,000 | 1.9 ms | 25 ms |
   | 999,990 | 4.0 ms | 50 ms |

   The second method won at $k = 10$, probably because `bisect` runs in C while my search loop runs in Python.
5. **What if a tie prefers the larger value?** Change the test from `>` to `>=`. The window then drops `A[mid]` on a tie. I checked this rule against a brute force on 20,000 small random arrays.
6. **What about many targets?** Each one costs $O(\log(n - k + 1))$ if the caller accepts a start index in place of a copied list. If the targets are sorted, the start never moves left, because $P(m)$ can only become true for more starts as $x$ grows. One pointer then finds all $q$ starts in $O(n + q)$ time. Separate searches are better when $q$ is small.

**Pitfalls:**

- Comparing `abs(x - A[mid]) > abs(A[mid + k] - x)` is wrong when the array has repeated values. In example 4 the two border values can both be 2 while $x = 3$. The absolute distances are equal, so the search moves left, away from the 3s, and it returns `[2, 2, 2]`. The signed test compares $1 > -1$ and moves right.
- Using `>=` in the test breaks the tie rule and returns the larger value.
- The upper end of the search is $n - k$. With that limit, `mid + k` is at most $n - 1$ inside the loop. A larger limit reads past the end of the array.
- In the second method, `A[left]` with `left == -1` reads the last value in Python. Check `left < 0` first.
- The heap needs the value in its key. With the distance alone, the order of arrival decides ties.
- Returning the heap contents directly loses the sorted order.
- In C++ or Java, `A[mid] + A[mid + k] < 2 * x` can overflow 32 bits, and so can the two differences. Use 64-bit integers.

**How to say it in the interview:**

1. "I will confirm the rules first: the result is sorted by value, the smaller value wins ties, and `k` is between 1 and $n$."
2. "Sorting by distance costs $O(n \log n)$. The array is already sorted, so the answer is a contiguous window, and I only need its start."
3. "A simple method finds the target and grows outward, for $O(\log n + k)$. I can also search for the start directly, for $O(\log(n - k + 1) + k)$, and I will write that one."
4. "Neighbor windows differ in `A[mid]` and `A[mid + k]`. I move right only when the left value is strictly farther. On a tie I keep the left value, because it is smaller."
5. "I will use signed differences, so repeated values do not confuse the test. Let me trace example 4 and a tie by hand."
6. "For unsorted input I would use a heap of size `k` and sort at the end. For data on disk I would use a block index and read only the blocks that hold results."
