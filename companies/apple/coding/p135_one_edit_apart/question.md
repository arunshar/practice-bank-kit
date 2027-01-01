# p135: Are two strings exactly one edit apart

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Reported:** Feb 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (Feb 2026). The source gives the task, four examples and the limits. It names no function and lists no follow-ups. Parts of this entry build on the edit distance entry of the amazon bank (a093).

## Problem

You receive two strings, `s` and `t`. Say whether one single edit turns `s` into `t`. An edit is one of these three changes:

- It adds one character to `s` at any place.
- It removes one character from `s`.
- It changes one character of `s` into a different character.

The edit must really happen, and there must be only one. No edit is needed when `s` and `t` are the same, so the answer is then `False`.

For practice, you write `is_one_edit_apart(s, t)`, which returns `True` or `False`.

## Examples

The first four examples come from the source. The others are mine.

| `s` | `t` | Answer | Reason |
|---|---|---|---|
| `"ab"` | `"acb"` | `True` | Add `c` between `a` and `b`. |
| `"cab"` | `"ad"` | `False` | One edit is not enough. |
| `"1203"` | `"1213"` | `True` | Change `0` into `1`. |
| `"a"` | `"a"` | `False` | The strings are equal. |
| `""` | `""` | `False` | The strings are equal. |
| `""` | `"x"` | `True` | Add `x`. |
| `"ab"` | `"ba"` | `False` | Exchanging two characters takes two edits. |
| `"aab"` | `"ab"` | `True` | Remove one `a`. |

## Constraints

From the source:

- Each string has between 0 and 10,000 characters.
- Every character is a digit or a letter, and the letters can be lower case or upper case.

## Variants

The source lists no variants. These four are mine.

1. **At most one edit:** Write `at_most_one_edit(s, t)`. Equal strings now give `True`.
2. **Name the edit:** Write `find_single_edit(s, t)`. It returns the edit that turns `s` into `t`, or `None` when the strings are not exactly one edit apart. The result is a tuple `(operation, index, character)`, and the index refers to `s`.

   - `("insert", index, character)` puts the character in front of the index. An index equal to the length of `s` appends it.
   - `("delete", index, "")` removes the character at the index.
   - `("replace", index, character)` puts the character at the index.

   Several indexes can work when a character repeats. Return the largest one. For `"aa"` and `"aaa"`, the result is `("insert", 2, "a")`.
3. **At most `k` edits:** Write `within_k_edits(s, t, k)`. It says whether at most `k` edits turn `s` into `t`. For `"horse"` and `"ros"`, the answer is `False` for `k = 2` and `True` for `k = 3`.
4. **Two streams:** Write `one_edit_apart_streams(first, second)`. Each argument is an iterable that gives one character at a time, and it can be read only once. The lengths are not known in advance. Answer the base question with a fixed amount of memory.

## Follow-ups

The source lists no follow-ups. These are mine.

1. Someone computes the full edit distance and compares it with 1. How does that compare with your method?
2. How do you prove that your method never misses a valid edit?
3. What changes if exchanging two neighboring characters also counts as one edit?
4. You have a large word list and a typed word. How do you find all words that are at most one edit away?
5. What can go wrong with accents and emoji?

## Assumptions

- **Case:** The comparison is case-sensitive, so `"a"` and `"A"` are one edit apart.
- **Any character works:** The code compares Python characters and does not check the alphabet. It does not enforce the length limit either.
- **Argument types:** The string functions expect `str` values and do not check this.
- **Value of `k`:** `k` is an integer of at least 0, and anything else raises `ValueError`, including a boolean.
- **Streams:** Both streams are finite. The function may stop reading early once the answer is `False`.
