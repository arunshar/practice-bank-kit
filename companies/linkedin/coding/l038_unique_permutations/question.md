# l038: Unique permutations of an array with duplicates (Permutations II)

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** untagged | **Level:** untagged | **Round:** phone screen | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported LinkedIn interview (Sep 2026). The report names only the problem number, LeetCode 47. The source describes the public version of that problem as practice material, and it says that the variant and the follow-ups of the real interview are not known.

## Problem

You get a list of integers called `numbers`. The same value may appear in it more than once.

Return every distinct ordering of the whole list. Each ordering uses all the elements, so each value appears in it exactly as many times as in `numbers`. Two orderings are the same when they hold equal values at every position, even if the equal values came from different places in the input. The result must not hold the same ordering twice.

The orderings may come back in any order.

The function is `unique_permutations(numbers)`, and it returns a list of lists.

## Examples

The source shows no examples, so all of these are mine.

| numbers | Output, in any order |
|---|---|
| `[1,1,2]` | `[[1,1,2],[1,2,1],[2,1,1]]` |
| `[1,2,3]` | `[[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]]` |
| `[0,-1,0]` | `[[-1,0,0],[0,-1,0],[0,0,-1]]` |
| `[7,7,7]` | `[[7,7,7]]` |
| `[5]` | `[[5]]` |
| `[]` | `[[]]` |

## Constraints

- The source gives no limits on the length or on the values. Ask for them.
- Values may be negative, zero or repeated.
- The output grows very fast. A list of 10 different values has 3,628,800 orderings.

## Variants

The source says that the interview variant is unspecified. These two are my guesses at natural changes.

1. **Sorted order, one at a time:** Produce the distinct orderings in increasing lexicographic order, and hand them to the caller one by one without holding all of them in memory. The function is `iter_unique_permutations(numbers)`. For `[2,1,1]` it gives `[1,1,2]`, then `[1,2,1]`, then `[2,1,1]`.
2. **Shorter orderings:** Return every distinct ordering that uses exactly `length` of the elements. The function is `unique_arrangements(numbers, length)`. For `[1,1,2]` with length 2 the result is `[[1,1],[1,2],[2,1]]` in any order.

## Follow-ups

The source lists no follow-ups. All of these are mine.

1. The caller wants only the number of distinct orderings. The function is `count_unique_permutations(numbers)`. For `[1,1,2]` it returns 3.
2. Given one ordering, return the one that comes right after it in lexicographic order, or `None` when it is the last one. The function is `next_permutation(numbers)`. For `[1,3,2]` it returns `[2,1,3]`.
3. Return the ordering at place `k` in lexicographic order, where the first place is 1, without producing the earlier ones. The function is `kth_unique_permutation(numbers, k)`. For `[1,1,2]` and `k = 2` it returns `[1,2,1]`.
4. Why is it a weak answer to produce all orderings of positions and remove the duplicates with a set?
5. The list has several thousand elements, but almost all of them are equal. What can break?

## Assumptions

- **Identity:** I take the public version of LeetCode 47 as the base problem, because the source confirms nothing beyond the number.
- **Output order:** Any order is accepted for `unique_permutations` and `unique_arrangements`. Lexicographic order is part of the contract only for `iter_unique_permutations`, `next_permutation` and `kth_unique_permutation`. Values compare as integers.
- **Empty list:** It has one ordering, the empty one. The result is `[[]]` and the count is 1.
- **Length zero:** `unique_arrangements(numbers, 0)` returns `[[]]`. A length equal to the size of the list gives the same orderings as the base problem.
- **Bad length:** A length that is negative, larger than the list, or not an integer raises `ValueError`.
- **Bad place:** A `k` below 1, above the number of distinct orderings, or not an integer raises `ValueError`.
- **Ties:** Equal elements cannot be told apart, so swapping them does not create a new ordering. `next_permutation([7,7])` is therefore `None`.
- **Invalid values:** An element that is not an integer raises `ValueError`. Booleans are refused too, because Python treats `True` as equal to 1. Each function raises at the call, including `iter_unique_permutations`.
- **Independent results:** The input is not modified, and each returned ordering is its own list. The caller may change one without affecting the others.
