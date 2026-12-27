# a063: Rearrange a string so equal characters are never adjacent

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, length not stated | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Aug 2026). The full question page was available, but it is short. It gives the task and a list of cases to test, and it has no worked examples, size limits, variants or follow-ups. The same task is widely known as LeetCode 767.

## Problem

You receive a string in which characters may repeat. Reorder its characters so that every pair of neighbors is different, and return the new string.

- The result must use each input character exactly as many times as the input does.
- Several results may be valid, and you may return any one of them.
- When no valid order exists, return an empty string. The source also allows another failure value that you agree on with the caller.

Before you write code, say exactly when no valid order exists.

## Examples

The source shows no examples. It names five kinds of input to test, and I wrote one example for each kind. Each output is one valid answer among possibly many.

| Kind of input | Input | One valid output |
|---|---|---|
| Balanced | `aabbcc` | `abcabc` |
| One character is as common as it can be | `aaabb` | `ababa` |
| One character is too common | `aaab` | `""` (failure) |
| Single character | `z` | `z` |
| Mixed case, where `a` and `A` count as different | `aA` | `aA` |

## Constraints

The source states no limits. I chose these for practice.

- The length $n$ is from 0 to $10^5$.
- The string may hold any characters, so do not assume lowercase English letters.
- The function runs on one machine, and the whole string fits in memory.

## Variants

The source lists no variants. It does tell the candidate to ask about case, and that open point gives the first one. The other two are my own additions, and they are common extensions of this task.

1. **Case is ignored:** `a` and `A` now count as equal, so they may not touch. The output still keeps each character's original case. For example, `aA` has no answer, and `aAb` can become `abA`.
2. **Larger gap (mine):** Two equal characters must sit at least `gap` positions apart. A gap of 2 is the base problem. For example, `aabbcc` with gap 3 can become `abcabc`, and `aabb` with gap 3 has no answer.
3. **Smallest result (mine):** Return the valid result that comes first in dictionary order. For example, `aabbcc` gives `abacbc`. The string `ababcc` is smaller, but it is not valid because its two `c` characters touch.

## Follow-ups

The source lists no follow-ups. These are my own.

1. Can you produce the answer strictly from left to right, one character at a time?
2. If no valid order exists, how few extra characters would you have to insert to make one possible?
3. How would you test a function that may return any valid answer?
4. What changes if the input is too large for memory?

## Assumptions

- **Failure value:** The function returns `""`. An empty input also returns `""`, because the empty string is its own valid order. The helper `can_rearrange` tells the two cases apart, and it returns `True` for an empty input.
- **Case:** Comparison is case-sensitive by default. The option `ignore_case=True` compares characters after Python's `casefold`.
- **What a character is:** A character is one Unicode code point. Spaces, digits and punctuation count like any other character. An accent that is stored as a separate code point is a separate character.
- **Touching rule:** Only positions $i$ and $i+1$ are neighbors. The first and last characters do not touch, so the string is not a circle.
- **Gap rule:** The distance between positions $i$ and $j$ is $|i-j|$, and a distance equal to `gap` is allowed. A gap of 1 allows any order. A gap below 1, or one that is not an integer, raises `ValueError`.
- **Dictionary order:** Characters are ordered by code point, so `B` comes before `a`.
- **Ties:** Any valid result is accepted, except in the smallest-result variant, which has one right answer.
- **Input type:** An input that is not a string raises `TypeError`.
