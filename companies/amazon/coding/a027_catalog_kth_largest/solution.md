# a027 solution: Catalog top-K and kth-largest selection

**Clarifying questions:**

1. Is the rank by value, by value over a live stream, or by frequency? The source says to settle this first.
2. Do equal values take separate ranks? I assume yes, so the second largest of `45, 45, 30` is 45.
3. Can `k` be larger than the number of values? I raise an error for a batch and return `None` for a stream.
4. Do you want the value alone or the products too? A list of products needs a tie rule.
5. May I reorder the input, and does it fit in memory? The answer decides which memory improvement is allowed.

**Brute force:** Sort all the values in falling order and return the one at index `k - 1`. This takes $O(n \log n)$ time and keeps $O(n)$ values for the sorted copy. It is `kth_largest_baseline`. It does more work than needed, because it also orders values that cannot be the answer.

**Optimal approach:** Read the values once and keep a min-heap of the `k` largest values so far. The smallest of those `k` values is at the root.

The key insight is that a value can be thrown away once `k` other values are at least as large. Later values can only push it further down, so it cannot matter again. When a new value arrives, there are two cases:

- The new value is at most the root. The heap already has `k` values that are at least as large, so ignore the new value.
- The new value is larger than the root. Replace the root with it, because the old root now has `k` values at least as large.

The heap therefore holds the `k` largest values after every step, and its root is the `k`th largest. The full input is not stored.

Here is the run for `[12, 45, 7, 45, 30]` with `k = 3`:

| Value | Heap contents in sorted order | Action |
|---|---|---|
| 12 | 12 | add |
| 45 | 12, 45 | add |
| 7 | 7, 12, 45 | add |
| 45 | 12, 45, 45 | replace 7 |
| 30 | 30, 45, 45 | replace 12 |

The root is 30, which is the answer.

**Why it is optimal:** The heap is the best fit when the values arrive once, but it is not the fastest offline method. Three facts support this.

- **Time, offline:** Take an input whose values are all different. If an algorithm skips one value, the answer depends on whether that value is very large or very small, so the algorithm cannot be right in both cases. It must read all $n$ values, and $\Omega(n)$ is a lower bound. Quickselect (`kth_largest_in_place`) meets it on average, and the heap is above it by a factor of at most $\log k$.
- **Time, streaming:** The $O(\log k)$ update cannot be improved in general if the code only compares values. Suppose that we add $k$ values and then $k - 1$ copies of infinity. The answers come out as the $k$ values in rising order, so the stream has sorted them. Sorting by comparisons needs $\Omega(k \log k)$ of them, and comparing with infinity gives no new information. These $2k - 1$ updates therefore cost $\Omega(\log k)$ each on average.
- **Memory, one pass:** Suppose that at least $k$ values have been read and the length of the stream is unknown. For any rank $j \le k$, adding $k - j$ copies of infinity makes the $j$th-largest value so far the answer. The stored state must therefore determine all $k$ largest values. An exact one-pass method cannot drop any of them.

**Complexity:** Here $n$ is the number of values and $u$ is the number of distinct values.

| Function | Time | Extra memory |
|---|---|---|
| `kth_largest_baseline` | $O(n \log n)$ | $O(n)$ |
| `kth_largest` | $O(n \log k)$ | $O(k)$ |
| `KthLargestStream` | $O(\log k)$ per `add`, $O(1)$ per `current` | $O(k)$ |
| `top_k_frequent` | $O(n + u \log k)$ on average | $O(u)$ |
| `kth_largest_distinct` | $O(n \log k)$ on average | $O(k)$ |
| `top_k_products` | $O(n \log k)$ | $O(k)$ |
| `kth_largest_in_place` | $O(n)$ on average, $O(n^2)$ worst case | $O(1)$ |
| `kth_largest_reread` | $O(n \log R)$ for a value range of width $R$ | $O(1)$ values |

The words "on average" cover hashing for the two functions that use it. For `kth_largest_in_place` they cover the random pivot.

**Variants:**

1. **Offline rank by value:** Use the heap when $k$ is small or the input is an iterator. Use quickselect when the list is in memory and may be reordered.
2. **Stream:** `KthLargestStream` holds the same heap in an object. `kth_largest` simply feeds the whole input to it, so the move from the array version to the `add` version is small. The answer is `None` until the heap has `k` values.
3. **Rank by frequency:** Count each distinct value, then keep a min-heap of `k` entries keyed by count. A position number sits between the count and the value, so tied values are not compared. Entry a012 adds a bucket version that takes $O(n)$ time on average.
4. **Rank among distinct values:** Keep a set with the same members as the heap, and skip a value that is already in the set. A value that left the heap can appear again. It is then below the root, so the size check rejects it and the set does not need to remember it.
5. **Return the products:** The ranking key is `(-score, product_id)`, so the smallest key is the best product. `heapq.nsmallest` keeps at most `k` keys at a time and returns them in order. In an interview, offer to write that heap by hand.

**Follow-ups:**

1. **Heap:** "Sorting orders everything, but I need only one rank. A min-heap of size `k` cuts the time from $O(n \log n)$ to $O(n \log k)$ and the memory from $O(n)$ to $O(k)$. It has to be a min-heap, because the value I may need to drop is the smallest one I kept. A max-heap of all the values also works, in $O(n + k \log n)$ time, but it stores the full input."
2. **Streaming:** "I keep the heap between calls. Each `add` costs $O(\log k)$ at most, and reading the answer costs $O(1)$. If fewer than `k` values have arrived, I return `None`. If `k` can grow later, this design fails, because it has already dropped values that the new rank may need."
3. **Memory:** "The answer depends on how I may read the data.
   - For one pass, `k` values are needed, by the argument above. If there are many duplicates, I can store each value once with a count, which needs at most $\min(k, u)$ entries.
   - For a list that I may reorder, quickselect uses constant extra memory. I split the list around a random pivot into larger, equal and smaller parts, and I continue only in the part that holds index `k - 1`. The equal part stops many duplicates from making it slow.
   - For integers on disk, I search over the answer. I guess a value, count how many values are at least that large in one pass, and halve the range. Each pass keeps only a few numbers. For 64-bit integers this is at most 65 passes, counting the first one that finds the minimum and maximum.
   - For the frequency version, exact counts need $O(u)$ entries. If an approximate answer is fine, a Misra-Gries or Space-Saving summary uses a fixed number of counters. Entry a012 covers Space-Saving."
4. **Many machines:** "Each machine sends its own `k` largest values, or all of its values if it has fewer. A value outside its machine's top `k` already has `k` values at least as large there, so it is not needed. The coordinator merges $m$ lists and sends or keeps at most $mk$ values. This does not work for frequency, because a value can be common overall and still miss every local top `k`. For frequency, I would first partition by a hash of the value so that each value is counted on one machine."
5. **Changes and removals:** "The heap has dropped values below the top `k`. If a top product leaves, the next one is needed and it is gone. I would keep every product in a balanced search tree ordered by score, with subtree sizes. Updates and rank queries then cost $O(\log n)$, and the memory grows to $O(n)$. If `k` is fixed, two heaps also work. One holds the top `k`, the other holds the rest, and stale entries are skipped when they reach a root."

**Pitfalls:**

- Using a max-heap of size `k` puts the largest value at the root, and you then cannot find the one to drop.
- Python lists accept index `-1`. With `k = 0`, the sort version would read `ordered[-1]` and return the minimum without an error, so check `k` first.
- Testing `if not answer` for "no answer yet" is wrong when the answer is 0. Compare with `None`.
- A quickselect with two parts takes $O(n^2)$ time on a list of equal values. Use three parts.
- After you swap a small value to the end, do not move the scan index, because the value that came back has not been checked.
- In the search over the answer, the middle must round up. If it rounds down, the loop does not end when `low` and `high` are neighbors.
- NaN compares as false with everything, so it would damage the heap order without an error.

**How to say it in the interview:**

1. "Before I code, do you want the `k`th largest by value, the same over a stream, or the most frequent values? I will also assume that duplicates take separate ranks."
2. "The simple version sorts and takes $O(n \log n)$ time and $O(n)$ memory. That is my baseline."
3. "I only need the best `k` values. I will keep them in a min-heap, and the root is both the answer and the next value to drop."
4. Write the code, starting with the check on `k`. Say why a value that equals the root can be ignored.
5. Trace `[12, 45, 7, 45, 30]` with `k = 3` by hand, since the interview editor may not run code. Then check `k = 1`, `k = n` and all-equal values.
6. "Time is $O(n \log k)$ and I keep `k` values. The same heap handles a stream. If I may reorder the list, quickselect gives $O(n)$ on average with constant extra memory."

**Note on the source:** The source shows no examples, so there is nothing to dispute there. Its stated costs agree with the table above: $O(n \log k)$ time and $O(k)$ memory for the rank by value, and $O(n + u \log k)$ time with $O(u)$ counts for the frequency version.
