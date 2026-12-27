# g031: Shortest substring to delete so the remaining characters are all distinct

**Metadata:** kind coding, topic two pointers and sliding window, roles SWE new grad (also useful for Research Engineer coding rounds), level new grad, round 1 of a four-round phone loop (behavioral plus coding), reported Apr to Jun 2026, mentions 1. Source: a reported Google interview (Sep 2026), describing a loop held between April and June 2026.

## Problem

You are given a string `s` of length `n`. You must remove exactly one contiguous block of characters from it. The block may be empty, and it may be the whole string. After the removal, the characters that are left (the part before the block joined to the part after it) must all be different from each other.

Find the length of the shortest block that makes this true. Also be ready to report where that block sits in the string.

A solution always exists, because removing the whole string leaves nothing, and an empty result has no repeated characters.

## Examples

| `s` | Answer (length) | One shortest block `[start, end)` | What remains |
|---|---|---|---|
| `"abcabc"` | 3 | `[0, 3)` "abc" | "abc" |
| `"abcd"` | 0 | `[0, 0)` empty | "abcd" |
| `"aabb"` | 2 | `[1, 3)` "ab" | "ab" |
| `"abca"` | 1 | `[0, 1)` "a" | "bca" |
| `"aaaa"` | 3 | `[0, 3)` "aaa" | "a" |
| `""` | 0 | `[0, 0)` | "" |
| `"abcdeaxyz"` | 1 | `[0, 1)` "a" | "bcdeaxyz" |

The record gives only the statement and no worked examples. The examples above were built for this bank and checked against a brute force.

## Variants

1. **Return the block itself:** Return the half-open index pair `[start, end)` of a shortest block. When several blocks tie, return the one with the smallest `start`.
2. **At most k copies:** The remaining characters may repeat, but each character may appear at most `k` times. The base problem is `k = 1`.
3. **Integer array input:** The input is a list of integers that may be very large or negative. The remaining values must be distinct.

## Follow-ups

1. Why does the right pointer never need to move backward?
2. What changes if you may delete any characters you like (a subsequence) instead of one contiguous block?
3. How does this relate to the classic "longest substring without repeating characters" problem?
4. What are the space costs for a small fixed alphabet versus full Unicode or arbitrary integers?
5. Can you answer many queries, each asking about a different string, faster than linear time each?

**Assumptions:**

- The answer is the length of the block. Variant 1 returns the indices as well.
- The empty block is allowed, so a string that is already all distinct has answer 0.
- Removing the whole string is allowed, so the answer always exists and is at most `n`.
- Characters are compared exactly, so case matters and `"a"` differs from `"A"`.
- The empty string returns 0 with block `[0, 0)`.
- Ties break toward the smallest start index.
