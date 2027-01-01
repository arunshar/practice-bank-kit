# x003: Detect duplicates, with distance and value limits

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: Software Engineer | level: not stated | round: technical phone screen, coding round | reported month: Mar 2026 and Apr 2026 | mentions: 4 | difficulty: not stated

**Source:** This is a reported Netflix interview (Mar 2026). A trend guide (Apr 2026) from the same source also lists the question. The source gives the full text of the base problem. For Variants 1 and 2 it gives only a short summary that names LeetCode 217, 219 and 220, so their wording here follows the standard form of those problems.

## Problem

You are given a list of show names. Decide whether any name appears two or more times in the list. Return `True` when at least one name repeats, and return `False` when all names are different.

**Function to write:** `contains_duplicate(items) -> bool`

The reported version also reads text input. The first line holds the count `N`, and the second line holds `N` names separated by spaces. The program prints `true` or `false`.

**Function to write:** `answer_from_text(text) -> str`, which takes the whole input text and returns `"true"` or `"false"`.

## Examples

All five examples come from the source.

| # | `N` | Names | Output | Reason |
|---|---|---|---|---|
| 1 | 5 | `A B C D A` | `true` | `A` appears twice. |
| 2 | 4 | `A B C D` | `false` | All names are different. |
| 3 | 0 | (empty line) | `false` | There are no names. |
| 4 | 1 | `X` | `false` | One name cannot repeat. |
| 5 | 6 | `A A A A A A` | `true` | `A` appears six times. |

## Constraints

- $0 \le N \le 2 \times 10^5$. This limit comes from the source.
- The source gives no limit on the length of a name.
- Aim for a solution that is clearly faster than comparing every pair of names.

## Variants

The source names the first two variants. It also says that the input type changes between strings and integers. Variants 3 to 5 and all the examples in this section were written for this bank.

1. **Distance limit:** Write `has_nearby_duplicate(items, index_diff)`. It returns `True` when two different positions `i` and `j` hold equal items and $|i - j| \le$ `index_diff`. For `[1, 2, 3, 1]`, the answer is `True` with limit 3 and `False` with limit 2.
2. **Distance and value limits:** Write `has_nearby_similar_pair(nums, index_diff, value_diff)` for an array of integers. It returns `True` when two different positions satisfy both $|i - j| \le$ `index_diff` and $|nums[i] - nums[j]| \le$ `value_diff`.

   | `nums` | `index_diff` | `value_diff` | Answer | Reason |
   |---|---|---|---|---|
   | `[10, 4, 17, 6, 30]` | 2 | 2 | `True` | Positions 1 and 3 hold 4 and 6. Both limits are met exactly. |
   | `[2, 8, 14, 2, 8, 14]` | 2 | 5 | `False` | Equal values are 3 positions apart, and all closer pairs differ by at least 6. |
   | `[-1, 1]` | 1 | 1 | `False` | The two values differ by 2. |
   | `[5, 5]` | 0 | 100 | `False` | Two different positions are at least 1 apart. |
   | `[7, 3, 7]` | 2 | 0 | `True` | Positions 0 and 2 hold the same value. |

3. **Return the pair:** Write `find_nearby_similar_pair(nums, index_diff, value_diff)`. It returns the positions `(i, j)` with `i < j`, or `None`. It picks the smallest `j` first and then the largest `i`. For `[0, 4, 2]` with limits 2 and 2, the answer is `(1, 2)`.
4. **Real numbers:** Write `has_nearby_similar_reals(nums, index_diff, value_diff)`, where the values may be real numbers. For `[0.0, 0.75]` with index limit 1, the answer is `False` with value limit 0.5 and `True` with value limit 0.75.
5. **Value limit only:** Write `has_similar_pair(nums, value_diff)`, where any two different positions may form a pair. For `[2, 8, 14, 2]` with limit 0, the answer is `True`.

In the reported round, the base problem was the first of three parts. The next two parts were x007 (longest_unique_run) and x010 (no_shared_letters).

## Follow-ups

The first follow-up comes from the source. The others were added for this bank.

1. How does your base solution change when a distance limit is added, and then a value limit as well?
2. How much memory does each version need, and can you answer the base problem with less?
3. What can go wrong with negative or very large values when you move your code from Python to Java?
4. The items arrive as an endless stream, and you must say after each one whether it matches a recent one. What changes after the first match?
5. The list has billions of names and does not fit on one machine. What would you do?
6. How would you test these functions?

## Assumptions

1. **Equal names:** Two names are equal when their characters are exactly equal. Case matters, so `Dark` and `dark` are different names.
2. **Item types:** In `contains_duplicate` and `has_nearby_duplicate`, the items are all `str` or all `int`. A mixed list, a boolean, any other type, or one plain string in place of the list raises `ValueError`.
3. **Different positions:** A position never pairs with itself, so `index_diff = 0` gives `False` for every input.
4. **Ties:** Both limits are inclusive. A pair that sits exactly on both limits counts.
5. **Short inputs:** An input with zero or one item gives `False`, or `None` for the pair version.
6. **Large limits:** `index_diff` may be larger than the array. Then every pair of positions is allowed.
7. **Invalid limits:** A negative limit or a boolean limit raises `ValueError`. A limit that is not an integer also raises it, except that `value_diff` may be a finite real number in `has_nearby_similar_reals`.
8. **Integer versions:** `has_nearby_similar_pair`, `find_nearby_similar_pair` and `has_similar_pair` raise `ValueError` for any value that is not an `int`. Booleans are rejected too.
9. **Real inputs:** In `has_nearby_similar_reals`, the array holds only `int` values or only finite `float` values. A mixed array, a NaN or an infinity raises `ValueError`. The difference is the ordinary Python subtraction, so float results follow normal rounding.
10. **Text input:** `N` uses only the ASCII digits 0 to 9. One or more spaces separate the names, and a name holds no spaces. The second line may be missing when `N` is 0. Windows line endings and blank lines at the end are accepted.
11. **Bad text:** Empty text, a bad `N`, a name count that differs from `N`, or extra text after the second line raises `ValueError`. The upper limit on `N` is not enforced.
12. **Input safety:** No function changes its input.
