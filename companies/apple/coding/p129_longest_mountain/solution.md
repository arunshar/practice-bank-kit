# p129: Longest stretch that rises and then falls

**Clarifying questions:**

- Must the piece be contiguous? Yes.
- Are the rise and the fall strict? Yes, so two equal neighbors end a mountain.
- Does a list that only rises or only falls count? No. Each side needs at least one step.
- Can two mountains share an item? Yes, the foot between them belongs to both.
- Do you want the length or the position? The question asks for the length.

**Brute force:** Check every contiguous piece against the two rules. There are about $n^2/2$ pieces, and one check takes up to $O(n)$ time, so the total is $O(n^3)$. A better version tries every item as the peak and walks outward on both sides. It is still $O(n^2)$ on a list such as one long rise, because every walk to the left is long. At $n = 10^4$ that is about $5 \cdot 10^7$ steps.

**Optimal approach:** Walk from left to right and measure one whole mountain at a time. Let `start` be the item where the next mountain may begin.

1. Set `end = start`. Move `end` forward while the next number is larger. The item reached is `peak`.
2. Move `end` forward while the next number is smaller.
3. If `start < peak < end`, both sides have at least one step. Record the length `end - start + 1`.
4. Set `start = end`, because the foot of this mountain can begin the next one. If `end` did not move, the next number is equal, so set `start` to the next item.

The key insight is that no mountain can begin strictly between `start` and `end` and be longer than the one just measured. A piece that begins on the rise has the same peak and the same last possible item, so it is shorter. A mountain cannot begin at the peak or on the fall before `end`, because its first step would go down.

This is the walk on Example 6, `[1, 3, 2, 5, 4, 0]`:

| `start` | `peak` | `end` | Length | Next `start` |
|---|---|---|---|---|
| 0 | 1 | 2 | 3 | 2 |
| 2 | 3 | 5 | 4 | 5 |

**Why it is optimal:** The insight above shows that the walk measures the longest mountain for every possible peak, so the answer is correct. For the running time, take $n \ge 3$ and a list whose items are all 5. The answer is 0. Suppose that a deterministic algorithm answers 0 without reading some item that is neither first nor last. Change that item to 6. The algorithm sees the same numbers and still answers 0, but `[5, 6, 5]` is now a mountain. So a correct algorithm must read at least $n - 2$ items of this list, and the worst case is $\Omega(n)$.

**Complexity:** The time is $O(n)$. `start` and `end` only move forward, and the walk compares each pair of neighbors at most four times. The extra space is $O(1)$.

**Variants:** The source shows none. These four are mine.

- **A, position:** Keep the best pair `(start, end)` and replace it only when the new mountain is strictly longer. The leftmost one then wins a tie. Time is $O(n)$ and extra space is $O(1)$.
- **B, live data:** Keep the last number, the steps up, the steps down and the best length. A step up after a fall starts a new rise of one step. An equal number resets both counts. A step down counts only when there was a rise. Each `add` is $O(1)$, and the object holds four values.
- **C, count:** When a step goes down, each item of the rise below the peak starts one mountain that ends at the new item. So each step down adds the current number of steps up. A peak with $u$ steps up and $d$ steps down gives $u \cdot d$ mountains. Time is $O(n)$ and extra space is $O(1)$ in the algorithm. The code pairs neighbors with a slice, which copies the list and makes the extra space $O(n)$ here.
- **D, flat top:** Add a third loop between the rise and the fall that passes over equal numbers. Record the piece when there was at least one step up and one step down. The next start is the last item reached, because equal numbers before it cannot begin a strict rise. Time is $O(n)$ and extra space is $O(1)$.

**Follow-ups:**

1. **One pass that never looks back:** Variant B does this. Two counters describe the piece that ends at the current number, so older numbers are not needed.
2. **Circular list:** Every interior item of a mountain is larger than one of the two ends, so the smallest number of the list can only be an end. I rotate the list to start at one smallest number and append a copy of that number. Then I run the same walk. A result of $n + 1$ uses that item twice, so I cap the answer at $n$, and I return 0 when $n < 3$. The time stays $O(n)$.
3. **Many machines:** An item with `arr[i-1] >= arr[i] <= arr[i+1]` cannot be inside a mountain, because it is neither on a rise, nor a peak, nor on a fall. It can only be an end. I call it a cut. Each worker starts at the first cut in its block and continues to the first cut after its block, or to the end of the list. The first worker starts at item 0, and a worker whose block has no cut does nothing. The answer is the maximum of the partial results. One very long mountain still falls to one worker.
4. **Fewest deletions:** This asks for the longest mountain that need not be contiguous. For each item I compute the longest strictly rising subsequence that ends there and the longest strictly falling one that starts there. Binary search gives both in $O(n \log n)$ time. For items where both lengths are at least 2, the largest value of rise + fall - 1 is what stays. The number of deletions is $n$ minus that value. If no item qualifies, no set of deletions works.
5. **Many ranges:** I run the walk once and store the mountains that cannot grow, in order, with their start, peak and end. Two of them share at most one item. For a range `[l, r]`, only the ones that cross `l` or `r` need to be cut to the range, and there are at most two. A cut piece counts only if it still has a step on both sides of its peak. For the ones fully inside, a sparse table over their lengths gives the maximum. Setup is $O(n \log n)$ time and space, and each query is $O(\log n)$ for the binary search.

**Pitfalls:**

- Setting the next start to `end + 1` loses a mountain that begins at the foot. `[1, 3, 2, 5, 4, 0]` then gives 3.
- Forgetting to move `start` when two neighbors are equal makes the loop run forever.
- Counting a slope without a peak gives 3 for `[1, 2, 3]`. The test `start < peak < end` prevents that.
- Using `<=` in the climb accepts `[1, 2, 2, 1]`, which is not a mountain.
- Recording a mountain only when a new rise begins misses the one that ends at the last item.

**How to say it in the interview:**

1. "I will confirm the rules first. The piece is contiguous, both slopes are strict, and each slope needs at least one step."
2. "Checking every peak and walking outward is correct, but long slopes are walked again and again, so it is quadratic."
3. "I can measure one whole mountain at a time. I climb while the numbers rise, then I descend while they fall, and I record the length only if both parts moved."
4. "The next mountain can start at the foot of this one, so I continue from there and not from the item after it."
5. "That is linear time and constant space. I will test an all-equal list, a pure slope, two mountains that share a foot, and a mountain that ends at the last item."
6. "If the numbers arrive live, two counters for steps up and steps down give the same answer."
