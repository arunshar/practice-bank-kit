# a071: solution

Here $N$ is the total number of input values, $D$ is the number of distinct values, and $k$ is the number of inputs.

**Clarifying questions:**

- Can a value repeat inside one array, or only across arrays? The example has `[1, 2, 2, 5]`, so both happen.
- Can an array be empty, and what do you want back when all three are empty?
- Can I trust that the inputs are sorted, or should I check?
- Is a new output array fine, and may I change the inputs?
- What range do the values have? This matters if I use a sentinel in a language with fixed-size integers.

**Brute force:** Put all values in a set and sort the set. This takes $O(N + D \log D)$ expected time and $O(D)$ extra space. It breaks the rule against sorting again, and it ignores the order that the inputs already have.

**Optimal approach:** The key insight is that the smallest value not yet handled must be at the front of one of the three arrays. Each array is sorted, so nothing behind its front can be smaller.

1. Keep one pointer per array, starting at index 0.
2. Read the three current values. An array that has run out reports infinity.
3. Take the smallest of the three. If it is infinity, every array is finished.
4. Append it only if it differs from the last output value.
5. Move every pointer that shows this value one step forward, and repeat.

The output never decreases, so all copies of a value are handled in a row. Comparing with the last output value is therefore enough to remove every duplicate, and no set is needed.

For the source example, the pointers first show 1, 1 and 2. We output 1 and move `a` and `b`. They now show 2, 3 and 2, so we output 2 and move `a` and `c`. Next they show 2, 3 and 4. The value 2 equals the last output, so we skip it and move `a`. The remaining rounds output 3, 4 and 5.

**Why it is optimal:** Any correct algorithm must read all $N$ values on some inputs. Suppose the inputs hold only even, distinct values, and the algorithm stops without reading one of them, say $v$. Change $v$ to $v + 1$. The arrays are still sorted, and everything the algorithm read is the same, so it gives the same output. The correct output is now different, because it holds $v + 1$ and not $v$. The algorithm is wrong on one of the two inputs. This gives a worst-case bound of $\Omega(N)$, and the three-pointer merge meets it.

**Complexity:**

| Version | Time | Extra space beyond the output |
|---|---|---|
| Set and sort | $O(N + D \log D)$ expected | $O(D)$ |
| Three pointers | $O(N)$ | $O(1)$ |
| Heap for $k$ arrays | $O(k + N \log k)$ | $O(k)$ |

Each round of the three-pointer loop moves at least one pointer, so there are at most $N$ rounds of constant work. The output itself takes $O(D)$ space. The order check adds one more $O(N)$ pass and does not change the bound.

**Variants:**

1. **Sorted linked lists:** `merge_k_linked_lists` keeps the current node of each list in a min-heap. It pops the smallest node, links it after the tail, and pushes the node that followed it. The entry is `(value, list index, node)`, and the index settles ties, so Python never tries to compare two nodes. A dummy node removes the special case for the first link. The time is $O(k + N \log k)$, and the extra space is $O(k)$ because the nodes are reused. The source shows only a title for this variant, so ask whether duplicates stay.

**Follow-ups:**

1. **k arrays:** Three pointers become $k$ pointers. Scanning all of them each round costs $O(Nk)$ in the worst case. A min-heap holds one current value per unfinished array, so the smallest is at the top. Each of the $N$ values enters and leaves the heap once, and each step costs $O(\log k)$. The total is $O(k + N \log k)$ time and $O(k)$ extra space.
   - **Can it be faster?** Not in general, if values may only be compared. Take $k$ arrays of $m = N / k$ values each, with all values distinct. There are $N! / (m!)^k$ ways to interleave them, and each way needs its own outcome. Since $N! \ge (N/e)^N$ and $m! \le m^m$, this count is at least $(k/e)^N$. The number of comparisons is at least its base 2 logarithm, which is $N (\log_2 k - \log_2 e)$. For $k \ge 4$ this is $\Omega(N \log k)$.
   - **Another method:** Merge the arrays in pairs, then merge the results in pairs. There are about $\log_2 k$ levels of $O(N)$ work, so the bound is the same. It needs $O(N)$ space for the middle results, and different pairs can run in parallel.
   - **Library call:** `heapq.merge(*arrays)` does the merge step in Python. Offer it, but be ready to write the heap yourself.
2. **Inputs too large for memory:** The heap version needs only the current value of each input. `iter_merge_unique` reads each stream one value at a time and yields results as it goes, so it holds $O(k)$ values. This is the merge step of an external sort. With files, read each one through a buffer, so that one disk read serves many values. If $k$ is larger than the number of files that can be open, merge in several passes.

**Pitfalls:**

- **Sentinel collision:** In Java or C++, `INT_MAX` can be a real input value. A loop that stops on it would drop that value. Use a wider type or explicit bounds checks. A Python `int` never equals `float("inf")`, so the code here is safe for integers.
- **First output:** Checking `merged[-1]` before anything is in the list raises `IndexError`. Starting with a `last = 0` marker is also wrong, because it drops a real leading 0.
- **Duplicates inside one array:** Moving each matching pointer one step is not enough by itself. The array `[2, 2]` shows 2 again next round, so the comparison with the last output must stay. The other choice is an inner loop that skips the whole run.
- **Truthiness:** `if not value` treats 0 as missing. Compare the index with the length.
- **Heap ties:** A tuple of `(value, node)` fails with a `TypeError` when two values are equal. Add the list index in the middle.
- **Dangling link:** With `unique=True`, the last kept node can still point at a dropped duplicate. Set its `next` to `None` at the end.

**How to say it in the interview:**

1. "Values can repeat inside an array and across arrays, and any array can be empty. I will return a new array. Is that right?"
2. "A set plus a sort works, but it wastes the order we already have and you asked for no extra sorting."
3. "The smallest remaining value is at the front of one of the three arrays. I keep three pointers, take the smallest, and skip it if it equals my last output."
4. "I treat a finished array as infinity, which keeps the branches simple. In Java I would check bounds, because the largest integer could be real data."
5. "Let me trace the example, then a case where everything is 7, then one empty array and three empty arrays." The candidate reported that interviewers reacted well to edge cases tested without a prompt.
6. "This is linear time and constant extra space. For $k$ arrays I would replace the three-way minimum with a min-heap of size $k$, for $O(N \log k)$ time."
