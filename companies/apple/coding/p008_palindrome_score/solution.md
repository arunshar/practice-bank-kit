# p008 solution: Palindrome check and a 0 to 100 closeness score

**Clarifying questions:**

- Do case, spaces and punctuation count? I use every character in Part 1. I ignore case, spaces and punctuation in Part 2 and in the clean check.
- Which characters are letters and digits? In the clean check they are A to Z, a to z and 0 to 9, and the input is ASCII.
- What does "close" mean to the user? Changed characters call for a mirrored comparison, and lost or extra characters call for an edit count.
- Are insertions, deletions and replacements all allowed, and do they cost the same? I allow all three at cost 1.
- What should the empty string return? I return `true` in Part 1 and 100 in Part 2.
- Who reads the score? A QA team needs a stable number and the reason behind it, so I return a report as well as the score.

**Brute force:** Part 1 can build the reversed string and compare it with the original. This takes $O(n)$ time and $O(n)$ extra space. The clean check can do the same after it copies the letters and digits in lower case, with the same bounds. For Part 2, the direct method for the edit count fills a table with one cell per substring. If the two end characters match, the cost is that of the inside. Otherwise the cost is 1 plus the cheapest of three moves, which drop the left end, drop the right end, or replace one end. The table takes $O(n^2)$ time and space, which is too much for a million characters.

**Optimal approach:** Part 1 uses two pointers. One starts at each end, and they move toward each other. The function returns `false` at the first difference and `true` when the pointers meet.

The clean check uses the same two pointers and needs no copy. Each step of the loop does one of four things.

1. If the left character is not a letter or digit, move the left pointer one place to the right.
2. Otherwise, if the right character is not a letter or digit, move the right pointer one place to the left.
3. Otherwise, if the two characters differ in lower case, return `false`.
4. Otherwise, move both pointers inward.

For `tab a cat`, the pairs `t` and `t` and then `a` and `a` match. The next pair is `b` and `c`, so the answer is `false`.

Part 2 has three steps.

1. Clean the text and keep the count of removed characters.
2. Walk over the $P = \lfloor n/2 \rfloor$ mirrored pairs and count the $M$ pairs that differ. Record the first few positions.
3. Find $E$, the fewest edits that give any palindrome, and stop after a fixed budget of $k$ edits.

The key insight for step 3 is that matching ends are free. Suppose that we have removed $a$ characters from the left and $b$ from the right. While the two remaining ends match, we remove both at no cost. Now group the states by $d = a - b$. For a given number of edits and a given $d$, only the state with the largest $a$ matters, because it leaves the shortest middle part. After $e$ edits there are at most $2e + 1$ values of $d$, so we store a short list and never build the table. An edit makes one of three moves: $a$ grows by 1, $b$ grows by 1, or both grow. An insertion needs no move of its own, because adding a partner for a character costs the same as deleting that character.

We may keep only the largest $a$ because the inside of a string never costs more than the whole string. Let $C(i, j)$ be the cost of the substring from $i$ to $j$. If an optimal repair pairs the two ends, then removing the pair cannot raise the cost. If it deletes the left end, then $C(i, j) = 1 + C(i+1, j)$. Removing one more character changes a cost by at most 1, so $C(i+1, j-1) \le 1 + C(i+1, j) = C(i, j)$. The right end works the same way.

The final score is

$$\text{score} = 100 - \frac{70 M + 30 E}{P}.$$

Both aspects are divided by $P$, so they share one scale. We can repair every differing pair with one replacement, so $E \le M \le P$. Both scores therefore stay between 0 and 100, and the edit score is never below the pair score. A text with all characters different needs exactly $P$ edits, because each edit removes at most two characters from the middle part. The bottom of the scale is therefore reachable at every length above 1.

**Why it is optimal:** Any correct exact check must read both characters of every pair when the answer is `true`. If it skipped one, we could change that character and make the answer wrong. That gives a lower bound of $2\lfloor n/2 \rfloor$ reads, so $O(n)$ time is the best possible. The same argument covers the pair score. It also covers the clean check in the worst case, because a string of $n$ letters leaves nothing to skip. I do not claim that the edit search is optimal. Its advantage is that the cost depends on the number of edits, and QA mostly cares about texts that are close to a palindrome.

**Complexity:**

| Step | Time | Extra space |
|---|---|---|
| Exact check | $O(n)$ | $O(1)$ |
| Clean check | $O(n)$, because every step moves a pointer inward or ends the loop | $O(1)$ |
| Cleanup and pair score | $O(n)$ | $O(n)$ for the cleaned copy |
| Edit count with budget $k$ | $O(nk + k^2)$ worst case | $O(k)$ |
| Longest block | $O(n)$ | $O(n)$ |

The edit bound holds because $a$ only grows for each value of $d$, so each of the $2k + 1$ values slides over the text at most once. With $k = 200$, a text of up to 401 cleaned characters always gets an exact edit count, because $E \le P \le 200$. With $n = 10^6$, the bound $nk$ is $2 \cdot 10^8$ steps. Few texts come near it, but a live service in plain Python needs a smaller budget or compiled code.

**Variants:**

- **Percentage of palindromic content:** `palindromic_content_percent` finds the longest contiguous palindromic block with Manacher's algorithm in $O(n)$ time. It reuses the mirror image of a block that it has already measured. This number answers a different question. `xabcba` gets 83 because five of its six characters form a palindrome. `abca` gets only 25, because a block must be contiguous.
- **Edits divided by length:** `length_normalized_blend` computes the blend that the source suggests. It runs the edit search without a budget, so its time is $O(n^2)$ in the worst case. The table below shows a problem with the blend.
- **Insertions and deletions only:** Pass `allow_replace=False`. The search then drops the move that removes both ends for one edit.

| Input | This bank | Source blend, three edit types | Source blend, no replacement |
|---|---|---|---|
| `RaceCar` | 100 | 100 | 100 |
| `abca` | 50 | 58 | 58 |
| `abcdef` | 0 | 15 | 5 |
| `xabcba` | 20 | 25 | 25 |

The source says that `abcdef` scores near 0, but it leaves the edit types open. With replacements allowed, $E$ is at most $n/2$, so an edit score divided by $n$ is never below 50. The blend then gives `abcdef` a score of $0.3 \cdot 50 = 15$. Without replacements it gives $0.3 \cdot 16.7 = 5$, which does fit "near 0". I divide by $P$ so that the scale reaches 0 with all three edit types. The code follows this rule, and the source example holds.

**Follow-ups:**

1. **How would you score an imperfect palindrome?** I start with the share of mirrored pairs that agree. It is exact, fast and easy to explain, because every lost point traces back to two positions. I then add the edit score, because one extra character at the front shifts every pair. `xabcba` has a pair score of 0, although one deletion repairs it.
2. **Which aspects and weights?** I use 70 for pairs and 30 for edits. The pair score gets more weight because it is exact at any length and points to the defect. The edit score gives partial credit for a shifted string. The final score lies between the two, so the weight has a clear meaning. It decides how harshly a shift is punished. If lost characters are the common fault, I would raise the edit weight. Length needs no weight of its own, because both aspects are divided by $P$. Noise stays outside the score, since a punctuation mark says nothing about symmetry. I report the removed count beside it.
3. **How do you handle millions of characters?** The pair scan is linear and can read the text in blocks from both ends. The edit search has a budget. Above the budget I use $M$ in place of $E$, which can only lower the score, and the report says so. An exact count for a distant string can run offline. I would sample pairs only for a rough live number, because a sample can miss a single defect.
4. **How would QA use it?** I would return the score, pair count, first differing positions, both aspect scores, edit count and policy version. The code leaves out the policy version, so the caller stores it next to the score. A gate that needs a perfect result checks for exactly 100, and the rounding rule makes that safe. Softer bands, such as pass, review and fail, need labeled examples. A comparison between two versions is valid only when the policy version, weights and budget match. I would compare each test string with its own baseline, since an average can hide one large drop. Short strings move in large steps, so the pair count must be read with the score.
5. **How would you test the scorer?** I would check fixed examples, then properties. The score is 100 exactly when the cleaned text is a palindrome, and reversing the cleaned text does not change the score. The edit score is never below the pair score. I would also compare the fast edit search with the full table on random short strings.
6. **How would you choose the weights with data?** I would ask several people to grade a varied set of strings and measure how well they agree. I would then fit the one free weight on part of the set and check it on the rest. I would raise the policy version whenever the weight changes.
7. **Can the clean check avoid a copy, and what about other scripts?** Yes. Each pointer skips the characters that do not count, so the extra space is constant. For other scripts I would first ask for the rule. `clean_text` followed by `is_palindrome` keeps letters and digits of any script and folds their case, and it costs $O(n)$ space. One character can fold to two, as the German sharp s does, so a pointer cannot compare folded characters one by one.

**Pitfalls:**

- Rounding can report 100 for a long text with one defect. The code caps such a text at 99.
- Python's `round` sends a half to the nearest even number, so 92.5 becomes 92. The code uses exact fractions and rounds a half up.
- The pair count is 0 for texts with zero or one character, so a plain division fails.
- A recursive version of the edit search reaches Python's default recursion limit of 1000 on long texts. The code uses loops.
- `strip()` on the input line removes spaces that belong to the string. Only the line ending should go.
- `?!` scores 100 because nothing is left after the cleanup. A caller should check the pair count before trusting that score.
- In the clean check, a loop that skips characters must also stop when the pointers meet. Otherwise a text such as `?!` runs past the end of the string.
- `isalnum` alone accepts letters and digits of other scripts. Add `isascii` when the rule names only A to Z, a to z and 0 to 9.
- Do not call two characters equal because their codes differ by 32. That holds for the two cases of a letter, but the codes of `0` and `P` are 48 and 80, so `0P` would pass.
- When the edit budget is exceeded, the score can be lower than the exact one. A small extra change can cross the budget and cause a visible drop, so check `edit_count` before you compare two scores.

**How to say it in the interview:**

1. "I will first confirm whether case and punctuation count. For the exact check I compare characters from both ends and stop at the first difference. That is linear time and constant space. If only letters and digits count, each pointer first skips everything else, and I compare in lower case."
2. "For the score, I define a cleanup rule and then measure two aspects. The first is the share of mirrored pairs that agree. The second is the fewest edits that would repair the string."
3. "I divide both by the number of pairs, so both run from 0 to 100. I weight them 70 and 30, because the pair score is exact and explainable, and the edit score adds credit for a shifted string."
4. "Here are three examples. `RaceCar` gets 100, `abca` gets 50 and `abcdef` gets 0. `xabcba` gets 20, and it shows why the second aspect exists."
5. "For millions of characters, the pair scan is linear and the edit search stops at a budget. The report says when it stopped."
6. "For QA, I return the positions and both aspect scores, and I store a policy version with them. I would tune the weights and thresholds on examples that people have graded."
