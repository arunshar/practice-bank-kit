# g034 solution: FDE string cleanup and transformation round

The report only names the theme, so the five tasks here are a reconstruction. Each one is a common cleanup step, and each has a one-pass solution built on a small amount of state or a stack.

**Clarifying questions:**

1. What counts as whitespace? Do tabs, newlines and non-breaking spaces all collapse to one space?
2. Should invisible control characters be deleted, or turned into spaces?
3. Do I lower-case with `lower()`, or should I use full Unicode case folding and NFKC normalization?
4. Is the input ASCII, or can it hold any Unicode text?
5. Does the whole input fit in memory, or does it arrive as a stream?
6. For the replacement table, do replacements chain, and which key wins when two keys start at the same place?
7. What should an empty input or an all-whitespace input return?

The interviewer in this report was hard to understand. Restating each rule back with a tiny example ("so `a \t b` becomes `a b`, correct?") is the fastest way to confirm a rule.

**Brute force:**

- Base task: apply each rule as a separate full pass. One pass removes control characters, a loop finds the first pair of adjacent spaces and replaces it with one space until no pair remains, and then the code strips and lower-cases. The repeated replace loop costs $O(n^2)$ in the worst case, such as one long run of spaces.
- Variant A: find the first marker, cut it and the character before it, and repeat. That is $O(n^2)$.
- Variant B: scan for any block of `k` equal characters, cut it, and restart the scan. Each pass removes `k` characters, so there are at most $O(n / k)$ passes of $O(n)$ each, which is $O(n^2 / k)$ and so $O(n^2)$ for a fixed `k`.
- Variant C: at each position, test every key with `startswith`. That is $O(n \cdot m \cdot L)$ for `m` keys of length at most `L`.

**Optimal approach:**

- **Base task:** Scan once and keep one flag, `pending_space`. A whitespace character only sets the flag, and only when some real character is already in the output. A real character first writes one space if the flag is set, then writes itself in lower case. A control character is skipped and does not touch the flag. Leading whitespace never sets the flag, and trailing whitespace leaves the flag set with nothing after it, so trimming happens without extra work.
- **Variant A (backspace):** Use a stack. A normal character is pushed, and a marker pops if the stack is not empty. The stack at the end is the answer.
- **Variant B (k-duplicates):** Use a stack of `(char, run_length)` pairs. When the next character matches the top, increase the count. When the count reaches `k`, pop the pair. The pop exposes the previous run, so a new block that forms across the gap is merged on the very next character with no rescan.
- **Variant C (longest-match replace):** Build a trie of the keys once. At position `i`, walk the trie along the text and remember the deepest node that ends a key. Emit that key's replacement and jump past it. If no key ended, copy one character and move one step.
- **Variant D (case conversion):** Scan once and decide at each letter or digit whether a word boundary sits before it. The two boundary tests are "lower or digit, then upper" and "upper, then upper followed by lower". Non-alphanumeric characters close the current word. Then join the lower-cased words with `_` for snake_case, or capitalize every word after the first for camelCase.
- **Variant E (streaming):** Move the base task's state, `started` and `pending_space`, into an object so it survives between chunks. A whitespace run split across chunks is still one run, because the flag carries over.

The key insight for all five is the same. Each rule only needs to look at a small, fixed amount of the past, such as one flag, the top of a stack, or the current trie node. So one left-to-right pass with that state replaces many full passes.

**Why it is optimal:**

Every output depends on every input character. A control character or a marker anywhere can change the result, so any correct algorithm must read all $n$ characters. That gives a lower bound of $\Omega(n)$, and the base task and Variants A, B, D and E meet it. The output can be as long as the input, so $O(n)$ space for the output is also required.

For Variant C, the trie walk from position `i` stops after at most `L` steps, so the scan costs $O(n \cdot L)$. The trie build adds $O(\sum |key|)$, and writing the output adds its length, which can be much longer than the input. Aho-Corasick can remove the factor `L` with failure links, giving $O(n + \sum |key| + \text{output})$. Leftmost-longest matching with jumps needs extra care on top of the standard automaton, so I would only build it when keys are long. For short keys such as street abbreviations, the plain trie is simpler and fast enough.

**Complexity:**

| Task | Time | Extra space |
|---|---|---|
| Base normalize | $O(n)$ | $O(n)$ output |
| A backspace | $O(n)$ | $O(n)$ stack |
| B k-duplicates | $O(n)$ | $O(n)$ stack |
| C replace | $O(n \cdot L + \sum \lvert key \rvert + \text{output})$ | $O(\sum \lvert key \rvert)$ trie plus the output |
| D case conversion | $O(n)$ | $O(n)$ |
| E streaming | $O(\text{chunk})$ per call | $O(1)$ state |

**Variants:**

- **A:** The solution is a stack in place of the flag. If the interviewer asks for $O(1)$ extra space to compare two such strings (the classic "backspace compare"), scan both strings from the right and keep a count of pending deletions.
- **B:** The stack stores counts, so each character is pushed and popped at most once. Storing counts is what keeps it linear. A stack of plain characters would need to count back `k` items each time.
- **C:** The `Replacer` class builds the trie once and reuses it across many records. That matters in a data pipeline, where the table is fixed and the records number in the millions.
- **D:** The same `split_words` function feeds both output styles. Adding kebab-case or PascalCase is one more join line.
- **E:** The output lags by at most one space, because the code cannot tell whether a gap is trailing until the next real character arrives. `finish()` drops that last pending gap.

**Follow-ups:**

1. **Unicode:** Apply `unicodedata.normalize("NFKC", s)` first. It maps full-width digits to ASCII digits and merges composed and decomposed accents, so equal text compares equal. Use `casefold()` in place of `lower()` for matching, because `casefold()` maps the German sharp s to `ss`. Both can change the string length, so apply them before the one-pass scan and never inside a loop that relies on fixed indexes. Removing accents (`café` to `cafe`) is a separate product decision, done with NFD and dropping category `Mn`.
2. **`+=` versus join:** Python strings are immutable, so `s += c` can copy the whole string on each step and cost $O(n^2)$. CPython sometimes optimizes this in place, but the optimization is not guaranteed. Appending to a list and calling `"".join` once is reliably $O(n)$.
3. **Regular expressions:** `" ".join(s.split())` and `re.sub(r"\s+", " ", s)` are fine for the base task, and I would say so in the room. They are risky when the rule depends on state, such as backspaces or chained deletions, which a regex cannot express. Regex patterns with nested quantifiers can also backtrack badly on hostile input. Many interviewers want the manual pass to see the state handling, so I would offer the regex as a one-line check and then write the loop.
4. **100,000 keys:** The trie still works, and its size is the total key length. To remove the factor `L` in the scan, build Aho-Corasick automaton links. For memory, store children in a dictionary per node only where needed, or use a double-array trie. If all keys are whole words, a simpler plan is to split the text on word boundaries and use one hash-map lookup per word.
5. **Idempotence:** `normalize(normalize(s)) == normalize(s)` holds, and the tests check it. It matters because pipelines retry and re-run jobs. A step that is idempotent can be applied twice without damage. Variant C is not idempotent (`a` to `aa` keeps growing), so a replay must skip records it has already processed.
6. **Pipeline and order:** Represent each step as a function from string to string and keep an ordered list of steps in config. Order matters. Take `"a  #b"` with two spaces. With backspaces first, the marker deletes one space and the result is `"a b"`. With whitespace collapse first, the two spaces become one, the marker deletes it, and the result is `"ab"`. So the agreed order must be written down. Replacement should run after lower-casing if the table keys are lower case. The test `test_order_matters` shows two orders giving different results.
7. **Testing customer rules:** Turn every example from the customer into a table test first. Then add a brute force that follows the rule text literally, and compare it to the fast code on thousands of random seeded inputs. Add property tests such as idempotence and "no letters invented or lost". Finally, run the code on a sample of the real export and diff before and after, so the customer can sign off on actual records.

**Pitfalls:**

- Writing a space for a leading whitespace run. The fix is to set the flag only after real output exists.
- Turning a control character into a space. That splits `a\x00b` into two words, which the rules say not to do.
- Forgetting non-ASCII whitespace such as ` `. Checking only `== " "` misses it.
- Popping from an empty stack on a leading backspace marker.
- In Variant B, storing plain characters and checking the last `k` items each time. That is correct but slow, $O(nk)$.
- In Variant C, committing to the first key found in the trie walk. The code must keep walking and remember the longest key that ends. It must also fall back to one character when a longer key's prefix matches but never completes, as in `"abx"` with key `"abc"`.
- In Variant C, rescanning the replacement text. That makes `{"a": "aa"}` loop forever.
- In Variant D, splitting every capital in `HTTPServer` into separate letters. Only the last capital before a lower-case letter starts a new word.
- In Variant E, emitting a pending space at the end of a chunk. The next chunk might be all whitespace, and the space would then be trailing.

**How to say it in the interview:**

1. "Let me restate the rules with a tiny example to make sure I have them right." Confirm whitespace, control characters, case and empty input.
2. "The simple version is several passes, or one regex. That works, but repeated replace loops can be quadratic, and some rules need state a regex cannot hold."
3. "Each rule only needs a little memory of the past, so I will do one pass with a flag, or a stack for the deletion rules." Write the base function and narrate the flag.
4. "Here are my tests: the examples, empty input, all whitespace, a leading and trailing run, and a control character between letters." Walk one example by hand.
5. For each added variant, name the state first ("stack of char and count", "trie of keys, keep the longest match") and then code it.
6. Close with complexity, then offer the production points: NFKC and casefold, streaming state, idempotence, and the order of pipeline steps.
