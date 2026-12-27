# k018 solution: Longest run of one character

The source gives only a one-line summary, so there is no source example to check. The code follows the choices in the Assumptions list of question.md.

**Clarifying questions:**

- Should I return the character, the run or its position? I return the character.
- Which run wins a tie? The report says the rightmost one.
- Can the string be empty, and what should I return then? I return `""`.
- Does case matter? I treat `a` and `A` as different characters.

**Brute force:** Start at each position and walk right while the character stays the same. Keep the longest block, and let a later block replace an equal one. This takes $O(n^2)$ time when the whole string is one character, because each start walks to the end. It uses $O(1)$ extra space.

**Optimal approach:** Read the string once from left to right. Keep `current`, the length of the run that ends at the character you just read. If the new character equals the previous one, the run grows by one. If it differs, a new run starts with length 1. After each character, compare `current` with `best`. If `current >= best`, store the new length and the character.

The key insight is that a run ending at position $i$ depends only on the run ending at position $i-1$. If $c_i$ is that length, then

$$c_i = \begin{cases} c_{i-1} + 1 & \text{if } s_i = s_{i-1} \\ 1 & \text{otherwise.} \end{cases}$$

The comparison sign carries the tie rule. The scan meets runs from left to right. With `>=`, a later run that reaches the same length replaces the earlier one, so the rightmost run stays at the end. With `>`, the leftmost run would stay.

**Why it is optimal:** Take $n \ge 3$ and the string `abcabc...`, cut to length $n$. Every run has length 1, so the answer is the last character $x$. Suppose that a correct method skips one position of this input other than the first.

- If it skips the last position, change that character to `d`. All runs still have length 1, so the true answer becomes `d`.
- If it skips a middle position, its two neighbors are different characters, so at least one of them is not $x$. Copy that neighbor into the skipped position. This makes the only run of length 2, so the true answer is no longer $x$.

The method sees the same data in both strings and returns $x$ for both, which is wrong. So a correct deterministic method must read at least $n-1$ characters of this input, and the worst case needs $\Omega(n)$ time. The scan meets that bound.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$.

**Variants:**

1. **Report the position:** `longest_run_span` stores the start of the current run and uses the same `>=` rule. The time is $O(n)$ and the extra space is $O(1)$.
2. **Best run of each character:** `longest_run_per_character` does the same scan and keeps one best value per character in a dictionary. The time is $O(n)$ on average. The space is $O(u)$ for $u$ different characters. A tie does not matter here, because the result holds only lengths.
3. **Circular string:** `longest_circular_run` first computes the normal length. If that length is $n$, the whole string is one run, and the function stops there. Otherwise, a wrapped run can exist only when the first and last characters match. Its length is the first run plus the last run, and these two cannot overlap because a different character lies between them. The time is $O(n)$ and the extra space is $O(1)$. I return only the length, because "rightmost" has no clear meaning on a circle.
4. **Text in pieces:** `longest_run_in_pieces` keeps `current` and `previous` alive between pieces. The time is linear in the total length, and the extra space is $O(1)$ beyond the current piece.

**Follow-ups:**

1. **Leftmost run on a tie:** Change `>=` to `>`. Nothing else changes. I would say this aloud, because it shows that I know which character of the code holds the rule.
2. **Reading less of the string:** No method can do so in the worst case, by the argument above. Some inputs do allow skipping. Scan from the right end, so that an earlier run must be strictly longer to win. Once the best length is $b$, only a block of $b+1$ equal characters helps. Look at the far end of the next possible block of that size and check back toward the part already read. A mismatch rules out every block that covers it, so the next block starts just beyond it. This reads fewer characters when a long run sits near the right end, but the simple scan is easier to get right.
3. **Many machines:** Cut the text into consecutive pieces. Each machine returns the piece length, the first character with the length of the run at the start, the last character with the length of the run at the end, and the best run with its character. To join two nonempty neighbors, list the candidates in text order: the left best, the joined run if the two touching characters match, and the right best. Go through that list with `>=`, so the rightmost one wins a tie. If the left piece is one single run and the characters match, the start run grows into the right piece. The end run follows the mirrored rule. This join is associative, so the pieces can be combined as a tree, as long as their order is kept.
4. **Up to `k` replacements:** This is a different problem. Use a sliding window and keep the count of each character in it. A window is valid when its length minus its largest count is at most $k$. The time is $O(n)$ for a fixed alphabet, because each step can recompute the largest count. Ask again what the tie rule means, because two valid windows may overlap.
5. **Short Python version:** `max(((c, sum(1 for _ in g)) for c, g in itertools.groupby(reversed(s))), key=lambda p: p[1], default=("", 0))[0]` is correct and takes $O(n)$ time. Python's `max` returns the first of several equal items, so the text must be read in reverse to get the rightmost run. That detail is easy to miss. In a live round I would write the loop, because it shows the reasoning and the tie rule.
6. **NumPy labels:** Find the positions where `a[1:] != a[:-1]`, and add one to each to get the starts of new runs. Put 0 in front and $n$ at the end, and take `np.diff` to get the run lengths. `np.argmax` returns the first maximum, so apply it to the reversed lengths and convert the index back. Handle an empty array separately. The work is still $O(n)$, but it runs in compiled code and uses $O(n)$ extra memory. Note that `NaN` never equals itself, so each `NaN` becomes its own run.
7. **Tests to run first:** I would run an empty string, one character, all equal characters, a tie between two characters, and a longest run at the start, in the middle and at the end. The tie `"aabb"` must give `"b"`, and `"bbaa"` must give `"a"`. The second one catches code that breaks ties by the alphabet.

**Pitfalls:**

- Using `>` returns the leftmost run on a tie. The usual version of this problem asks only for a length, so many memorized solutions use `>` or `max` and never face the tie.
- Calling `max` on `(length, character)` pairs breaks ties by the character order. It returns `"b"` for `"bbaa"`, and the right answer is `"a"`.
- Some versions update the best run only when the character changes. They miss a run that reaches the end of the string unless they check once more after the loop.
- A new run starts at length 1. Code that starts the first run at 1 but resets later runs to 0 makes the later ones one too short, so it can pick the wrong character.
- Comparing `s[i]` with `s[i - 1]` at `i = 0` reads the last character in Python, because index -1 is valid. The first run is then too long when both ends match.
- Counting all copies of a character answers a different question. In `"aabbbaa"` the letter `a` appears four times, but the answer is `"b"`, whose run has length 3.

**How to say it in the interview:**

1. "I need the character with the longest block of equal neighbors. On a tie I take the rightmost block. I will return an empty string for empty input and treat upper and lower case as different."
2. "The direct way starts at each position and walks right. That is quadratic when all characters are equal."
3. "A run that ends here depends only on the run that ended one step earlier. It grows by one if the characters match, and otherwise it restarts at 1."
4. "So I keep the current length, the best length and the best character. I update when the current length is greater than or equal to the best, and the equal case gives me the rightmost run."
5. "Let me trace `aabb`. The current length goes 1, 2, 1, 2. The last step ties with the best, so the answer moves from `a` to `b`."
6. "This takes linear time and constant space. In the worst case any method must read almost every character, so linear time is the best possible."
