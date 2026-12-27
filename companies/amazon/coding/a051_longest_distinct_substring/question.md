# a051: Longest substring without repeating characters

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer | **Level:** not given | **Round:** onsite coding | **Reported month:** Sep 2026 | **Difficulty:** not given | **Mentions:** 1

**Source:** a reported Amazon interview (Sep 2026). The full question page was available, but it is short. It gives no examples, limits, variants or follow-ups.

## Problem

You receive a string `text`. Look at every contiguous piece of it in which each character occurs at most once. Return the length of the longest such piece.

Write `longest_distinct_length(text)`.

The candidate reported that this was the well-known public problem without any change. It shared a 30-minute coding block with the word grid problem a025, and behavioral questions about deadlines came first. The preparation notes suggest that you finish this one in 10 minutes.

## Examples

The source shows no examples. All of these are mine.

| Input | Output | One longest piece |
|---|---|---|
| `"abcabcbb"` | 3 | `"abc"` |
| `"bbbbb"` | 1 | `"b"` |
| `"pwwkew"` | 3 | `"wke"` |
| `"abba"` | 2 | `"ab"` |
| `"tmmzuxt"` | 5 | `"mzuxt"` |
| `""` | 0 | `""` |

In `"pwwkew"`, the letters `p`, `w`, `k` and `e` are not a valid answer of length 4, because they are not contiguous.

## Constraints

- The source gives no limits on the length or the alphabet. Ask about both.
- This bank assumes a length up to about $10^5$ and any Unicode characters.

## Variants

The source has no variants. These two are mine.

1. **Return the piece:** Return the substring itself. The bank's name is `longest_distinct_substring(text)`.
2. **Allow a few copies:** Each character may occur at most `limit` times in the piece. Return the greatest length. The bank's name is `longest_with_limit(text, limit)`.

## Follow-ups

The source has no follow-ups. These three are mine, and the first two match the streaming and scale questions that Amazon reports often mention.

1. **Stream:** Characters arrive one at a time without end, and a caller may ask for the best length so far at any moment. The bank's name is `DistinctStream()` with `add(character)` and `best()`.
2. **Many machines:** The text is cut into consecutive blocks, and each block sits on a different machine. How do you get the answer for the whole text? The bank's name is `longest_distinct_in_blocks(blocks)`, which models this on one machine.
3. **What is a character?** How does the answer change for accented letters and emoji that are built from several code points?

## Assumptions

- **Character:** One character is one Unicode code point, which is what Python yields when it walks a string. Case, spaces and punctuation all count, so `a` and `A` differ.
- **Empty input:** The length is 0, and the substring version returns the empty string.
- **Ties:** `longest_distinct_substring` returns the longest piece that starts first.
- **Touching copies:** Two equal characters side by side can never share a piece, so `"aa"` gives 1.
- **Invalid text:** A value that is not a `str` raises `ValueError`. This includes `None` and `bytes`.
- **Invalid limit:** `limit` must be an int of at least 1. Zero, a negative number, a bool or another type raises `ValueError`.
- **Stream input:** `add` takes a string of exactly one character. Anything else raises `ValueError` and leaves the stream unchanged. `best()` is 0 before the first character.
- **Blocks:** The blocks are in text order. An empty block is allowed, and an empty list gives 0. A block that is not a `str` raises `ValueError`.
