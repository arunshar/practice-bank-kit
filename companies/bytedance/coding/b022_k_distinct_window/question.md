# b022: Longest substring with at most K distinct characters

**Metadata:** kind coding | topic two pointers and sliding window | role SWE | level untagged | round SDE phone screen warmup in a 30 minute slot | reported Sep 2026 | mentions 2 | difficulty easy

**Source:** This is a reported ByteDance interview (Sep 2026). Only a short summary was available. It gave the title and the place in the round, so the details below follow the standard form of the problem. The same phone screen paired it with a much harder grid search that has a fuel limit.

## Problem

You receive a string `s` and an integer `K`. A substring is a run of neighboring characters in `s`. Return the length of the longest substring that uses `K` or fewer different characters. Repeats of a character count once toward the limit.

## Examples

The source showed no example. All of these examples were written for this bank.

| `s` | `K` | Answer | Reason |
|---|---|---|---|
| `"eceba"` | 2 | 3 | `"ece"` uses only `e` and `c`. |
| `"aabacbebebe"` | 3 | 7 | `"cbebebe"` uses only `c`, `b` and `e`. |
| `"aaaa"` | 1 | 4 | The whole string uses one character. |
| `"abc"` | 5 | 3 | `K` is larger than the number of different characters. |
| `"abc"` | 0 | 0 | Only the empty substring uses zero characters. |
| `""` | 2 | 0 | The string is empty. |

## Constraints

The source gave no limits. For practice, use these limits, which were chosen for this bank:

- The length of `s` is from 0 to 100,000.
- `K` is an integer from 0 upward, and it may be larger than the length of `s`.
- `s` may hold any characters, including digits, spaces and non-ASCII letters.

## Variants

The source listed no variant. These four are common changes to the problem and were added for this bank.

1. **Return the substring:** Return the text of a longest valid substring. Return the leftmost one when several tie.
2. **Exactly K:** Return the length of the longest substring with exactly `K` different characters, or 0 when none exists.
3. **Count the substrings:** Return how many non-empty substrings have at most `K` different characters, and then how many have exactly `K`. Substrings at different positions count separately.
4. **Streaming input:** Characters arrive one at a time, and you cannot store the whole stream. After each one, report the best length so far.

## Follow-ups

The source listed no follow-up. An interviewer could reasonably ask these questions, which were written for this bank.

1. Why is the method linear when it has a loop inside a loop?
2. Can the left edge jump straight to its new place, so that each step does constant work?
3. Why does the plain window fail to count substrings with exactly `K` different characters, and what fixes it?
4. What changes if the alphabet is small and known, such as lowercase English letters?
5. How would you split the work across machines for a very long string?

## Assumptions

- **Return value:** The source did not say whether to return the length or the text. The base problem returns the length, and variant 1 returns the text.
- **K = 0:** The answer is 0, because only the empty substring qualifies. This also holds for the exact variant and for both counts, which cover non-empty substrings only.
- **Negative K:** The code raises `ValueError`.
- **Large K:** When `K` is at least the number of different characters, the answer is `len(s)`.
- **Character set:** No alphabet is assumed. Each Python code point is one character, and upper and lower case differ. A letter with a separate combining accent therefore counts as two characters.
- **Ties:** The length does not depend on ties. Variant 1 returns the leftmost longest substring.
- **Streaming input:** Each push takes exactly one character. A push of any other length raises `ValueError`.
- **Zero length:** An empty `s` gives 0, and variant 1 returns the empty string when `s` is empty or `K` is 0.
