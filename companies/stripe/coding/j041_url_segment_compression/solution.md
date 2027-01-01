# j041: URL or path segment compression (solution)

**Clarifying questions:**
- Can a minor part have one character? The formula gives a count of $-1$ for it. We keep such a part unchanged, and the helper `compress_word` also supports the other two choices.
- Are empty parts possible, as in `//` or a trailing `/`? We keep them, because dropping them could change the meaning of the path.
- Does `ab` become `a0b`? Yes. The formula holds for every length of at least 2.
- How do the extra minor parts merge in Part 2? We join their original characters without the dots. The first `m - 1` parts stay separate.
- Does the cap apply to each major part or to the whole string? It applies to each major part.
- Is the input a real URL with a scheme and a query string, or plain text with two separators? We treat it as plain text.

**Brute force:** Scan the string one character at a time and append to an output string and to a group string. At each separator, walk over the group again to count its inner characters. Repeated string appends can copy the whole output each time, so the worst case is $O(n^2)$ for $n$ characters. The tests use this version as the reference because it shares no code with the solution.

**Optimal approach:** The two separators form two levels, and `/` is the outer one. The key insight is that the rule for one part does not care whether its text is one original part or several parts joined together. So Part 2 needs one new step and no new rule.

1. Split the string on `/` to get the major parts.
2. Split each major part on `.` to get its minor parts.
3. For Part 2, join the minor parts from index `m - 1` onward when there are more than `m`.
4. Shorten each remaining minor part. Write the first character, the number $L - 2$, and the last character.
5. Join with `.` and then with `/`.

Step 3 works on the original text, before anything is compressed. In Example 2, `comabc` therefore starts with the `c` of `com` and ends with the `c` of `abc`. Python's `split` with an explicit separator keeps empty strings, and `join` puts the separators back in the same places.

**Why it is optimal:** The output keeps every `/`, so the number of slashes in the output equals the number in the input. Suppose a correct algorithm skips one input character. We could change that character from `/` to a letter, or from another character to `/`. The slash count would change, but the algorithm would give the same answer, which is wrong for one of the two inputs. So every correct algorithm reads all $n$ characters. Linear time is therefore the best possible, up to a constant factor.

**Complexity:** Parts 1 and 2 take $O(n)$ time and $O(n)$ space. Only a part of two characters grows, and it grows to three. The output therefore has at most $1.5n$ characters. Variant 1 takes $O(n)$ time and a constant number of variables. Variant 3 costs the same as Part 2.

**Variants:**

*Variant 1, one character at a time:* Yield the first character of a part at once. Keep only the length of the open part, its most recent character, and the number of minor parts in this major part. At a separator, yield the count and the last character, and then yield the separator. With a cap, the part number `m` is the last one allowed. When it is open, a dot is dropped and the counting goes on until a slash or the end of the input. The code never asks how many minor parts end up in that last part, and the rule gives the right answer for one as well as for many. The end of the input closes the open part.

*Variant 2, limit on the output length:* The output length never drops when `m` grows, so we can binary search on `m`. The search range ends at $M$, the largest number of minor parts in any major part, because a larger cap changes nothing. This takes $O(n (1 + \log M))$ time.

The length claim needs a proof. Raising the cap by one splits a joined tail of length $a + b$ into a part of length $a$ and a tail of length $b$, and it adds one dot. Let $f(L)$ be the compressed length of a part with $L$ characters. Then $f(0) = 0$, $f(1) = 1$, and $f(L)$ is 2 plus the number of digits of $L - 2$ for $L \ge 2$. We need $f(a+b) \le f(a) + 1 + f(b)$.

- When $a = 0$, the left side is $f(b)$, so the claim holds.
- One extra character raises $f$ by at most 2, which happens from length 1 to length 2. So when $a = 1$, $f(1+b) \le f(b) + 2 = f(1) + 1 + f(b)$. The cases $b = 0$ and $b = 1$ are the same.
- When both are at least 2, let $D$ be the number of digits of the larger of $a - 2$ and $b - 2$. Then $a + b - 2 \le 2(10^D - 1) + 2 = 2 \cdot 10^D$, which has at most $D + 1$ digits. So $f(a+b) \le D + 3$. The longer part contributes $D + 2$ and the shorter one at least 3, so the bound holds.

*Variant 3, no zero counts:* Only the helper for one part changes. It returns the text when the length is at most 2. The result is then never longer than the input, which is the point of that rule.

**Follow-ups:**

1. **Which choice for a one-character part?** It depends on who reads the output. Keeping `c` is the shortest form, but the output parts no longer share one shape. Writing `c0c` keeps the shape, but `cc` also becomes `c0c`, so two inputs collide. Rejecting is right when the input format promises at least two characters, because then a single character is an error in the data. I would ask first and keep the character when nobody has a preference.
2. **Can the original string be recovered?** It cannot be recovered from the result alone. `cat` and `cut` both become `c1t`. The input `c1t` also becomes `c1t`. Keep a table from the short form to the original if you need the way back.
3. **How would you find collisions and keep the short forms distinct?** Group the strings in a dictionary keyed by the compressed form. A group with two or more different strings is a collision. Then keep a longer prefix for the strings in that group, or add a short suffix, and check the new forms against all of the existing ones. A stable suffix is safer in a live system, because a longer prefix can change old short forms when a new string arrives.
4. **What if you compress first and join afterwards?** The answers differ. For the source input with `m = 2`, the compressed parts `c1m` and `a1c` join into `c1ma1c`. That shortens to `c4c`, which looks right by accident. For `a.hello.world`, joining first gives `a.h8d`. Compressing first gives `h3o` and `w3d`, and the result `h4d` counts characters of the short form. The statement says to use the original characters.
5. **What if the dropped dots should count?** Join the tail with `.` in place of the empty string, so `com.abc` gives `c5c`. Empty parts then need a new rule. In `a..b` with `m = 2`, the tail is `.b`, and its compressed form is `.0b`. That adds a third dot-separated part and breaks the cap.
6. **How would you handle a full URL?** Parse it first with a real URL parser such as `urllib.parse.urlsplit`. Compress only the host and the path, and leave the scheme and the port alone. Decide whether to drop or keep the query string, because it can hold private data. Leave percent escapes encoded until after the split, because `%2F` decodes to `/` and would create a false separator.
7. **Which tests come first?** I start with the empty string, a one-character part, and parts of two and three characters. Then I test a major part with exactly `m` minor parts and one with `m + 1`. The case `m = 1` checks an empty prefix, and the joined part `g10c` checks a count with two digits. If the code is done, I use the time that is left for these tests and not for Part 3.

**Pitfalls:**
- The count can have several digits. Code that writes `chr(ord("0") + count)` or reserves one place for the count fails on `g10c`. In a language with character arrays, append the count digit by digit. The source suggests a drill for this: compress runs in place on a character array, with one pointer that reads and one that writes.
- The slice for the kept prefix ends at `m - 1`. Using `m` leaves one part too many.
- Exactly `m` minor parts must come out unchanged, and `m + 1` parts must be joined. In this code, `<` in place of `<=` gives the same result, because joining a single part returns that part.
- `w[0] + str(len(w) - 2) + w[-1]` turns the single character `c` into `c-1c`, and it raises `IndexError` for an empty part.
- The Part 2 example with `m = 2` does not show the mistake of joining compressed parts, because both orders give `c4c`. The example with `m = 1` does show it. There the compressed parts join into `g4ec1ma1c`, and the wrong result is `g7c`.
- `split()` with no argument splits on whitespace. It does not do this job.
- A cap of 0 makes the slice index -1 in Python, which quietly gives a wrong answer. Reject it.

**How to say it in the interview:**
1. "I will restate the rule. Each part between separators keeps its first and last character, and the middle becomes a count."
2. "Before I code, I want to confirm two cases: a part with one character, where the count would be negative, and empty parts."
3. "I will write one helper for a single part. Then I split on the slash, split on the dot, and join back."
4. "For the cap, I add one step between the split and the helper. It joins the original text from position m minus 1 onward, and the helper does not change."
5. "I will run the cap at 2, 5 and 1. The last one gives a count with two digits."
6. "Both parts are linear. If the input is a stream, I keep only the length, the last character and the number of parts, and I stop cutting at dots once I reach the last allowed part."
