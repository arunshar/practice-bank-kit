# u116: Letter combinations for a phone number

**Metadata:** kind: coding | topic: backtracking and recursion | roles: SWE | level: untagged | round: onsite coding | reported month: Mar 2026 (last asked 15 Mar 2026) | mentions: 2 | difficulty: medium | listed frequency: low

**Source:** a reported Uber interview (Mar 2026). A full question page was available. It lists two related reports from Mar 2026, one for a machine learning engineer loop and one for a software engineer onsite. Only the titles of those two reports were visible. Parts of the answer are reused from the linkedin bank (l001).

## Problem

A standard phone keypad prints letters on the keys 2 to 9.

| Key | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|
| Letters | abc | def | ghi | jkl | mno | pqrs | tuv | wxyz |

You get a string `digits` that holds only the digits 2 to 9. Replace each digit by one letter of its key. Return every string that you can make this way.

Write `letter_combinations(digits) -> list[str]`. The strings may come in any order. An empty input gives an empty list.

## Examples

The first three examples come from the source. The last two are mine.

| # | `digits` | Output |
|---|---|---|
| 1 | `"23"` | `["ad","ae","af","bd","be","bf","cd","ce","cf"]` |
| 2 | `""` | `[]` |
| 3 | `"7"` | `["p","q","r","s"]` |
| 4 | `"22"` | `["aa","ab","ac","ba","bb","bc","ca","cb","cc"]` |
| 5 | `"203"` | `ValueError`, because the key 0 has no letters |

## Constraints

These limits come from the source.

- `0 <= len(digits) <= 4`
- Every character of `digits` is a digit from 2 to 9.

## Variants

1. **With and without recursion (from the source):** The interviewer wants to discuss a recursive version and an iterative version of the same function. Write the second one as `letter_combinations_without_recursion(digits)`.
2. **One string at a time (mine):** The number is much longer than 4 digits, and the caller reads only some of the strings. Write `iter_letter_combinations(digits)`, which returns an iterator over the same strings and keeps little in memory.
3. **Known words only (mine):** You also get a list of known words. Write `words_for_number(digits, known_words)`, which returns the words that spell the whole number. For `"228"` and `["cat","bat","act","cab"]` the answer is `["cat","bat","act"]`, because `cab` is typed as 222.

## Follow-ups

The first two come from the source. The others are mine.

1. How much time does each version take, and why?
2. How much working memory does each version need beyond the output?
3. What does your recursive version return for an empty input if you leave out the special case?
4. How would you answer many numbers against one fixed list of known words?
5. How would you return only the string at position `k` of the alphabetical list?

## Assumptions

- **Order:** The source accepts any order. The tests compare sorted lists.
- **Repeats:** Two different choices of letters give two different strings, so the output has no duplicates.
- **Bad input:** A value that is not a string, and any character other than the ASCII digits 2 to 9, raises `ValueError`. This covers 0, 1, spaces, dashes and digits of other scripts. `iter_letter_combinations` raises it at the call and not at the first read.
- **Length:** The code does not enforce the limit of 4. The output grows with every digit, so memory is the real limit for the two functions that return a list.
- **Known words:** A word must have exactly one letter per digit. Matching is exact, so a capital letter or a dash never matches. The result keeps the order of first appearance and lists a repeated word once.
- **Bad words:** One bare string in place of the list, an empty word, or a word that is not a string raises `ValueError`.
- **Empty number with known words:** The result is `[]`, because no known word is empty.
