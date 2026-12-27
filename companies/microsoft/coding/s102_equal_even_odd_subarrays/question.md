# s102: Count subarrays with equally many even and odd numbers

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** Software Engineer or untagged. **Level:** not shown. **Round:** not shown. **Reported month:** not shown. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported Microsoft interview (month not shown). Only a title in a list of coding problems was available. The source shows no statement, example, limit, variant or follow-up. The details below follow the standard form of this problem.

## Problem

You receive a list of integers `nums`. A subarray is a run of neighboring elements, and it has at least one element.

A subarray is balanced when it holds exactly as many even numbers as odd numbers. Return the number of balanced subarrays. Two subarrays at different positions count separately, even when they hold the same values.

**Function to write:** `count_balanced_subarrays(nums) -> int`

## Examples

The source gives no example. I wrote all of these:

| `nums` | Output | Reason |
|---|---|---|
| `[1,2,3,4]` | 4 | The subarrays are `[1,2]`, `[2,3]`, `[3,4]` and the whole list. |
| `[2,4,1,3,6]` | 4 | The subarrays are `[4,1]`, `[2,4,1,3]`, `[4,1,3,6]` and `[3,6]`. |
| `[5,5,2,2]` | 2 | The subarrays are `[5,2]` and the whole list. |
| `[-3,0]` | 1 | The number -3 is odd, and 0 is even. |
| `[2,4,6]` | 0 | There is no odd number. |
| `[7]` | 0 | One element is never balanced. |
| `[]` | 0 | An empty list has no subarray. |

## Constraints

The source gives no limits. This entry uses these working limits:

- The list holds between 0 and 200,000 integers.
- Values may be negative, zero or positive.
- Checking every pair of endpoints is too slow at the largest size.

## Variants

The source shows no variant. I added all of these:

1. **Longest:** `longest_balanced_subarray(nums)` returns the length of the longest balanced subarray, or 0 when none exists.
2. **List them:** `list_balanced_subarrays(nums)` returns the `(start, end)` index pair of every balanced subarray.
3. **Fixed difference:** `count_with_difference(nums, difference)` counts the subarrays where the number of odd elements minus the number of even elements is exactly `difference`.
4. **More odd than even:** `count_more_odd_than_even(nums)` counts the subarrays that hold strictly more odd elements than even elements.
5. **Distinct values:** `count_balanced_distinct(nums)` counts the subarrays where the number of different even values equals the number of different odd values. For `[2,2,3]` the answer is 2, while the base problem gives 1.

For `[2,4,1,3,6]`, the longest length is 4 and the pairs are `(1,2)`, `(0,3)`, `(1,4)` and `(3,4)`. The count for difference 1 is 4, and 5 subarrays hold more odd elements than even elements.

## Follow-ups

The source shows no follow-up. I added all of these:

1. A colleague proposes a window that grows on the right and shrinks on the left. Does it work here?
2. The numbers arrive one at a time. Write the class `BalancedCounter`. Its method `add(value)` returns how many balanced subarrays end at the new value, and its attribute `total` holds the count so far.
3. The list is split into chunks on several machines. Write `count_from_chunks(chunks)`, which returns the count for the joined list, and say what each machine must send.
4. How large can the answer be, and what can go wrong in C++ or Java?
5. The interviewer replaces "even and odd" with "three kinds of element, all equally frequent". What changes?

## Assumptions

1. **Zero-length rule:** The empty subarray never counts, although it holds zero even and zero odd numbers.
2. **Counting rule:** Subarrays count by position, and overlapping subarrays all count.
3. **Elements or values:** The base problem counts elements, so a repeated value counts each time. Only variant 5 counts different values.
4. **Parity:** Zero is even. A negative number has the parity of its absolute value.
5. **Input type:** Every value must be an integer. A float, a string or a boolean raises `TypeError`. The same rule holds for `difference`.
6. **Listing order:** Pairs are 0-based and include both ends. They are ordered by end and then by start.
7. **Ties in the longest variant:** Only the length is returned, so ties do not matter.
8. **Difference sign:** The difference is odd minus even, and it may be negative or zero. Zero gives the base answer.
9. **Chunks:** A chunk may be empty, and the chunks are given in list order.
10. No function changes its input.
