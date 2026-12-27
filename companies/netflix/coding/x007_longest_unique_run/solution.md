# x007 solution: Longest contiguous run without repeats

**Clarifying questions:**

- Do you want the length or the block itself? The reports show both.
- Which block should I return on a tie? I return the one that starts first.
- Does the block have to be contiguous? The statement says yes, and I would confirm it with `A B C B B D E F`.
- Can the input be empty? I return 0 or an empty block.
- Are names compared exactly, with case? I assume that they are.
- How many different shows can appear? The answer sets the memory use.

**Brute force:** Check every pair of start and end positions, and test each block for a repeat. There are about $n^2/2$ blocks and each test takes up to $O(n)$ time, so the total is $O(n^3)$. A better version extends each start until the first repeat. Let $u$ be the number of different items. A block without repeats has at most $u$ items, so this version takes $O(n \cdot u)$ time.

**Optimal approach:** Scan the items once and keep a window `items[left..i]` that has no repeat. The key insight is that a new item can break the window in only one way. An earlier copy of that same item is still inside. The window must then start just after that copy.

Store the latest index of each item in a dictionary. For each item at position `i`:

1. Look up `previous`, the latest index of the item, or $-1$ when it is new.
2. Set `left = max(left, previous + 1)`.
3. Store `i` as the latest index of the item.
4. When the window length `i - left + 1` is strictly larger than the best length, store `left` and the new length.

At the end, cut the best block out of the input once.

This is the trace for the source row with the wrong answer, `A B C B B D E F`:

| `i` | item | `previous` | `left` | window | best |
|---|---|---|---|---|---|
| 0 | A | -1 | 0 | `A` | 1 |
| 1 | B | -1 | 0 | `A B` | 2 |
| 2 | C | -1 | 0 | `A B C` | 3 |
| 3 | B | 1 | 2 | `C B` | 3 |
| 4 | B | 3 | 4 | `B` | 3 |
| 5 | D | -1 | 4 | `B D` | 3 |
| 6 | E | -1 | 4 | `B D E` | 3 |
| 7 | F | -1 | 4 | `B D E F` | 4 |

**The source example that is wrong:** The page prints 5 for this input and names the block `C B D E F`. The input has two `B` items between `C` and `D`, so that block skips one of them. The input has 8 items, so a block of five starts at one of the positions 0 to 3 and covers both positions 3 and 4 in every case. Both positions hold `B`. The correct answer is 4. The solution code on the same page uses the same window rule, and that rule gives 4 on this input, so I kept the code and corrected the example.

**Why it is optimal:**

- **The answer is correct:** Let $L(i)$ be the smallest start for which `items[L(i)..i]` has no repeat. A start works for position $i$ exactly when it meets two conditions. It must work for position $i-1$, so it is at least $L(i-1)$. It must also lie after the last earlier copy of `items[i]`, so it is at least `previous + 1`. The smallest such start is $\max(L(i-1), \text{previous}+1)$, which is step 2. The longest block ends at some position, so the largest window over all $i$ is the answer.
- **The tie rule holds:** $L(i)$ never decreases. A later window of the same length therefore starts later, and the strict comparison keeps the earlier one.
- **Linear time is needed in the worst case:** Take $n \ge 2$ copies of one item, so the answer is 1. Suppose that a deterministic algorithm stops without reading some position. Replace the item there with a different one. The algorithm sees the same data and still returns 1, but the correct answer is now at least 2. A correct algorithm must read all $n$ items of this input, so the worst case is $\Omega(n)$.

**Complexity:** The time is $O(n)$ expected, because each item costs one dictionary lookup and one write. For names, hashing also reads each name once, so the total is linear in the size of the text. The extra space is $O(u)$, plus the returned block.

**Variants:**

- **From characters to names (source):** Nothing changes in the loop. The dictionary needs only hashable items, so one function serves names, ids and characters. A table with one slot per letter would not carry over to names.
- **Small ids (mine):** Keep the window as the bits of one integer. Bit $x$ is 1 exactly when id $x$ is inside. The code tests the bit of the new id, clears bits from the left until that bit is 0, and then sets it. With at most 64 ids, the mask fits in one machine word in a language such as Java. Python integers grow as needed, but each operation then costs time in proportion to the mask size, so a dictionary is better for a large catalog.
- **At most $k$ copies (mine):** Keep a count per item. After adding an item, only that item can be over the limit. Move `left` forward and lower counts until it is legal. The time is $O(n)$ for every $k$, because `left` only moves forward.

**Follow-ups:**

1. **"Can you do better?" (source):** I would first ask whether the interviewer means speed or clarity. The January candidate had a correct answer with a count dictionary, and the feedback was about clean code.
   - **Clarity:** A count dictionary says more than the problem needs, because each count is 0 or 1. A set says the same thing. While the new item is in the set, remove the leftmost item. Then add the new item. This is `longest_unique_block_alt`. Each item enters once and leaves at most once, so it stays linear.
   - **Speed:** The code in the January report copies the block every time the best length grows. With $u$ different items, those copies can add up to $1 + 2 + \dots + u = u(u+1)/2$ items, so the code is quadratic when all items differ. I measured that pattern on a list of 100,000 different ids. It took about 11 seconds, and the version that stores two integers and copies once took about 0.01 seconds.
2. **Explain a bit mask (the source asks this for x010):** A bit mask is one integer that is used as a row of yes or no flags. `1 << x` is the number with only bit `x` set. `mask & (1 << x)` tests the flag, `mask | (1 << x)` sets it, and `mask ^ (1 << x)` flips it. Here the mask is the set of items in the window. For names, I would first give each different name the next free number with a dictionary, and that dictionary already costs $O(u)$ space. The mask therefore helps when the alphabet is small and known, such as 26 letters. To convince a doubtful interviewer, I would trace `0 1 0 2`, where the mask goes `001`, `011`, `011`, `111`.
3. **Endless batches (mine):** The scan needs only the dictionary, `left`, the position and the best length. `LongestUniqueStream` keeps these four and never stores the history. Its dictionary grows with the number of different shows ever seen. To bound it by the current window, keep a queue and a set of the window items and drop items as they leave on the left. With many members, I would keep one such state per member.
4. **Many machines (mine):** Cut the history into consecutive parts. Each machine reports its best length, its longest prefix without a repeat, its longest suffix without a repeat, and whether the whole part has no repeat. A block that crosses one cut is a suffix of the left part plus a prefix of the right part. To merge two neighbors, run the same scan over the left suffix followed by the right prefix and take the largest of the three lengths. The merged prefix grows into the right part only when the whole left part has no repeat, and the suffix follows the mirrored rule. Merging is associative, so the parts can be combined in a tree as long as their order is kept. The prefixes and suffixes hold up to $u$ items, so this pays off when $u$ is much smaller than a part.
5. **Names that differ in case or spaces (mine):** I would compare stable show ids when they exist, because two different shows can share a name. If only names exist, I would normalize them once before the scan and agree on the rule with the interviewer. The loop stays the same.

**Pitfalls:**

- Adding the new item to the set before the check. The January candidate made this mistake first. The loop then removes everything up to and including the new item, so the window is empty at every step and the function returns an empty list for every input.
- Setting `left = previous + 1` without `max`. The window moves backward on `[1, 2, 2, 1]`, and the answer becomes 3.
- Restarting the window at `i` after a repeat. The input `dvdf` then gives 2.
- Comparing with `>=` when the first block should win a tie.
- Copying the block at every improvement, which can make the total time quadratic.
- Measuring the length only when a repeat appears. This misses a block that reaches the end of the input.
- Trusting `N` in the program form. A blank second line is legal only when `N` is 0.

**How to say it in the interview:**

1. "I will confirm the contract with an example. For `A B C B B D E F`, the block must be contiguous, so I expect 4 with `B D E F`. Do you want the length or the block, and which one on a tie?"
2. "The brute force extends every start until it meets a repeat. Neighboring starts repeat most of that work."
3. "I will keep a window without repeats. When the new show is already in the window, the left edge moves just past its earlier copy."
4. "I will write the set version if you prefer the shortest code, or the latest-index version if you want the left edge to jump. Both are linear." Then code one of them, and say the invariant aloud.
5. "I will store the start and the length and cut the block once at the end, because copying at each improvement can be quadratic."
6. "Now I will run tests: empty, all equal, all different, `[1, 2, 2, 1]` for a stale copy, and a tie." The reports say that clean code and tests written on the spot matter in this round.
