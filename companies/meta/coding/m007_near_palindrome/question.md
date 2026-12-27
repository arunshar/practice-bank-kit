# m007: Palindrome after deleting at most one character, then at most k

- **Kind:** coding
- **Topic:** two pointers and sliding window
- **Roles:** SWE, MLE, Infra Eng
- **Level:** new grad in one report, and untagged in the others
- **Round:** phone screen and onsite coding, with a listed length of 40 minutes
- **Reported month:** Aug 2026. One of the August posts describes a new grad loop from Oct 2025.
- **Mentions:** 6
- **Difficulty:** the listing tags the base problem easy, one candidate called it medium, and the k version is called hard
- **Source:** a reported Meta interview (Aug 2026)

## Problem

You receive a string `s`. You may remove one character from it, or you may leave it unchanged. Decide whether the result can read the same from left to right and from right to left.

Return `True` when at least one such choice works, and return `False` otherwise.

Write `can_be_palindrome_with_one_deletion(s)`.

## Examples

These four examples come from the source.

| `s` | Result | Reason |
|---|---|---|
| `"aba"` | `True` | It already reads the same both ways, so nothing is removed. |
| `"abca"` | `True` | Removing `b` gives `"aca"`, and removing `c` gives `"aba"`. |
| `"abc"` | `False` | Every single removal leaves two different characters. |
| `"abcdef"` | `False` | One removal still leaves five different characters. |

These three examples are mine.

| `s` | Result | Reason |
|---|---|---|
| `"a"` | `True` | One character is a palindrome. |
| `"ab"` | `True` | Removing either character leaves one character. |
| `"cuppucu"` | `True` | Removing the last `u` gives `"cuppuc"`. Removing the first `c` does not work. |

## Constraints

- The base problem has `1 <= len(s) <= 100000`, and `s` holds lowercase English letters.
- The k version in the variants has `1 <= len(s) <= 500` and `0 <= k <= len(s)`.

## Variants

1. **At most k deletions (from the source, code required):** You also receive an integer `k`. Decide whether removing at most `k` characters can turn `s` into a palindrome. Write `can_be_palindrome_with_k_deletions(s, k)`. The visible source gives no example for this version, so the examples below are mine.

   | `s` | `k` | Result |
   |---|---|---|
   | `"racxecyar"` | 2 | `True` |
   | `"racxecyar"` | 1 | `False` |
   | `"abcdef"` | 5 | `True` |
   | `"abcdef"` | 4 | `False` |
   | `"ab"` | 0 | `False` |

2. **Fewest deletions (mine):** Return the smallest number of removals that leaves a palindrome. Write `min_deletions_to_palindrome(s)`. For example, `"racxecyar"` gives 2 and `"abcdef"` gives 5.
3. **Exactly k deletions (mine):** One candidate wrote about removing "k characters" without the words "at most". Decide whether removing exactly `k` characters can leave a palindrome. Write `can_be_palindrome_with_exactly_k_deletions(s, k)`. For example, `"aba"` with `k = 1` gives `True`, because removing `b` leaves `"aa"`.

## Follow-ups

1. From the source: extend the solution from one deletion to at most `k` deletions, and write the code. In one report the interviewer announced this extension before the candidate started to code.
2. Mine: what changes when `s` has 100000 characters and `k` is small, such as 10?
3. Mine: return the index to remove in the base problem, or say that no removal is needed.
4. Mine: what changes if you may insert characters, or replace them, and may not delete them?

## Assumptions

- **Source coverage:** One listing gave only a short summary, and one report lacked its header and first lines. Two other sources state the one-deletion rule in full, so the rule itself is not in doubt.
- **At most, not exactly:** Zero deletions are allowed in the base problem and in variant 1.
- **Return type:** Some reports print `true` or `false`. The functions here return a Python `bool`.
- **Short strings:** The empty string and every one-character string count as palindromes. The source starts at length 1, and the code also accepts length 0.
- **Large k:** Any `k >= len(s)` gives `True` in variant 1. In variant 3, `k == len(s)` gives `True` because the empty string remains, and `k > len(s)` gives `False`.
- **Negative k:** A negative `k` raises `ValueError` in both k versions, including on an empty string.
- **Character comparison:** Characters match only when they are the same Python character. Case, spaces and punctuation all count, and nothing is filtered out. The code does not depend on the lowercase alphabet.
