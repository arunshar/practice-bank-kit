# p144: Every start position of a pattern in a string, also as a generator

**Clarifying questions:**

- Do overlapping matches count? Yes.
- Can the pattern be empty? No.
- Is the whole text in memory, or does it arrive piece by piece? The list form has the whole string. The generator form should also work on a stream.
- What should the generator give back: `True`, the index or the matched text? I use the start index, because it holds the most information.
- Is the match case-sensitive? Yes.

**Brute force:** For every index, compare the slice of $s$ with the pattern. With $n$ characters in the text and $m$ in the pattern, this takes up to $O(nm)$ time. At the limits of the source that is about $10^7$ character comparisons, which is acceptable. It is a fair first answer. It needs the last $m$ characters of the text in memory, and it repeats comparisons on texts such as `aaaa...`.

**Optimal approach:** Read the text once and remember one number, `matched`. It is the length of the longest start of the pattern that the text read so far ends with. This is the Knuth-Morris-Pratt (KMP) algorithm.

The key insight is that a failed comparison does not make us read old characters again. The last `matched` characters of the text are equal to the start of the pattern. So the pattern alone tells us which shorter start can still continue. We compute these fallbacks once.

1. For each prefix of the pattern, compute the length of its longest border. A border is a shorter string that is both the start and the end of the prefix. For `aabaa` the lengths are `[0, 1, 0, 1, 2]`.
2. For each text character, compare it with `pattern[matched]`. While they differ and `matched` is above 0, set `matched` to the border of the current prefix.
3. If they are equal now, add 1 to `matched`.
4. If `matched` equals $m$, report the index `position - m`, where `position` counts the characters read. Then fall back to the border of the whole pattern, because the next match can overlap this one.

Here is the run for the text `aabaaabaa` and the pattern `aabaa`:

| Index | Character | `matched` before | Fallbacks | `matched` after | Report |
|---|---|---|---|---|---|
| 0 | a | 0 | none | 1 | |
| 1 | a | 1 | none | 2 | |
| 2 | b | 2 | none | 3 | |
| 3 | a | 3 | none | 4 | |
| 4 | a | 4 | none | 5, then 2 | 0 |
| 5 | a | 2 | 2 to 1 | 2 | |
| 6 | b | 2 | none | 3 | |
| 7 | a | 3 | none | 4 | |
| 8 | a | 4 | none | 5, then 2 | 4 |

**Why it is optimal:** Take the text with $n$ letters `a` and the pattern with $m$ letters `a`, where $n \ge m$. Every index from 0 to $n - m$ is a match. If an algorithm skips any character of the text or of the pattern, that character could be a `b`, and the answer would be different. So every correct algorithm must read all $n + m$ characters on this input. The time is $\Omega(n + m)$ in the worst case, and KMP meets this bound. On other inputs, methods such as Boyer-Moore can skip parts of the text. I do not claim that the $O(m)$ memory is the minimum. The two-way algorithm needs only constant extra memory when the text stays in memory.

**Complexity:** Let $z$ be the number of reported matches. For variant C, let $M$ be the total length of the distinct patterns.

| Function | Time | Extra space without the output |
|---|---|---|
| `find_pattern` | $O(n + m)$, and $O(1)$ when $m > n$ | $O(m)$ |
| `iter_pattern` | $O(n + m)$ for the whole text | $O(m)$ plus the current piece |
| `find_separate_matches` | $O(n + m)$ | $O(m)$ |
| `find_patterns` | $O(n + M + z)$ expected | $O(M)$ |

The loop over fallbacks does not break the linear bound. Each character raises `matched` by at most 1, and each fallback lowers it by at least 1. So there are at most $n$ fallbacks in the whole run. The same argument covers the border table. In `find_patterns`, reading the input list adds the length of repeated patterns, and the word "expected" comes from the dictionaries.

**Variants:**

- **A, generator:** The loop already reads the text from left to right and needs no old characters. I move it into a generator, and `yield` the index where the list version would append it. The state survives between pieces, so a match that crosses pieces needs no extra code. The pattern is checked in a normal function that returns the generator. In a single generator function, the check would run only when the caller asks for the first value.
- **B, no shared characters:** After a match, set `matched` to 0. The scan then forgets the characters of the match, so the next match must start behind it. Picking the earliest match each time also gives the largest possible number of separate matches, because it leaves the most text for the rest.
- **C, many patterns:** One run per pattern costs $O(kn + M)$ for $k$ patterns. The Aho-Corasick automaton reads the text once. It puts all patterns into a trie, and a failure link from each node replaces the border table. Several patterns can end at the same character, such as `she` and `he`. A second link jumps straight to the next shorter pattern that ends there, so each step along it reports one match.

**Follow-ups:**

1. **The built-in search:** `s.find(pattern, i + 1)` in a loop is short, and I would use it in real code for ordinary text. It has two weak points. Each call compares up to $m$ characters again, so `aaaa...` with a long pattern of `a` takes $O(nm)$ in total. It also needs the whole text in memory. `re.finditer` with an escaped pattern skips overlapping matches, so it solves variant B.
2. **Memory and delay:** The generator keeps the pattern, the border table and two counters, which is $O(m)$. It does not store old text. One character can cause up to $m - 1$ fallbacks, for example a `b` after many letters `a` with a pattern of only `a`. The average over the text stays constant. If every character needs a fixed time limit, a full transition table gives one lookup per character. It costs $O(m\sigma)$ memory for an alphabet of $\sigma$ characters.
3. **Stopping early:** A generator runs only when the caller asks for the next value. After the first match it stays paused at the `yield`, and it reads no more text. When the caller drops it, Python closes it. The text source itself may need its own `close` call, for example for a file or a network stream.
4. **Ignoring case:** For ASCII text I convert the pattern and each piece with `lower()`, which keeps all lengths. General Unicode is harder, because some characters change length. `"ß".casefold()` gives two letters, so the indexes would no longer fit the original text. I would then keep a map from converted positions to original ones.
5. **The `?` wildcard:** No. The border table depends on the rule that two characters equal to a third one are equal to each other. With a wildcard, `a` fits `?` and `?` fits `b`, but `a` does not fit `b`. The direct $O(nm)$ comparison still works. A bitset version keeps one bit per pattern prefix and updates all of them with a shift and an AND for each character.
6. **Many machines:** Give each machine one block of the file plus the next $m - 1$ characters. A match then lies completely inside the part of the machine where it starts. Each machine reports only matches that start in its own block, so nothing is reported twice. Add the offset of the block to each index. Blocks are cut by bytes, so text that is not ASCII also needs care at the edges of characters.
7. **Tests:** I compare with slices on all short strings over two letters, because a small alphabet creates many overlaps. I add a pattern longer than the text, a match at each end, and a long text of one repeated letter. For the generator I count how many characters it has read when each signal arrives.

**Pitfalls:**

- Resetting `matched` to 0 after a match loses overlapping matches. Example 2 catches this.
- Leaving `matched` at $m$ after a match makes the next comparison read `pattern[m]`, which does not exist.
- Moving the text position back after a mismatch gives the quadratic method again, and it fails on a stream.
- Using `if` in place of `while` for the fallback stops too early. One fallback may not be enough.
- Searching each piece alone misses matches that cross two pieces.
- `re.finditer` also treats characters such as `.` and `*` as special unless the pattern is escaped.

**How to say it in the interview:**

1. "Overlapping matches count, and the generator should report a match as soon as its last character arrives."
2. "The direct way compares a slice at every index. That is $O(nm)$, and it is fine for these limits."
3. "To read each character once, I keep the length of the longest pattern start that the text currently ends with."
4. "On a mismatch I fall back to the longest border of that start. I compute the borders from the pattern once."
5. "After a full match I also fall back to the border, so that overlapping matches are found."
6. "That gives $O(n + m)$ time and $O(m)$ memory. The same loop with `yield` is the generator, and it works on a stream."
7. "I will trace `aaaa` with `aa`, and then a mismatch that needs two fallbacks."
