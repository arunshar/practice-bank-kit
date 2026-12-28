# m006 solution: Kth largest element of an unsorted array

**Clarifying questions:**

- Do equal values take separate positions? I assume yes, so the second largest of `[9, 9, 7]` is 9.
- Are heaps and library sorting allowed? One reported phone screen banned heaps from the start, so ask before you code.
- May I reorder the input list? If not, I copy it, and that costs $O(n)$ extra memory.
- What should happen when the list is empty or when `k` is out of range? I raise `ValueError`.
- Does the data arrive all at once or as a stream? A stream changes the best answer.

**Brute force:** Sort the list from largest to smallest and return index $k - 1$. This takes $O(n \log n)$ time and $O(n)$ memory for the copy. It also orders values that the question never asks about.

**Optimal approach:** I use quickselect, which is quicksort that keeps only one side.

1. Pick a random pivot value in the current range.
2. Split the range into three zones: values larger than the pivot, values equal to it, and values smaller than it.
3. The answer belongs at index $k - 1$ in descending order. If that index is in the equal zone, return the pivot.
4. Otherwise keep only the zone that holds the index, and repeat.

The key insight is that one partition puts the pivot at its final sorted position. We then know which zone holds the answer, and we never need to order the other zones. The equal zone handles duplicates, because a list with one repeated value finishes after one partition.

The heap solution is the simpler alternative. It keeps a min-heap with the $k$ largest values seen so far, and the root of that heap is the answer.

**Why it is optimal:** Any correct algorithm must read all $n$ values. Suppose it skips one value $x$, and suppose the other values are all different. If $x$ is larger than all of them, the answer is the $(k-1)$-th largest of the others, or $x$ itself when $k = 1$. If $x$ is smaller than all of them, the answer is the $k$-th largest of the others, or $x$ itself when $k = n$. These two answers differ, so an algorithm that skipped $x$ is wrong in one of the two cases. The lower bound is therefore $\Omega(n)$, and quickselect matches it in expectation.

The expected time is linear for this reason. A random pivot falls in the middle half of the sorted range with probability of about $1/2$, and then at most about $3/4$ of the range survives. We expect about two tries for each such cut. The expected work is at most about $2n(1 + 3/4 + (3/4)^2 + \dots) = 8n$ steps. This holds for every input order, because the randomness comes from the code.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `kth_largest_in_place` (quickselect) | $O(n)$ expected, $O(n^2)$ worst | $O(1)$ |
| `kth_largest` (quickselect on a copy) | $O(n)$ expected, $O(n^2)$ worst | $O(n)$ |
| `kth_largest_one_pass` (min-heap) | $O(n \log k)$ worst | $O(k)$ |
| `kth_largest_guaranteed` (median of medians) | $O(n)$ worst | $O(n)$ |
| `KthLargestStream.add` | $O(\log k)$ worst | $O(k)$ in total |

**Variants:**

- **Heaps are banned:** Use `kth_largest_in_place`. It needs no library structure and no recursion.
- **K-th smallest:** Position $k$ from the bottom is position $n - k + 1$ from the top, so `kth_smallest` calls the same code. Check `k` before you convert it, because the conversion can turn a bad `k` into a different number.
- **Duplicates:** Remove duplicates with a set, then select. `k` must now be at most the number of different values.
- **Stream:** `KthLargestStream` keeps the min-heap between calls. Once the heap holds $k$ values, a new value that is not larger than the root cannot change the answer, so the method skips it.
- **One read of the input:** The same heap works on a generator, because it never looks back at a value that it dropped.

**Follow-ups:**

1. **Support online insertion:** Keep a min-heap of size $k$. Each insertion takes $O(\log k)$ time, and the current answer is the root. This works because a dropped value has $k$ values at least as large ahead of it, and insertions only add more. Deletions break this argument, because a dropped value can become relevant again. For deletions, or for a `k` that changes per query, I would use a balanced tree that stores subtree sizes. It answers each query in $O(\log n)$ time.
2. **Pivot strategy, worst case and expected case:**
   - A fixed pivot, such as the last element, takes $O(n^2)$ time for the maximum of a list sorted in descending order when we partition in descending order. Each round then removes one value, and $n + (n-1) + \dots + 1$ is quadratic.
   - A random pivot keeps the $O(n^2)$ worst case, but no fixed input order triggers it reliably. The expected time is $O(n)$.
   - Lomuto and Hoare are partition schemes, and random is a way to choose the pivot, so you can combine them. Lomuto uses one forward scan and is the easiest to write. Its two-zone form becomes quadratic when all values are equal, even with a random pivot.
   - Hoare moves two pointers toward each other and usually swaps less. It stops on equal values, so it splits a constant list evenly. Its returned index is only a boundary, so the pivot may not be at its final position. Many bugs come from that detail.
   - I write the three-way version. It is about as short as Lomuto, and it handles duplicates directly.
   - `kth_largest_guaranteed` uses median of medians. It takes the median of each group of five and then uses the median of those medians as the pivot. About $3n/10$ values are on each side of that pivot or equal to it, so $T(n) \le T(n/5) + T(7n/10) + cn$ up to small constants. Since $1/5 + 7/10 < 1$, the total is $O(n)$ in the worst case. Its constant is larger, so it is rarely the first choice in practice.
3. **Which one in production:** I use the heap for a stream, for a small $k$, or when the input must stay unchanged and memory is tight. I use quickselect for one query on data that is already in memory and may be reordered. If many queries hit the same fixed data, I sort once and then index.
4. **Data on many machines:** Each machine sends its own $k$ largest values, and a coordinator selects among them. Every value in the global top $k$ is also in the top $k$ of its machine, so nothing is lost. When $k$ is huge, the coordinator can broadcast a pivot and sum the counts from each machine, which is quickselect over the network.

**Pitfalls:**

- Zero and negative `k` need a check. In Python, `sorted_list[k - 1]` with `k = 0` silently returns the last element.
- The target index is $k - 1$ in descending order and $n - k$ in ascending order. Pick one order and keep it for the whole solution.
- After you swap a value in from the right, do not move the scan pointer. That value has not been read yet.
- The scan loop must run while `scan <= last_equal`. With `<`, one value is never classified.
- Use a loop for quickselect. A recursive version can pass Python's default limit of 1000 frames when the pivots are bad.
- The heap must be a min-heap of the largest values. A max-heap of all values also works, but it stores $n$ values.
- In the stream version, the heap can hold fewer than $k$ values at the start. Its root is not the answer yet.

**How to say it in the interview:**

1. "I will count duplicates as separate positions, and I will raise an error for an empty list or a bad k. Are heaps allowed, and may I reorder the list?"
2. "Sorting gives $O(n \log n)$. A min-heap of size k gives $O(n \log k)$ and also handles a stream."
3. "For one query in memory I prefer quickselect. One partition tells me which side holds the answer, so I drop the other side."
4. "I pick the pivot at random and split into larger, equal and smaller zones. The equal zone keeps repeated values from making it quadratic."
5. Write the loop, state the invariant for the three zones, and trace `[7, 2, 9, 4, 9, 1]` with `k = 3` by hand.
6. "The expected time is $O(n)$ and the worst case is $O(n^2)$. Median of medians removes that worst case at the price of a larger constant."

**Practice plan:** The source suggests writing the heap version and the quickselect version from memory, with less than 8 minutes for each. It pairs LeetCode 215, which is this problem, with LeetCode 703, which is the stream variant. If heaps are banned, only quickselect was accepted, so the partition code needs the most practice.

**Notes on the source:** The source shows no examples, so there was none to check against the code. The two sources agree on the problem. The four variants and the two follow-ups that question.md credits to the source come from the fuller one.
