# m020 solution: check an abbreviation

**Clarifying questions:**

- Do neighboring digits form one number? The statement says yes, so `12` means twelve.
- Is a leading zero, or a plain `0`, invalid? The statement says yes.
- Must the short form cover the whole word? Yes, so a match of only the first part is not enough.
- Can the word contain digits? The constraints say no. This matters, because a digit in `abbr` would then have two meanings.
- Can the inputs be much larger than 20 and 10 characters? This decides whether a huge number needs care.

**Brute force:** Build every short form of the word and look for `abbr` among them. Each letter is either kept or replaced, so a word of $n$ letters has $2^n$ short forms. The cost is $O(2^n \cdot n)$ time. For $n = 20$ this is about a million strings, which is wasteful but correct. The tests use this idea as a reference on short words.

**Optimal approach:** Read `abbr` once from left to right. Keep `pos`, the number of letters of the word that are already covered, and `count`, the number that is being read.

1. On a digit, return `False` if it is `0` and no number is open. Otherwise set `count = count * 10 + digit`. Return `False` if `count` is larger than the number of letters left.
2. On a letter, first add `count` to `pos` and reset `count` to 0. Then require `pos < n` and `word[pos] == letter`, and add 1 to `pos`.
3. At the end, return whether `pos + count == n`.

The key insight is that `abbr` leaves no choices. Each number moves the position by a fixed amount, and each letter is checked at one known position. There is nothing to search and nothing to undo.

An open number is never 0, because a number cannot start with `0`. So `count == 0` safely means that no number is open, and no extra flag is needed.

**Why it is optimal:** Take any input whose answer is `True`. Every character of `abbr` can be changed to another character of the same kind so that the answer becomes `False`:

- A letter can be changed to a different letter, and then it fails at the same position.
- A digit can be changed to another digit. This either creates a leading zero or changes the number, and then the total length no longer equals $n$.

A method that skips a character of `abbr` cannot tell these two inputs apart. So any correct method must read all $|abbr|$ characters on such an input, and the scan reads each one once.

**Complexity:** The time is $O(|abbr|)$. It does not depend on the word length, because Python knows `len(word)` without a scan. The extra space is $O(1)$. The value of `count` stays below $10n + 10$, because the scan stops as soon as it is too large.

**Variants:**

- **List every short form:** `all_abbreviations` goes through the $2^n$ choices of which letters to replace, and it writes each run of replaced letters as one number. Two different choices never give the same string, because the string shows which positions were kept. So there are exactly $2^n$ results and no duplicates to remove. Building them takes $O(2^n \cdot n)$ time. Sorting adds $O(2^n \cdot n)$ comparisons, and each one looks at up to $n$ characters. Backtracking also works, and it is the form many interviewers expect.
- **One short form, many words:** `words_matching` reads `abbr` once. The result is a required length and a small table from position to letter. Each word is then rejected by its length in $O(1)$ time, or checked at the fixed letters only. The worst case is $O(|abbr| + W \cdot |abbr|)$ for $W$ words, plus one pass to find the longest word. This is the same bound as calling the base function $W$ times, but the length check removes most words in a mixed list.

**Follow-ups:**

1. **A very long `abbr`:** The scan stays linear, because it compares `count` with the letters left after every digit. Without that check, a run of $d$ digits builds an integer with $d$ digits, and the repeated multiplication costs $O(d^2)$ in Python. In C++ or Java the number would overflow, and a wrapped value could give a wrong `True`. Slicing the run and calling `int` is also risky, because recent Python versions raise `ValueError` above 4,300 digits by default.
2. **Characters arrive one at a time:** The loop already works this way. Its whole state is `pos` and `count`, so I would move them into a small class with `feed(ch)` and `finish()`. A failure can be reported at once. Success is known only at `finish()`, because a later character can still break the match.
3. **Digits in the word:** The format becomes ambiguous. For the word `a1`, the text `a1` could keep the `1`, or it could replace one character. I would first ask for an escape rule, such as a backslash before a literal digit, which keeps the single scan. If the format cannot change, I would use dynamic programming over pairs (position in word, position in `abbr`), where each digit may be literal or may start a number.
4. **Shortest short form that is unique in a dictionary:** Only words of the same length can conflict. For each of them, compute a bitmask of the positions where it differs from the target. A short form is unique exactly when its kept letters hit every one of these masks. Then search over the sets of kept letters and take the shortest form, and prune when the current length already reaches the best one. The search is exponential in the word length in the worst case, so it fits short words only.
5. **Tests by hand:** I would trace `a2e` for a mismatch, `5` for a number at the end, `a3` for a word that is not finished, `a5` for a number that goes too far, `a04` for a leading zero, and `10` on a ten-letter word for a zero that is allowed.

**Pitfalls:**

- Forgetting to add the last number makes `5` fail for `apple`.
- Returning `True` when `abbr` ends, without comparing with `n`, accepts `a3` for `apple`.
- Rejecting every `0` breaks `10`. Only a zero at the start of a number is invalid.
- Reading `word[pos]` without the bounds check raises `IndexError` on `5e` for `apple`.
- Using `count >= n - pos` as the stop rule rejects a number that ends exactly at the end of the word.
- `str.isdigit` returns `True` for characters such as a superscript two, and `int` then fails on it. The code compares with the ten ASCII digits.

**How to say it in the interview:**

1. "I will restate the rules: digits join into one number, there are no leading zeros, and the short form must cover the whole word."
2. "I could generate every short form, but there are $2^n$ of them. The abbreviation already tells me exactly where to go, so one pass is enough."
3. "I keep my position in the word and the number I am reading. A digit extends the number, and a letter closes the number and must match."
4. "I stop early when the number is larger than what is left. That also protects me from overflow."
5. "I will trace `i12iz4n`. The position goes 0, 1, 13, 14, 15, 19, 20, and 20 is the word length, so the answer is true."
6. "The time is linear in the abbreviation and the space is constant. I would test the leading zero, the number at the end, and the number that goes one too far."

The full October report placed this as the second question of an E6 phone screen, and another E6 screen placed it first. Aim to finish it in about ten minutes, so that there is time for a follow-up. That time target is my advice, and it does not come from the source.
