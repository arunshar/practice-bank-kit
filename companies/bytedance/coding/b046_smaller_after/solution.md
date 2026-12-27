# b046: Count smaller values to the right of each element, solution

**Clarifying questions:**

1. Do equal values count? The source says strictly smaller, so they do not.
2. What are the limits on `n` and on the values? The source gives $n \le 100000$ and values from -10000 to 10000, so negative values are possible.
3. Do you want one count per index or only the total? The source wants one count per index, in index order.
4. Do I have the whole array at the start? The base problem says yes. Follow-up 2 covers a stream.
5. Can the array be empty? The source says $n \ge 1$, and my function returns an empty list for an empty array.

**Brute force:** For each index, scan everything to its right and count the smaller values. This compares $n(n-1)/2$ pairs, so it takes $O(n^2)$ time and $O(1)$ extra space. At $n = 100000$ that is about $5 \cdot 10^9$ comparisons, which is too slow. The tests use this method as the reference answer.

**Optimal approach:** Scan the array from right to left, and keep a record of the values already seen. When the scan reaches index `i`, the record holds exactly the elements to the right of `i`. The answer for `i` is the number of recorded values that are smaller than `nums[i]`.

The key insight is that only the order of the values matters. I replace each distinct value by its rank in sorted order, starting at 1. The record is then an array of counters, one per rank, and each index needs two operations:

- **Query:** Add up the counters at ranks 1 to `rank - 1`. This sum is the answer for `i`. Stopping at `rank - 1` leaves out the equal values.
- **Update:** Add 1 to the counter at `rank`.

A plain array makes one of these operations slow. A Fenwick tree makes both fast. Its cell $p$ stores the sum of a block of counters that ends at $p$, and the block length is the lowest set bit of $p$. A query removes the lowest set bit at each step, and an update adds it. Both take $O(\log d)$ steps, where $d$ is the number of distinct values.

Here is the trace on the source example. The ranks are 1 for the value 1, 2 for 2, 3 for 5, and 4 for 6.

| Index | Value | Rank | Ranks already seen | Count of smaller ranks |
|---|---|---|---|---|
| 3 | 1 | 1 | none | 0 |
| 2 | 6 | 4 | 1 | 1 |
| 1 | 2 | 2 | 1, 4 | 1 |
| 0 | 5 | 3 | 1, 2, 4 | 2 |

Reading the counts from index 0 to index 3 gives `[2, 1, 1, 0]`.

**Why it is optimal:** The time is optimal among algorithms that learn about the values only by comparing them. Look at inputs that are permutations of $1, \dots, n$. The output determines the permutation. The first count $c$ says that the first value is the $(c+1)$-th smallest of all values. Remove that value, and the second count fixes the second value in the same way. So the $n!$ permutations give $n!$ different outputs. A comparison algorithm is a binary decision tree, and each leaf gives one output, so the tree has at least $n!$ leaves. Its depth is at least $\log_2(n!)$, which is $\Omega(n \log n)$.

This argument does not cover algorithms that use the values as array indices or work on their bits. It also needs $n$ distinct values, and the stated limits allow at most 20001.

**Complexity:** Let $d$ be the number of distinct values, let $k$ be the reach, and let $R$ be the size of the value range. The space column leaves out the output.

| Function | Time | Extra space |
|---|---|---|
| `count_smaller_after` | $O(n + d \log d + n \log d)$, which is $O(n \log n)$ | $O(n)$ |
| `count_smaller_after_merge` | $O(n \log n)$ | $O(n)$ |
| `count_inversions` | same as `count_smaller_after` | $O(n)$ |
| `count_at_most_after` | same as `count_smaller_after` | $O(n)$ |
| `count_smaller_within` | same as `count_smaller_after`, for any $k$ | $O(n)$ |
| `RunningSmallerCounter.push` | $O(\log R)$ per value | $O(R)$ in total |

The rank step uses a dictionary, so these bounds count each dictionary operation as $O(1)$ on average. At the stated limits, $d \le 20001 < 2^{15}$, so each query or update takes at most 15 steps.

**Variants:**

1. **Total only:** The number of inversions is the sum of the counts, because each inversion is counted once at its left index. The total can reach $n(n-1)/2$, which is 4999950000 at $n = 100000$. This does not fit in a 32-bit integer, so C++ or Java needs a 64-bit total.
2. **Equal values count:** Query the ranks 1 to `rank` in place of 1 to `rank - 1`. The query still comes before the update, so the element does not count itself.
3. **Limited reach:** Before the query at `i`, subtract 1 at the rank of index `i + k + 1`, because that element has just left the window. The tree then holds exactly the positions `i + 1` to `i + k`. Each element enters once and leaves at most once, so the bound does not change.

**Follow-ups:**

1. **No tree:** Use merge sort on the indices. When a merge takes an element from the left half, every right element that was already taken is strictly smaller and stands to its right in the array. Add that number to the count of the left element. On a tie, take the left element first, so equal values do not count. Every pair of positions meets in exactly one merge, so nothing is missed or counted twice. My version merges from the bottom up, so it uses no recursion.
2. **Values arrive one at a time:** The ranks cannot come from sorting, because the later values are unknown. The known range gives the rank directly as `value - low + 1`. Each push takes $O(\log R)$ time, and the memory is $O(R)$ for a stream of any length. Here $R$ is 20001. If the range is huge or unknown, use a balanced search tree that stores subtree sizes. It takes $O(\log m)$ time per value after $m$ values.
3. **Sorted list with binary search:** The search takes $O(\log n)$, but an insertion into a Python list shifts up to $n$ entries. The worst case is $O(n^2)$ shifts, for example on an ascending array, because the right-to-left scan then inserts every value at the front. The shifts are fast memory moves, so the method is a fair fallback for smaller inputs. In one run on this Mac with $n = 100000$ random values, it took 0.84 seconds, the Fenwick tree took 0.08 seconds and the merge sort took 0.14 seconds.
4. **Many machines:** Split the array into consecutive blocks. Each machine solves its own block, which covers the pairs inside that block. Each machine also sends a histogram of its values, with 20001 counters at the stated limits. A coordinator gives each machine the sum of the histograms of all later blocks. The machine turns that sum into prefix sums, and one lookup per element adds the smaller values in later blocks. The network carries only histograms, and the result is exact. If the range is very large, a distributed merge sort is the alternative.
5. **One element changes:** Suppose index $p$ changes from $a$ to $b$. The count at $p$ must be recomputed. A count at $i < p$ changes by at most 1, and it changes only when exactly one of $a$ and $b$ is smaller than `nums[i]`. A direct pass fixes the whole output in $O(n)$ time. Up to $n - 1$ stored counts can change, so storing the full output explicitly can force that cost. If the caller asks for single counts between updates, I would split the array into blocks of about $\sqrt{n}$ elements and keep each block sorted. An update repairs one block in $O(\sqrt{n})$ time. A query scans part of one block and does a binary search in each later block, which takes $O(\sqrt{n} \log n)$ time.

**Pitfalls:**

- A query up to `rank` counts equal values. The array `[2, 2, 2]` exposes this bug.
- In the merge method, taking the right element first on a tie causes the same error.
- Ranks must start at 1. An update at position 0 of a Fenwick tree never ends, because the lowest set bit of 0 is 0.
- Raw negative values cannot be tree positions. In Python, a negative index silently reads from the end of the list, so I use ranks and check every position.
- The merge method must move indices and not only values, because the counts belong to the original positions.
- In variant 3, the element that leaves is at `i + k + 1`. Removing `i + k` makes the window one position too short.

**How to say it in the interview:**

1. "I will confirm that only strictly smaller values count, and I will ask about the limits. With $n$ up to 100000, the $O(n^2)$ scan is too slow."
2. "If I scan from right to left, the values I have already seen are exactly the ones to the right. For each value, I need to know how many seen values are smaller."
3. "Only the order matters, so I replace values by ranks. A Fenwick tree over the ranks gives me the prefix count and the update in $O(\log n)$ each."
4. I trace `[5, 2, 6, 1]` from the right, and I show that the query stops at `rank - 1`.
5. I write the code and test `[2, 2, 2]`, a single element, and an array with negative values.
6. "The total is $O(n \log n)$ time and $O(n)$ space. Merge sort gives the same bound without a tree, and no comparison-based method can beat it in the worst case, up to a constant factor."
