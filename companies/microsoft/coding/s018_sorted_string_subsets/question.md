# s018: All subsequences of a string in lexicographic order

**Metadata:** kind coding | topic backtracking and recursion | difficulty medium (the tag on the onsite report, and the phone screen report carries no tag) | roles SWE | level Senior in one report and mid-level in the other | round Core AI technical phone screen (45 minutes in total) and onsite | reported Aug 2026 for the phone screen and Nov 2026 for the onsite | mentions 2 (one report for each form, and the onsite page is labeled as a single report)

**Source:** two reported Microsoft interviews (Aug 2026 and Nov 2026). The phone screen version has a full write-up with two examples. The onsite version has a full statement with a signature, limits, one example and two follow-ups. The Aug 2026 trend table adds a title and nothing else.

The phone screen opened with an introduction and behavioral questions about AI, so the coding part had less than 45 minutes. In the onsite round, this was the second problem after Valid Parentheses (s100 in this bank), so one round had to hold both.

## Problem

You receive a string `s` whose characters are all different. A subsequence keeps some of the characters of `s` and drops the others. The characters that stay must keep the order that they have in `s`. Return every subsequence, sorted in lexicographic order.

The two reports ask for slightly different results, so prepare both.

**Form 1, phone screen:** Write `sorted_subsets(s)`. It returns every subsequence, and the empty string is one of them. The report also asks for printed output with one subsequence per line. Write `format_subsets(s)`, which returns that text. Its first line is blank, because the empty string comes first.

**Form 2, onsite:** Write `buildSubsequences(s: str) -> List[str]`. It returns every subsequence except the empty one, in ascending lexicographic order.

## Examples

The first two rows come from the phone screen report, and the third row comes from the onsite report. The onsite report also suggests the input of the fourth row for practice, and I worked out its result. The others are mine.

| Call | Result |
|---|---|
| `sorted_subsets("abc")` | `["", "a", "ab", "abc", "ac", "b", "bc", "c"]` |
| `sorted_subsets("cab")` | `["", "a", "ab", "b", "c", "ca", "cab", "cb"]` |
| `buildSubsequences("xyz")` | `["x", "xy", "xyz", "xz", "y", "yz", "z"]` |
| `buildSubsequences("zxy")` | `["x", "xy", "y", "z", "zx", "zxy", "zy"]` |
| `sorted_subsets("")` | `[""]` |
| `sorted_subsets("ba")` | `["", "a", "b", "ba"]` |
| `buildSubsequences("ba")` | `["a", "b", "ba"]` |
| `buildSubsequences("z")` | `["z"]` |
| `format_subsets("ba")` | `"\na\nb\nba\n"` |
| `sorted_subsets("aa")` | `ValueError` |

In the second row, `"ac"` is missing because `c` comes before `a` in `"cab"`. In the third row, `"xz"` comes after `"xyz"`. Their second letters decide this, and the length of a string matters only when one string starts with the other.

## Constraints

- Form 1 has `0 <= len(s) <= 20`.
- Form 2 has `1 <= len(s) <= 16`, and every character is a lowercase letter from `a` to `z`. The onsite report states both rules.
- All characters of `s` are different. The onsite report states this rule. The Core AI candidate did not report it for form 1. There it comes from the write-up on the same page, so confirm it with the interviewer.

## Variants

The source shows only the two forms above. The variants below are mine. Variant 2 also answers a follow-up that the onsite report lists.

1. **One at a time:** Write `iter_sorted_subsets(s)`. It yields the results of form 1 in the same order without holding them all in memory. It accepts a string of any length, because the caller may stop early.
2. **Repeated characters:** Write `sorted_unique_subsets(s)`. The string may repeat characters, and each different subsequence appears once. For `"aba"`, the result is `["", "a", "aa", "ab", "aba", "b", "ba"]`.
3. **Jump to one position:** Write `kth_subset(s, k)`. It returns the item at index `k` of the form 1 result, counted from 0, without building the list. For `"cab"` and `k = 5`, the result is `"ca"`. It accepts a string of any length.

## Follow-ups

The Core AI report says that a follow-up was asked, but it does not describe it. The candidate solved both parts and still felt that the interviewer had wanted another solution. That is the candidate's guess. Prepare more than one method. The onsite report lists questions 1 and 2 below. The others are mine.

1. Can you produce the results already in order, so that no sort of the results is needed?
2. What changes when the string can repeat characters, so that two choices can give the same subsequence?
3. What is the exact size of the output, and what does that say about the best possible running time?
4. The full result does not fit in memory. What do you do?
5. How do you find the k-th result directly, and how do you find the index of a given result?
6. What changes when only subsequences of length `m` are wanted?
7. What changes when the order follows a custom alphabet?
8. Would a loop over bit masks be simpler, and does it give the right order?

## Assumptions

- **Empty string:** Form 1 and all three variants include it. Form 2 leaves it out.
- **Lexicographic order:** Characters compare by Unicode code point, as Python strings do, so `"B"` comes before `"a"`. A string comes before every longer string that starts with it.
- **Character:** One character is one Unicode code point.
- **Repeated characters:** Form 1, form 2, variant 1 and variant 3 raise `ValueError`. Variant 2 is the version that accepts them.
- **Length limits:** Form 1 and variant 2 raise `ValueError` above 20 characters. Form 2 raises it for an empty string, for more than 16 characters, and for any character outside `a` to `z`.
- **Printed text:** Every result ends with one newline, including the last. A newline or a carriage return inside `s` raises `ValueError`, because the input is one line.
- **Index k:** `k` must be a plain integer with `0 <= k < 2 ** len(s)`. A negative number, a number that is too large, a float or a boolean raises `ValueError`.
- **Input type:** Anything other than a `str` raises `ValueError`. Variant 1 raises at the call, before the first item is requested.
