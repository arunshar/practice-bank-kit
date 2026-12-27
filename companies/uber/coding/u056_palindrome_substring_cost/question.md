# u056: Total replacement cost to make every substring a palindrome

**Metadata:** kind coding | topic dynamic programming on sequences, knapsack and intervals | role Software Engineer II (SDE II) | level SDE II | round online assessment | reported month May 2026 | mentions 1

**Source:** This entry comes from a reported Uber interview (May 2026). The candidate gave a two-line summary and one example. The source page expanded that summary into a full statement, so the exact assessment wording may differ. The trend guide lists the same question under Jun 2026.

## Problem

You are given a string `s` of lowercase letters with length `n`. One replacement changes one character of a substring to any other lowercase letter.

For $0 \le l \le r < n$, let `cost(l, r)` be the smallest number of replacements that turns the substring `s[l..r]` (both ends included) into a palindrome. Each substring is priced on its own, starting from the original string, so changes made for one substring do not carry over to another.

Return the sum of `cost(l, r)` over every pair $l \le r$.

- **Input:** one line that holds `s`.
- **Output:** one integer, the total cost.
- **Function to write:** `total_palindrome_cost(s: str) -> int`

## Examples

The first example comes from the source. The others are ours.

| Input | Output | Origin | Reason |
|---|---|---|---|
| `abc` | 3 | source | `ab`, `bc` and `abc` each cost 1. The single letters cost 0. |
| `aba` | 2 | ours | `ab` and `ba` each cost 1, and `aba` costs 0. |
| `abca` | 6 | ours | `ab`, `bc`, `ca`, `abc`, `bca` and `abca` each cost 1. |
| `aaaa` | 0 | ours | Every substring is already a palindrome. |
| `z` | 0 | ours | A single letter is a palindrome. |
| `ACGT` | 7 | ours | Three pairs and two triples cost 1 each, and the whole string costs 2. |

## Constraints

- $1 \le n \le 2 \cdot 10^5$. The source page chose this limit and says that the real limit was not reported.
- The candidate reported time limit failures on about half of the hidden cases, so large inputs matter.

## Variants

- **V1, DNA letters (from the report):** The candidate described a DNA sequencing story. The string then holds only `A`, `C`, `G` and `T`. The task is unchanged.
- **V2, one substring (ours):** Return `cost(l, r)` for one given pair of indices. The function is `substring_cost(s, l, r)`.

## Follow-ups

The source lists no follow-ups. These are ours, and an interviewer could reasonably ask them.

1. How large can the answer get, and does it fit in 32 bits?
2. What changes when the alphabet is very large, such as Unicode text or integer tokens?
3. How would you answer many `cost(l, r)` queries on one string?
4. What changes if one operation inserts a character instead of replacing one?
5. How would you convince yourself that a fast answer is right during an online assessment?

## Assumptions

1. The limit is $n \le 2 \cdot 10^5$, as on the source page.
2. Single-character substrings count in the sum and cost 0. The middle character of an odd-length substring never needs a change.
3. Equal substrings at different positions are counted separately, because the sum runs over index pairs.
4. The empty string returns 0, although the limits exclude it.
5. Characters are compared exactly, so `a` and `A` differ. The code accepts any characters, which covers both lowercase text and the DNA story. The alphabet is assumed to contain at least the letters of `s`.
6. The full integer is returned with no modulus.
7. The function receives the string without its line break. The caller strips the input line.
8. In V2, indices must satisfy $0 \le l \le r < n$. Anything else, including a negative index, raises `ValueError`. When `l == r` the cost is 0.
