# b094: Quicksort, worked solution

The source gave only the title, so this page solves the standard form in `question.md`. The source has no example to check. The five examples in `question.md` were written for this bank, and the tests cover all of them.

**Clarifying questions:**

1. Should I sort in place, or return a new array? I sort in place and offer a copying version.
2. Do you want expected $O(n \log n)$ time, or a worst-case guarantee? I start with the expected bound and can add the guarantee.
3. Can the array hold many equal values? I assume that it can, so I use a three-way partition.
4. Must equal items keep their input order? I assume that they need not for plain numbers.
5. Can the array be large or already sorted? I assume both, so I avoid a fixed pivot position and deep recursion.

**Brute force:** Find the smallest remaining value, move it to the front, and repeat. This is selection sort. It always scans the whole remaining part, so it takes $O(n^2)$ time and $O(1)$ extra memory.

**Optimal approach:** Pick one value as the pivot. Rearrange the range so that smaller values come first, values equal to the pivot come next, and larger values come last.

The key insight is that the equal block is then in its final place. No value on the left ever needs to be compared with a value on the right again, so the two sides are independent smaller problems. There is no merge step, because the sides already stand in the correct order.

The partition uses three pointers and one pass. This invariant holds before each step:

- `items[lo:first_equal]` holds values smaller than the pivot.
- `items[first_equal:scan]` holds values equal to the pivot.
- `items[scan:last_unread + 1]` has not been read.
- `items[last_unread + 1:hi + 1]` holds values larger than the pivot.

A small value swaps to the front, and both left pointers advance. A large value swaps to the back, and only `last_unread` moves, because the value that arrives has not been read. An equal value stays, and `scan` advances. The unread part shrinks by one in each step, so the pass ends.

For `[9, 4, 7, 1, 8]` with pivot 7, the pass gives `[1, 4, 7, 8, 9]`. The value 7 is final, and the ranges `[1, 4]` and `[8, 9]` remain.

Two more choices keep the cost low:

- A random pivot position means that no fixed input is slow on purpose.
- The code sorts the smaller side first and stores the larger side for later. The active range at least halves each time a range is stored, so at most $\log_2 n$ ranges wait at any moment.

**Why it is optimal:** A sort that learns only from comparisons follows a binary decision tree. The tree needs a separate leaf for each of the $n!$ input orders of distinct values, so its height is at least $\log_2 n!$. The largest $n/2$ factors of $n!$ are each at least $n/2$, so $\log_2 n! \ge (n/2)\log_2(n/2)$. That is $\Omega(n \log n)$. The average leaf depth of a binary tree with $n!$ leaves is also at least $\log_2 n!$, so the bound also covers the expected cost of a randomized sort on a random order. Quicksort therefore has the best possible growth rate in expectation among comparison sorts. A sort that uses digits or counts is outside this model.

**Complexity:**

- **Expected time:** It is $O(n \log n)$ for every input. For distinct values, the items of rank $i < j$ meet only if one of them is the first pivot chosen among the ranks $i$ to $j$. That event has probability $2/(j-i+1)$. The sum over all pairs is about $2n \ln n$, or $1.39\, n \log_2 n$ pairs. The three-way code spends one or two tests on each pair.
- **Worst-case time:** It is $O(n^2)$, when almost every random pivot lands near an end of its range. This is very unlikely for large $n$. Variant 3 removes the case.
- **Repeated values:** With $d$ distinct values, each value is a pivot at most once, so each item is scanned at most $d$ times. The time is then $O(nd)$ even in the worst case. An array of equal values takes one pass.
- **Extra memory:** It is $O(\log n)$ in the worst case for the pending ranges. The copying version adds $O(n)$ for the copy.

**Variants:**

1. **Sort a range:** `quicksort_range` is the same code with checked bounds. Python reads index $-1$ as the last item, so a negative `lo` must raise an error. The other two base functions call this one.
2. **Two-way partition:** `quicksort_hoare` moves two pointers toward each other and swaps each misplaced pair. It does fewer swaps than the three-way version when most values are distinct. The pivot moves to `lo` first, and the split is `lo..j` and `j+1..hi`. That pairing guarantees `j < hi`, so both sides are non-empty. Both pointers stop on values equal to the pivot, so an array of equal values splits near the middle and takes $O(n \log n)$ time.
3. **Worst-case guarantee:** `introsort` gives each range a budget of about $2\log_2 n$ partition rounds. A range that spends its budget goes to heap sort, which takes $O(m \log m)$ time on $m$ items. All partition rounds together cost $O(n \log n)$, and the heap sort ranges do not overlap, so the total is $O(n \log n)$ on every input. Ranges of at most 16 items use insertion sort. The tests build a slow input with an adversary that picks values during the sort, and the budget holds against it.
4. **Stable sort by key:** `quicksort_stable` copies records into smaller, equal and larger buckets in one left-to-right pass. Each bucket keeps the input order, so ties keep it too. For descending order, the code swaps the smaller and larger buckets and does not reverse the output, because a reversal would also reverse the ties. It uses $O(n)$ extra memory.

**Follow-ups:**

1. **Pivot choice and slow inputs:** I pick a random position. A first or last pivot takes $\Theta(n^2)$ time on sorted input, and sorted input is common in practice. A median of three fixes that case, but a crafted input can still make it quadratic. A random choice moves the risk from the input to the random numbers.
2. **Many equal values:** A one-pointer partition that sends all equal values to one side takes $\Theta(n^2)$ time on an array of equal values, even with a random pivot. The three-way partition removes the whole equal block in one pass. The Hoare partition avoids the problem by stopping on equal values.
3. **Recursion depth:** Plain recursion can reach depth $n$ on bad pivots, and Python stops at 1000 frames by default. I recurse only into the smaller side and loop on the larger side, which limits the depth to $\log_2 n$. My code does the same with an explicit list of ranges.
4. **Stability:** The in-place version is not stable, because a long swap can carry one item past an equal item. There are two simple repairs. I can use the bucket version with $O(n)$ memory, or I can sort pairs of value and original index, which makes every key distinct.
5. **Merge sort or heap sort:** I choose merge sort when I need stability with a worst-case bound, when the data is a linked list, or when the data sits on disk. I choose heap sort when I need $O(1)$ extra memory and a worst-case bound. Quicksort scans memory in order and has short inner loops, so it is often faster on arrays in memory.
6. **The k-th smallest value:** I partition once and continue only into the side that holds position $k$. If $k$ falls in the equal block, I stop. This is quickselect. The expected work shrinks geometrically, so it takes expected $O(n)$ time.
7. **Several cores:** The two sides are independent after a partition, so I can sort them as separate tasks and stop splitting below a size limit. The first partition still reads all $n$ items on one core, and that limits the speedup. A sample sort fixes this. It picks several pivots from a sample, lets each worker split its own block into buckets, and then sorts the buckets in parallel. In CPython I would use processes, because the default build runs only one thread of Python code at a time.
8. **Speed in practice:** I would use insertion sort for short ranges, choose the pivot as a median of a few samples, and use a two-way partition when values are mostly distinct. I would measure each change on real data. In production Python I would call the built-in sort, which is stable and has a worst-case $O(n \log n)$ bound.

**Pitfalls:**

- Do not advance `scan` after a swap with the right end. The value that arrives is unread.
- The loop condition is `scan <= last_unread`. A strict comparison leaves one item unread.
- In the Hoare version, do not mix the split `lo..j`, `j+1..hi` with a pivot taken from `hi`. The left side can then be the whole range, and the sort does not end.
- Do not choose the first or last item as the pivot without a reason. Sorted input makes that choice quadratic.
- Do not put equal values on one side only. Test an array in which every value is the same.
- Store the larger side, and continue with the smaller side. The opposite order can leave about $n$ ranges waiting.
- A NaN is neither smaller nor larger than any number, so it breaks the order. The code rejects it before it moves anything.

**How to say it in the interview:**

1. "I will sort in place. I will also assume that the input can be sorted already and can have many equal values, unless you tell me otherwise."
2. "The idea is to pick a pivot and split the range into smaller, equal and larger. The equal block is then final, and I sort the two sides independently."
3. "I write the partition first. I keep three pointers, and I will state what each region holds before I write the loop."
4. "I pick the pivot at random, so no fixed input is slow on purpose. I handle the smaller side first, so the stack stays at $\log_2 n$."
5. "Expected time is $O(n \log n)$, the worst case is $O(n^2)$, and extra memory is $O(\log n)$. If you need a guarantee, I can add a round budget and fall back to heap sort."
6. "I will trace a mixed case, an array of equal values, a sorted array, and the empty array."
