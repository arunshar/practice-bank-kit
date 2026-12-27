# s004: Longest substring without repeating characters, returning the substring

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** new grad loops and one mid-level onsite | **Round:** onsite for the mid-level report, not given for the others | **Reported month:** not given | **Difficulty:** medium | **Frequency:** low | **Mentions:** 3

**Source:** reported Microsoft interviews. Only a two-sentence summary and a matching title were available. The summary names the well-known public problem and gives two follow-ups. The statement below is the standard form of that problem in my words. The answer is reused from the amazon bank (a051) and extended.

## Problem

You receive a string `text`. Look at every contiguous piece of it in which each character occurs at most once, and find the longest such piece.

Write two functions:

- `longest_distinct_length(text)` returns the length of the longest piece. The interview starts here.
- `longest_distinct_substring(text)` returns the piece itself. When several pieces share the greatest length, return the one that starts first.

A piece must be contiguous, so you cannot skip a character in the middle to avoid a repeat.

## Examples

The source shows no examples. All of these are mine.

| Input | Length | Substring |
|---|---|---|
| `"abcabcbb"` | 3 | `"abc"` |
| `"bbbbb"` | 1 | `"b"` |
| `"pwwkew"` | 3 | `"wke"` |
| `"abba"` | 2 | `"ab"` |
| `"tmmzuxt"` | 5 | `"mzuxt"` |
| `""` | 0 | `""` |

In `"pwwkew"`, the letters `p`, `w`, `k` and `e` are not a valid answer of length 4, because they are not contiguous. The pieces `"wke"` and `"kew"` tie, and `"wke"` starts first.

## Constraints

- The source gives no limits on the length or the alphabet. Ask about both.
- This bank assumes a length up to about $10^5$ and any Unicode characters.

## Variants

The source has no variants. This one is mine.

1. **Allow a few copies:** Each character may occur at most `limit` times in the piece. Return the greatest length. The bank's name is `longest_with_limit(text, limit)`.

## Follow-ups

The first two come from the source. The other three are mine.

1. **Return the substring:** Return the piece itself and not only its length. This is `longest_distinct_substring(text)` above.
2. **From 2N steps to N steps:** A common first version handles each character up to twice, which is about $2N$ steps. Rework it so that one pass of $N$ steps is enough. The bank keeps such a first version as `longest_distinct_substring_first_version(text)`, and it must return the same piece. The source also names the technique, and solution.md explains it.
3. **Stream:** Characters arrive one at a time without end, and a caller may ask for the best length so far at any moment. The bank's name is `DistinctStream()` with `add(character)` and `best()`.
4. **Many machines:** The text is cut into consecutive blocks, and each block sits on a different machine. How do you get the length for the whole text? The bank's name is `longest_distinct_in_blocks(blocks)`, which models this on one machine.
5. **What is a character?** How does the answer change for accented letters and emoji that are built from several code points?

## Assumptions

- **Ties:** The source gives no tie rule. This bank returns the longest piece that starts first.
- **Alphabet:** The source gives no alphabet. One character is one Unicode code point, which is what Python yields when it walks a string. Case, spaces and punctuation all count, so `a` and `A` differ.
- **Empty input:** The length is 0, and the substring version returns the empty string.
- **Touching copies:** Two equal characters side by side can never share a piece, so `"aa"` gives 1.
- **Invalid text:** A value that is not a `str` raises `ValueError`. This includes `None` and `bytes`.
- **Invalid limit:** `limit` must be an int of at least 1. Zero, a negative number, a bool or another type raises `ValueError`.
- **Stream input:** `add` takes a string of exactly one character. Anything else raises `ValueError` and leaves the stream unchanged. `best()` is 0 before the first character.
- **Blocks:** The blocks are in text order. An empty block is allowed, and an empty list gives 0. A block that is not a `str` raises `ValueError`.
