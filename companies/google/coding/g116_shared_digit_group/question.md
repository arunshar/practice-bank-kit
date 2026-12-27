# g116: Largest group of two-digit numbers that share a digit

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level early career and new grad, round online assessment (problem 2 of 2), last asked May 2026, mentions 4, difficulty easy.

**Source:** a reported Google question. The mention count is the number of related reports that the source lists. It is not a count of separate confirmed reports. All four reports date from December 2025, and the source gives May 2026 as the last time it was asked. The 90 minutes in the source cover both problems. The other problem is about a board with coins, and the source calls this one the easier of the two. The source rates the frequency as medium.

## Problem

You get an array of two-digit integers. Choose a group of them so that one single digit appears in every number of the group. Return the size of the largest such group.

The shared digit can be any digit from 0 to 9. It may be the tens digit in one number and the ones digit in another.

The function to write is `largest_shared_digit_group(numbers: Sequence[int]) -> int`.

## Examples

Examples 1 to 3 come from the source. Example 4 was written for this bank.

| # | numbers | output | reason |
|---|---|---|---|
| 1 | `[52, 25, 55, 11, 34]` | 3 | 52, 25 and 55 all contain 5 |
| 2 | `[11, 21, 31, 41, 16, 17, 18, 34, 57]` | 7 | The first seven numbers all contain 1 |
| 3 | `[12, 23, 34]` | 2 | Neighbors share a digit, but no digit is in all three |
| 4 | `[10, 20, 30]` | 3 | All three contain 0 |

## Constraints

- The array has at most 100 numbers.
- Each number is from 10 to 99.

## Variants

The one-line summary in the source says that the chosen numbers share "at least one common digit". The detailed rule settles the meaning, because it asks for one digit that appears in every number. Two other readings are possible, and both are different problems. The source warns against the second one. The functions were added for practice.

1. **Every pair shares a digit:** Different pairs may share different digits, so `[12, 23, 13]` gives 3. Write `largest_pairwise_group(numbers)`.
2. **A chain of shared digits:** Numbers belong together when a chain of shared digits connects them, so `[12, 23, 34]` gives 3. Write `largest_linked_group(numbers)`.

## Follow-ups

The source shows no follow-ups. These were added for practice.

1. Return the digit and the numbers in the group. Write `shared_digit_group_members(numbers)`.
2. The numbers can have any length. Write `largest_group_any_length(numbers)`.
3. Numbers are added and removed over time, and the answer is needed after each change. Write the class `SharedDigitCounter(numbers=())` with the methods `add(number)`, `remove(number)` and `largest()`.

## Assumptions

- **Repeated numbers:** Each array position counts on its own, so `[12, 12]` gives 2. The source does not show this case.
- **Repeated digits:** A number such as 55 counts once for the digit 5.
- **Empty array:** The answer is 0. The source gives only the upper limit on the length.
- **Bad input:** A value that is not an integer from 10 to 99 raises `ValueError`. The length limit is not checked.
- **Ties:** When two digits give groups of the same size, `shared_digit_group_members` uses the smaller digit.
- **Any length:** In the second follow-up, numbers are non-negative and have no leading zeros. The number 0 contains the digit 0.
