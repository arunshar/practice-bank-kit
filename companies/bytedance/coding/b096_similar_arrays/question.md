# b096: Fewest operations to make two arrays similar

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** not shown | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (month not shown). Only the title was available. The statement below is the standard form of the problem that carries this title, so ask the interviewer to confirm the operation before you start.

## Problem

You receive two lists of positive integers, `nums` and `target`, and they have the same length.

One operation works on `nums` only. You choose two different indices `i` and `j`. You add 2 to `nums[i]`, and you subtract 2 from `nums[j]`.

The two lists are similar when each value appears the same number of times in both. The order of the values does not matter.

Return the smallest number of operations that makes `nums` similar to `target`. The input is chosen so that some sequence of operations works.

Write `min_operations(nums, target) -> int`.

## Examples

The source shows no example. All of these examples are mine:

| nums | target | result | what it covers |
|---|---|---|---|
| `[3,10,7,4]` | `[8,5,6,5]` | `2` | the steps are shown below |
| `[1,4,6]` | `[2,3,6]` | `1` | 1 becomes 3, and 4 becomes 2 |
| `[1,1,9,20]` | `[20,5,1,5]` | `2` | one pair of indices is used twice |
| `[1,4]` | `[3,2]` | `1` | 1 becomes 3, and 4 becomes 2, so the order differs |
| `[5,5,8]` | `[8,5,5]` | `0` | the lists are already similar |
| `[7]` | `[7]` | `0` | one element, so no operation is possible or needed |

Here is the first example in detail. Add 2 to the value 4 and subtract 2 from the value 10, which gives `[3,8,7,6]`. Then add 2 to the value 3 and subtract 2 from the value 7, which gives `[5,8,5,6]`. This list holds the same values as `[8,5,6,5]`.

## Constraints

- The source gives no limits.
- I assume up to $10^5$ elements and values up to $10^6$, so a solution should run in about $O(n \log n)$ time.

## Variants

The source shows no variant. These are mine, for extra practice:

1. **Any step size:** The operation adds and subtracts a given `step` of at least 1. Write `min_operations_with_step(nums, target, step) -> int`. For `[1,7,5]`, `[4,4,5]` and step 3 the result is `1`.
2. **No promise that a solution exists:** Write `can_be_similar(nums, target, step=2) -> bool` and `min_operations_or_minus_one(nums, target, step=2) -> int`. For `[1,3]` and `[2,2]` the results are `False` and `-1`.
3. **Return the operations:** Write `operation_plan(nums, target, step=2)`. It returns a short list of `(i, j, times)` entries. Each entry means that index `i` goes up and index `j` goes down, `times` times in a row. For `[1,1,9,20]` and `[20,5,1,5]` one valid plan is `[(1, 2, 2)]`.
4. **Small value range:** Write `min_operations_counting(nums, target, step=2) -> int`. It runs in $O(n + R)$ time, where $R$ is the number of integers from the smallest value to the largest value.
5. **Fixed positions:** `nums[p]` must become exactly `target[p]` at every position. Write `min_operations_fixed_positions(nums, target, step=2) -> int`. For `[1,5]` and `[5,1]` the result is `2`, although the base problem returns `0`.
6. **One index per operation:** An operation adds `step` to one element or subtracts `step` from one element. Write `min_single_moves(nums, target, step=2) -> int`. For `[1,2]` and `[5,2]` the result is `2`.

## Follow-ups

The source shows no follow-up. These are the ones I would expect:

1. Can each element of `nums` end at any value in `target`? Explain.
2. Why does your choice of a goal for each element give the smallest total? Can you prove it?
3. How do you test whether a solution exists?
4. Could the rule that `i` and `j` differ ever cost an extra operation?
5. Could an element become zero or negative on the way, when all values must stay positive?
6. Can you go faster when all values lie in a small range?
7. What can go wrong with integer size in C++ or Java?

## Assumptions

1. **Operation:** Each operation adds 2 at one index and subtracts 2 at a different index. The source shows only the title, so this is the standard form.
2. **Which list changes:** Only `nums` changes. The functions never modify the lists that the caller passes.
3. **Values:** The standard form uses positive integers. The code also accepts zero and negative integers, because the method does not depend on the sign. It raises `ValueError` for a value that is not an integer, and it treats `True` and `False` as invalid.
4. **No solution:** The functions raise `ValueError` when no sequence of operations works. `min_operations_or_minus_one` returns `-1` for that case, and `can_be_similar` returns `False`.
5. **Different lengths:** An operation cannot change the length, so lists of different lengths count as a case with no solution.
6. **Empty lists:** Two empty lists are similar, so the result is `0`.
7. **Step:** A step below 1 raises `ValueError` in every function that takes a step, including those of assumption 4.
8. **Ties:** Equal values in `nums` are matched in index order. `operation_plan` may have several correct answers, and any plan with the smallest total is accepted.
9. **Fixed positions and single moves:** These variants also raise `ValueError` when no solution exists. Single moves do not need equal sums.
