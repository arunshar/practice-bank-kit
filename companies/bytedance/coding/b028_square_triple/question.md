# b028: Does an array contain a Pythagorean triple

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Aug 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported ByteDance interview (Aug 2026). A full question page and a short listing card were available.

## Problem

You receive an array of integers `nums`. Decide whether you can pick three elements from three different positions and name them $a$, $b$ and $c$ so that $a^2 + b^2 = c^2$.

The values can be positive, negative or zero. You may use the same value more than once only when the array has enough copies of it. The three positions can be in any order in the array.

Write `has_square_triple(nums) -> bool`.

## Examples

These four examples come from the source:

| nums | result | reason |
|---|---|---|
| `[0, 1, -2, 3, 4, 5]` | `True` | $3^2 + 4^2 = 5^2$ |
| `[0, 0, 0]` | `True` | $0 + 0 = 0$ uses three separate zeros |
| `[0, 1, -1]` | `True` | $0^2 + 1^2 = (-1)^2$ |
| `[0]` | `False` | one element cannot fill three positions |

These examples are mine:

| nums | result | what it covers |
|---|---|---|
| `[]` | `False` | empty array |
| `[0, 0]` | `False` | two zeros are not enough |
| `[7, 7, 0]` | `True` | a repeated value with a zero |
| `[7, 7, 7]` | `False` | a repeated value with no zero |
| `[-3, -4, -5]` | `True` | only negative values |
| `[1, 2, 3]` | `False` | the plain sum matches, but the squares do not |

## Constraints

- The source gives no limit on the length of the array.
- The source says that the range of the values has no bound.
- The three elements must come from three different positions.

## Variants

The source shows no variant. These three are mine, for extra practice:

1. **Return the positions:** Write `find_square_triple(nums) -> tuple[int, int, int] | None`. It returns positions `(i, j, k)` in the original array with `nums[i]^2 + nums[j]^2 = nums[k]^2`, or `None`. For `[5, 100, -3, 4]` both `(2, 3, 0)` and `(3, 2, 0)` are correct.
2. **Many repeated values:** Write `has_square_triple_by_value(nums) -> bool`. It works on the distinct absolute values and must still respect the number of copies.
3. **Bounded values:** Write `has_square_triple_bounded(nums, limit) -> bool`, where every value satisfies $|v| \le$ `limit`. Make it faster than quadratic when the array is long and the limit is small. For `[3, 4, -5]` and limit `5` the result is `True`.

## Follow-ups

1. **From the source:** Can the general problem be solved faster than $O(n^2)$ when the values have no bound? The interviewer accepted that the general case stays quadratic, and that another bound would need a limit on the values.
2. **From the source:** Why may you treat $c^2$ as the largest of the three squares, even when two squares are equal?
3. **From the source:** Why does a plain set of values give wrong answers? The interviewer used the input with one zero to test this.
4. **From the source:** How much space do you use when you sort a copy, and what changes when you sort the input in place?
5. **From the source:** Which tests would you write?
6. **Mine:** What can overflow when you write this in C++ or Java?

## Assumptions

- **Input order:** The source does not say whether the function may reorder the input. This entry sorts a copy and leaves `nums` unchanged.
- **Zero:** Zero is a legal value for $a$, $b$ or $c$. The source examples `[0, 0, 0]` and `[0, 1, -1]` require this.
- **Ties:** $c^2$ may equal $a^2$ or $b^2$, which happens exactly when the other leg is zero. The equal values must still come from different positions.
- **Short arrays:** An array with fewer than three elements gives `False`.
- **Which triple:** `find_square_triple` may return any valid triple, and the two legs may be in either order.
- **Input checks:** A value that is not an integer raises `ValueError`. A boolean counts as a non-integer here. The bounded version also raises `ValueError` for a negative limit or a value above the limit.
- **Arithmetic cost:** Each addition or comparison counts as one step. Python integers do not overflow, but operations on very large integers take longer.
