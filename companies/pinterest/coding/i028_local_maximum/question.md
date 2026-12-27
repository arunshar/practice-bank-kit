# i028: Find a local maximum in an array

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** ML intern | **Level:** Intern | **Round:** online assessment on CodeSignal, 70 to 75 minutes | **Reported:** Jun and Oct 2026 for the assessment as a whole | **Mentions:** 1 | **Difficulty:** easy

**Source:** a reported Pinterest interview (Oct 2026). Only a one-line summary was available, and it asks for a local maximum in an array. The source gives no signature, no examples, no limits and no rule for ends or ties. Every detail below is my choice, based on the common form of this problem. The core answer is reused from the Meta bank (m014).

**Sitting:** This task appeared in a 70-minute sitting with ten problems. Seven were multiple choice. The other two coding problems were gradient descent for linear regression and Gaussian Naive Bayes.

## Problem

You receive a non-empty list of integers, `nums`. A position is a local maximum when its value is strictly larger than the value on each side. The first and last positions have only one neighbor, and only that neighbor counts for them.

Write `find_local_maximum(nums)`, which returns the index of a local maximum. If the list has several, you may return any one of them.

In the main form, no two adjacent values are equal. If the list does contain equal neighbors, return any index whose value is at least as large as each neighbor.

## Examples

The source gives no examples. All of these are mine.

| `nums` | Accepted results | Reason |
|---|---|---|
| `[1, 6, 4]` | 1 | 6 is larger than 1 and 4. |
| `[2, 5, 9]` | 2 | The last position has only a left neighbor. |
| `[9, 5, 2]` | 0 | The first position has only a right neighbor. |
| `[1, 3, 2, 7, 4]` | 1 or 3 | Both 3 and 7 are local maxima. |
| `[-8]` | 0 | A single value has no neighbors. |
| `[4, 4]` | 0 or 1 | Neither value is below its neighbor. |
| `[]` | `ValueError` | An empty list has no position to return. |

## Constraints

- The source states no limits. I use $1 \le n \le 2 \cdot 10^5$ and integers of any size.
- My target for `find_local_maximum` is $O(\log n)$ time. A correct $O(n)$ answer is a reasonable first submission.
- The source says that the NumPy rule differs between sittings, so use plain Python here.

## Variants

These are mine. They cover the other ways in which the real prompt could be worded.

1. **Return the value:** Write `local_maximum_value(nums)`, which returns the value at a local maximum. Its rules are those of `find_local_maximum`.
2. **Return every index:** Write `find_all_local_maxima(nums, count_ends=True)`, which returns all strict local maxima in increasing order. Equal neighbors are allowed, and the result may be empty. When `count_ends` is `False`, the first and last positions never count.
3. **Return the first index:** Write `find_first_local_maximum(nums)`, which returns the smallest index that is a strict local maximum, or `None` when there is none. Equal neighbors are allowed.
4. **Count a flat top once:** Write `find_flat_tops(nums)`. A flat top is a longest run of equal adjacent values whose outside neighbors are all strictly smaller. Return the pairs `(first, last)` of its end positions, in increasing order. A run of one value counts, and a missing neighbor does not rule a run out.
5. **Local minimum:** Write `find_local_minimum(nums)`, which has the rules of `find_local_maximum` with "larger" and "smaller" swapped.

My examples for the variants:

| Call | Accepted results |
|---|---|
| `local_maximum_value([1, 3, 2, 7, 4])` | 3 or 7 |
| `find_all_local_maxima([5, 1, 3, 2, 7])` | `[0, 2, 4]` |
| `find_all_local_maxima([5, 1, 3, 2, 7], count_ends=False)` | `[2]` |
| `find_all_local_maxima([1, 4, 4, 1])` | `[]` |
| `find_first_local_maximum([2, 2, 1, 3])` | 3 |
| `find_first_local_maximum([5, 5, 5])` | `None` |
| `find_flat_tops([1, 4, 4, 1, 2])` | `[(1, 2), (4, 4)]` |
| `find_flat_tops([5, 5, 5])` | `[(0, 2)]` |
| `find_local_minimum([9, 7, 3, 5, 8])` | 2 |

## Follow-ups

The source lists none. These are mine.

1. How do you know that the index you return is always a local maximum?
2. What changes when a strict local maximum is required and adjacent values may be equal?
3. What changes when the first and last positions do not count?
4. The assessment is timed and has two more coding problems. Which version do you submit first?
5. The values now arrive as a stream that is too long to store. How do you report local maxima?

## Assumptions

- **Output:** The source does not say whether the output is an index, a value or a list. The base function returns one index, and variants 1 to 3 cover the other forms.
- **Ends:** The first and last positions count, and a missing neighbor never rules a position out. Only `count_ends=False` changes this.
- **Ties in the base function, `local_maximum_value` and `find_local_minimum`:** An equal neighbor is accepted, so an answer exists for every non-empty list. When no adjacent values tie, the answer is strict.
- **Ties in variants 2 and 3:** The comparison is strict, so a value equal to a neighbor is not a local maximum.
- **Single value:** Position 0 is a local maximum. With `count_ends=False`, a list of one or two values gives `[]`.
- **Several answers:** Any valid answer is accepted in the base function and in variants 1 and 5. The other variants have exactly one right answer.
- **Empty input:** Every function raises `ValueError`.
- **Input:** The values are integers, and no function changes its input.
