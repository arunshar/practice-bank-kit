# s004: solution

Here $n$ is the length of the text, and $A$ is the number of different characters that can occur.

**Clarifying questions:**

- Do you want the length or the substring itself? If you want the substring, which one wins a tie?
- Which characters can occur? Are upper and lower case different?
- How long can the string be, and what should an empty string return?
- Must the piece be contiguous? The word substring says so, but it is worth one short check.

**Brute force:** Try every start and every end, and check each piece with a set. There are $O(n^2)$ pieces and each check takes up to $O(n)$ time, so the total is $O(n^3)$. A simple improvement extends each start until the first repeat. It takes $O(n \cdot \min(n, A))$ time.

**Optimal approach:** The key insight is that a repeat tells us exactly where the next valid piece can start. Keep a window that ends at the current index `right` and has no repeat. Suppose the new character was last seen at index $p$. Every window that contains both copies is invalid, so the window must start at $p + 1$ or later.

1. Store the last index of each character in a hash map.
2. At each index `right`, set `left = max(left, last_seen[character] + 1)`. Use $-1$ as the last index of a character that has not appeared.
3. Store the new last index, and compare `right - left + 1` with the best length.

The `max` matters when the old copy already lies before the window. Here is the dry run for `"abba"`:

| `right` | character | last index | `left` | length | best |
|---|---|---|---|---|---|
| 0 | a | -1 | 0 | 1 | 1 |
| 1 | b | -1 | 0 | 2 | 2 |
| 2 | b | 1 | 2 | 1 | 2 |
| 3 | a | 0 | 2 | 2 | 2 |

At the last step the old `a` is at index 0. Without `max`, `left` would move back to 1 and the window `"bba"` would give the wrong answer 3.

**Why it is correct:** After each step, `left` is the smallest start for which the window ending at `right` has no repeat. This holds for the first character. At a later step, a start before the old `left` already gave a repeat, and a start at or before $p$ includes two copies of the new character. Any other start is valid, so the maximum of the two bounds is the smallest valid start. The best piece ends at some index, and the scan measures the longest valid window at every index.

**Why it is optimal:** Take $n \ge 2$ and a text of $n$ copies of `a`, whose answer is 1. Suppose an algorithm stops without reading one position. That position could hold `b` instead, and then the answer would be 2. The algorithm cannot tell the two texts apart, so it is wrong on one of them. A correct algorithm therefore reads all $n$ characters of this text, which gives a worst-case bound of $\Omega(n)$. The scan meets this bound in expected time.

**Complexity:** The scan takes $O(n)$ expected time, because it does one hash lookup and one hash update per character. The map holds one entry per different character, so it uses $O(\min(n, A))$ space. For a small known alphabet, an array of $A$ last indices gives $O(n + A)$ worst-case time.

**Variants:**

1. **Allow a few copies:** One last index is no longer enough, so `longest_with_limit` stores a count per character. After adding a character, it moves `left` forward until that character's count is within the limit. No other count can be too high, because the window was valid before. Each character enters once and leaves at most once, so the total is still $O(n)$ expected time. With `limit = 1` it gives the base answer.

**Follow-ups:**

1. **Return the substring:** `longest_distinct_substring` also stores the start of the best window and slices once at the end. A strict comparison keeps the first piece on a tie, and `>=` would keep the last one. Slicing at every improvement would copy text many times, so I store two integers. The final slice adds only the size of the answer.
2. **From 2N steps to N steps:** The first version keeps a set of the characters in the window. When the new character is already in the set, it removes characters from the left one at a time until the old copy is gone.
   - **Where 2N comes from:** The right end moves $n$ times and the left end moves at most $n$ times, so there are at most $2n$ moves. This is already $O(n)$, because the left end never moves back. Say this clearly, since the nested loop looks quadratic.
   - **How to reach N:** Store the last index of each character in a map. The left end then jumps straight to one past the old copy, and the inner loop disappears. The loop body runs exactly $n$ times.
   - **What it costs:** The order of growth does not change, so this is a constant-factor gain. The map keeps characters that have left the window, so it can hold more entries than the set, and the `max` becomes necessary.
3. **Stream:** The scan never reads an old character again, so it already works online. `DistinctStream` keeps the last indices, the window start, the position and the best length. Each `add` takes $O(1)$ expected time, and `best()` takes $O(1)$. Memory is $O(A)$ entries, and it does not grow with the length of the stream once every character has appeared. Returning the substring itself would also need a copy of the best window, which has at most $A$ characters.
4. **Many machines:** Each machine summarizes its block with four facts: the best length, the longest prefix without a repeat, the longest such suffix, and whether the whole block has no repeat.
   - **Merge:** A piece across the cut is a suffix of the left block plus a prefix of the right block, and both parts have no repeat. It therefore lies inside the left summary's suffix joined to the right summary's prefix. Run the base scan on that short text, and take the maximum with the two block results.
   - **Prefix and suffix:** The merged prefix can reach into the right block only when the whole left block has no repeat. The suffix follows the mirrored rule.
   - **Cost:** Each summary holds at most $2A$ characters, so one merge takes $O(A)$ expected time. Merging is associative, so the machines can combine results in a tree. `longest_distinct_in_blocks` runs the same tree of merges on one machine. A plain left-to-right merge would not need the prefix of the running result, but a tree does.
   - **When to use it:** One machine can stream a very large file, so I would split the work only when the data already lives on many machines or the time limit requires it.
5. **What is a character?** Python compares code points. The letter é can be one code point, or an `e` followed by a combining accent, and a family emoji joins several code points. Unicode normalization to NFC fixes many accent cases, but it does not merge every sequence. To match what a user sees, split the text into grapheme clusters first and run the same scan over that list. The standard library has no function for this split, so it needs a library. A byte-level scan in another language would give wrong answers for non-ASCII UTF-8 text, because different characters share bytes.

**Pitfalls:**

- The window start moves backward when `max` is missing. Test `"abba"` and `"tmmzuxt"`.
- The window length is `right - left + 1`, and dropping the 1 is a common slip.
- The start must be one past the old copy. Using the old copy's own index keeps the repeat in the window.
- An array of 26 slots fails on spaces, digits and capitals. Ask about the alphabet first.
- A non-strict comparison returns the last piece on a tie. In `"pwwkew"` it would return `"kew"`.
- Using 0 as the default last index makes an unseen character look as if it occurred at index 0.

**How to say it in the interview:**

1. "I will find the longest contiguous piece without a repeated character. I will start with the length and then return the piece. May I assume any characters, with case mattering, and the first piece on a tie?"
2. "The direct way checks every start and extends to the first repeat. That repeats a lot of work across starts."
3. "A window with a set fixes that. The right end adds a character, and the left end removes characters until the repeat is gone. That is at most $2n$ moves."
4. "I can do it in one pass of $n$ steps. I keep the last index of each character, so the left end jumps to one past the old copy. It must never move back, so I take the maximum." Then write the loop.
5. "To return the substring, I store the best start and the best length, and I slice once at the end."
6. "Let me dry-run `abba`, because the old `a` is outside the window by then. I will also check an empty string and `bbbbb`. This takes linear expected time, and memory is bounded by the number of different characters."

If you know the problem, say so. The two follow-ups are predictable, so writing the one-pass version with the best start from the beginning answers both.
