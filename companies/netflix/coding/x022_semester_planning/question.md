# x022: Fewest semesters to finish all courses

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: Software Engineer, Ads | level: not stated | round: phone screen | reported month: Feb 2026 | mentions: 1 | difficulty: untagged

**Source:** This is a reported Netflix interview (Feb 2026). Only a short summary was available, and it held no statement, limits or examples. The candidate gave two problem numbers, and the machine translation garbled them. The replies mention a limit on courses per semester and the smallest number of semesters. They also spell a number that sounds like public problem 1494, which is the version with a limit. The statement below is therefore the standard form of that public family, and the match is not confirmed.

## Problem

A student has to finish `n` courses with the labels 1 to `n`. You get a list called `relations`. A pair `[u, v]` in it means that course u has to be finished in an earlier semester than course v.

Every course takes exactly one semester. In one semester the student may take any number of courses, as long as all prerequisites of each one were finished in earlier semesters.

Return the smallest number of semesters in which the student can finish all `n` courses. Return -1 when the relations make this impossible.

```python
def minimum_semesters(n, relations) -> int: ...
```

## Examples

The source shows no examples. All of these were written for this bank.

| n | relations | Result | Reason |
|---|---|---|---|
| 3 | [[1,3],[2,3]] | 2 | Courses 1 and 2 share the first semester. Course 3 follows. |
| 4 | [[1,2],[1,3],[2,4],[3,4]] | 3 | The semesters are {1}, {2, 3} and {4}. |
| 4 | [[4,3],[3,2],[4,2]] | 3 | Courses 4, 3 and 2 need three semesters in a row. Course 1 fits in any of them. |
| 5 | [] | 1 | Nothing blocks any course. |
| 3 | [[1,2],[2,3],[3,1]] | -1 | Each course waits for another one. |

## Constraints

The source gives no limits. These were chosen for this bank.

- `1 <= n <= 100000` and `0 <= len(relations) <= 100000` for the base problem and for variant 1.
- `1 <= n <= 15` for variant 2.
- `k >= 1` in both variants.
- One chain of prerequisites can be as long as `n`.

## Variants

Both variants add a limit `k`, so the student takes at most `k` courses in one semester.

1. **Any plan within the limit:** This is the follow-up that the candidate reported. It only limited the number of courses and did not ask for the smallest number of semesters. The exact output is not known, so this bank asks for a plan. Write `plan_with_limit(n, relations, k)`, which returns the labels taken in each semester. A semester must not leave a place empty while a course is available for it. Return `[]` when no plan exists.
2. **Fewest semesters within the limit:** This is the harder full version, and the candidate was not asked to solve it. Write `minimum_semesters_with_limit(n, relations, k)`, which returns the smallest number of semesters, or -1 when no plan exists.

These examples for the variants were also written for this bank.

| n | relations | k | Fewest semesters | One best plan |
|---|---|---|---|---|
| 4 | [[3,4]] | 2 | 2 | [[1, 3], [2, 4]] |
| 5 | [] | 2 | 3 | [[1, 2], [3, 4], [5]] |
| 4 | [[1,4],[2,4],[3,4]] | 2 | 3 | [[1, 2], [3], [4]] |
| 6 | [[1,2],[1,3],[1,6],[4,6],[5,6]] | 2 | 3 | [[1, 4], [2, 5], [3, 6]] |

For the first row, variant 1 also accepts the plan [[1, 2], [3], [4]], which has three semesters.

## Follow-ups

The first follow-up comes from the source. The others were written for this bank.

1. What changes when at most k courses fit in one semester?
2. Does your plan with the limit always use the fewest semesters? If not, how far off can it be?
3. How would you explain the exact solution for the limit if there is no time to code it?
4. What would you do for the exact question when n is in the thousands?
5. How would you return the best plan and not only its length?
6. What changes if a course can take more than one semester?

## Assumptions

- **Direction:** `[u, v]` means that u comes first.
- **Same semester:** A course and its prerequisite can never share a semester, even when there is room.
- **Labels:** They run from 1 to `n`. Any other label raises `ValueError`, including zero, negative numbers, `True` and values that are not integers.
- **Bad shapes:** An entry without exactly two labels raises `ValueError`.
- **Bad n or k:** Each must be an integer of at least 1, so 0 raises `ValueError`.
- **Cycles:** They are valid input and give -1, or `[]` for the plan. A pair `[a, a]` counts as a cycle. One cycle anywhere means that not all courses can be finished, so there is no partial answer.
- **Repeated pairs:** A repeated pair has no extra effect.
- **Large k:** A `k` above `n` is allowed and gives the same result as no limit.
- **Ties in variant 1:** Any choice of courses and any order inside a semester is accepted.
- **Upper limits:** Only variant 2 enforces one. It raises `ValueError` when `n` is above 15, because its work grows very fast with `n`.
