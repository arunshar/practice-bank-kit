# m046: Smallest substring that covers another string

**Metadata:** kind coding | topic two pointers and sliding window | difficulty hard | roles SWE | level not stated | round phone screen, second problem (25 minutes in the source) | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only a short summary was available. It shows no worked examples, limits, function signature, variants or follow-ups. It names the problem as LeetCode 76, and it says that a candidate who misses the optimal approach is dropped.

## Problem

You get two strings, `s` and `t`. Find the shortest contiguous piece of `s` that covers `t`, and return that piece.

A piece covers `t` when it holds every character of `t` at least as many times as `t` does. For example, a piece that covers `"aab"` needs two or more `a` and one or more `b`. The characters may appear in any order, and the piece may hold other characters too.

Write `smallest_cover(s, t)`. Return the empty string when no piece of `s` covers `t`.

## Examples

All of these examples are mine, because the source shows none.

| s | t | Output | Reason |
|---|---|---|---|
| `"xaybzcab"` | `"abc"` | `"cab"` | The last three characters hold one of each. |
| `"abcaab"` | `"aab"` | `"aab"` | Two copies of `a` are needed. |
| `"ab"` | `"aab"` | `""` | `s` has only one `a`. |
| `"abba"` | `"ab"` | `"ab"` | `"ab"` and `"ba"` tie, and the leftmost one wins. |
| `"q"` | `"q"` | `"q"` | The whole string is the answer. |
| `"abc"` | `""` | `""` | Nothing is required, so the empty piece covers it. |

## Constraints

The source states no limits. These are my choices.

- Both strings may hold up to 100,000 characters, and the base problem should finish in well under a second.
- Either string may be empty.
- The strings may hold any Unicode characters, and upper and lower case are different.

## Variants

All of these variants are mine.

1. **Each distinct character once:** Ignore how often a character repeats in `t`. The piece needs each distinct character of `t` at least once. Write `smallest_cover_distinct(s, t)`, which returns the piece.
2. **Every shortest piece:** Write `all_smallest_cover_starts(s, t)`, which returns the start index of every shortest covering piece in increasing order.
3. **Characters arrive one at a time:** The text is an iterator that you can read only once, and it may be too long to store. Write `smallest_cover_span_from_stream(characters, t)`, which returns `(start, end)` with `end` exclusive, or `None`. The stored state may grow with the length of `t`, but it may not grow with the length of the stream.
4. **Order matters:** The characters of `t` must appear in the piece in the same order as in `t`, with gaps allowed. Write `smallest_cover_in_order(s, t)`, which returns the piece.

| Call | Output |
|---|---|
| `smallest_cover_distinct("abcaab", "aab")` | `"ab"` |
| `all_smallest_cover_starts("abba", "ab")` | `[0, 2]` |
| `smallest_cover_span_from_stream(iter("xaybzcab"), "abc")` | `(5, 8)` |
| `smallest_cover_in_order("xaybzcab", "abc")` | `"aybzc"` |

## Follow-ups

All of these follow-ups are mine.

1. What is the running time of your code, and how do you prove it?
2. How do you know that your answer is always the shortest piece?
3. What changes when `s` is huge and the characters of `t` are rare in it?
4. What do you do when `s` is fixed and many different `t` strings arrive?
5. How do you handle a text that you can read only once?
6. What changes when the characters must appear in order?

## Assumptions

- **Ties:** When several shortest pieces exist, return the one with the smallest start index. This holds for the base problem and for variants 1, 3 and 4.
- **Empty `t`:** The empty piece covers it. The functions that return text give `""`. The stream version returns `(0, 0)` and reads nothing. The version that lists starts gives every position from 0 to `len(s)`, because an empty piece fits at each one.
- **No answer:** The functions that return text give `""`, the list version gives `[]`, and the stream version gives `None`.
- **Boundaries:** A piece may touch either end of `s`, and it may be all of `s`.
- **Characters:** One character is one Python code point. The code does not fold case, and it does not merge different encodings of the same accented letter.
- **Input types:** `s` and `t` are Python `str` values, and the functions do not check other types. Each stream item must be a string of length 1, and any other string that is read raises `ValueError`.
