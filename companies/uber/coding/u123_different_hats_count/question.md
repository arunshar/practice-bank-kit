# u123: Number of ways to give each person a different hat

**Metadata:** kind: coding | topic: dynamic programming on sequences, knapsack and intervals | roles: SWE | level: untagged | round: phone screen | reported month: Apr 2026 (last asked 1 Apr 2026) | mentions: 1 | difficulty: hard | listed frequency: single report

**Source:** a reported Uber interview (Apr 2026). The answer starts from an entry in another bank that asks a larger version of the same question.

## Problem

There are `n` people and 40 kinds of hats, numbered from 1 to 40. The list `hats[i]` holds the hat numbers that person `i` accepts.

In a valid assignment, every person wears exactly one hat from their own list, and no hat number is worn by two people. Some hats may stay unused.

Count the valid assignments, and return the remainder of that count after division by `10^9 + 7`.

```python
def count_assignments(hats: list[list[int]]) -> int: ...
```

## Examples

The first two examples come from the source. The others are mine.

| `hats` | Answer | Why |
|---|---|---|
| `[[3,4],[4,5],[5]]` | 1 | The last person needs 5, so the second takes 4 and the first takes 3. |
| `[[3,5,1],[3,5]]` | 4 | The pairs are (3,5), (5,3), (1,3) and (1,5). |
| `[[1,2,40],[1,2,40],[1,2,40]]` | 6 | The three hats can be handed out in 3! orders. |
| `[[1,2],[1,2],[1,2]]` | 0 | Three people share only two hats. |
| `[[7],[7],[1,2,3]]` | 0 | There are enough hats, but two people need hat 7. |

## Constraints

These limits come from the source.

- `1 <= len(hats) <= 10`
- `1 <= len(hats[i]) <= 40`
- `1 <= hats[i][j] <= 40`
- The numbers inside one list are distinct.

## Variants

The source shows no variant. This one is the larger version that another company asked, and I keep it here for practice.

1. **Hats with values:** Hat `h` is worth `points[h - 1]`, and the score of an assignment is the sum of the values of the worn hats. Write `assignments_and_best(hats, points)`, which returns the exact number of valid assignments and the largest score. Return `(0, 0)` when no valid assignment exists. With `hats = [[1,2],[2,3]]` and `points = [5,7,4]` the answer is `(3, 12)`.

## Follow-ups

The source shows no follow-up from an interviewer. Its study notes ask you to explain aloud what your state stores and why, which is follow-up 1. The others are mine.

1. Why did you choose this state, and what would go wrong with the other natural choice?
2. Return one valid assignment for a few hundred people, or `None` if there is none. Write `one_assignment(hats)`.
3. Can the count also be computed quickly for a few hundred people?
4. Suppose that a person may go without a hat. What changes?
5. Suppose that there are three identical copies of every hat. What changes?

## Assumptions

- **What counts as different:** Two assignments differ when at least one person wears a different hat number.
- **Repeated numbers:** The source rules them out inside one list. The code counts a repeated number once.
- **Hat numbers above 40:** The code accepts any positive integer as a hat number in `count_assignments` and `one_assignment`. In `assignments_and_best` a hat number may not exceed `len(points)`.
- **Number of people:** The code does not enforce the limit of 10. The two counting functions are meant for about that many people.
- **Empty cases:** Both cases are outside the source limits. A person with an empty list makes every assignment invalid. With no people there is one empty assignment, so the count is 1.
- **Values:** Hat values are non-negative integers. A best score of 0 can be real, so `(1, 0)` and `(0, 0)` mean different things.
- **Exact count with values:** `assignments_and_best` returns the exact count with no modulus.
- **Ties in `one_assignment`:** Any valid assignment is accepted.
- **Bad input:** A hat number that is below 1, a boolean or not an integer raises `ValueError`. A negative, boolean or non-integer value does the same.
