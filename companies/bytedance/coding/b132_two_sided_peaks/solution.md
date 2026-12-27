# b132: Solution

**Clarifying questions:**

- Must the nearest neighbor be smaller than the value at `i`, or do the neighbors only need to fall among themselves?
- Does an equal value break the decrease?
- Does a side with no neighbors pass?
- Can `local_area` be 0 or larger than the list?
- How long can the list be, and can `local_area` be close to that length?

**Brute force:** For each index, walk left and then right for at most `local_area` steps, and stop at the first step that does not fall. This takes $O(n \cdot (1 + \min(k, n)))$ time and $O(1)$ extra space, where $k$ is `local_area`. The report says that this is fast enough for the assessment.

**Optimal approach:** The direct walk repeats work, because neighbors of `i` share steps with neighbors of `i + 1`. Let $L_i$ be the number of falling steps in a row that start at `i` and go left. It is $L_{i-1} + 1$ when `raw_data[i - 1] < raw_data[i]`, and 0 otherwise. Compute $R_i$ the same way from the right. Index `i` qualifies when $L_i \ge \min(k, i)$ and $R_i \ge \min(k, n - 1 - i)$. The `min` handles the short sides.

**Why it is optimal:** Take $k = 0$. The answer then holds all $n$ indices, so writing it takes $\Omega(n)$ time. A large window also forces reading. Take the list $0, 1, \ldots, n - 1$ with $k \ge n - 1$ and $n \ge 2$, whose answer is the last index. Raising any earlier value above its right neighbor, or lowering the last value below its left neighbor, removes that index. So an exact algorithm must read every value of this input.

**Complexity:** The time is $O(n)$ for every `local_area`. The extra space is $O(n)$ for the two run arrays.

**Variants:**

- **The center is not compared:** A side with $m$ neighbors has $m - 1$ steps among them. Check $L_{i-1} \ge m - 1$ on the left and $R_{i+1} \ge m - 1$ on the right. A side with fewer than two neighbors passes.
- **Flat steps allowed:** Change `<` to `<=` in the run rule. Nothing else changes.
- **Every window size at once:** A side whose run reaches the end of the list sets no limit. Otherwise its limit is the run length. The answer for an index is the smaller of the two limits, or `None` when neither side sets one. This works because a window that passes still passes when it shrinks.

**Follow-ups:**

1. **Time that does not grow with the window:** The two run arrays give it. Each adjacent pair is compared once in each direction. A monotonic stack is not needed, because the test only looks at adjacent steps.
2. **Stream:** Keep the previous value and the current run of rises. A new index passes the left test when the run is at least $\min(k, i)$. It then waits until $k$ later values have fallen in a row, or until the stream ends. A rise or a tie drops it.
3. **Memory:** It is $O(1)$. For $k \ge 1$, only one index can wait at a time. A waiting index `i` has only falls after it. A later index `j` needs a rise from `j - 1` to `j` to pass its own left test, and that rise drops `i` first. For $k = 0$ each index is reported at once.
4. **One value changes:** Only the two steps next to that value change. For a fixed $k$, only indices within distance $k$ of it can change their result. Recheck those with runs capped at $k$, which reads $O(k)$ values. Keeping uncapped runs current can cost $O(n)$, because a run can be long.
5. **Several machines:** Give each machine one block plus $k$ extra values on each side. Each machine reports only the indices of its own block. This is cheap when $k$ is small compared with the block. When $k$ is large, each block instead shares the lengths of the runs at its two ends, and a short second pass joins them.

**Pitfalls:**

- Requiring a full window drops valid indices near the two ends. The report names short sides as the most common mistake.
- Using `<=` in the base problem lets a flat stretch qualify.
- Comparing every neighbor with `raw_data[i]` alone is wrong. In `[2, 1, 5, 9]` with $k = 3$, the values 5, 1 and 2 are all below 9, but they do not fall all the way.
- A negative index in Python wraps to the end of the list. Check `0 <= j` in the direct walk.
- In the stream, do not report an index before its right window is full or the stream has ended.

**How to say it in the interview:**

1. State your reading: the values fall from `i` outward, ties fail, and an empty side passes.
2. Give the direct walk and its cost, and say that it passes for a small window.
3. Point out that neighboring indices check the same steps.
4. Define the run of falls on each side and the test with `min`.
5. Dry-run `[1, 2, 3]` with `local_area = 5` to show the short sides.
6. State $O(n)$ time and space, and offer the stream version with constant memory.
