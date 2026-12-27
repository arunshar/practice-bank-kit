# i027 solution: Longest run of one repeated character

The source gives only a one-line summary and the LeetCode number, so there is no source example to check. The code follows the choices in the Assumptions list of question.md.

**Clarifying questions:**

- Can the string be empty, and what should I return then? I return 0.
- Does case matter? I treat `a` and `A` as different characters.
- Do you want the length or the run itself? The base task wants the length.
- Are the characters only lowercase letters? My code does not depend on the answer.

An online assessment has no interviewer to ask. Read the statement for these four points, and then write down the choice you made.

**Brute force:** Start at each position and walk right while the character stays the same. Keep the largest count. This takes $O(n^2)$ time when the whole string is one character, because each start walks to the end. It uses $O(1)$ extra space.

**Optimal approach:** Read the string once from left to right. Keep `current`, the length of the run that ends at the character you just read. If the new character equals the previous one, the run grows by one. If it differs, a new run starts with length 1. After each character, update `best` with the larger of `best` and `current`.

The key insight is that a run ending at position $i$ depends only on the run ending at position $i-1$. If $c_i$ is that length, then

$$c_i = \begin{cases} c_{i-1} + 1 & \text{if } s_i = s_{i-1} \\ 1 & \text{otherwise.} \end{cases}$$

The longest run ends somewhere, so the answer is the maximum of all $c_i$. The brute force counts the same characters again from each start, and this scan counts each one once.

**Why it is optimal:** Take the string of $n$ equal characters, whose answer is $n$. Suppose that a correct method skips one position on this input. Change that position to a different character. The method sees the same data and still returns $n$, but the true answer is now smaller. So a correct deterministic method must read all $n$ characters of this input, and the worst case needs $\Omega(n)$ time. The scan meets that bound.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$.

**Variants:**

1. **Report the run:** `longest_run_span` stores the start of the current run. It replaces the best run only when the new one is strictly longer, so the earliest run wins a tie. The time is $O(n)$ and the extra space is $O(1)$.
2. **Best run of each character:** `longest_run_per_character` does the same scan and keeps one best value per character in a dictionary. The time is $O(n)$ on average. The space is $O(u)$ for $u$ different characters.
3. **Circular string:** `longest_circular_run` first computes the normal answer. If that answer is $n$, the whole string is one run, and the function stops there. Otherwise, a wrapped run can exist only when the first and last characters match. Its length is the first run plus the last run, and these two cannot overlap because a different character lies between them. The time is $O(n)$ and the extra space is $O(1)$. Scanning `s + s` and capping the result at $n$ also works, but it doubles the text.
4. **Text in pieces:** `longest_run_in_pieces` keeps `current` and `previous` alive between pieces. The time is linear in the total length, and the extra space is $O(1)$ beyond the current piece.

**Follow-ups:**

1. **Avoid reading everything:** No method can do so in the worst case, by the argument above. Some inputs do allow skipping. Once the best length is $b$, only a run of at least $b+1$ helps. Look at the last position of the next possible block of that size and scan backward from it. If a mismatch appears, start the next block just after the mismatch. This reads fewer characters when long runs appear early, but the simple scan is easier to get right in a timed test.
2. **Many machines:** Cut the text into consecutive pieces. Each machine returns five values: the piece length, the first character with the length of the run at the start, the last character with the length of the run at the end, and the best run. To join two nonempty neighbors, take the larger of both best values. If the left piece ends with the character that starts the right piece, also consider the left end run plus the right start run. If the left piece is one single run, the joined start run can grow into the right piece, and the end run follows the mirrored rule. This join is associative, so the pieces can be combined as a tree, as long as their order is kept.
3. **Up to `k` replacements:** This is a different problem (LC 424). Use a sliding window and keep the count of each character in it. A window is valid when its length minus its largest count is at most $k$. The time is $O(n)$ for a fixed alphabet, because each step can recompute the largest count. With $k=0$ it gives the same answer as this task.
4. **Short Python version:** `max((len(list(g)) for _, g in itertools.groupby(s)), default=0)` is correct and takes $O(n)$ time. It builds a list for each run, so the extra space can reach $O(n)$. Using `sum(1 for _ in g)` in place of `len(list(g))` fixes that. I would submit it in an online assessment if I remembered it exactly. In a live round I would write the loop, because it shows the reasoning.
5. **NumPy labels:** Find the positions where `a[1:] != a[:-1]`, and add one to each to get the starts of new runs. Put 0 in front and $n$ at the end, take `np.diff`, and return the maximum. Handle an empty array separately. The work is still $O(n)$, but it runs in compiled code and uses $O(n)$ extra memory. Check first that the sitting allows NumPy. Also note that `NaN` never equals itself, so each `NaN` becomes its own run.
6. **Tests before submitting:** I would run an empty string, one character, all equal characters, no equal neighbors, and a longest run at the start, in the middle and at the end. The last case catches code that updates `best` only when a run breaks.

**Pitfalls:**

- Some versions update `best` only when the character changes. They miss a run that reaches the end of the string unless they check once more after the loop.
- A new run starts at length 1. Resetting to 0 makes every later run one too short.
- Starting `best` at 1 gives the wrong answer for an empty string.
- Comparing `s[i]` with `s[i - 1]` at `i = 0` reads the last character in Python, because index -1 is valid. The first run is then too long when both ends match.
- Counting all copies of a character answers a different question. In `"aabbbaa"` the letter `a` appears four times, but its longest run is 2.
- Polishing this task costs time that the KNN and bagging tasks need. The report says to get each task working first.

**How to say it in the interview:**

1. "I need the longest block of equal neighboring characters. I will return 0 for an empty string and treat upper and lower case as different."
2. "The direct way starts at each position and walks right. That is quadratic when all characters are equal."
3. "A run that ends here depends only on the run that ended one step earlier. It grows by one if the characters match, and otherwise it restarts at 1."
4. "So I keep the current length and the best length, and I update the best after every character. That also covers a run at the end."
5. "Let me trace `aabbbaa`. The current length goes 1, 2, 1, 2, 3, 1, 2, so the best is 3."
6. "This takes linear time and constant space. A string of all equal characters forces any method to read every position, so linear time is the best possible worst case."
