# Solution s064: Longest uniform substring after at most k letter replacements

**Clarifying questions:**

- The report says that the real question was a variant. I would restate the task and one example before coding, so that a changed rule shows up early.
- Should I return the length or the block itself? I assume the length. The block is variant 1.
- May I use fewer than `k` replacements? I assume that I may.
- Is the text only uppercase letters? The source says so. I use a hash map, so other characters also work.
- Can `k` be 0 or larger than the string? I handle both without a special case.

**Brute force:** Try every block `s[i..j]`. Extend `j` one step at a time and keep the count of each letter and the highest count. A block of length $L$ whose most frequent letter appears $f$ times needs $L - f$ replacements, so it is valid when $L - f \le k$. This takes $O(n^2)$ time and $O(\min(n, \sigma))$ space, where $\sigma$ is the alphabet size. The report says that the candidate implemented this version too, so `longest_run_simple` in solution.py holds it. For $n = 10^5$ it checks about $5 \cdot 10^9$ blocks, which is too slow.

**Optimal approach:** Slide a window over the string and never let it shrink.

1. Add the next letter on the right and raise its count.
2. Update `top`, the highest count of one letter that any valid window has reached so far. Never lower it.
3. If `window length - top > k`, remove one letter on the left. The window then has the same length as before this step. Many people write a `while` loop here. With a `top` that never falls, the loop body runs at most once per step, so `if` is enough.
4. Record the window length when it beats the best length.

The key insight is that a longer answer needs a higher count. When a window reaches length `top + k`, a longer valid block must hold some letter more than `top` times. The code can therefore ignore windows that do not raise `top`, and it keeps the window at its best length while it moves.

Here is a trace of `"BAABAC"` with `k = 1`.

| added letter | counts in the window | `top` | window after the step | length |
|---|---|---|---|---|
| `B` | B1 | 1 | `B` | 1 |
| `A` | B1 A1 | 1 | `BA` | 2 |
| `A` | B1 A2 | 2 | `BAA` | 3 |
| `B` | A2 B1 | 2 | `AAB` (moved) | 3 |
| `A` | A3 B1 | 3 | `AABA` | 4 |
| `C` | A2 B1 C1 | 3 | `ABAC` (moved) | 4 |

The last window needs two replacements, so it is not valid. The answer is still right, because the length 4 was reached by a valid window one step earlier.

**Why the stored count is safe:** The proof has two parts.

- **The answer is reachable:** After every step, the window length is at most `top + k`. `top` rises only when the letter just added sets a new record, and it rises by 1 while the window also grows by 1. The bound still holds at that moment with a true count, so that window is valid. The valid window that set `top` can be extended to any neighbours until it has `k` changes or covers the whole string. A valid block with at least `min(n, top + k)` letters therefore exists.
- **Nothing longer is missed:** Take the longest valid block, and let it end at index `e` with length `L`. Suppose that the window is shorter than `L` after step `e`. The left edge never moves back and the window length never falls, so the window started after the block's start at step `e`. The left edge must therefore have passed the block's start during some step `r` with `r <= e`. Before that removal, the window ran from the block's start to `r`, which is a prefix of the block. A prefix of a valid block is valid, because dropping letters cannot add replacements. Its highest count was at most `top`, so the removal test failed and no letter was removed. This is a contradiction, so the window reaches length `L`.

**Why it is optimal:** Suppose that $2k < n$ and that a deterministic algorithm skips one position. An adversary answers its first $k$ reads with `B` and all later reads with `A`. If the skipped letter is `A`, the whole string needs $k$ changes and the answer is $n$. If the skipped letter is `C`, the whole string needs at least $k + 1$ changes and the answer is below $n$. The algorithm cannot tell the two strings apart, so it fails on one of them. Every correct deterministic algorithm must therefore read all $n$ letters for such `k`, and the window method matches this $\Omega(n)$ bound.

**Complexity:** Each step does a constant number of map operations, so the time is $O(n)$, with expected constant-time hashing. The map holds at most one entry per distinct letter, so the space is $O(\min(n, \sigma))$. For uppercase text that is at most 26 entries.

**Variants:**

1. **Return the block itself:** Store the start whenever the length strictly improves. The window is valid at that moment. During the first growth phase the window is a prefix and `top` is its true highest count. After the first move the length equals `top + k`, so it can grow only when the new letter raises `top`, and then `top` is again a true count. One final pass over the block finds its most frequent letter. The time stays $O(n)$.
2. **Fixed target letter:** Count the letters in the window that differ from the target, and shrink from the left while that count exceeds `k`. This takes $O(n)$ time and $O(1)$ space. Running it once per letter also solves the base problem in $O(n \sigma)$ time, which is easier to prove and is a good fallback.
3. **Reverse question:** Slide a window of the fixed size and find the highest count `top` that one letter reaches. The answer is `length - top`, in $O(n)$ time. Early windows that are not yet full do no harm, because the first full window contains them.
4. **Each position has its own cost:** For each distinct letter, slide a window whose cost is the sum of `costs[i]` over the other letters. Shrink while the cost exceeds the budget. Costs are never negative, so shrinking never raises the cost. The time is $O(n d)$ for $d$ distinct letters.
5. **Delete instead of replace:** The answer is the highest count of one letter in any block with at most `k` other letters. That number is exactly the final `top`. If the final length is below $n$, it equals `top + k`, and a higher count would have given a longer replacement block. If the final length is $n$, the window never moved, so `top` is the highest count in the whole string.
6. **Streaming input:** For each letter seen, keep the last `k + 1` positions that hold a different character. Among the blocks that end at the newest character, the longest valid one for that letter starts just after the oldest of those positions. If fewer than `k + 1` are stored, the block starts at index 0. Each push costs $O(d)$ time, plus $O(k)$ once for each new letter. The space is $O(d \cdot \min(n, k + 1))$.

**Follow-ups:**

1. **How do you go from brute force to optimal?** The brute force restarts its counts for every left edge. If a block is valid, every block inside it is valid too, so the left edge never needs to move back. One window can therefore reuse its counts, and each letter enters once and leaves at most once. This removes a factor of $n$. I would write the brute force first, run one example, and then keep it as a checker for the fast version.
2. **How do you prove that the fast solution is right?** The doubtful part is the stored highest count, because it can be out of date. It can be higher than any count in the current window. This only keeps the window at a length that some valid window already reached. A longer answer needs a new record count, and the code sees that record when it happens. The proof is above.
3. **What about Unicode text?** The map handles any code point, and the time does not depend on the alphabet size. A letter with a combining accent can take two code points, so I would first ask what counts as one character. I would then split the text into those units.
4. **How do you answer many values of `k`?** One query costs $O(n)$. I would first cache answers by `k`, and return $n$ at once when `k` is at least $n$ minus the highest total count. The answer never falls as `k` grows. To answer every `k` in constant time, I would fill a table with one pass per `k`, which costs $O(n^2)$ in the worst case.
5. **What if the string does not fit in memory?** The window method needs the letter that leaves on the left. It can reread that letter from a second file pointer, so a file needs only the counts in memory. A one-pass stream uses variant 6, whose memory does not depend on the string length once `k` and the alphabet are fixed.
6. **Which part stops working with costs?** The highest count that never falls stops working. With equal costs, a block is valid when its length is at most `top + k`. This lets one record number describe every window. With separate costs, the price depends on which positions are in the window, so a block with a lower count can be longer. The window must check its true cost and shrink when it is too high.
7. **How would you test it?** I would use the empty string, `k = 0`, `k` above the length, and a string with all letters different. I would also compare the code with the brute force on every string of up to six letters over a three-letter alphabet. The test file does this.

**Pitfalls:**

- The number of changes is the window length minus the highest count. It is not the number of distinct letters.
- The test must use `> k`. Using `>= k` rejects blocks that need exactly `k` changes.
- The final window can be invalid, so do not slice the string with the final edges in variant 1. Store the start when the best length improves.
- An array indexed by `ord(c) - 65` needs a check first. In Python, a wrong character can give a negative index, which silently reads from the end of the list.
- Recomputing the highest count with `max(counts.values())` at every step is correct. It costs $O(\sigma)$ per step, so say so if you choose it.

**How to say it in the interview:**

1. "I will return the length. I assume that I can use fewer than `k` changes, so a large `k` gives the full length. Is that right?"
2. "For one block, the cheapest plan keeps the most frequent letter. The cost is the block length minus the highest count."
3. "Checking all blocks takes quadratic time. I will write that version first, because it is short and easy to trust." Then say: "If a block is valid, every smaller block inside it is valid, so a sliding window works."
4. "I keep letter counts and the best count seen so far. When the window needs more than `k` changes, I move its left edge by one." Then write the code.
5. "I do not lower the best count, because only a higher count can give a longer answer. If you prefer, I can recompute it over 26 letters."
6. "On `BAABAC` with `k = 1`, the window grows to `AABA` and then slides, so the answer is 4. The time is linear and the space is at most 26 counts."
