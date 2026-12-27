# a109: Largest string from elements that unlock over time

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, 40 minutes, hard | **Reported:** Apr 2026 | **Mentions:** 1

**Source:** a reported Amazon interview (Apr 2026). It is a single report. It gives the inputs, the pick and unlock rules, the return value and one example. The limits, the variants and the other examples are the bank's own work.

## Problem

You get a list `values` of positive integers, a string `state` of the same length `n`, and an integer `m`. Each character of `state` is `0` or `1`. The element `values[i]` is available when `state[i]` is `1`, and it is locked when `state[i]` is `0`.

You build a result `s` by doing this operation `m` times:

1. Pick any element that is available and not yet used, and append its value to `s`.
2. Turn into `1` every `0` in `state` that has a `1` directly to its left. All of these changes happen together.

Each position can be picked at most once. A used position keeps its `1` in `state`, so it can still unlock the position to its right.

Return the lexicographically largest `s` that can be built. Two results are compared integer by integer from the front, and the larger integer wins at the first difference.

The reported title speaks of a string, but the result is a list of integers.

This bank uses `largest_sequence(values, state, m)`.

## Examples

**Example 1 (from the source):**

```text
values = [10, 5, 7, 6]
state  = "0101"
m = 2
step 1: positions 1 and 3 are open -> pick 6 (position 3), state becomes 0111
step 2: positions 1 and 2 are left -> pick 7 (position 2)
answer = [6, 7]
```

The `10` has no `1` to its left, so it stays locked for the whole process.

**Example 2 (the bank's own):**

```text
values = [1, 2, 3, 9]
state  = "1010"
m = 3
answer = [3, 9, 2]
```

The first update turns both position 1 and position 3 into `1`.

**Example 3 (the bank's own):**

```text
values = [1, 2, 3, 99]
state  = "1000"
m = 4
answer = [1, 2, 3, 99]
```

One new position opens after each pick, so there is only one choice at every step.

## Constraints

The source says that the values are positive integers, that `state` is a binary string of the same length, and that `m` is an integer. It gave no size limits. The bank uses these:

- `0 <= n <= 200000`
- `len(values) == len(state) == n`
- Every value is a positive integer. There is no upper limit.
- `state` holds only the characters `0` and `1`.
- `m` is an integer from 0 to the number of positions that can ever become available.

## Variants

The source showed no variants. These are the bank's own.

- **V1, positions:** Return the picked positions (0-based), first pick first. When several available values are equal, pick the smallest position. Use `largest_sequence_positions(values, state, m)`.
- **V2, characters:** The elements are the characters of a string, and the result is a string. Characters are compared by Unicode code point. Use `largest_string(elements, state, m)`. For example, `elements = "bdace"`, `state = "10010"` and `m = 3` give `"ced"`.
- **V3, reuse allowed:** A picked position stays available and can be picked again. Here `m` may be larger than `n`. Use `largest_sequence_with_reuse(values, state, m)`. For Example 1 with `m = 3`, the answer is `[6, 7, 7]`.
- **V4, only the picked element unlocks:** After you pick position `i`, only position `i + 1` unlocks. No other `0` changes. Each position is used at most once. Use `largest_sequence_picked_unlocks(values, state, m)`. For example, `values = [1, 2, 1, 9]`, `state = "1010"` and `m = 4` give `[1, 9, 1, 2]`.

## Follow-ups

The first two come from the notes on the source page. The others were written by the bank.

1. May `m` be larger than the number of `1` characters in the original state? Can the unlocking fail to supply enough elements?
2. A used position must never be picked again. How does your data structure ensure that?
3. How do you prove that no other order of picks gives a larger result?
4. How would you speed this up when the values come from a small fixed set?
5. What changes if the state update runs before the pick?
6. What changes if you want the lexicographically smallest result?
7. What changes if a `1` unlocks up to `d` positions to its right in each update?
8. Suppose that you may not make a separate pass over `state` before the first pick. How do you find the positions that open in each step?

## Assumptions

- **Reuse:** A picked position cannot be picked again. The source states this. V3 covers the other rule as practice.
- **Used positions:** A used position keeps its `1` and still unlocks its right neighbor. The source says that only the value is consumed.
- **Order inside a step:** The pick comes first and the update comes second. The first pick sees the original state.
- **Simultaneous update:** One update moves each unlock by one position only. A position that has just become `1` does not unlock its neighbor until the next update.
- **Direction:** Unlocking moves only to the right, and it does not wrap around the end. Zeros before the first `1` never unlock.
- **Ties:** Equal values give the same result whichever one is picked. V1 fixes the choice by taking the smallest position.
- **Zero length:** `m = 0` returns an empty list (or an empty string in V2), even when `n = 0`.
- **Too long:** The source does not say whether `m` can exceed what unlocking can supply. If `m` is larger than the number of positions that can ever open, the function raises `ValueError`. It may be larger than the number of `1` characters at the start. In V3 the error happens only when `m > 0` and `state` has no `1`.
- **Bad input:** Unequal lengths, a value that is not a positive integer, a state character other than ASCII `0` or `1`, a negative `m` and a non-integer `m` all raise `ValueError`. A boolean counts as neither a value nor an `m`.
- **Possible duplicate:** Another title asks for the lexicographically largest identifier. It may be the same problem, but nothing confirms it.
