# g126 solution

Here $n$ is the number of values so far, and $U$ is the number of ints in the bounded range.

**Clarifying questions:**

- For an even count, do you want the average of the two middle values as a float?
- What should a query do before any value arrives?
- Are the values ints or floats, and do duplicates count separately?
- Is anything known about the range of the values? This question opens the door to the first follow-up.
- Will you only ask for the median, or for other positions too?

**Brute force:** Keep all values in a list and sort a copy for each query. An add takes $O(1)$ amortized time and a query takes $O(n \log n)$. A list that stays sorted is better. Binary search finds the place in $O(\log n)$, but the list must shift its items, so an add takes $O(n)$.

**Optimal approach:** The median depends only on the values next to the middle, so we never need the full order. We need the largest value of the lower half and the smallest value of the upper half. A heap gives quick access to one extreme, so use two heaps.

- `lower` is a max-heap with the lower half.
- `upper` is a min-heap with the upper half.

Two facts hold after every add. Every value in `lower` is at most every value in `upper`. The size of `lower` equals the size of `upper`, or is larger by one.

1. **The sizes are equal:** `lower` must grow. Push the new value into `upper`, pop the smallest value there, and push that into `lower`.
2. **`lower` is larger by one:** `upper` must grow. Push the new value into `lower`, pop the largest value there, and push that into `upper`.

In case 1, the popped value is the smallest among the upper half and the new value, so it is at most everything left in `upper`. The order fact therefore still holds. Case 2 is the mirror image.

An odd count returns the top of `lower`. An even count returns the average of both tops.

Here is the dry run for the first example. It covers two odd and two even lengths.

| Add | Case | `lower` | `upper` | Median |
|---|---|---|---|---|
| 5 | 1 | 5 | empty | 5.0 |
| 2 | 2 | 2 | 5 | 3.5 |
| 10 | 1 | 2, 5 | 10 | 5.0 |
| 4 | 2 | 2, 4 | 5, 10 | 4.5 |

**Why it is optimal:** Consider structures that learn about values only by comparing them. Such a structure can sort $n$ values.

1. Add the $n$ values, and then add $n - 1$ copies of a number smaller than all of them. There are now $2n - 1$ values, so the median is the value at position $n$. That is the smallest of the original values.
2. Add two copies of a number larger than all of them. The median moves up by one position to the next original value.
3. Repeat step 2 until all $n$ values have come out in order.

This uses $4n - 3$ adds and $n$ queries. Sorting by comparisons needs $\Omega(n \log n)$ comparisons in the worst case. Adds and queries therefore cannot both take $o(\log n)$ amortized comparisons. The heaps meet this limit with $O(\log n)$ adds and $O(1)$ queries. The test `test_medians_can_sort` runs these steps. For the k-th smallest the argument is shorter, because $n$ adds followed by the queries 1 to $n$ sort the values directly.

**Complexity:**

| Class | Add | Query | Space |
|---|---|---|---|
| `MedianStream` | $O(\log n)$ | $O(1)$ | $O(n)$ |
| `BoundedMedianStream` | $O(1)$ | $O(U)$ | $O(U)$ |
| `KthSmallestStream` | $O(\log n)$ expected | $O(\log n)$ expected | $O(n)$ |
| `BoundedKthStream` | $O(\log U)$ | $O(\log U)$ | $O(U)$ |

The two bounded classes also need $O(U)$ time to create their counters. `answer_kth_calls` takes $O(c \log c)$ expected time and $O(c)$ space for $c$ calls.

**Variants:**

1. **The plan is known in advance:** Collect all values that will ever be added, remove duplicates and sort them. The position of a value in this list replaces the value, which is called coordinate compression. The positions form a small known range, so the Fenwick tree of follow-up 2 works for any numbers, and this includes floats. Binary search turns each added value into its position.

**Follow-ups:**

1. **A very small range:** Keep one counter for each possible value. Memory no longer grows with $n$. This does not break the lower bound, because using a value as an array index is not a comparison.

   ```text
   add(x):            amount[x - low] += 1;  total += 1
   kth_smallest(k):   for each value v from low to high:
                          if k <= amount[v - low]: return v
                          k -= amount[v - low]
   median():          average of kth_smallest((total + 1) // 2)
                             and kth_smallest(total // 2 + 1)
   ```

   An add takes $O(1)$ and a query scans up to $U$ counters. For grades from 0 to 100, one scan reads at most 101 counters, however long the stream is, and the median needs at most two scans. If queries are much more common than adds, you can also store the current middle position and move it by a step after each add.
2. **The k-th smallest for any k:** The two heaps are tied to one fixed split of the data. The value at another position can be deep inside a heap, and a heap has no quick way to find it. We need a structure that can count how many values are smaller.
   - **Any numbers:** Use a balanced search tree where each node stores the size of its subtree. At a node, compare $k$ with the size of the left subtree, and then go left, stop, or go right with a smaller $k$. Python has no such tree, so `KthSmallestStream` uses a treap. Each node gets a random priority, and no node has a higher priority than its parent. The expected depth is $O(\log n)$ for every order of arrival.
   - **A known range:** Put a Fenwick tree over the counters. An add changes $O(\log U)$ sums. A query walks down in powers of two and skips a block only when it holds fewer than $k$ values. This is better than the scan when $U$ is large.
   - **A fixed k:** If $k$ never changes, keep a max-heap with the $k$ smallest values. An add takes $O(\log k)$, and the answer is the top once $k$ values have arrived. For a fixed percentile, such as the 90th, the two heaps still work with a different size rule.
   - **In other languages:** C++ has an order-statistic tree in the GNU policy-based library, but it is not in the standard library. Java's `TreeMap` cannot count smaller keys quickly, so a Fenwick tree is the usual choice there.
3. **Only the latest $w$ numbers:** Every add now also removes an old value, so keep the latest $w$ values in a queue as well. The treap would need a delete by value in $O(\log w)$ expected time, which the code does not include. With counters, a removal decreases one counter. Two heaps can work with lazy deletion, where an expired value is marked and thrown away when it reaches the top.
4. **Too long for memory:** With a small range, the counters already solve this exactly. Without one, the sorting steps above show that an exact structure must keep enough data to give back every value. I would then offer an approximate answer from a quantile sketch. KLL is one example, and it bounds the error in rank with high probability. Sketches from several machines can be merged, but the median of several medians is in general not the global median.

**Pitfalls:**

- **Signs:** The basic `heapq` functions give a min-heap, so the lower half stores negated values. Negate again on every read.
- **Pushing straight into the smaller heap:** Add 5 and then 2. If 2 goes directly into `upper`, the halves are crossed. Pass the value through the other heap.
- **Integer division:** With `//`, the median of -3 and -8 becomes -6, and the right answer is -5.5.
- **Overflow:** In languages with fixed-size ints, the sum of the two tops can overflow. Convert to a wider type first.
- **Negative index:** With counters, a value just below `low` gives index -1, and Python silently changes the last counter.
- **`<=` in the Fenwick search:** Skip a block only when it holds fewer than $k$ values. With `<=`, the search passes the value it is looking for.
- **A plain search tree:** Sorted input turns an unbalanced tree into a list, and each add then takes $O(n)$.

**How to say it in the interview:**

1. "An even count averages the two middle values, and I will raise an error on an empty stream."
2. "Sorting on each query wastes work, because I only need the values around the middle."
3. "A max-heap holds the smaller values, and a min-heap holds the larger ones. The first heap has the same size or one more."
4. "Each new value passes through one heap, and one value crosses over. An add is $\log n$, a query is constant, and the space is linear. I will trace 5, 2, 10, 4."
5. "With a tiny range, I replace the heaps with one counter per value. Adds are constant, and a query scans the range."
6. "For any k, the fixed split of the heaps is no longer enough. I would use a balanced tree with subtree sizes, or a Fenwick tree if the range is known."
