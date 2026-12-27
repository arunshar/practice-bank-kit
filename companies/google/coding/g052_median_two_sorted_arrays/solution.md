# g052 solution: Median of Two Sorted Arrays (LC 4) with a many-array follow-up

**Clarifying questions:**

1. Can either array be empty, and can both be empty? (This entry assumes either can be empty, and both empty raises an error.)
2. Are duplicates allowed, and are the arrays sorted ascending? (Yes and yes.)
3. Should the result be a float even when the median is one element? (Yes.)
4. Are the values integers or floats, and how large can they get? (This matters for overflow in other languages and for the value-range search in the follow-up.)
5. What time bound do you want? The interviewer usually wants $O(\log \min(m, n))$, so asking shows you know a merge is not the target.

**Brute force:**

Merge the two arrays with two pointers, as in merge sort, and read the middle one or two elements. This takes $O(m + n)$ time. You can stop the merge at the middle, which halves the work and drops the space to $O(1)$, but the time is still linear. Concatenating and sorting costs $O((m + n) \log (m + n))$ and wastes the sorted input.

**Optimal approach:**

The key idea is to search for a cut, not for a value. Picture the merged array split into a left half and a right half. The left half takes some prefix of `a` (say `i` elements) and some prefix of `b` (say `j` elements). Because the left half must hold exactly `half = (m + n + 1) // 2` elements, choosing `i` fixes `j = half - i`. So the whole problem reduces to finding one number `i`.

A cut is correct when every element on the left is at most every element on the right. Within one array this already holds, because each array is sorted. So only two cross checks remain: `a[i-1] <= b[j]` and `b[j-1] <= a[i]`.

These checks tell you which way to move. If `a[i-1] > b[j]`, you took too many elements from `a`, so move `i` left. If `b[j-1] > a[i]`, you took too few from `a`, so move `i` right. That is a binary search on `i` over `[0, m]`, where `a` is the shorter array.

Missing neighbors at the edges become $-\infty$ on the left and $+\infty$ on the right, so the checks need no special cases. Once the cut is correct, an odd total gives `max(a[i-1], b[j-1])`. An even total gives the average of that value and `min(a[i], b[j])`.

**Why it is optimal:**

The answer can depend on any of the `min(m, n) + 1` possible cut positions in the shorter array. Each comparison of elements gives a constant amount of information, so a comparison-based method needs $\Omega(\log \min(m, n))$ comparisons to tell those positions apart. The partition search meets that bound. Searching on the shorter array also guarantees that `j` stays inside `[0, n]` for every `i`.

**Complexity:**

Time is $O(\log \min(m, n))$ and extra space is $O(1)$.

**Variants:**

**Kth smallest of two arrays:** Use the same cut, but the left side holds exactly `k` elements, so `j = k - i`. Restrict `i` to `[max(0, k - n), min(k, m)]` so that `j` is always valid. The answer is `max(a[i-1], b[j-1])`. Time stays $O(\log \min(m, n))$. The code is `kth_smallest_two`.

**Many sorted arrays:** The partition trick does not extend cleanly to k arrays, because one cut index no longer fixes all the others. Three practical methods exist, and they are covered in Follow-up 1 below. The code has `median_k_sorted_heap` and `median_k_sorted_value_search`.

**Follow-ups:**

**Follow-up 1 (k sorted arrays):** Let N be the total number of elements, L the longest array, and V the value range.

1. A min-heap merge, as in LC 23, keeps one frontier element per array. You pop about N/2 times, and each pop costs $O(\log k)$, so the cost is $O(N \log k)$ time and $O(k)$ space. It works for any comparable values.
2. A divide-and-conquer merge pairs arrays and merges them level by level. It costs $O(N \log k)$ too, but it builds full merged arrays and uses $O(N)$ space. It is the right tool when you need the whole merged output, and it is wasteful when you only need the median.
3. A binary search on the answer value is best when values are integers. For a candidate `v`, the count of elements at most `v` equals the sum of `bisect_right(arr, v)` over all arrays, and this count only grows as `v` grows. Binary search finds the smallest `v` whose count reaches the target rank. Each probe costs $O(k \log L)$, so the total is $O(k \log L \log V)$. This is sublinear in N, so it wins when arrays are long and k is moderate.

A strong answer names the crossover. When N is small or values are not integers, the heap is simpler and safe. When N is large and values are bounded integers, the value search is much faster. For floats, you can run the value search over the candidate elements of one array at a time, or fall back to the heap.

**Follow-up 2 (why not two heaps):** The LC 295 method keeps a max-heap for the lower half and a min-heap for the upper half. It inserts each number in $O(\log N)$, so building it costs $O(N \log N)$. That method is built for a stream where numbers arrive one at a time with no order. Here the inputs are static and sorted, so the order is already known, and the partition search needs only $O(\log \min(m, n))$ time. The two-heap method becomes the right choice only if new numbers keep arriving after the first query. A one-minute version of this answer says the heaps rebuild order that the input already gives you for free.

**Follow-up 3 (floats):** A value-range search on floats has no natural "next value", so `lo = mid + 1` does not apply. One option stops after a fixed number of iterations or when `hi - lo` falls below a tolerance, and then snaps to the nearest real element. A cleaner option searches over the actual elements as candidates, so the answer is always an element of the input. The two-array partition search has no such problem, because it compares elements and never invents values.

**Pitfalls:**

1. Searching on the longer array lets `j` go negative or exceed `n`. Always swap so `a` is the shorter array.
2. The even and odd cases need care. Using `half = (m + n + 1) // 2` puts the extra element on the left, so an odd total reads only the left maximum.
3. Index errors at the edges come from `i = 0`, `i = m`, `j = 0`, or `j = n`. Sentinels of $-\infty$ and $+\infty$ remove all four cases.
4. Both arrays empty must be rejected, because the median is undefined.
5. Integer division returns an int in some languages. Return a float, and in Java or C++ add the two middle values as `long` or compute `a + (b - a) / 2` to avoid overflow. In Python, averaging two integers near $10^{18}$ can lose precision when the sum is turned into a float.
6. In the value search, negative values need floor division for `mid`. Python's `//` already floors, but C++ and Java truncate toward zero, which can loop forever.
7. In the heap merge, an empty input array must be skipped when building the heap.

**How to say it in the interview:**

1. Restate the problem, confirm the edge cases (empty sides, duplicates, float output), and say the merge baseline is $O(m + n)$.
2. Say that the target is logarithmic, and that the trick is to binary search a cut in the shorter array so that the left half holds half of all elements.
3. State the two cross checks, `a[i-1] <= b[j]` and `b[j-1] <= a[i]`, and explain which way each failure moves `i`.
4. Write the code with $\pm\infty$ sentinels, then trace one odd example and one example with an empty array.
5. Give the complexity, $O(\log \min(m, n))$ time and $O(1)$ space, with the lower-bound argument in one sentence.
6. For the k-array follow-up, compare the heap merge at $O(N \log k)$ with the value search at $O(k \log L \log V)$, and explain why the streaming two-heap method is unnecessary for static sorted inputs.
