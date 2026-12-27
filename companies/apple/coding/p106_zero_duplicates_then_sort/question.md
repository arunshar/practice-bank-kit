# p106: Zero out repeated values, then sort by hand

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** Feb 2026 | **Mentions:** 1

This is a reported Apple interview (Feb 2026). The source rates it easy.

## Problem

You receive an unsorted list of integers. It holds about 75 items, and some values can appear more than once.

Write a function that does the following.

1. Every extra copy of a value becomes `0`.
2. The resulting list is put in ascending order.

You must do the ordering with your own code. Built-in sort routines are not allowed, such as `list.sort`, `sorted`, `Array.prototype.sort` or `std::sort`. Quicksort and bubble sort are also not allowed.

The interviewer expects you to think about running time and memory.

The phrase "extra copy" has two possible meanings, so settle it before you write code.

## Examples

The first three examples come from the source.

| Input | Meaning used | Output |
|---|---|---|
| `[4,2,7,2,9,4,1,7,7,3]` | keep the first copy | `[0,0,0,0,1,2,3,4,7,9]` |
| `[1,2,2,3,3,3]` | keep the first copy | `[0,0,0,1,2,3]` |
| `[1,2,2,3,3,3]` | zero every repeated value | `[0,0,0,0,0,1]` |

For the first input, the list before ordering is `[4,2,7,0,9,0,1,0,0,3]`.

These examples are mine.

| Input | Meaning used | Output |
|---|---|---|
| `[-2,5,-2,5]` | keep the first copy | `[-2,0,0,5]` |
| `[0,3,0,3]` | keep the first copy | `[0,0,0,3]` |
| `[]` | either | `[]` |

## Constraints

- The source gives only the size, about 75 items.
- It states no range for the values.
- My practice rule: `zero_repeats_and_sort` and `zero_repeats_and_sort_in_place` must need only $O(n \log n)$ comparisons in the worst case.

## Practice interface

The source names no functions. These names are mine.

| Function | What it does |
|---|---|
| `zero_repeats(values)` | Step 1 only: keeps the first copy, zeros later ones and leaves the positions alone |
| `zero_repeats_and_sort(values)` | The base problem |
| `zero_all_repeated_and_sort(values)` | Variant 2 |
| `zero_repeats_and_sort_bounded(values, max_value)` | Variant 3 |
| `zero_repeats_and_sort_small(values)` | Variant 5 |
| `zero_repeats_and_sort_in_place(values)` | Variant 6, returns `None` |

Variant 4 is the base function, because it accepts any integers.

## Variants

1. **Keep the first copy:** Each distinct value survives once. The source calls this the most common meaning.
2. **Zero every repeated value:** Only values that appeared exactly once survive.
3. **Known value range:** The values are non-negative and have a small known maximum, for example 0 to 1000.
4. **Any integers:** The values can be negative or very large.
5. **Very small input:** The interviewer accepts the simplest code that obeys the rules.
6. **No extra lookup structure (my addition):** Change the list itself and use only a fixed number of extra variables. Other questions in this bank report bans of this kind.

## Follow-ups

- Which meaning of zeroing the repeats do you want?
- What range can the values have?
- Does the position of the zeros matter?
- Can negative values appear?
- How do your time and memory change between your options?

## Assumptions

- The base problem keeps the first copy of each value and zeros the later ones.
- Values can be any integers, including negative ones.
- The order is plain ascending numeric order. Zeros therefore sit after all negative values and before all positive values.
- A `0` in the input stays `0` under both meanings.
- The function returns a new list and leaves the input unchanged. Only variant 6 changes the input.
- An empty list gives an empty list.
- The figure of 75 items is a hint about size. The code does not enforce it.
- For variant 3, a value below 0 or above the stated maximum is an error, and so is a negative maximum.
