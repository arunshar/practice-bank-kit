# b022: Longest substring with at most K distinct characters

**Metadata:** kind coding | topic two pointers and sliding window | role SWE | level untagged, and one report is a senior screen | round phone screen, 30 minute slot | reported Apr and Sep 2026 | mentions 2 | frequency low | difficulty easy

**Source:** This is a reported ByteDance interview (Apr and Sep 2026). This entry uses the full page. The page gives the function signature, the return value, one example and one variant. It gives no size limits.

**Rounds:** The page describes two phone screens.

- One SWE screen used this question as a quick warmup, with a few minutes to solve it. A far more difficult grid search with a fuel limit came next (b077). That entry is also from Apr 2026, so this is most likely the Apr 2026 report.
- One senior SWE screen from Sep 2026 fixed the limit at two characters. The same screen also asked b045, which builds IP addresses from a digit string. The candidate's Python code took so long to run in the online editor that it looked stuck in an endless loop at first.

## Problem

You receive a string `s` and an integer `k`. A substring is a run of neighboring characters in `s`. It is valid when it uses `k` or fewer different characters, and repeats of a character count only once toward that limit. Return the length of the longest valid substring.

The source gives this signature:

```python
def lengthOfLongestSubstringKDistinct(s: str, k: int) -> int: ...
```

## Examples

The first example comes from the source. The others were written for this bank.

| `s` | `k` | Answer | Reason | From |
|---|---|---|---|---|
| `"eceba"` | 2 | 3 | `"ece"` uses only `e` and `c`. | source |
| `"aabacbebebe"` | 3 | 7 | `"cbebebe"` uses only `c`, `b` and `e`. | bank |
| `"aaaa"` | 1 | 4 | The whole string uses one character. | bank |
| `"abc"` | 5 | 3 | `k` is larger than the number of different characters. | bank |
| `"abc"` | 0 | 0 | Only the empty substring uses zero characters. | bank |
| `""` | 2 | 0 | The string is empty. | bank |

Variant 1 has these examples, which were also written for this bank:

| `s` | Answer | Reason |
|---|---|---|
| `"ccaabbb"` | 5 | `"aabbb"` uses only `a` and `b`. |
| `"abaac"` | 4 | `"abaa"` uses only `a` and `b`. |
| `"abcabc"` | 2 | Any three neighbors are three different characters. |

## Constraints

The source gave no limits. For practice, use these limits, which were chosen for this bank:

- The length of `s` is from 0 to 100,000.
- `k` is an integer from 0 upward, and it may be larger than the length of `s`.
- `s` may hold any characters, including digits, spaces and non-ASCII letters.

## Variants

The first variant comes from the source. The other four are common changes to the problem and were added for this bank.

1. **From the source, a limit of two:** In the senior screen, `k` was always 2. Write `longest_at_most_two(s)`, which returns the length. The function name is from this bank. As an extra challenge from this bank, use only a fixed number of variables.
2. **Return the substring:** Write `longest_at_most_k_text(s, k)`, which returns the text of a longest valid substring. Return the leftmost one when several tie.
3. **Exactly k:** Write `longest_exactly_k(s, k)`. It returns the length of the longest substring with exactly `k` different characters, or 0 when none exists.
4. **Count the substrings:** Write `count_at_most_k(s, k)`, which returns how many non-empty substrings have at most `k` different characters. Also write `count_exactly_k(s, k)`, which counts those with exactly `k`. Substrings at different positions count separately.
5. **Streaming input:** Characters arrive one at a time, and you cannot store the whole stream. Write the class `KDistinctStream(k)`. Its method `push(char)` returns the best length so far.

## Follow-ups

The source lists no follow-up question. Its preparation advice leads to the first two items here. The others were written for this bank.

1. **From the source's advice:** Why is your method correct? Prepare a short spoken argument.
2. **From the source's advice:** Which other substring problems can you solve with small changes to this code?
3. What is the running time, and how do you prove it?
4. Can you also limit the work for each single character?
5. Can your method count the substrings with exactly `k` different characters? If it cannot, what fixes it?
6. What changes if the alphabet is small and known, such as lowercase English letters?
7. How would you split the work across machines for a very long string?
8. The online editor seems to hang on your code. How do you decide between slow execution and an infinite loop?

## Assumptions

- **Return value:** The source asks for the length, and the base problem returns the length. Variant 2 returns the text.
- **k = 0:** The source does not cover this case. The answer here is 0, because only the empty substring qualifies. This also holds for the exact variant and for both counts, which cover non-empty substrings only.
- **Negative k:** The source does not cover this case. Every function that takes `k` raises `ValueError`, and so does the constructor of the streaming class.
- **Large k:** When `k` is at least the number of different characters, the answer is `len(s)`.
- **Character set:** No alphabet is assumed. Each Python code point is one character, and upper and lower case differ. A letter with a separate combining accent therefore counts as two characters.
- **Ties:** The length does not depend on ties. Variant 2 returns the leftmost longest substring.
- **Streaming input:** Each push takes exactly one character. A push of any other length raises `ValueError`.
- **Zero length:** An empty `s` gives 0, and variant 2 returns the empty string when `s` is empty or `k` is 0.
