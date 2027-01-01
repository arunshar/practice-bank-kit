# g031 solution: Shortest substring to delete so the remaining characters are all distinct

**Clarifying questions:**

- Should I return the length of the block, or the block itself? (Assume the length, with the indices as an extension.)
- Is the empty block allowed when the string is already all distinct? (Assume yes, so the answer is 0.)
- May I delete the whole string? (Assume yes, so an answer always exists.)
- What is the alphabet? Is the comparison case sensitive? (Assume any characters, compared exactly.)
- If several blocks tie, which one should I return? (Assume the smallest start index.)

**Brute force:**

Try every block `[i, j)` and check whether `s[:i] + s[j:]` has repeats. There are $O(n^2)$ blocks and each check costs $O(n)$, so the total is $O(n^3)$ time. Fixing `i` and scanning `j` with a running set brings this down to $O(n^2)$.

**Optimal approach:**

The kept text is a prefix `s[:i]` and a suffix `s[j:]`. Three facts must hold together. The prefix has no repeats, the suffix has no repeats, and no character appears in both.

The key insight is monotonic. If a block `[i+1, j)` works, then `[i, j)` also works, because a shorter prefix only removes characters. So the smallest valid `j` for prefix length `i` never decreases as `i` grows. That lets one left pointer and one right pointer each move only forward.

1. Start with an empty prefix. Move `j` left from `n` while the suffix stays distinct. This gives the longest distinct suffix, and `j - 0` is the first candidate.
2. Grow the prefix by one character `c = s[i-1]`. If `c` is already in the prefix, stop, because every longer prefix also has that repeat.
3. While `c` is in the suffix set, or `j < i`, drop `s[j]` from the suffix and move `j` right.
4. Record `j - i` if it beats the best so far. A strict comparison keeps the smallest start on ties.

For the $k$-copies variant the sets become counters, and the conditions become "prefix count at most $k$" and "prefix count plus suffix count at most $k$".

**Why it is optimal:**

Take a string of two or more characters that are all distinct, so its answer is 0. Any correct algorithm must read every character of it, because copying another of its characters into an unread position `p` changes the answer to 1. So $\Omega(n)$ time is a worst-case lower bound when the alphabet is at least as large as `n`, and the two-pointer method meets it. With a small fixed alphabet, both scans stop at the first repeat, so the method can finish without reading the middle of a long string. Correctness follows from the monotonic property above. For each prefix length the method finds the smallest valid `j`, so it checks the best block for every possible prefix.

**Complexity:**

Time is $O(n)$, because `i` and `j` each move at most `n` steps and each step does $O(1)$ hash work. Extra space is $O(\min(n, \sigma))$, where $\sigma$ is the alphabet size. For lowercase letters that is a fixed 26 slots.

**Variants:**

- **Return the block:** The same loop tracks `best_start` and `best_end`. The strict `<` update keeps the smallest start among ties. See `shortest_deletion_span`.
- **At most k copies:** Replace the sets with counters. The prefix loop stops when a prefix count passes `k`. The right pointer moves while `pre[c] + suf[c] > k` or `j < i`. The monotonic property still holds, so the cost stays $O(n)$. See `shortest_deletion_span_k`.
- **Integer arrays:** Nothing changes, because the code only needs hashable values. Very large or negative integers hash in $O(1)$ in Python. See the integer tests.

**Follow-ups:**

1. **Why j never moves back:** A valid pair `(i+1, j)` implies a valid pair `(i, j)`, because the shorter prefix removes a character and cannot create a conflict. So the smallest valid `j` for `i+1` is at least the smallest valid `j` for `i`.
2. **Deleting any positions:** The problem becomes trivial. Keep one copy of each distinct character, so the answer is `n - len(set(s))`. See `min_deletions_any_positions`.
3. **Relation to the classic problem:** "Longest substring without repeating characters" keeps one window and deletes both ends. This problem deletes one window and keeps both ends. Both use a monotonic two-pointer scan with a set, so they are mirror images.
4. **Space by alphabet:** A fixed alphabet uses a fixed array of counts, which is $O(1)$ space and fast. Full Unicode or arbitrary integers need a hash map of size $O(\min(n, \sigma))$. In Python, iterate over code points, and note that one visible glyph can span several code points.
5. **Many strings:** Each string still needs $\Omega(\text{its length})$ by the lower bound, so linear time per query is the best possible. For repeated queries on substrings of one fixed string, precompute for each index the longest distinct run starting there, and that can answer some query shapes faster. That design goes beyond what a phone screen usually asks.

**Pitfalls:**

- Forgetting the empty block, which makes an already distinct string return 1 by mistake.
- Letting `j` fall below `i`, so the prefix and the suffix overlap and a character is counted twice.
- Continuing the prefix loop after a repeat inside the prefix. Every longer prefix is invalid, so the loop must stop.
- Building the suffix from the front instead of from the back, which misses the longest distinct suffix.
- Assuming the deleted block must contain every repeated character. In `"abxxxcd"` one `x` may stay, so the answer is 2 and not 3. I wrote that test wrong at first, and the brute force caught it.
- Ties: updating on `<=` returns the largest start, which breaks a smallest-start contract.

**Notes on the source:** The record gives no worked examples and no output format. Every example in `question.md` was built for this bank and checked against the brute force in `test_solution.py`.

**How to say it in the interview:**

1. "I keep a prefix and a suffix, and I delete the middle. The kept parts must each be distinct and must not share a character."
2. "The brute force tries all $O(n^2)$ blocks with an $O(n)$ check, which is $O(n^3)$, and I can improve it."
3. "A shorter prefix never hurts, so the best suffix start only moves right as the prefix grows. That gives me two forward pointers."
4. "I first take the longest distinct suffix. Then I add prefix characters one at a time and push the suffix start right until the new character leaves the suffix."
5. "I stop when the prefix repeats itself. Each pointer moves at most `n` times, so this runs in $O(n)$ time with space bounded by the alphabet."
6. "I will test the empty string, an already distinct string, all one character, and a tie, and then I can extend this to at most $k$ copies by swapping sets for counters."
