# p032 solution: K closest value pairs in a sorted array

**Clarifying questions:**

- May one element appear in several returned pairs? I assume yes, which the source calls the common reading.
- Can values repeat? I assume yes, and I count pairs by position.
- How are ties ordered? I use smaller `i` and then smaller `j`.
- Do you want values or positions? The example shows values.
- What if fewer than `k` pairs exist? I return all of them.
- Are the numbers integers, and how large are `n` and `k`? The base solution works for integers and for finite floats, but not for floats mixed with integers that are too large for a float.

**Brute force:** List all $n(n-1)/2$ pairs, sort them by (distance, $i$, $j$), and keep the first $k$. This takes $O(n^2 \log n)$ time and $O(n^2)$ space. It is short and clearly correct, so the tests use it as the independent check.

**Optimal approach:** Fix the left position $i$ and look at the pairs $(i, i+1), (i, i+2), \dots$ in that order. The array is sorted, so their distances never decrease. The pairs therefore form $n - 1$ rows, and each row is already sorted by (distance, $i$, $j$). The task becomes reading the first $k$ items of a merge of sorted rows.

1. Put the first pair of every row into a min-heap as `(distance, i, j)`.
2. Take the smallest entry and output its values.
3. Replace it with the next pair of the same row, `(i, j + 1)`, if that pair exists.
4. Stop after $k$ outputs, or when the heap is empty.

The key insight is that a pair cannot be the next answer before the pair to its left in the same row has been used. So one candidate per row is enough. The heap holds the first unused pair of each row, and the smallest of those is the smallest unused pair overall. Tuples compare by distance, then `i`, then `j`, which is exactly the required tie rule.

For `[1, 2, 4, 7, 11, 16]`, the heap starts with the distances 1, 2, 3, 4 and 5. It gives `(1, 2)` and adds `(1, 4)` with distance 3. Then it gives `(2, 4)`. With `k = 2`, the work ends there.

**Why it is optimal:** Two arguments cover the case $k \le n - 1$ for general numbers in the comparison (decision tree) model.

- **The $n$ term:** Every number must be read. Suppose an algorithm never reads one inner number of a strictly increasing array. That number could lie very close to its left neighbor or very close to its right neighbor, and the closest pair differs between the two cases. The algorithm cannot tell them apart, even for $k = 1$. So $\Omega(n)$ time is needed.
- **The $k \log n$ term:** Take arrays whose neighbor gaps are all different and lie between 1 and 2. Any pair that is not a neighbor pair has a distance above 2, so the answer is the $k$ smallest gaps in sorted order. The gaps can appear in any order, so there are $(n-1)!/(n-1-k)!$ possible answers. A decision tree needs at least the base-2 logarithm of that many steps, which is $\Omega(k \log n)$ for $2 \le k \le n - 1$.

The two bounds together match $O(n + k \log n)$. The argument uses the required output order, and it does not cover $k > n - 1$. I would not claim optimality there.

**Complexity:** Building the heap with `heapify` takes $O(n)$ time. Each of the $k$ outputs costs one heap operation, which takes $O(\log n)$ time. The total is $O(n + k \log n)$ time and $O(n)$ extra space, plus $O(k)$ for the output. The source states this cost in one place and $O((n + k) \log n)$ in another. The second figure is what $n - 1$ separate pushes would guarantee, and it is a looser bound for `heapify`.

**Variants:**

1. **Neighbors only:** `k_closest_adjacent_pairs` picks the $k$ smallest of $n - 1$ gaps with `heapq.nsmallest`. It takes $O(n \log k)$ time and $O(k)$ extra space.
2. **No shared position, smallest total:** `disjoint_pairs_min_total` is a dynamic program.
   - **Neighbors are enough:** Take the $2k$ positions of any valid choice, in sorted order, and pair them first with second, third with fourth, and so on. An odd number of chosen positions lies to the left of each gap inside such a pair, so every full pairing must cover that gap at least once. The new pairing covers it exactly once and covers no gap between two pairs, so its total is not larger. Next, move the right end of each pair to the position just after its left end. That position was unused or was already the right end, and no distance grows.
   - **Recurrence:** Let $T(c, p)$ be the smallest total for $c$ pairs among the first $p$ numbers. Then $T(c, p) = \min(T(c, p-1),\; T(c-1, p-2) + a_{p-1} - a_{p-2})$, with positions counted from 0. The last number is either unused or paired with its left neighbor.
   - **Cost:** The time is $O(nk)$. The totals need two rows, and the one-byte marks used to rebuild the pairs need $O(nk)$ space.
   - **Faster version:** A greedy method with undo takes $O(n + k \log n)$ time. It takes the smallest gap $x$ with neighbor gaps $l$ and $r$, and replaces all three with one entry of cost $l + r - x$. Taking that entry later undoes the first choice. I would describe it only after the dynamic program works, and this bank does not include code for it.
3. **No shared position, closest first:** `disjoint_pairs_closest_first` keeps the unused positions in a linked list. The closest unused pair is always a pair of neighbors in that list. After a pair is taken, its two outer neighbors become neighbors, and their distance goes into the heap. Entries with a used position are skipped when they surface. Each step makes at most two entries stale and adds at most one, so the time is $O(n + k \log n)$ and the space is $O(n)$. On `[0, 3, 5, 8]` this gives a total of 10, while the best total is 6. The two goals are different problems.
4. **Only the k-th distance:** `kth_smallest_distance` searches over the answer. For a limit $d$, two pointers count the pairs with distance at most $d$ in $O(n)$ time. The count never falls as $d$ grows, so binary search finds the smallest $d$ whose count reaches $k$. That $d$ is a real distance, because the count rises exactly there. The time is $O(n \log W)$ with $W$ as the largest value minus the smallest, and the extra space is $O(1)$. The cost does not depend on $k$.

**Follow-ups:**

1. **Cost, and k near the number of pairs:** The cost is $O(n + k \log n)$ time and $O(n)$ space. When $k$ is close to $n(n-1)/2$, this becomes $O(n^2 \log n)$, the same as the brute force. Then I would list all pairs and call the built-in sort, because the code is simpler. I would also expect it to run faster, and I would measure that. The heap still has an advantage in memory if the caller reads the output as a stream.
2. **Large n and small k:** Only $\min(k, n - 1)$ rows matter. Suppose the first pair of a row is not among the $k$ smallest first pairs. Then at least $k$ other pairs come before it, so nothing in that row can be in the answer. I scan the gaps once with `heapq.nsmallest(k, ...)` and start the heap with those rows. The time is $O((n + k) \log k)$ for $2 \le k \le n - 1$, and the extra space is $O(k)$.
3. **One more pair at a time:** I turn the function into a generator that yields where it now appends. The heap is the saved state. The setup costs $O(n)$, and each further pair costs $O(\log n)$. The caller must not change the array between requests.
4. **Input that is not sorted:** I sort first, which adds $O(n \log n)$ time. I ask whether ties should use the original positions. If so, sorting `(value, original index)` keeps the positions, but the row order no longer gives that tie rule. I would then collect every pair up to the $k$-th distance and order the pairs with equal distances separately.
5. **Each value pair once:** I remove repeated values and count how often each value occurred. Every value that occurs at least twice gives one pair `(v, v)` with distance 0, and those pairs come first. Then I run the same heap on the distinct values for the remaining places.
6. **Testing:** I compare the result with the brute force on random sorted arrays. A small value range produces many ties and duplicates. I add `k = 0`, fewer than two numbers, `k` equal to the number of pairs, `k` above it, negative numbers and unsorted input.

**Pitfalls:**

- Looking only at neighbor pairs is wrong in the base problem. For the sample with `k = 5`, the pair `(1, 4)` belongs in the answer.
- Pushing both `(i, j + 1)` and `(i + 1, j)` creates the same pair twice unless you track visited pairs. One row per left position avoids this.
- Leaving `i` and `j` out of the heap key makes the tie order depend on luck.
- The next distance in a row is `nums[j + 1] - nums[i]`. It is easy to write `nums[j + 1] - nums[j]` by mistake.
- The heap approach for shared positions does not solve the version without shared positions, even with a "used" check, if the goal is the smallest total.
- In a language with fixed-size integers, `nums[j] - nums[i]` can overflow. Python integers do not overflow.
- With floats, a computed distance is rounded, so two distances that differ on paper can tie. A difference or a total of very large floats can also overflow to infinity, and then the values that overflow all count as equal.

**How to say it in the interview:**

1. "First I will settle the contract. Elements can be reused, duplicates count by position, ties go by left and then right position, and I return everything if `k` is too large."
2. "The brute force lists all pairs and sorts them in $O(n^2 \log n)$ time. It does not use the fact that the input is sorted."
3. "For a fixed left element, the distance only grows as the right element moves right. So I have $n - 1$ sorted rows, and I need the first `k` items of their merge."
4. "I keep one candidate per row in a min-heap. I pop the smallest and push the next pair from the same row." Then I write the code and trace the sample with `k = 2`.
5. "Building the heap is $O(n)$ and each output is $O(\log n)$, so the total is $O(n + k \log n)$ time with $O(n)$ extra space."
6. "I would test duplicates, `k = 0`, one element, and `k` above the pair count. If elements cannot be reused, it is a different problem, and I would first ask which goal you want."
