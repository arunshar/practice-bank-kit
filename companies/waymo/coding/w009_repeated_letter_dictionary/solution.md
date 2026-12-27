# w009: Dictionary words behind a string with repeated letters, solution

The source example is correct under the base rule. The string `heellp` shrinks to `help`, and `help` is the only equal word in the list.

**Clarifying questions:**

1. What happens to a word with its own double letter, such as `book`? This question decides the algorithm. The base problem compares with the shrunken string, so `book` never matches. Variant 1 lets it match.
2. Must the repeats be neighbors? I assume yes.
3. May I only remove extra copies? I assume yes, so I never add or replace a letter.
4. What order should the result have, and what happens to duplicate entries? I keep the dictionary order and every duplicate.
5. Is there one string or many strings for the same dictionary? One string is the base case. Many strings justify work on the dictionary first.
6. Can the input be empty, and is it lowercase only? I handle empty input, and I compare characters exactly.

**Brute force:** Repeatedly find one pair of equal neighbors in the string, delete one of the two letters, and start again. Each pass costs $O(n)$ for a string of length $n$, and up to $n - 1$ deletions can happen. Shrinking therefore costs $O(n^2)$. Then compare the result with each word, which costs $O(L)$ for $L$ dictionary characters in total. At $n = 10^5$ the quadratic part is too slow in Python.

**Optimal approach:** The key insight is that a letter survives exactly when it differs from the letter before it. One pass over the string is enough, because the last kept letter is the only memory that the pass needs.

1. Walk through the string. Append a letter only when it differs from the last kept letter.
2. Join the kept letters into the target.
3. Walk through the dictionary and keep each word that is equal to the target.

For `heellp`, the kept letters are `h`, `e`, `l`, `p`, and the target is `help`.

The target is computed once, before the loop over the words. The dictionary words are never shrunk. Shrinking both sides would be a third rule, under which `heellp` would match itself.

**Why it is optimal:** Take a string with no equal neighbors, such as `abab`, and a dictionary that holds only copies of it. Every word matches. If a program skips one letter of the string or of a copy, that letter could be a `z`, and the correct answer would be different. The program must therefore read all $n + L$ characters on such inputs. The solution takes $O(n + L)$ time, so no algorithm has a better worst-case bound. Many other inputs allow an early exit, for example when a word has the wrong length.

**Complexity:** Here $n$ is the length of the string, $k$ is the number of words, and $L$ is the total length of the words.

| Part | Time | Extra space without the output |
|---|---|---|
| `collapse_runs` | $O(n)$ | $O(n)$ |
| `matching_words` | $O(n + k + L)$ | $O(n + k)$ |
| `is_stretched` for a word of length $m$ | $O(n + m)$ | $O(1)$ |
| `stretched_words` | $O(n + k + L)$ | $O(n + k)$ |
| `StretchLookup` construction | expected $O(k + L)$ | $O(k + L)$ |
| `StretchLookup.matches` | expected $O(n + gr)$ | $O(n)$ |

The term $k$ in the space comes from the checked copy of the word references. In the last row, $r$ is the number of runs in the string, and $g$ is the number of words with the same shrunken form.

**Variants:**

1. **Words keep their own double letters:** Split both strings into runs, where a run is a maximal block of equal neighboring letters. The word matches when both strings have the same run letters in the same order, and each run in the string is at least as long as the run in the word.

   This condition is exact. Writing each letter of a word run $c^a$ one or more times gives $c^b$ for any $b \ge a$, and it cannot give $b < a$. Neighboring runs of the word have different letters, so their expansions never merge.

   `is_stretched` checks one word with two pointers and constant extra space. If it runs separately for each word, the bound is $O(kn + L)$, which is the bound that the source gives. A string such as `aaaa...a` with many copies of the word `a` reaches that cost, because each call scans the long run again. `stretched_words` avoids this by storing the runs of the string once. Each run that a word reaches uses up at least one letter of the word, except for the run where the check fails. One word of length $m$ therefore costs $O(m + 1)$, and the full cost drops to $O(n + k + L)$.

2. **Many strings, one dictionary:** Two strings can only match when their shrunken forms are equal. `StretchLookup` groups the words by shrunken form in a hash map and stores the run lengths of each word. A query shrinks the string, reads one group, and compares run lengths. A query can still be slow when many words share one form, such as `a`, `aa` and `aaa`.

   Under the base rule this variant is simpler. Store how often each word appears, and look up the shrunken string.

**Follow-ups:**

1. **Must the repeats be neighbors?** I assume so, because the example only shows neighbors. If repeats can be anywhere, one possible rule keeps only the first copy of each letter. Then `helhp` becomes `help`, and a set of seen letters replaces the comparison with the last kept letter. That rule also turns `banana` into `ban`, so no word that uses a letter twice can ever match. I would ask for an example before I write it.
2. **May matching only remove extra copies?** Yes, under both rules here. In variant 1, at least one copy of each run must stay, and a run that is too short cannot be repaired. That is why `helo` does not match `hello`. If letters could also be added or changed, the task would become an edit-distance search, and that is a different problem.
3. **Which rule would you pick?** I would test the interviewer's intent with `boook` and the words `bok` and `book`. The base rule returns only `bok`, and variant 1 returns both. If the interviewer has no preference, I would choose variant 1, because real dictionaries contain words such as `book` and `hello`. I would say the choice aloud, and I would keep the matching rule in one function so that it is easy to replace.
4. **What if the data is too large for memory?** The dictionary can be read one word at a time, because each word is tested alone. Only the shrunken string or its run list stays in memory. A string that arrives as a stream can be shrunk on the fly with the last letter and a counter. The submitted code first copies the word list so that it can reject bad entries, and I would remove that copy for this case.
5. **What if a stretch needs three or more copies?** Only the run test changes. A run of length $b$ in the string matches a run of length $a$ in the word when $b = a$, or when $b \ge 3$ and $b > a$. The grouping by shrunken form still works, because the run letters must still be equal.
6. **How would you test it?** I would write a small expander that writes each letter of a word one or more times, up to a length limit. For all short strings over two letters, I would compare the expander with the matcher. I would add hand-written cases for a run that is too short, runs in the wrong order, and extra letters at either end. The test file does this.

**Pitfalls:**

- The matching rule is open, and code written before that question may solve the wrong problem.
- Shrinking both strings and comparing them accepts `helo` for `hello`, because it loses the run lengths. It is only a filter for variant 1.
- `"".join(set(s))` removes separated repeats as well, and it loses the order.
- A total letter count is not enough. The string `aab` has more letters `a` than `abb` needs, but it has too few letters `b`.
- A two-pointer loop that stops when one string ends must still check that both strings ended.
- Shrinking the string again for every word costs $O(kn)$.
- The detailed version asks for an empty line when nothing matches. `solve` prints a newline in that case. The sample program in the source writes no final newline, so it prints nothing at all when no word matches. Ask whether the checker compares white space.

**How to say it in the interview:**

1. "Before I code, I want to settle one point. If the string is `boook`, should `book` match, or only `bok`?"
2. "I will also assume that repeats are neighbors, that I only remove copies, and that the output follows the dictionary order."
3. "For the simple rule, I shrink the string once and compare it with every word. This is linear in the input size."
4. "If double letters matter, I compare runs. The letters must agree in order, and each run in the string must be at least as long as the run in the word."
5. "I store the runs of the string once. Then each word costs only its own length, and a long run is not scanned again."
6. "I will trace `heellp` with `help`, then test a run that is too short and extra letters at the end. If many strings share one dictionary, I would group the words by their shrunken form."
