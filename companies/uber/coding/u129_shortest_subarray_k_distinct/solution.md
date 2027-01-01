# u129: Shortest subarray with at least k different values, solution

**Clarifying questions:**

- Should I return the length or the block itself? The statement asks for the length, and variant 1 returns the block.
- What do I return when no block is good? The statement says `-1`.
- Does "at least `k`" allow more than `k` different values? The statement says yes.
- Can `k` be larger than the number of different values? Yes, and then the answer is `-1`.
- How large are the array and the values? The array has up to 100,000 elements and the values go up to 1,000,000, so a quadratic scan is too slow.

**Brute force:** Try every start index, and extend to the right while a set holds the values seen. Stop when the set reaches `k` values, and keep the shortest length. This takes $O(n^2)$ expected time and $O(k)$ extra space. For $n = 10^5$ that can reach about $5 \times 10^9$ steps.

**Optimal approach:** Keep a window `arr[left..right]` and a map from each value in the window to its count.

1. Move `right` one step and add the new value to the map.
2. While the map holds at least `k` values, the window is good. Compare its length with the best one, then remove `arr[left]` and move `left` one step. Delete a value from the map when its count reaches 0.
3. If no window was recorded, the answer is `-1`.

The key insight is that a good window stays good when it grows. Call a start useful for `right` when the block from that start to `right` is good. The useful starts are exactly the indices below some border, and the border never moves left as `right` grows. The loop in step 2 moves `left` to that border. When it records any window for this `right`, the last one is the shortest good block that ends there.

There is one shortcut to justify. When the loop runs at a later `right`, it does not look again at the starts that it passed earlier. Each of those starts already had a good block with a smaller `right`, and that block was shorter.

This is the trace of the second source example, `arr = [2, 2, 1, 1, 3]` with `k = 3`.

| `right` | New value | Map before shrinking | Lengths recorded | `left` after |
|---|---|---|---|---|
| 0 | 2 | 2:1 | none | 0 |
| 1 | 2 | 2:2 | none | 0 |
| 2 | 1 | 2:2, 1:1 | none | 0 |
| 3 | 1 | 2:2, 1:2 | none | 0 |
| 4 | 3 | 2:2, 1:2, 3:1 | 5, then 4 | 2 |

At `right = 4` the window of length 5 is good. Dropping one 2 leaves another 2 inside, so length 4 is good as well. Dropping the second 2 leaves two values, and the loop stops. The answer is 4.

**Why it is optimal:** Every correct deterministic method must read the whole array in the worst case. Take $n \ge 2$, $k = 2$ and an array whose elements are all 1. The answer is `-1`. Suppose a method answers without reading some element. Changing that element to 2 makes the answer 2, and the method would still return `-1`. So the worst case takes $\Omega(n)$ time, and the window method matches this in expected time.

**Complexity:** Each index enters the window once and leaves it at most once, so the two loops together do at most $2n$ moves. The time is $O(n)$ with expected constant-time hash operations. The map holds at most $k$ values, because the loop shrinks the window as soon as it holds $k$. The extra space is $O(\min(n, k))$.

**Variants:**

1. **Report the block:** `shortest_good_bounds` stores `(left, right)` only when the new length is strictly smaller. Windows are recorded in order of `right`, so the strict test keeps the leftmost block on a tie. The base function calls it and returns the length.
2. **Count the good subarrays:** After the loop, the starts `0` to `left - 1` all give a good block that ends at `right`, and no later start does. I add `left` for each `right`. The total can reach $n(n+1)/2$, and the time stays $O(n)$.
3. **Count with exactly k:** A block with at least $k$ values has either exactly $k$ or at least $k + 1$. So the count is $\text{atLeast}(k) - \text{atLeast}(k + 1)$, which takes two passes.
4. **Streaming input:** Store only the latest index of each value, for the $k$ values that were used most recently. The shortest good block that ends at the new value starts at the oldest of these $k$ indices. An ordered map keeps them from oldest use to newest, so each push takes expected $O(1)$ time. The memory is $O(k)$.

**Follow-ups:**

1. **More than k values:** A shortest good subarray holds exactly $k$ different values. Suppose it held more. Removing its last element lowers the number of different values by at most one, so the shorter block would still be good. That contradicts the choice of a shortest block. The problem "shortest with exactly $k$" therefore has the same answer.
2. **Longer lengths:** Yes. A good block with $L < n$ has a neighbor on at least one side, and adding it keeps the block good. So I can binary search on the length. Checking one length takes a fixed-size window pass of $O(n)$ expected time, and the total is $O(n \log n)$. It is correct, but it is slower than the direct window.
3. **Values up to 1,000,000:** Replace the hash map with an array of 1,000,001 counters, and keep a separate number for how many counters are above 0. The time no longer depends on hashing. Setup costs time and memory for a million entries, even when the input is short. I would check the range before I use a value as an index.
4. **Exactly k is harder:** For one right end, the starts with at least $k$ values run from 0 up to one border, so one left edge describes them. The starts with exactly $k$ values lie between two borders. One is the border for $k$, and the other is the border for $k + 1$. I need two left edges, or two runs of the simpler count.
5. **Many machines:** Each machine returns a short summary of its chunk. The summary holds the best length inside the chunk and two lists. One list gives the first $k$ different values from the left end with the position of their first use. The other gives the first $k$ different values from the right end with the position of their last use. A block that crosses a border joins the end of one chunk with the start of the next. Two pointers over the two lists find the best such block. A merged summary again holds $O(k)$ items, so the final merge does not read the array again.

**Pitfalls:**

- Record the length before you remove `arr[left]`. After the removal the window may no longer be good.
- Use `while` and not `if` for the shrinking step. In `[2, 2, 1, 1, 3]` with `k = 3`, a single `if` records 5 and misses 4.
- The test is "at least `k`". With a strict "more than `k`", example 1 gives 4 in place of 3, and example 2 gives `-1`.
- Delete a value when its count reaches 0. Otherwise, the size of the map is not the number of different values.
- Keep "not found" apart from a real length. Starting the best length at 0 hides every answer, and returning the large start value on failure is also wrong.
- In the streaming version, a repeated value must move to the newest position. Without that step the wrong value is thrown out.
- The count in variant 2 can exceed a signed 32-bit integer. For $n = 100{,}000$ it can reach 5,000,050,000, so use 64 bits in C++ or Java.

**How to say it in the interview:**

1. "I need the shortest block with at least `k` different values, and `-1` if there is none."
2. "Trying every start costs quadratic time. If a block is good, every larger block around it is good, so two pointers that only move right are enough."
3. "I add on the right. While the window has at least `k` values, I record its length and drop one element on the left." Write the code while saying this.
4. "I record before I shrink, because the last removal makes the window bad."
5. "On `[2, 2, 1, 1, 3]` with `k = 3`, the window becomes good at the last element with length 5. It shrinks once to 4, and then it loses the value 2."
6. "Each element enters and leaves at most once, so the time is linear and the map holds at most `k` values."
