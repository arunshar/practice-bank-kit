# a126: Remove Duplicate Letters

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported:** no month given | **Mentions:** 1 (a default count) | **Difficulty:** not stated

**Source:** a reported Amazon interview (no month given). Only the title was available. The statement below is the standard form of the problem with that title, written in my own words. The same problem is LeetCode 316, and LeetCode 1081 asks the same thing under another name.

## Problem

You get a string `text` of lowercase English letters, and some letters may repeat. Delete characters until every distinct letter of `text` appears exactly once. You may not reorder the characters that stay.

There can be many valid results. Return the one that comes first in dictionary order.

Write `remove_duplicate_letters(text)`, which returns that string.

## Examples

The source shows no examples. All of these are mine or come from the standard form of the problem.

| `text` | Result | Reason |
|---|---|---|
| `"bcabc"` | `"abc"` | The last three characters already give the best order. |
| `"cbacdcbc"` | `"acdb"` | The only `a` and the only `d` fix part of the order. |
| `"abacb"` | `"abc"` | The first `a` and the first `b` stay. |
| `"ba"` | `"ba"` | Both letters are needed, and the order cannot change. |
| `"aaaa"` | `"a"` | One copy stays. |
| `""` | `""` | There is nothing to keep. |

## Constraints

The source states no limits. I chose these.

- The length of `text` is between 0 and $10^5$.
- `text` holds only the letters `a` to `z`.

## Variants

The source lists no variants. These three are mine, for practice.

1. **Any characters:** The string can hold any characters, such as digits, capitals or accented letters. Dictionary order uses the Unicode code point. Write `smallest_distinct_subsequence(text)`.
2. **Largest result:** Return the valid result that comes last in dictionary order. Write `largest_distinct_subsequence(text)`.
3. **Up to `limit` copies:** Keep exactly `min(limit, count)` copies of each character, where `count` is how often it appears in `text`. Return the smallest such string. Write `smallest_with_limit(text, limit)`. For example, `("bbaab", 2)` gives `"baab"`, and `("bbaabb", 2)` gives `"aabb"`.

## Follow-ups

The source lists no follow-ups. These are likely ones that I chose.

1. Can you prove that your method returns the smallest string?
2. The string is a file that does not fit in memory. What changes?
3. The characters arrive as a stream that you can read only once. Can you print the answer as you go?
4. How would you test this without a known answer key?

## Assumptions

- **Statement:** The interview used the standard form, because only the title was available.
- **Empty input:** The empty string returns the empty string.
- **Invalid input:** `remove_duplicate_letters` raises `ValueError` for any character outside the ASCII letters `a` to `z`. The variants accept every character.
- **Ties:** Two different choices of positions can spell the same string. The function returns the string, so this does not matter.
- **Result length:** Every valid result has the same length, so no result is a proper prefix of another one.
- **Limit:** `limit` must be an integer of at least 1. Zero, negative numbers, booleans and other types raise `ValueError`.
- **Characters:** One character means one Unicode code point. An accent stored as a separate code point counts as its own character.
