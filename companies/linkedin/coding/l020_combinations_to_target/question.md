# l020: Unique combinations that sum to a target (Combination Sum II)

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** Senior, applications track | **Round:** onsite coding, same round as l021 (closest BST values) | **Reported month:** interview in mid Sep 2026, posted in Oct 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported LinkedIn interview (Oct 2026). The original report gives only a problem number, and the full statement comes from the practice panel beside it. One version of the report shows the number 410, while two other pages read it as LeetCode 40, which is this problem. The identity is therefore likely but not certain. The hint, the test cases and one approach panel were collapsed.

## Problem

You get a list of positive integers called `candidates` and a positive integer called `target`. The list may hold the same value more than once.

Choose some elements of the list so that their sum is exactly `target`. Each element of the list may be chosen at most once. If a value appears twice in the list, a combination may hold that value up to two times.

Return every distinct combination. Two combinations are the same when they hold the same values the same number of times, even if the values came from different positions. The result must not hold the same combination twice.

Write each combination in nondecreasing order, and list the combinations in lexicographic order. The practice panel added this order so that the output can be tested.

The function is `unique_combinations(candidates, target)`.

## Examples

The first two examples come from the source.

| candidates | target | Output |
|---|---|---|
| `[10,1,2,7,6,1,5]` | 8 | `[[1,1,6],[1,2,5],[1,7],[2,6]]` |
| `[2,5,2,1,2]` | 5 | `[[1,2,2],[5]]` |

In the first example `[1,7]` appears once, although the list holds two 1s.

These examples are mine.

| candidates | target | Output |
|---|---|---|
| `[1,1,1]` | 2 | `[[1,1]]` |
| `[2]` | 4 | `[]`, because the 2 cannot be used twice |
| `[10,9,2,1]` | 11 | `[[1,10],[2,9]]` |
| `[]` | 1 | `[]` |

## Constraints

The practice panel gives these limits, and the original report does not state any.

- The list has 1 to 100 elements.
- Each element is from 1 to 50.
- The target is from 1 to 30.

## Variants

1. **Unlimited reuse (LeetCode 39):** Each value may be used any number of times. The preparation notes in the source ask you to compare the two problems. The function is `combinations_with_reuse(candidates, target)`. My example is `[2,3,5]` with target 8, which gives `[[2,2,2,2],[2,3,3],[3,5]]`.
2. **Split a list to limit the largest sum (LeetCode 410):** This may be the problem that was really asked, because one version of the report shows its number. The source has no statement for it, so this one comes from general knowledge of the problem. You get a list of non-negative integers and a number `parts`. Cut the list into exactly `parts` non-empty contiguous parts so that the largest part sum is as small as possible, and return that sum. The function is `min_largest_part_sum(numbers, parts)`. My example is `[4,1,6,3]` with 2 parts, which gives 9 from `[4,1]` and `[6,3]`.

## Follow-ups

The original report lists no follow-ups. The first one comes from the preparation notes in the source, and the others are mine.

1. Which line of your code changes between this problem and the version with unlimited reuse?
2. The caller wants only the number of combinations, and that number may be too large to list. The function is `count_unique_combinations(candidates, target)`.
3. The list and the target are large, but very few combinations reach the target. How do you avoid wasted work? The function is `unique_combinations_few_answers(candidates, target)`.
4. What breaks if the list may hold zeros or negative numbers?
5. The result is too large for memory. How does the interface change?

## Assumptions

- **Identity:** I treat LeetCode 40 as the base problem and keep LeetCode 410 as a variant.
- **Output order:** The order is part of the contract. Values compare as numbers, so `[2,9]` comes after `[1,10]`.
- **No answer:** The function returns an empty list.
- **Empty list:** The source limit starts at one element. I accept an empty list and return `[]`.
- **Invalid values:** A candidate or target that is zero, negative or not an integer raises `ValueError`. Booleans are refused too.
- **Size limits:** The code does not enforce the upper limits of the source.
- **Input list:** The function does not modify the list that it receives.
- **Repeated values under unlimited reuse:** A repeated value counts as one value.
- **Splitting variant:** Zeros are allowed. An empty list, or a `parts` value outside 1 to the list length, raises `ValueError`.
