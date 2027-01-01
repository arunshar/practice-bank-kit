# a035 solution: Longest uptime run after one fixed-length repair

The source gave only a short summary, so there were no source examples to check. The numbered examples in `question.md` were added for this bank, and the tests confirm them.

**Clarifying questions:**

- Is the repair exactly `k` slots long, or up to `k` slots? The source says exactly `k`.
- Must the block fit inside the log, and what happens when `k` is longer than the log? This bank says that it must fit, so no repair happens in that case.
- Can the block cover slots that are already up? Yes, and they stay up.
- May I skip the repair? Yes, because the source says at most one.
- How long can the log be, and can it be empty?

**Brute force:** Try each of the $n - k + 1$ block positions. Copy the log, set the block to `1`, and scan for the longest run. Each position costs $O(n)$, so the total is $O(n(n-k+1))$ time and $O(n)$ space.

**Optimal approach:** The source hints at this idea: add the fixed length `k` to the runs of ones beside each window. Suppose the block starts at slot `s`. After the repair, the run through the block has three parts:

$$\text{length}(s) = \text{ones ending at } s-1 \;+\; k \;+\; \text{ones starting at } s+k$$

The key insight is that only these two neighboring runs matter. When `s` moves right by one slot, both parts are cheap to update.

1. The left count grows by one if slot `s - 1` is up, and it resets to zero otherwise.
2. The right part uses a pointer `right_end` to the first slot at or after the block that is down. This pointer never moves back.
3. The answer is the largest length over all `s`. If `k` is 0 or does not fit, the answer is the longest run in the untouched log.

Runs that do not touch the block need no separate check when $1 \le k \le n$. Take any run of length $L$ in the untouched log. If $L \ge k$, some block lies inside that run and changes nothing. If $L < k$, some block inside the log covers the whole run. In both cases that block produces a run of at least $L$ slots.

Dry run on `"1101011"` with `k = 2`:

| `s` | left ones | `k` | right ones | length |
|---|---|---|---|---|
| 0 | 0 | 2 | 0 | 2 |
| 1 | 1 | 2 | 1 | 4 |
| 2 | 2 | 2 | 0 | 4 |
| 3 | 0 | 2 | 2 | 4 |
| 4 | 1 | 2 | 1 | 4 |
| 5 | 0 | 2 | 0 | 2 |

**Why it is optimal:** The scan checks every legal block, so the result is correct. For the time bound, take a log of all ones, where the answer is $n$. Suppose an algorithm skips two slots `i < j` with $j - i \ge k$. An adversary can set both to `0`. No single block covers both, so the true answer drops below $n$ and the algorithm cannot notice. The skipped slots must therefore fit inside `k` neighboring slots, so a correct deterministic algorithm reads at least $n - k$ slots of this log. That is $\Omega(n)$ whenever $k \le n/2$. For `k` close to $n$ the bound is weak, and checking the input for bad characters still needs a full read.

**Complexity:** The scan takes $O(n)$ time, because `s` and `right_end` each move right at most $n$ times. It uses $O(1)$ extra space. The Python helper for the untouched log uses `split`, which takes $O(n)$ space. A simple counter would keep that at $O(1)$.

**Variants:**

1. **Free flips:** Keep a window that holds at most `k` zeros. Move the right edge one slot at a time, and move the left edge while the window has too many zeros. This takes $O(n)$ time and $O(1)$ space. The base task instead requires all fixed zeros to lie within `k` neighboring slots, so `"1101011"` with `k = 2` gives 7 here and 4 there.
2. **Report the repair:** Run the same scan and store `s` when the length strictly improves. The strict comparison keeps the smallest start. Compare the result with the untouched log to decide between a start and `None`.
3. **Several repairs:** Fix the left end `i` of the final run. The first zero at or after `i` blocks the run, so some repair must cover it. Starting that repair exactly at the zero reaches as far right as possible. Repeat this for each repair.
   - Let `jump[p]` be the first zero at or after `p + k`. The run from `i` ends at the zero reached after `repairs` jumps.
   - Repeated squaring applies the jump table $r$ times, which takes $O(n \log r)$ time after capping $r$ at $n$. The space is $O(n)$.
   - A block that would pass the end of the log slides left until it fits. It still covers everything from the zero to the end.

**Follow-ups:**

1. **Stream:** Keep two numbers for the current slot. The first is the plain run that ends here. The second is the run that ends here and contains a finished repair.
   - A block that ends here gives `k` plus the plain run that ended `k` slots ago. An older repaired run grows by one only if this slot is up. Take the larger value.
   - The code needs the last `k + 1` plain run lengths, so it uses $O(\min(n, k))$ space and $O(1)$ time per slot. `longest_run_from_stream` implements this.
2. **Run lengths:** Only $O(m)$ blocks need a check when the log has $m$ runs. For each run of zeros, try the block that starts at its first zero and the block that ends at its last zero. Slide either one back inside the log if it hangs over an edge.
   - If a block starts on a `1`, sliding it right by one keeps the total at least as large, because that slot joins the left run. The mirrored argument holds for the other end.
   - The remaining blocks start and end strictly inside zero runs. They gain no neighbors and score exactly `k`, which every legal block reaches.
   - A one-off script confirmed this claim against the main code for every log of up to 11 slots.
   - Two pointers over the run list then give $O(m)$ time. A log with no zeros needs only its own length.
3. **Many machines:** Split the log into chunks, and give each worker the $k$ slots on both sides of its chunk when `k` is small.
   - Each worker returns its count of leading ones, its count of trailing ones and its chunk length. A prefix pass over these summaries gives the true run that enters each chunk from the left and from the right.
   - Each worker then scores the block starts that it owns. The right run at `s + k` can begin in the overlap and reach the overlap's end, which often lies in the middle of the next chunk. The leading and trailing counts can miss the ones after that point. Each worker therefore also returns the number of ones in a row that start at slot `k` of its own chunk, counting slots from 0. Its left neighbor adds that number to a right run that reaches the overlap's end. If those ones reach the end of the chunk, the neighbor also adds the run that enters that chunk from the right.
   - The final answer is the maximum over workers. When `k` is larger than a chunk, the worker needs the chunk that holds slot `s + k`, and I would send run lengths to keep that small.
4. **Overhang allowed:** When `k` is at least the log length, one repair covers the whole log and the answer becomes $n$. For $k \le n$ the answers do not change, because an overhanging block can slide inside and still cover the same slots of the log. The code change is to replace `k` with `min(k, n)`.

**Pitfalls:**

- Solving the "flip at most `k` zeros" task by habit gives answers that are too large. Example 1 catches this.
- Starting the block only at a zero and letting it pass the end of the log is safe only if the length is clipped to the log.
- Trying only blocks that start at the first zero of a zero run misses cases. For `"0001"` with `k = 2`, the best block ends at the last zero and gives 3.
- The count of block positions is `n - k + 1`. Dropping the last one breaks `"1110"` with `k = 1`.
- The case where `k` is longer than the log needs an explicit decision.
- `str.isdigit` accepts digits outside ASCII, so the code compares with `0` and `1` directly.

**How to say it in the interview:**

1. "The repair has a fixed length, so this differs from flipping any `k` zeros. I will first confirm what happens when `k` is longer than the log."
2. "Brute force tries each block and rescans the log, which is quadratic in the worst case."
3. "For one block, the result is the ones on its left, plus `k`, plus the ones on its right."
4. "I slide the block from left to right. The left count updates in constant time, and the right pointer only moves forward, so the scan is linear with constant extra space."
5. "I will trace `1101011` with `k = 2`, which gives 4, and then test an empty log, a log of all zeros and a block at the last slot."
6. "If the log is a stream, I keep the last `k + 1` run lengths and update two counters per slot."
