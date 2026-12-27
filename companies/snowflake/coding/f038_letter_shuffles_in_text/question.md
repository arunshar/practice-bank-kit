# f038: Find all anagrams in a string

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported:** month untagged | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Snowflake interview (month untagged). Only a title and a one-sentence summary were available. The summary gives the two strings and the result to return. The limits and Example 1 follow the well-known standard form of this problem. The function names, the other examples, the variants and the follow-ups are mine.

## Problem

You get two strings, a text `s` and a pattern `p`. Find every place in `s` where an anagram of `p` starts, and return those start positions as a list.

An anagram of `p` uses exactly the characters of `p`, each the same number of times, in any order. It must appear in `s` as one unbroken run of neighboring characters. The first character of `s` has position 0.

Write `find_anagrams(s, p)`. It returns the start positions in increasing order.

## Examples

**Example 1 (standard form of the problem):** `s = "cbaebabacd"`, `p = "abc"` gives `[0, 6]`. The run at position 0 is `cba`, and the run at position 6 is `bac`.

**Example 2 (mine):** `s = "abab"`, `p = "ab"` gives `[0, 1, 2]`. The runs `ab`, `ba` and `ab` overlap, and each one is reported.

**Example 3 (mine):** `s = "abbaa"`, `p = "aab"` gives `[2]`. The run `abb` has the right letters in the wrong amounts.

**Example 4 (mine):** `s = "ab"`, `p = "abc"` gives `[]`, because `p` is longer than `s`.

## Constraints

The source states no limits. The standard form uses these:

- Both lengths are from 1 to 30,000.
- Both strings hold lowercase English letters.

Assumption 3 allows any characters, so the code also handles other text.

## Variants

The source lists no variants. All of these are mine.

1. **Yes or no:** Report only whether any anagram of `p` appears in `s`. Write `contains_anagram(s, p)`. For example, `s = "xxoab"`, `p = "bao"` gives `True`.
2. **No shared characters:** The reported runs must not overlap. Scan from the left and take each run as soon as it is available. Write `find_disjoint_anagrams(s, p)`. For example, `s = "ababa"`, `p = "ab"` gives `[0, 2]`.
3. **Almost an anagram:** Report each run of length `len(p)` that becomes an anagram of `p` after at most `max_changes` of its characters are replaced. Write `find_near_anagrams(s, p, max_changes)`. For example, `s = "texaz"`, `p = "tea"`, `max_changes = 1` gives `[0, 1]`.
4. **Text arrives one character at a time:** The text may never end. Write a class `AnagramStream(p)` with a method `feed(char)`. It returns the start position of the anagram that ends at this character, or `None`. For example, `p = "tea"` and the characters `e`, `a`, `t`, `a` give `None`, `None`, `0`, `None`.

## Follow-ups

The source lists no follow-ups. All of these are mine.

1. The strings hold only the letters `a` to `z`. What changes in your code?
2. Can you skip parts of `s` without checking every position?
3. The text is far larger than one machine. How do you split the work?
4. You get one text and thousands of patterns. What do you do?
5. Letter case, spaces and punctuation should be ignored. What changes?
6. How would you test this?

## Assumptions

1. **Output order:** The positions are zero-based and in increasing order. Each position appears once. No match gives an empty list.
2. **Overlap:** The base problem reports overlapping runs. Only variant 2 forbids them, and two runs that touch without sharing a character are both allowed there.
3. **Alphabet:** Any character is allowed. A character is one Python string element, which is one Unicode code point.
4. **Matching:** The match is exact. Case matters, and spaces and punctuation are ordinary characters.
5. **The pattern itself counts:** `p` is an anagram of itself.
6. **Empty input:** An empty `s` gives `[]` or `False`. An empty `p` raises `ValueError`, because it would match at every position.
7. **Bad types:** A value for `s` or `p` that is not a string raises `ValueError`.
8. **Near anagrams:** `max_changes` is an integer of 0 or more, and a boolean is rejected with `ValueError`. The value 0 gives the base problem. A value of `len(p)` or more accepts every full run. A run shorter than `p` is never reported.
9. **Stream:** An item that is not a string of length 1 raises `ValueError`. It does not take up a position and does not change later results.
