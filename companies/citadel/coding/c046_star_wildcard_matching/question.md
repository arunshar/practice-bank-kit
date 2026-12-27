# c046: Match a string against a pattern with a star

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** MLE, Research Scientist, quant researcher on EQR | **Level:** new grad | **Round:** Citadel Securities phone screen, live coding closer (planned 45 minutes, ran 75) | **Reported month:** Dec 2025 | **Mentions:** 1

**Source:** a reported Citadel interview (Dec 2025). Two texts describe it, and both are about the same report.

- **Short summary (first text):** It has two sentences. It says that the star is the only special character, and it says how the interviewer pushed the first solution further (see Follow-ups).
- **Round report (second text):** The coding task closed a mostly verbal research round. It asks for string matching with a `*` wildcard operator and places the task in the family of LeetCode 10 (regular expression matching) and LeetCode 44 (wildcard matching).

Neither text says what the star means. The full problem page was not available. The statement below is a standard completion written for this bank.

## Problem

Write `matches(text, pattern)`. It returns `True` when the pattern describes the whole text, and `False` otherwise.

The pattern is a string in which `*` is the only special character. A star stands for any run of characters, and the run may be empty. Every other character stands for itself. The whole text must be covered, so finding the pattern somewhere inside the text is not enough.

Before you code, say which other meaning the star could have and ask which one is wanted. The second meaning is in Variants.

## Examples

The source shows no examples. All of these were written for this bank.

| Text | Pattern | Result | Reason |
|---|---|---|---|
| `"AAPL"` | `"AAPL"` | `True` | There is no star, so the strings must be equal. |
| `"AAPL"` | `"AA"` | `False` | The end of the text is not covered. |
| `"AAPL"` | `"A*L"` | `True` | The star covers `AP`. |
| `"AAPL"` | `"AAPL*"` | `True` | The star covers nothing. |
| `"abcbd"` | `"a*bd"` | `True` | The star covers `bc`, so the first `b` is not the one that counts. |
| `"abab"` | `"ab*aba"` | `False` | The two fixed parts would have to share characters. |
| `""` | `"*"` | `True` | A star may cover an empty text. |
| `""` | `""` | `True` | Both are empty. |
| `"a"` | `""` | `False` | An empty pattern covers only an empty text. |

## Constraints

The source gives no limits. These were chosen for this bank.

- The text has 0 to 200,000 characters.
- The pattern has 0 to 5,000 characters and any number of stars.
- Only `matches_fast` must be quick on the hardest inputs of this size. The tests give the other functions easier or shorter inputs.
- Both strings may hold any Unicode characters, and the text may contain a `*`.

## Variants

The source names both wildcard matching and regular expression matching, so any of these meanings is possible in the interview. The exact rules of all three variants were written for this bank.

- **The star repeats the character before it:** Write `matches_repeat(text, pattern)`. Here `x*` means zero or more copies of `x`, as in a regular expression. The star is still the only special character, so a dot is just a dot. A star with no character before it, or right after another star, raises `ValueError`. For example, `"aab"` matches `"c*a*b"`, and `"aa"` matches `"a*b*a"`, but `"ab"` does not match `"a*"`.
- **A dot and a repeating star:** Write `matches_regex(text, pattern)`. A dot stands for exactly one character, whatever it is. `x*` means zero or more copies of `x`, and `.*` stands for any run of characters. A badly placed star raises `ValueError`, as in the previous variant. For example, `"ab"` matches `".*"`, `"aab"` matches `"c*a*b"`, and `"abc"` matches `"a.c"`, but `"ab"` does not match `"."`.
- **More pattern symbols:** Write `matches_extended(text, pattern)`. The star keeps its first meaning. A `?` stands for exactly one character. A backslash makes the next character stand for itself, so `\*` is a literal star. For example, `"a*c"` matches `"a\*?"` (shown as raw characters), and `"abc"` does not.

## Follow-ups

The first two follow-ups are from the source. The others were written for this bank.

1. Write a first version that calls itself and saves the results it has already worked out. Call it `matches_first(text, pattern)`. It gives the same answers as `matches` and may refuse long inputs.
2. The interviewer asks you to improve that version. Solve `matches` with two positions that move through the strings in a loop, without recursion and with a constant amount of extra memory.
3. Write `matches_fast(text, pattern)`. It gives the same answers as `matches`, but it must stay fast on long repetitive inputs. An example is a text of 200,000 copies of `a` with the pattern `*`, then 4,000 copies of `a`, then `b*`. It may use extra memory in proportion to the pattern.
4. Can your solution to the second follow-up ever return `False` for a text that does match? Give an argument.
5. Does the same idea work when the star repeats the character before it?
6. The text arrives in chunks and you cannot read it twice. What changes?
7. How do you test whether the pattern occurs anywhere inside the text?
8. You must test one incoming symbol against 10,000 patterns. How do you avoid 10,000 full checks?
9. The verbal part of the round has run long, and only a few minutes are left. What do you write, and what do you say?

## Assumptions

- **Meaning of the star:** The base problem uses "any run of characters", because both texts call the star a wildcard. The other meaning is covered by the first two variants.
- **Empty run:** A star may cover zero characters. Two or more stars in a row mean the same as one star in `matches`, `matches_fast` and `matches_extended`.
- **Touching parts:** Fixed parts of the pattern may touch in the text, but they never overlap. So `"aba"` matches `"ab*a"`, and `"ab"` matches `"a*b"`, but `"aba"` does not match `"ab*ba"`.
- **A star in the text:** It is an ordinary character. A star in the pattern can cover it, like any other character.
- **Comparison:** Characters are equal when they are the same Unicode code point. Upper and lower case differ, and no normalization is done.
- **Special characters:** `?`, `.` and the backslash are ordinary characters with two exceptions. In `matches_regex` the dot is special. In `matches_extended`, `?` and the backslash are special.
- **Escapes:** In `matches_extended`, a backslash may come before any character. A backslash at the very end of the pattern raises `ValueError`, even when the text could not match anyway.
- **Bad patterns:** `matches_repeat` and `matches_regex` check the whole pattern first, so a badly placed star raises `ValueError` for every text. They have no escape symbol, so no pattern item can demand a literal star in the text, or a literal dot in `matches_regex`.
- **Short inputs for the first version:** `matches_first` accepts a text and a pattern whose lengths add up to at most 400 (`FIRST_VERSION_LIMIT`). Longer inputs raise `ValueError`, because Python limits how deep calls can nest.
- **Input types:** Both arguments must be strings. Anything else raises `ValueError`.
