# s073: Pattern of length m repeated k or more times, on a string (LC 1566 variant)

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE (Software Engineer, from a phone screen report that probably matches), level untagged, round technical phone screen (probable, see below), reported month Sep 2026, mentions 1, difficulty untagged, frequency trend count 1.

**Source:** a reported Microsoft interview (Sep 2026). Only a title and two keywords (string, pattern) were available. The title says that this is a string variant of the public problem LeetCode 1566. The problem below follows the standard form of that public problem, moved from an array to a string. The change that the interviewer made beyond this is unknown.

A separate Sep 2026 phone screen report mentions an unnamed variant of a simple string problem as the first of two coding questions, after 15 minutes of project discussion. The second question matches the entry next to this one in the source list, so the two records probably describe the same interview. No source confirms it. That candidate reported that time was very tight.

## Problem

You receive a string `s` and two positive integers `m` and `k`.

A block is a run of `m` neighboring characters in `s`. Decide whether some block appears at least `k` times in a row, where each copy starts exactly where the previous copy ends. The copies may not overlap, and no character may sit between them.

Implement `contains_repeated_pattern(s, m, k)`. Return `True` when such a block exists, and `False` otherwise.

## Examples

The source shows no examples. All of these were added for this bank.

| `s` | `m` | `k` | Output | Reason |
|---|---|---|---|---|
| `"xyaaaa"` | 1 | 3 | `True` | "a" appears four times in a row, and three are enough. |
| `"zababq"` | 2 | 2 | `True` | "ab" appears twice in a row, starting at index 1. |
| `"ababac"` | 2 | 3 | `False` | "ab" appears only twice in a row. |
| `"abxab"` | 2 | 2 | `False` | The two copies of "ab" have a gap between them. |
| `"aaa"` | 2 | 2 | `False` | The two copies of "aa" would overlap. |

## Constraints

The source gives no limits. These were chosen for this bank.

- The length of `s` is between 0 and 100,000.
- `m` and `k` are at least 1, and `m * k` may be larger than the length of `s`.
- `s` may hold any characters.

## Variants

The source shows no variants. These were added for this bank because the real change is unknown.

1. **Return the position:** Implement `first_repeated_pattern(s, m, k)`. Return the smallest index where `k` copies in a row begin, or `-1` when there is none. For `"zababq"`, 2, 2 the answer is 1.
2. **Return the largest count:** Implement `max_repeat_count(s, m)`. Return the largest number of copies in a row over all blocks of length `m`. For `"xyaaaa"`, 1 the answer is 4.
3. **The block length is not given:** Implement `shortest_repeated_length(s, k)`. Return the smallest block length that has `k` copies in a row, or `0` when no length works. For `"zababq"`, 2 the answer is 2.
4. **Copies may be anywhere:** Implement `has_frequent_block(s, m, k)`. Return whether some block of length `m` starts at `k` or more different indices. Gaps and overlaps are both allowed. For `"abxab"`, 2, 2 the answer is `True`.
5. **Characters arrive one at a time:** Implement the class `RepeatWatcher(m, k)` with the method `push(character)`. Each call returns whether the text received so far contains `k` copies in a row.

The original public problem uses an integer array. The function `contains_repeated_pattern` must accept a list too.

## Follow-ups

The source shows no follow-ups. These are likely ones, added for this bank.

1. Can you do it with constant extra memory?
2. The text is too large for memory. What must you keep?
3. What changes when `m` is not given?
4. What changes when the copies do not have to be next to each other?
5. How would you split the work over many machines?
6. How would you test this function?

## Assumptions

- **Meaning of "repeated":** The copies are consecutive and do not overlap, as in the public problem. Variant 4 covers the other reading, so ask the interviewer which one applies.
- **Touching rule:** Each copy starts exactly `m` characters after the previous copy starts. One extra character between copies breaks the repeat.
- **At least k:** More than `k` copies also count.
- **k equal to 1:** Any block counts as one copy. The answer is `True` exactly when `s` has at least `m` characters. For variant 1 the index is then 0.
- **Short or empty string:** When `s` has fewer than `m * k` characters, the answer is `False`. The empty string always gives `False`, `-1` or `0`.
- **Count when no block fits:** `max_repeat_count` returns 0 when `s` is shorter than `m`.
- **Ties:** Variant 1 returns the leftmost index. Variant 3 returns the shortest length.
- **Matching:** Characters match only when they are exactly equal, so case and spaces count.
- **Invalid input:** An `m` or `k` below 1 raises `ValueError`. A `push` call raises `ValueError` unless it gets a string of exactly one character, and the failed call leaves the watcher unchanged.
- **After a success:** Once `push` has returned `True`, every later valid call returns `True`, because the text received so far still contains the repeat.
