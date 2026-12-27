# a021: Course Schedule with ordering and cycle follow-ups

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** L5 and SDE II in two reports, not stated in the third | **Round:** Bar Raiser (round 4), L5 round 1, onsite round 2 | **Reported:** Aug 2026 and Oct 2026 | **Mentions:** 3 | **Difficulty:** untagged (one candidate called it fairly basic)

**Source:** a reported Amazon interview (Aug 2026 and Oct 2026). The Bar Raiser report gave a short statement, two follow-ups and a solution. It was posted in August 2026, and its header places the interview between April and June 2026. The L5 report gave only the public problem number, LeetCode 210, and a one-line description. Its rounds lasted one hour, and behavioral questions filled the last half hour. The SDE II report said only that the problem was a variant. No report showed an example or a size limit.

## Problem

A school offers `num_courses` courses, and their labels are the integers from 0 to `num_courses - 1`. You also receive a list of prerequisite pairs. The pair `[a, b]` means that a student must finish course b before starting course a.

Decide whether a student can finish every course. Return `True` if so, and `False` if the prerequisites make it impossible.

```python
def can_finish(num_courses, prerequisites) -> bool: ...
```

## Examples

The source shows no examples. All of these were written for this bank.

| num_courses | prerequisites | Result | Reason |
|---|---|---|---|
| 2 | [[1, 0]] | True | Take 0, then 1. |
| 2 | [[1, 0], [0, 1]] | False | Each course waits for the other. |
| 4 | [[1, 0], [2, 0], [3, 1], [3, 2]] | True | Take 0, then 1 and 2, then 3. |
| 5 | [[1, 0], [2, 1], [3, 2], [1, 3], [4, 3]] | False | Courses 1, 2 and 3 wait for each other, and 4 waits for 3. |
| 3 | [] | True | No course has a prerequisite. |

## Constraints

- The source gives no size limits. Assume that both the number of courses and the number of pairs can be large. One chain of prerequisites can be tens of thousands of courses long.
- Every label in a pair must be between 0 and `num_courses - 1`.
- The pairs come in no particular order.

## Variants

1. **Name the order (L5 report, Oct 2026):** The candidate named the public problem that asks for a valid course order. That is the same task as follow-up 1 below. The page's own question card read the number as LeetCode 2115 and showed the recipes-and-supplies problem, which is entry a076. The report does not settle which one was asked.
2. **Undescribed variant (SDE II report, Oct 2026):** The candidate said that the interviewer changed the problem but that the same method worked. The change is not described. Variants 3 and 4 are this bank's own practice versions, and neither is reported.
3. **Smallest order (added for this bank):** Among all valid orders, return the one that is smallest when lists are compared from left to right. Write `smallest_order(num_courses, prerequisites)`. For 3 courses and [[0, 2]], the answer is [1, 2, 0].
4. **Every course that is on a cycle (added for this bank):** Return all courses that lie on at least one cycle, in increasing order. Leave out courses that only wait for a cycle. Write `courses_on_cycles(num_courses, prerequisites)`. For the five-course example above, the answer is [1, 2, 3].

## Follow-ups

Both follow-ups come from the Bar Raiser report. The examples are this bank's.

1. Return one valid order of the courses, if one exists. Write `course_order(num_courses, prerequisites)`. For the four-course example above, [0, 1, 2, 3] and [0, 2, 1, 3] are both correct.
2. If the prerequisites contain a cycle, print the courses on one cycle. Write `find_cycle(num_courses, prerequisites)`. For the five-course example above, [1, 2, 3], [2, 3, 1] and [3, 1, 2] are all correct. The candidate ran out of time here and could only explain the idea.

## Assumptions

- **Direction:** `[a, b]` means that b comes first. The source states this.
- **Bad labels:** A label outside the range raises `ValueError`, and so does a negative label. A label must be an integer, so `True` and `1.0` are rejected.
- **Bad shapes:** An entry that does not hold exactly two labels raises `ValueError`. A negative or non-integer `num_courses` does too.
- **Zero courses:** They can be finished, their order is the empty list, and they have no cycle.
- **Repeated pairs:** A repeated pair has no extra effect.
- **A course that needs itself:** The pair `[a, a]` is a cycle with one course, so course a can never be finished.
- **No valid order:** `course_order` and `smallest_order` return `None`. This keeps the case apart from the empty order of zero courses. The public version of this problem returns an empty list instead, so ask which one the interviewer wants.
- **Several valid orders:** `course_order` may return any of them.
- **Cycle output:** `find_cycle` returns any one cycle, starting at any course on it. Each course appears once. Each course must be finished before the next one, and the last must be finished before the first. The result is the empty list when there is no cycle.
- **One cycle or all cycles:** The report's question card asks for one cycle, and the candidate's own account speaks of all the courses in the cycle. This entry reads both as every course of one cycle. Variant 4 covers the wider reading.
- **Study limits:** A student can take any number of courses over time. There is no limit per term. Entry a077 covers the time to finish courses in parallel.
