# f066: Reverse a string in place

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported month:** Oct 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Snowflake interview (Oct 2026). Only a title and two topic keywords were available, and a separate list of bare titles also names this problem. The source shows no statement, no example, no limits and no follow-up. The same report also covers a stack that returns its minimum, which is f067 in this bank, so one round may have asked both. The rules below are the standard form of the problem, and I filled them in.

## Problem

A string arrives as a list `chars` in which each item is one character. Write `reverse_string(chars) -> None`. It changes that same list so that the characters appear in the opposite order. The first character becomes the last one, the second becomes the second to last, and so on.

The function returns nothing, because the caller looks at its own list afterwards. The extra memory must stay constant, so it must not grow with the length of the list.

## Examples

The source shows no example, so all of these are mine.

| `chars` before | `chars` after | What it checks |
|---|---|---|
| `["s", "n", "o", "w"]` | `["w", "o", "n", "s"]` | an even length |
| `["f", "l", "a", "k", "e"]` | `["e", "k", "a", "l", "f"]` | an odd length |
| `["A", " ", "b", "!"]` | `["!", "b", " ", "A"]` | spaces, case and punctuation |
| `["n", "o", "o", "n"]` | `["n", "o", "o", "n"]` | a palindrome |
| `["x"]` | `["x"]` | one character |
| `[]` | `[]` | an empty string |

## Constraints

- The source gives no limits. I plan for a length $n$ of up to about $10^6$.
- The goals are $O(n)$ time and $O(1)$ extra memory.
- Do not use `list.reverse()`, `reversed()` or slicing, because they would hide the point of the question.

## Variants

The source reports no variants. These are mine, and `solution.py` has code for each one.

1. **Part of the list:** Write `reverse_range(chars, start, stop)`. It reverses only the positions from `start` up to but not including `stop`. For `["a", "b", "c", "d", "e"]` with `start = 1` and `stop = 4`, the list becomes `["a", "d", "c", "b", "e"]`.
2. **Rotation:** Write `rotate_left(chars, k)`. It moves the first `k` characters to the end and keeps their order, with constant extra memory. For `["a", "b", "c", "d", "e"]` with `k = 2`, the list becomes `["c", "d", "e", "a", "b"]`.
3. **UTF-8 bytes:** Write `reverse_utf8(data)`. The text arrives as a `bytearray` in UTF-8, where one character can take one to four bytes. The function reverses the order of the code points, and the buffer must still hold valid UTF-8. The bytes of `"aé€"` become the bytes of `"€éa"`.

## Follow-ups

The source reports no follow-ups. These are mine.

1. **Immutable strings:** What changes when the input is a Python `str`?
2. **Visible characters:** Is a list of code points enough when the text has combining accents or emoji sequences?
3. **A large file:** The text is a file that is larger than memory. How do you reverse it in place?
4. **Many threads:** Can several threads share the work, and does that help?
5. **Linked list:** What changes if the characters sit in a singly linked list?

## Assumptions

- **Input type:** The input is a mutable list of one-character strings. The function does not check each item. A plain `str` raises `TypeError` in every list function, even when it is empty, because it cannot change in place. `reverse_utf8` raises `TypeError` for anything that is not a `bytearray`.
- **Return value:** Every function returns `None` and changes the object that the caller passed.
- **Short inputs:** A list with zero or one character stays as it is, and this is not an error. In a list of odd length, the middle character keeps its place.
- **Meaning of a character:** In the base problem, one list item is one character. Every item counts, including spaces and punctuation, and case is kept.
- **Range bounds:** `reverse_range` needs `0 <= start <= stop <= len(chars)`. An empty range with `start == stop` changes nothing. Any other bounds raise `ValueError`, so a negative index never counts from the end.
- **Rotation amount:** `k` may be larger than the length, and then the rotation wraps around. An empty list stays empty for every valid `k`. A negative `k` raises `ValueError`.
- **Bad bytes:** `reverse_utf8` raises `ValueError` when the input is not valid UTF-8, and it leaves the buffer unchanged in that case.
