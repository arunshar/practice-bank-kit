# c017: Smallest missing values reachable with one increment

**Kind:** coding (topic arrays, hashing and prefix sums). **Roles:** SWE, campus SDE. **Level:** campus. **Round:** online assessment. **Reported month:** Oct 2026. **Mentions:** 1. **Source:** a reported Citadel interview (Oct 2026).

## Problem

You have `n` memory blocks. Block `i` holds an integer, and every integer is at least 0 and less than `n`.

You may make one change or no change. A change picks one block whose value is below `n - 1` and raises that value by exactly 1. A block that already holds `n - 1` cannot be raised.

The MEX of an array is its first gap when you count up from 0. In other words, no smaller whole number is missing. For example, the MEX of `[0, 1, 3]` is 2.

Return every MEX that the array can have after zero or one change. List each value once, in ascending order.

Write `findValidSizes(memoryBlocks)`, which returns that list. The function name comes from the source.

The source warns that the reported wording supports two definitions of the output. This section uses the first one, and Variants gives the second. In a real interview, ask which one applies before you write code.

## Examples

Only the input of example 1 and its answer come from the source. The other examples are additions for this bank.

| # | memoryBlocks | answer | origin |
|---|---|---|---|
| 1 | `[0, 0]` | `[1, 2]` | source |
| 2 | `[0]` | `[1]` | added |
| 3 | `[0, 1, 2]` | `[0, 1, 3]` | added |
| 4 | `[0, 0, 2]` | `[1, 3]` | added |
| 5 | `[0, 2, 2]` | `[0, 1]` | added |
| 6 | `[1, 1, 2]` | `[0]` | added |
| 7 | `[0, 1, 1, 3]` | `[0, 2, 4]` | added |

In example 1, no change gives MEX 1. Raising either block gives the values 0 and 1, so the MEX is 2.

In example 3, no change gives 3. Raising the 0 gives `[1, 1, 2]` with MEX 0, and raising the 1 gives `[0, 2, 2]` with MEX 1. The block that holds 2 is at the cap, so it cannot be raised.

## Constraints

- `0 <= memoryBlocks[i] < n` (source)
- `1 <= n <= 200000` (added, because the source gives no size limit)

## Variants

1. **Every valid size (source):** A size `k` is valid when zero or one change can give an array that contains each of `0, 1, ..., k - 1`. Return every valid size in ascending order. The source gives `[0, 1, 2]` for `[0, 0]`. Write `valid_sizes_by_presence(blocks)`.
2. **Standard input (source):** The input starts with a line for `n`, and then every value has a separate line. The output also has one answer per line. Write `solve(text, by_presence=False)`, which returns the text to print. It uses the definition in Variant 1 when `by_presence` is true.

## Follow-ups

The source shows no follow-ups. These are additions for practice.

1. **Show the change:** For each reachable MEX, name a change that produces it. Write `change_for_each_value(blocks)`.
2. **Count the choices:** Doing nothing is one choice, and each block that can be raised is one more choice. How many choices lead to each MEX? Write `choices_per_value(blocks)`.
3. **A budget of changes:** You may now make up to `budget` changes, and one block may be raised many times. Return the largest MEX you can reach. Write `largest_value_with_budget(blocks, budget)`.
4. **No cap:** What changes if a block that holds `n - 1` may also be raised?
5. **Live updates:** Single blocks are overwritten over time, and after each write you must report the largest reachable MEX. How would you do it?

## Assumptions

1. **Output definition:** The base function returns only the MEX values that some choice produces. The source does not confirm which definition the real test used.
2. **Doing nothing:** It is a legal choice, as the source says. The MEX of the original array is therefore in the answer.
3. **The cap:** A block may be raised only when its value is strictly below `n - 1`. A value of exactly `n - 1` stays fixed.
4. **Duplicates in the answer:** Several choices may give the same MEX, and the list holds it once.
5. **Size 0:** Size 0 needs no values, so it is valid for every array under Variant 1.
6. **Bad input:** An empty array, a value outside `0` to `n - 1`, or a value that is not an integer raises `ValueError`. Python booleans count as non-integers here.
7. **Standard input:** Any whitespace may separate the numbers. Each number must use only the ten ASCII digits, and leading zeros are allowed. A wrong number of values raises `ValueError`. The returned text has no newline at the end.
8. **Follow-up 1:** The result maps each MEX to a block index, or to `None` for doing nothing. The original MEX maps to `None`. Every other MEX maps to the smallest index that works.
9. **Follow-up 3:** The budget is a non-negative integer, and anything else raises `ValueError`. The cap applies to each single raise.
10. **Input array:** No function changes the list that the caller passes in.
