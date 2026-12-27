# q028: solution

The source card hints at sorting or at a scan by index, and its tags are array, sorting and two-pointer. The base problem here reads like LeetCode 2817. That match is this bank's inference, because the card names no number.

**Clarifying questions:**

- Does every element count as a peak, or only a local maximum? I assume every element counts.
- Is a distance of exactly `d` allowed? I assume that it is.
- What should I return when no pair is far enough apart? I return `None`, because 0 is a real answer.
- Can heights repeat or be negative? I allow both.
- Do you want the difference or the pair of positions? The base problem returns the difference.

**Brute force:** Check every pair `(i, j)` with $j - i \ge d$ and keep the smallest difference. This takes $O(n^2)$ time and $O(1)$ extra memory. It is also the reference in the tests.

**Optimal approach:** Sort the peaks by height and keep each peak's original position. Then slide a window over the sorted order.

The key insight is about when a window is useful. A window holds an allowed pair exactly when its largest position minus its smallest position is at least `d`. The height difference between the two ends of the window is at least the difference of any pair inside it. So a good window gives an upper bound on the answer, and we want good windows to be as short as possible.

1. Move the right end one peak at a time.
2. While the window is good, record `height[right] - height[left]` and move the left end forward.
3. Keep the smallest and the largest position in the window with two monotonic deques.

The recorded values give the exact answer for two reasons:

- **No value is too small:** Each recorded window contains an allowed pair, and that pair's difference is at most the recorded value. So the answer is at most every recorded value.
- **The best value is reached:** Let the best pair sit at sorted ranks $a < b$. When the right end arrives at $b$, the window from $a$ to $b$ is good. If the left end is still at or before $a$, the shrinking loop reaches $a$ and records the best difference. If the left end already passed $a$, then a window that started at $a$ was good for an earlier right end. That window recorded a difference no larger than the best one, because the heights are sorted.

**Another good answer:** Scan `j` from left to right and keep the heights of positions up to `j - d` in sorted order. Search for the two neighbors of `heights[j]` in that order, because only they can be closest. A balanced tree gives $O(n \log n)$ time. Python has no built-in balanced tree, and `insort` on a list moves up to $O(n)$ elements per insertion. The stream variant uses this method because it cannot sort ahead of time.

**Why it is optimal:** Set $d = 1$. The answer is 0 exactly when two heights are equal, so the problem includes element distinctness. That problem needs $\Omega(n \log n)$ steps in the algebraic decision tree model, which covers comparisons and arithmetic on the inputs. The sort meets that bound. The bound does not cover methods that use the values as table indexes, so follow-up 3 can be faster.

**Complexity:** Sorting takes $O(n \log n)$ time. Each peak enters and leaves the window and each deque at most once, so the scan takes $O(n)$ time. The extra memory is $O(n)$.

**Variants:**

1. **Return the pair:** Compute the smallest difference `g` first. Store the ascending list of positions for each height. Then go through `i` from left to right and look for the first position at or after `i + d` with height `heights[i] - g` or `heights[i] + g`. The first `i` with a partner wins, which gives the tie rule directly. The total is $O(n \log n)$ expected time with a hash map.
2. **Only true peaks count:** Collect the strict local maxima with their original positions, and run the same scan on them. Do not renumber the peaks, because the distance uses the original positions.
3. **Uneven spacing:** The scan only compares the largest and smallest coordinate in the window. It never needs consecutive positions, so the same code works with any integer coordinates.
4. **Heights arrive one at a time:** Hold the last `d` heights in a queue. When a new peak arrives, the oldest one in a full queue is exactly `d` back, so move it into the sorted list. Then compare the new height with its two neighbors in that list.

**Follow-ups:**

1. **When `d = 1`:** Every pair of different peaks is allowed. Sort the heights and take the smallest difference between neighbors in sorted order.
2. **Many values of `d`:** Sort once and run the $O(n)$ scan for each query. The answer never decreases as `d` grows, because a larger `d` only removes pairs. Equal queries can be cached.
3. **A small range of heights:** Replace the sort with a counting sort. The total becomes $O(n + R)$ time and memory.
4. **At most `d` apart:** The set of candidates now loses old peaks. Keep a sorted window of the last `d` heights, remove the peak that falls out, and compare the new height with its neighbors. A balanced tree gives $O(n \log d)$ time. The spread test from the main solution no longer decides the question, because a window with a large spread can still hold a close pair.
5. **The real cost of a stream call:** The search takes $O(\log m)$ steps for $m$ stored heights. The insertion shifts up to $m$ list entries, so one call is $O(m)$ in the worst case. The shift is one fast memory move, so it works well for moderate sizes. For very long streams I would use a balanced tree or a list split into blocks.
6. **Data larger than memory:** Sort the `(height, position)` records on disk with an external merge sort. Then stream them through the window. The deques hold only part of the window, but a large `d` can still make them long, so I would measure their size. In the worst case they need $O(n)$ memory.

**Pitfalls:**

- Comparing only neighbors in sorted order fails, because those neighbors may be too close in position. In `[5, 5, 9]` with `d = 2`, the answer is 4 and not 0.
- Losing the original positions during the sort removes the information that the distance rule needs.
- Returning 0 for "no pair" hides the difference between equal peaks and no allowed pair.
- Allowing `d = 0` would let a peak pair with itself, and the answer would be 0 for every non-empty list.
- In the stream version, inserting the new height before the search makes it match itself. Releasing a peak one step early or late breaks the exact-`d` rule.

**How to say it in the interview:**

1. "I will confirm that every element is a peak, that a distance of exactly `d` counts, and what to return when no pair exists."
2. "The brute force checks all pairs in quadratic time. I will use it to test the faster version."
3. "I sort by height and keep the positions. A window in that order holds an allowed pair exactly when its position spread is at least `d`."
4. "I grow the window on the right and shrink it while it is good, and I record the height difference between its ends."
5. "Two monotonic deques give the smallest and largest position, so the scan is linear and the sort dominates at $n \log n$."
6. "I will test a pair at exactly `d`, equal heights that are too close, and a `d` larger than the list. If peaks arrive online, I switch to an ordered set of the peaks that are at least `d` back."
