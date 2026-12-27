# b012 solution: Longest substring with all distinct characters

**Clarifying questions:**

- Does the piece have to be contiguous? The report says yes, and the `pwwkew` example depends on it.
- Which characters can appear, and does a space count? The report says printable ASCII, so a space counts.
- Is the comparison case sensitive? I assume that it is.
- What is the answer for empty input? I return 0.
- Do you want the length or the text? The report asks for the length only.

**Brute force:** Check every pair of start and end positions, and test each piece for a repeat. There are about $n^2/2$ pieces and each test takes up to $O(n)$ time, so the total is $O(n^3)$. A better brute force extends each start until the first repeat. Let $\sigma$ be the number of different characters that can appear. A piece without repeats has at most $\sigma$ characters, so this version takes $O(n \cdot \min(n, \sigma))$ time.

**Optimal approach:** Scan the string once and keep a window `s[left..i]` that has no repeated character. The key insight is that the window for position $i$ depends on only two facts, which are the previous `left` and the latest earlier position of `s[i]`.

Store the latest index of each character in a map. For each new character `ch` at position `i`:

1. Look up `previous`, the last index of `ch`, or $-1$ when it is new.
2. Set `left = max(left, previous + 1)`. The window now starts after the old copy.
3. Store `i` as the latest index of `ch`.
4. Compare the window length `i - left + 1` with the best length.

This is a trace of `abba`, which shows why the `max` is needed:

| `i` | `ch` | `previous` | `left` | window | best |
|---|---|---|---|---|---|
| 0 | a | -1 | 0 | `a` | 1 |
| 1 | b | -1 | 0 | `ab` | 2 |
| 2 | b | 1 | 2 | `b` | 2 |
| 3 | a | 0 | 2 | `ba` | 2 |

At `i = 3` the old `a` is at index 0, and `previous + 1` is 1. Moving `left` back to 1 would give the window `bba`, which repeats `b`.

**Why it is optimal:**

- **The answer is correct:** Let $L(i)$ be the smallest start for which `s[L(i)..i]` has no repeat. A start works for position $i$ exactly when it meets two conditions. It must work for position $i-1$, so it is at least $L(i-1)$. It must also lie after the last earlier copy of `s[i]`, so it is at least `previous + 1`. The smallest such start is $\max(L(i-1), \text{previous}+1)$, which is the update in step 2. The longest piece ends at some position, so the maximum of $i - L(i) + 1$ over all $i$ is the answer.
- **Linear time is needed in the worst case:** Take $n \ge 2$ and the input of $n$ copies of `a`, whose answer is 1. Suppose that a deterministic algorithm stops without reading some position. Change that position to `b`. The algorithm sees the same characters and still returns 1, but the correct answer is now 2. A correct algorithm must therefore read all $n$ characters of this input, so the worst case is $\Omega(n)$.

**Complexity:** The time is $O(n)$ expected with a hash map, because each character costs one lookup and one write. The extra space is $O(\min(n, \sigma))$. For printable ASCII, $\sigma = 95$, so the map stays small.

**Variants:** The sources show no variant. These four are mine.

- **Second version with a set:** Keep the characters of the window in a set. While `ch` is in the set, remove `s[left]` and move `left` by one. Each character enters once and leaves at most once, so the time is still $O(n)$. The window is easy to explain, but `left` moves one step at a time.
- **ASCII with fixed memory:** Replace the map with a table of 128 integers that stores one past the latest index, with 0 for "not seen". The code checks that each code point is below 128 and raises `ValueError` if it is not.
- **Return the piece:** Store the best start together with the best length. Update both only when the new length is strictly larger, and then the leftmost piece wins a tie. The final slice copies at most $\sigma$ characters.
- **At most $k$ copies:** Keep a count for each character. After adding `ch`, only `ch` can be over the limit. Move `left` forward and lower counts until `ch` has at most $k$ copies. The time is $O(n)$ for every $k$, because `left` only moves forward.

**Follow-ups:** The sources show no follow-up, so I wrote these questions and answers.

1. **Return the piece and define the tie:** I store the start of the best window and compare with `>`. Using `>=` would return the rightmost longest piece.
2. **Up to $k$ copies:** I switch from latest indices to counts, because one latest index does not tell me where the oldest surplus copy is. A queue of the last $k$ positions per character would allow the jump again for $k \ge 1$, at the cost of more memory.
3. **Text in chunks:** The scan needs only the map, `left`, the position and the best length. I keep these four in an object and feed it one chunk at a time. The memory depends on the number of distinct characters and does not depend on the text length, apart from the size of the integers. If the caller wants the text, I also keep the characters of the current window and the best piece, which are at most $\sigma$ characters each.
4. **Unicode:** Python iterates over code points. The letter "é" can be one code point or an `e` plus a combining accent, and some emoji use several code points. I would ask whether the product counts code points or visible characters. For visible characters, I would split the text into grapheme clusters with a Unicode library and run the same loop over the clusters. I would also ask about normalization, so that both forms of "é" compare equal.
5. **Constant extra variables:** For each `i`, scan back from `i - 1` to `left` and look for `s[i]`. If a copy is found at `j`, set `left = j + 1`. This needs no map, and the time becomes $O(n \cdot \min(n, \sigma))$. For ASCII, the table of 128 integers is already constant memory and keeps the time linear, so I would prefer it.
6. **Many machines:** A legal piece has at most $\sigma$ characters. I split the starts into blocks and give each machine its block plus the next $\sigma - 1$ characters. Every legal piece then lies fully inside the part of the machine that owns its start, so the maximum of the partial answers is correct. This works well when $\sigma$ is much smaller than a block, as with ASCII.

**Pitfalls:**

- Setting `left = previous + 1` without `max` moves the window backward. The input `abba` then gives 3.
- Clearing the map or restarting at `i` after a repeat loses valid characters. The input `dvdf` then gives 2.
- Calling `strip()` on the input line deletes spaces that count. The code removes only the line ending.
- Updating the best length before moving `left` counts a window that still has a repeat.
- Computing the best length only when a repeat appears misses a longest piece that reaches the end, as in `ab`.
- Indexing a table with 26 slots assumes lower case letters, and the report allows any printable ASCII character.

The three source examples agree with the code. The older solution in the legacy bank uses the same idea and gave the same answers in a random comparison.

**How to say it in the interview:**

1. "I will confirm the contract first. The piece is contiguous, any printable character including a space can appear, and the empty string gives 0."
2. "The brute force extends every start until it meets a repeat. It repeats work, because neighboring starts share most of their characters."
3. "I will keep a window with no repeat and a map from each character to its latest index. When a character repeats inside the window, the left edge jumps to one past the old copy."
4. "The left edge never moves back, so I take the maximum. I will trace `abba` by hand, because it breaks the version without the maximum."
5. "The time is linear and the space is the number of distinct characters in the string. I will also check the empty string, `bbbbb` and `dvdf`."
6. "I can return the text, allow k copies or process a stream with small changes." Finish quickly, because one USDS report paired this problem with the Course Schedule problem that returns an order in the same hour.
