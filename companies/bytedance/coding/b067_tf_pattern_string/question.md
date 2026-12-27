# b067: Smallest string generated from a T/F pattern

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** untagged. **Round:** untagged. **Reported month:** not shown. **Mentions:** 1. **Difficulty:** hard.

**Source:** a reported ByteDance interview (month not shown). Only a short summary of the question was available. It gave the task, the window rule, the answer length and the empty-string rule, and it matched the task to LeetCode 3474. The alphabet, the limits and the exact window positions below come from the standard form of that problem.

## Problem

You receive a string `pattern` of length `n` that holds only the letters `T` and `F`. You also receive a non-empty string `word` of length `m`.

Build a string `text` of length `n + m - 1` from lowercase English letters. This length gives exactly `n` windows of length `m`, and window `i` is `text[i .. i + m - 1]`.

- If `pattern[i]` is `T`, window `i` must be equal to `word`.
- If `pattern[i]` is `F`, window `i` must be different from `word` in at least one position.

Return the lexicographically smallest `text` that meets all `n` conditions. Return the empty string when no such text exists.

## Examples

The source shows no example. I wrote all of these, and the tests check them against a brute force.

| `pattern` | `word` | Answer | Reason |
|---|---|---|---|
| `TF` | `aa` | `aab` | The first two letters are fixed, and the last one must break window 1. |
| `FT` | `ab` | `aab` | Window 0 reads `aa`, which already differs from `ab`. |
| `FFT` | `aaa` | `abaaa` | One `b` breaks window 0 and window 1. |
| `TFFT` | `aba` | `abaaba` | The two `T` windows touch and fix every letter. |
| `TT` | `ab` | empty | Position 1 would have to be both `b` and `a`. |
| `TFT` | `aa` | empty | The `T` windows fix `aaaa`, so window 1 reads `aa`. |
| `F` | `a` | `b` | The only letter must differ from `a`. |
| `FF` | `c` | `aa` | No window can match by accident. |

## Constraints

The source gives no limits. The standard form uses these:

- `1 <= n <= 10^4`
- `1 <= m <= 500`
- `pattern` holds only `T` and `F`, and `word` holds only lowercase English letters.

## Variants

The source shows no variant. I added both of these for practice.

1. **Free windows:** The pattern may also hold `?`, which puts no condition on its window. For example, `?` with `aa` gives `aa`, and `F?F` with `aa` gives `abab`.
2. **Other alphabets:** The allowed letters arrive as a string, listed from smallest to largest. The alphabet may hold only two letters, or only one.

## Follow-ups

The source shows no follow-up. I wrote all of these for practice.

1. Prove that the method returns the smallest string and never needs to undo a choice.
2. Both strings may now have up to $10^6$ letters. Can you solve the problem in $O(n + m)$ time?
3. Another program proposes an answer. How do you check quickly that it meets every condition?
4. How many different letters does an answer ever need at the free positions?
5. How would you return the lexicographically largest string?

## Assumptions

1. **Window positions:** Letter `i` of the pattern describes the window that starts at index `i`, counting from 0. The summary does not state this, and the standard form does.
2. **Alphabet:** The summary does not state it. The default is the 26 lowercase English letters. The code takes the alphabet as a parameter, and its order defines what "smallest" means.
3. **Letters of the word:** Every letter of `word` must be in the alphabet. Otherwise the code raises `ValueError`.
4. **Overlapping windows:** Two `T` windows may overlap, and then they must agree on every shared position. If they disagree on one position, the answer is the empty string.
5. **Touching windows:** Two windows whose starts are exactly `m` apart share no position, so they cannot disagree.
6. **Ties:** Two different strings of the same length are never equal in order, so the smallest answer is unique.
7. **Zero length:** An empty `pattern` or an empty `word` raises `ValueError`. With both strings non-empty, a real answer has at least one letter, so the empty string can only mean "no answer".
8. **Bad letters in the pattern:** Any character other than `T` and `F` raises `ValueError`. Lowercase `t` and `f` are also rejected. Only variant 1 accepts `?`.
9. **Bad alphabet:** An empty alphabet or one with a repeated letter raises `ValueError`.
10. **Limits:** The code does not enforce the upper limits on `n` and `m`.
