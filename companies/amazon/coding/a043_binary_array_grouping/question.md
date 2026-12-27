# a043: Minimum adjacent swaps to group a binary array

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not given | **Round:** online assessment | **Reported month:** Sep 2026 | **Difficulty:** not given | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Amazon interview (Sep 2026). The full question page was available, and it is short.

## Problem

You get an array `arr` that holds only 0s and 1s. One move exchanges two elements that sit next to each other.

The array is grouped when all of its 0s are at one end and all of its 1s are at the other end. Either end may hold the 0s, so both `000...111` and `111...000` are accepted.

Return the smallest number of moves that groups the array. The source calls the function `minMoves(arr)`. The bank's name is `min_moves(arr)`.

## Examples

This example comes from the source.

| `arr` | Output | Reason |
|---|---|---|
| `[0, 1, 0, 1]` | 1 | Exchanging the two middle elements gives `[0, 0, 1, 1]`. |

These examples are mine.

| `arr` | Output | Reason |
|---|---|---|
| `[0, 1, 0, 0]` | 1 | Moving the 1 to the front takes one move. Moving it to the back takes two. |
| `[1, 1, 0]` | 0 | The array is already grouped, with the 1s first. |
| `[1, 0, 0, 1]` | 2 | Both final orders cost 2. |
| `[1, 0, 1, 0, 1]` | 3 | Both final orders cost 3. |
| `[1, 1, 1]` | 0 | An array with a single value is already grouped. |

## Constraints

- The length `n` is roughly between 1 and 100,000. The source says that this bound is approximate.
- Each element is 0 or 1.

## Variants

The source allows both final orders inside the base problem, and it shows no other variant. The three variants below are mine.

1. **Fixed final order:** The caller says which value must come first. Return the fewest moves for that order only. The bank's name is `min_moves_fixed_order(arr, first)`. For `[0, 1, 0, 0]`, the answer is 2 when `first` is 0 and 1 when `first` is 1.
2. **Return the moves:** Return a shortest list of moves. Each entry is the index `i` of a move that exchanges positions `i` and `i + 1`, in the order in which the moves happen. The bank's name is `move_plan(arr)`.
3. **The 1s may stop anywhere:** The 1s must form one unbroken block, but 0s may remain on both sides of it. Return the fewest adjacent swaps. The bank's name is `min_moves_to_gather_ones(arr)`. For `[1, 0, 1, 0, 1]`, the answer is 2.

## Follow-ups

The source lists no follow-ups. The first one is based on a warning in the source, and the other three are mine.

1. **Integer width:** In C++ or Java, which integer type does each number in your solution need at the largest length?
2. **Elements arrive one at a time:** After each new element, report the answer for the array so far. The bank's name is `running_min_moves(arr)`, which returns one answer per prefix.
3. **Swaps at any distance:** One move may now exchange any two positions. Return the fewest moves, with either final order allowed. The bank's name is `min_any_distance_swaps(arr)`.
4. **More than two values:** The array holds `k` different labels, and equal labels must end up together with the groups in any order. How does the solution change?

## Assumptions

- **Either order:** `min_moves` picks the cheaper final order, and the caller is not told which one was used.
- **Ties in the plan:** When both orders cost the same, `move_plan` puts the 0s first. Several shortest lists can exist, and any of them is correct.
- **One value only:** An array of only 0s or only 1s is already grouped and costs 0. This also holds when the order is fixed.
- **Empty array:** The constraints exclude it. The bank returns 0, or an empty list for the functions that return lists.
- **Bad values:** Any element that does not equal 0 or 1 raises `ValueError`, and so does a `first` that is not 0 or 1. This includes -1, 2 and the text `"0"`. `True` and `False` are accepted because Python treats them as 1 and 0.
- **Input is not changed:** Every function leaves the caller's array as it was.
- **Input bound:** The approximate limit of 100,000 is used for planning, and the code does not enforce it.
