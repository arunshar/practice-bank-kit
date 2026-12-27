# j041: URL or path segment compression (solution)

Only a two-sentence summary of this question was available. The rules for short segments, for joining and for the output limit are mine, and so are the examples. Expect the interviewer's rules to differ in small ways, and settle them before you code.

**Clarifying questions:**
- What happens to a segment with one or two characters? We leave it alone, and we never write a count of 0.
- Does a three-character segment still change, although it gets no shorter? We change it, so `abc` becomes `a1c`.
- How do the extra minor segments merge in Part 2? We join the text without the dots. The first `max_minor - 1` segments stay separate.
- Does the cap apply to each major segment or to the whole path? We apply it to each major segment.
- Are empty segments possible, as in `//` or a trailing `/`? We keep them, because dropping them could change the meaning of the path.
- Is the input a real URL with a scheme and a query string, or plain text with two separators? We treat it as plain text.

**Brute force:** Scan the string one character at a time and append to an output string and to a group string. At each separator, walk over the group again to count its inner characters. Repeated string appends can copy the whole output each time, so the worst case is $O(n^2)$ for $n$ characters. The tests use this version as the reference because it shares no code with the solution.

**Optimal approach:** The two separators form two levels, and `/` is the outer one. The key insight is that each step then becomes small and separate.

1. Split the path on `/` to get the major segments.
2. Split each major segment on `.` to get its minor segments.
3. For Part 2, join the minor segments from index `max_minor - 1` onward when there are more than `max_minor`.
4. Shorten each remaining minor segment. If its length $L$ is at most 2, keep it. Otherwise write the first character, the number $L - 2$, and the last character.
5. Join with `.` and then with `/`.

Step 3 sits between the split and the shortening, so Part 2 adds one small helper and leaves the Part 1 rule untouched. Python's `split` with an explicit separator keeps empty strings, and `join` puts the separators back in the same places.

**Why it is optimal:** The output keeps every `/`, so the number of slashes in the output equals the number in the input. Suppose a correct algorithm skips one input character. We could change that character from `/` to a letter, or from another character to `/`. The slash count would change, but the algorithm would give the same answer, which is wrong for one of the two inputs. So every correct algorithm reads all $n$ characters. Linear time is therefore the best possible, up to a constant factor.

**Complexity:** Parts 1 and 2 take $O(n)$ time and $O(n)$ space. The split pieces and the output each hold at most $n$ characters, because a compressed segment is never longer than the original one.

**Variants:**

*Part 2, cap on the minor segments:* With cap 2, `docs.example.org` splits into `docs`, `example`, `org`. The tail becomes `exampleorg`, and the result is `d2s.e8g`. With a cap of 1, the kept prefix is empty and the whole major segment becomes one piece.

*Variant 1, limit on the output length:* The output length never drops when the cap grows, so we can binary search on the cap. The search range ends at $m$, the largest number of minor segments in any major segment, because a larger cap changes nothing. This takes $O(n (1 + \log m))$ time.

The length claim needs a proof. Raising the cap by one splits a joined tail of length $a + b$ into a segment of length $a$ and a tail of length $b$, and it adds one dot. Let $f(L)$ be the compressed length of a segment with $L$ characters. Then $f(L) = L$ for $L \le 2$, and $f(L)$ is 2 plus the number of digits of $L - 2$ otherwise. We need $f(a+b) \le f(a) + 1 + f(b)$.

- One extra character raises $f$ by at most 1. So when $a \le 2$, $f(a+b) \le a + f(b) = f(a) + f(b)$. The case $b \le 2$ is the same.
- When both are at least 3, let $D$ be the number of digits of the larger of $a - 2$ and $b - 2$. Then $a + b - 2 \le 2(10^D - 1) + 2 = 2 \cdot 10^D$, which has at most $D + 1$ digits. So $f(a+b) \le D + 3$. The longer part contributes $D + 2$ and the shorter one at least 3, so the bound holds.

*Variant 2, one character at a time:* Yield the first character of a segment at once. Keep only the segment length and the most recent character. At a separator, yield the count and the last character, and then yield the separator. The end of the input closes the last segment. This takes $O(n)$ time and a constant number of variables.

**Follow-ups:**

1. **Can the original path be recovered?** It cannot be recovered from the result alone. `cat` and `cut` both become `c1t`. The input `c1t` also becomes `c1t`. Keep a table from the short form to the original if you need the way back.
2. **How would you find collisions and keep the short forms distinct?** Group the paths in a dictionary keyed by the compressed form. A group with two or more different paths is a collision. Then keep a longer prefix for the paths in that group, or add a short suffix, and check the new forms against all of the existing ones. A stable suffix is safer in a live system, because a longer prefix can change old short forms when a new path arrives.
3. **What if you compress first and join afterwards?** The answers differ. For `a.hello.world` with cap 2, joining first gives `a.h8d`. Compressing first gives `h3o` and `w3d`, which join into `h3ow3d`. Shortening that again gives `h4d`, and the 4 counts characters of the short form. The summary puts the cap before the compression, so we join first.
4. **What if the dropped dots should count?** Join the tail with `.` in place of the empty string, so `example.org` gives `e9g`. This has a trap. A tail such as `.b` has only two characters and stays as it is, so `a..b` with cap 2 would still hold three minor segments. A tail that ends with a dot has the same problem. Agree on a rule for empty segments first.
5. **How would you handle a full URL?** Parse it first with a real URL parser such as `urllib.parse.urlsplit`. Compress only the host and the path, and leave the scheme and the port alone. Decide whether to drop or keep the query string, because it can hold private data. Leave percent escapes encoded until after the split, because `%2F` decodes to `/` and would create a false separator.
6. **Which tests come first?** Start with lengths 0 to 4 for one segment. Then test doubled and trailing separators, a cap just below, at and above the number of minor segments, and a cap of 1. Add one long segment so that the count has two digits.

**Pitfalls:**
- `ab` must not become `a0b`, and a one-character segment must not be printed twice.
- The slice for the kept prefix ends at `max_minor - 1`. Using `max_minor` leaves one segment too many.
- An off-by-one in the cap check is easy to make. Exactly `max_minor` segments must come out unchanged, and `max_minor + 1` segments must be joined. In this code, `<` in place of `<=` gives the same result, because joining a single segment returns that segment.
- `split()` with no argument splits on whitespace. It does not do this job.
- Dropping empty segments turns `/api//v1/` into a different path.
- A cap of 0 makes the slice index -1 in Python, which quietly gives a wrong answer. Reject it.
- A regular expression that looks for three or more characters works for Part 1, but Part 2 is harder to add to it.

**How to say it in the interview:**
1. "I will restate the rule. Each piece between separators keeps its first and last character, and the middle becomes a count."
2. "Before I code, I want to confirm three cases: pieces with one or two characters, empty pieces, and how extra pieces merge in the next part."
3. "I will write one helper for a single piece and test it on lengths 0 to 4. Then I will split on the slash, split on the dot, and join back."
4. "For the cap, I will add one step between the split and the helper. It joins everything from position cap minus 1 onward."
5. "I will run a cap below, at and above the number of pieces, and then a cap of 1."
6. "The time is linear, and it has to be, because any unread character could be a slash. If the input does not fit in memory, I can keep only the length and the last character of the current piece."
