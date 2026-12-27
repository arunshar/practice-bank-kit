# m040 solution: Decide whether a string is a valid number

**Clarifying questions:**

- Are `"1."` and `".1"` both valid? I assume yes, because one digit anywhere in the mantissa is enough.
- Are spaces around the number allowed? I assume no, as the rules say.
- Do only ASCII digits count, and are leading zeros legal? I assume yes to both.
- Are `inf`, `nan`, hexadecimal and digit separators out of scope? I assume yes.
- Do you want only a yes or no answer, or the value too? I assume yes or no.
- Can the text be too large for memory? This question prepares the known follow-up.

**Brute force:** Apply the written rules directly. Try every `e` or `E` as the start of the exponent, and try every `.` as the decimal point. Check the pieces on both sides of each split. There are at most $n$ choices for each split and each check costs $O(n)$, so $O(n^3)$ is a safe upper bound. The slices use $O(n)$ extra space. The test file uses this version as its reference.

**Optimal approach:** Read the string once from left to right. The key insight is that the past matters only through the kind of part you are in. You never need the earlier characters themselves. For example, after `12` and after `98765` the set of legal continuations is the same.

Eight states are enough. A blank cell means that the string is invalid.

| State (what was just read) | sign | digit | point | e or E | May end here |
|---|---|---|---|---|---|
| start | sign | integer | bare point | | no |
| sign | | integer | bare point | | no |
| integer | | integer | fraction | exponent mark | yes |
| bare point | | fraction | | | no |
| fraction | | fraction | | exponent mark | yes |
| exponent mark | exponent sign | exponent digits | | | no |
| exponent sign | | exponent digits | | | no |
| exponent digits | | exponent digits | | | yes |

The split between bare point and fraction decides the hard cases. In `1.` the point follows a digit, so the scan goes straight to fraction, and the string may end. In `.` the scan is in bare point, and it still needs a digit.

A scan with three flags (digit seen, point seen, exponent seen) works too. It needs one extra care: the digit flag must be reset to false when the exponent starts. Without the reset, `1e` passes. I prefer the table because each edge case is one visible cell.

**Edge walk:** These are the seven inputs from the source.

| Input | States visited | Result |
|---|---|---|
| `"."` | bare point | `False` |
| `".1"` | bare point, fraction | `True` |
| `"1."` | integer, fraction | `True` |
| `"1e"` | integer, exponent mark | `False` |
| `"+.8"` | sign, bare point, fraction | `True` |
| `"4e+"` | integer, exponent mark, exponent sign | `False` |
| `" 3 "` | the first space has no kind, so the scan stops | `False` |

**Why it is optimal:** Take any valid string of length $n$ and an algorithm that answers `True` without reading some position. Replace the character at that position with a space. The algorithm sees the same input and still answers `True`, but the new string is invalid. So a correct algorithm must read all $n$ characters of a valid string, and $\Omega(n)$ time is needed. The scan matches this bound.

**Complexity:** The time is $O(n)$, with three dictionary lookups per character. The extra space is $O(1)$, because only the current state is kept. An invalid string stops at the first character that has no legal move.

**Variants:**

1. **Return the value:** `parse_number` checks the string first and then splits it at the exponent and at the point. The coefficient is the integer spelled by all mantissa digits. The power is the exponent minus the number of fraction digits. The result is exact, while a float rounds `0.1` and overflows on `1e999`. Validation is $O(n)$, but building a big integer from $n$ digits block by block takes $O(n^2)$ digit operations. A caller should not expand $10^{power}$ blindly, because a short string can name a huge exponent.
2. **Spaces around the number:** `is_valid_padded_number` removes spaces from both ends and runs the same check. It passes the space character to `strip`, because a bare `strip()` also removes tabs and newlines. In the chunk version, I would add a loop on start for leading spaces and one accepting "trailing spaces" state.

**Follow-ups:**

1. **Edge inputs:** Use the edge walk above. Say the visited states aloud for each input, and then add `""`, `".e1"`, `"1e2.5"` and `"1.2.3"`.
2. **Very long input:** The scan needs only the current state, so it does not care where the text is cut. `is_valid_number_chunks` carries the state across chunk borders. Memory is one chunk plus a constant. It also stops requesting chunks after the first bad character. You cannot check each chunk separately, because `"1.5"` and `"2.5"` are both valid while `"1.52.5"` is not.
3. **Many machines:** A machine that holds a middle piece does not know its starting state. It can compute the ending state for each of the eight possible starting states, plus one dead state. This gives a table of nine entries per piece. Combining two neighboring tables means looking up the second with the result of the first, and this operation is associative. The pieces can therefore be merged in a tree. With $p$ machines, the scan takes $O(n/p)$ time and the merge takes $O(\log p)$ rounds. I have not coded this version.
4. **Changed rules:** The loop stays the same and the table changes. For `1_000`, I would add an underscore kind and one "after underscore" state per digit run, and each of these states accepts only a digit. For words such as `inf`, I would add one state per letter, or compare the text after the sign with a short list of words first.
5. **Regular expression:** An interviewer may ask for one as a cross-check. The pattern is `[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?`, used with `re.fullmatch`. Three traps exist. `$` with `re.match` accepts a trailing newline, and `\d` accepts digits from other scripts. The third trap is the shorter form `[0-9]+\.?[0-9]*`, which can split a run of digits in many ways. Python's engine then backtracks in $O(n^2)$ time on a long run of digits followed by a bad character. In one run, 20,000 digits and an `x` took about 6 seconds with that form and about 1 millisecond with the pattern above. Ask before you use it, because the point of the round is the case analysis.

**Pitfalls:**

- `float(s)` in a try block is usually forbidden. It is also wrong here, because it accepts `" 3 "`, `"1_000"`, `"nan"` and `"inf"`.
- `str.isdigit` returns true for characters such as `²` and `١`. Compare with the ten ASCII digits.
- The end of the string needs its own check. `"1e"`, `"4e+"`, `"+"` and `""` contain no illegal step, and they fail only because they stop too early.
- A sign is legal in two places only: at the very start and right after `e` or `E`.
- A point is not legal after the exponent starts.
- Recent Python versions refuse `int(text)` above a digit limit, which is 4,300 by default. `parse_number` converts blocks of 500 digits to avoid this error.

**How to say it in the interview:**

1. "I will confirm the rules first: one digit anywhere in the mantissa is enough, the exponent is an integer, and spaces are invalid."
2. "I will not use the float parser. I will read the string once and track which part of the number I am in."
3. "These are my eight states. Let me draw the legal moves and mark the three states where the string may end."
4. "Now I will code the table and a short loop. A missing move returns false, and the end of the string checks the state."
5. "Let me trace the edge cases: a lone point, `.1`, `1.`, `1e`, `+.8`, `4e+` and the padded 3."
6. "It takes linear time and constant space. Because it keeps only one state, the same loop handles input that arrives in chunks."
