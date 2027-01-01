# p144: Every start position of a pattern in a string, also as a generator

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** May 2026 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (May 2026). The question page gives a full statement with three examples. It adds that the candidate in the real interview had to write a generator, and variant A covers that form. The page shows no follow-up. Variant C is adapted from the microsoft bank (s007), and the rest is new.

## Problem

You receive a string `s` and a string `pattern` with at least one character.

Return every index `i` at which the pattern starts in `s`. This means that the characters of `s` from index `i` to index `i + len(pattern) - 1` are exactly the pattern. Return the indexes in ascending order.

Matches may overlap, so two neighboring indexes can both be in the answer.

Write `find_pattern(s, pattern) -> list[int]`.

## Examples

Examples 1 to 3 come from the source. The others are mine.

| # | `s` | `pattern` | Result | Reason |
|---|---|---|---|---|
| 1 | `"abcabc"` | `"abc"` | `[0, 3]` | The pattern appears twice. |
| 2 | `"aaaa"` | `"aa"` | `[0, 1, 2]` | Overlapping matches count. |
| 3 | `"hello"` | `"xyz"` | `[]` | There is no match. |
| 4 | `"abababa"` | `"aba"` | `[0, 2, 4]` | Neighboring matches share one letter. |
| 5 | `"aabaaab"` | `"aab"` | `[0, 4]` | A failed start at index 3 hides nothing. |
| 6 | `""` | `"a"` | `[]` | The string is empty. |
| 7 | `"Abc abc"` | `"abc"` | `[4]` | Upper case and lower case differ. |

## Constraints

These come from the source.

- `0 <= len(s) <= 10^4`.
- `1 <= len(pattern) <= 10^3`.
- Both strings hold printable ASCII characters.

## Variants

Variant A comes from the source. Variants B and C are my own practice extensions.

- **A, generator:** Write `iter_pattern(text, pattern)`. It is a generator that gives one signal for each match. The source asks for nothing more, and I added three rules. The signal is the start index of the match. `text` is a string, or any iterable of strings that are pieces of one long text, and a match may cross pieces. Each signal must come as soon as the last character of the match is read, and before the next piece is read. For the pieces `["xa", "", "b", "cabc"]` and the pattern `"abc"` it yields 1 and then 4.
- **B, no shared characters:** Write `find_separate_matches(s, pattern)`. Scan from left to right and pick the first match. The next match must start behind the last character of the match that was picked. For `"aaaa"` and `"aa"` the result is `[0, 2]`.
- **C, many patterns:** Write `find_patterns(s, patterns)`. It returns a map from each distinct pattern to the list of all its start indexes. For `"ushers"` and `["he","she","hers","his"]` the result is `{"he": [2], "she": [1], "hers": [2], "his": []}`.

## Follow-ups

The source shows none. These are my own practice questions.

1. Why not call the built-in string search in a loop?
2. In the generator form, how much memory do you need, and how long can one character take?
3. The caller wants only the first match and then stops. What does your generator do?
4. How would you ignore upper and lower case?
5. The pattern may hold `?`, which matches any one character. Does your method still work?
6. The text is a 1 TB file that is split across many machines. How do you find all matches?
7. How would you test this function?

## Assumptions

- **Empty pattern:** The source rules it out. The code raises `ValueError`.
- **Types:** A pattern or an `s` that is not a string raises `TypeError`. In variant A, a piece that is not a string raises `TypeError` when it is read. In variant C, a single string in place of the collection raises `TypeError`.
- **When variant A raises:** A bad pattern raises at the time of the call, before the first value is requested.
- **Comparison:** Characters must be equal. No character has a special meaning, and the code accepts any Unicode string.
- **Size:** The code does not enforce the upper limits of the source.
- **Indexes in variant A:** They count characters from the start of the whole text. Empty pieces are allowed, and the text may be endless.
- **Order in variant C:** The map keeps the patterns in the order of their first appearance. A pattern that is listed twice has one entry.
