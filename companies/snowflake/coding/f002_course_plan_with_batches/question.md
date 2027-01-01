# f002: Course schedule with durations and batches

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding, 55 min | **Reported month:** Aug 2026 | **Mentions:** 9 | **Difficulty:** medium

**Source:** a reported Snowflake interview (Aug 2026). The full question page was available. It says that a timing or batching follow-up comes almost every time.

## Problem

A program has `num_courses` courses, labeled 0 to `num_courses - 1`. You also get a list of pairs `[a, b]`. Each pair says that course `b` has to be finished before course `a` can start.

Solve two forms of the problem. They match the public problems LeetCode 207 (Course Schedule) and 210 (Course Schedule II).

1. **Feasibility:** `can_finish(num_courses, prerequisites) -> bool` tells whether a student can complete all the courses.
2. **Order:** `find_order(num_courses, prerequisites) -> list[int]` returns all the courses in an order that respects every pair. Any valid order is accepted. Return an empty list when no valid order exists.

The interviewer may leave one case unsaid: the pairs can contradict each other, so that no plan works. Ask about it before you code.

## Examples

The first two inputs and their feasibility answers come from the source. The orders and the other rows are mine.

| num_courses | prerequisites | can_finish | find_order |
|---|---|---|---|
| 4 | `[[1,0],[2,1],[3,2]]` | `True` | `[0,1,2,3]` |
| 2 | `[[1,0],[0,1]]` | `False` | `[]` |
| 4 | `[[1,0],[2,0],[3,1],[3,2]]` | `True` | `[0,1,2,3]` or `[0,2,1,3]` |
| 3 | `[[1,1]]` | `False` | `[]` |
| 0 | `[]` | `True` | `[]` |

## Constraints

- The source gives rough limits for the order form. There are up to about 2000 courses, and the number of pairs can come close to `num_courses` squared.
- The source gives no limits for the timed forms. Assume that a single chain can hold tens of thousands of courses.
- Durations are whole numbers.

## Variants

1. **No batch boundary (source):** `minimum_time(n, relations, time) -> int`. Interviewers have given this public problem (LeetCode 2050, Parallel Courses III) almost unchanged as the whole question. Courses are labeled 1 to `n`, and course `i` takes `time[i - 1]`. A course starts as soon as all its own prerequisites have finished, whatever the other courses are doing. Return the smallest total time. In this form a pair `[u, v]` means that `u` comes first.
2. **Show a cycle (source, as practice advice):** `find_cycle(num_courses, prerequisites) -> list[int]` returns the courses of one cycle, or an empty list. Each course comes before the next one, and the last comes before the first.
3. **Course objects that can fail (source):** Each course is an object with its own id and a list of previous courses. An outside call `didFail(course)` tells whether the course has to run again. A failed course goes back into the queue. The source also suggests practicing with a `run() -> bool` method on the course. This bank uses `run_courses(courses, did_fail, max_attempts=10)`, which returns the ids in the order of the attempts.

## Follow-ups

Any number of courses can run at the same time in all of these. Pairs keep the form `[a, b]`, where `b` comes first.

1. **Unit durations (source):** Every course takes 1 unit. A course starts only after all its prerequisites have finished. Return the total time. Write `unit_total_time(num_courses, prerequisites)` with labels from 0.
2. **Durations and batches (source):** A list `times` gives the durations. All the courses that are ready form a batch, and the next batch starts only when every course of the current batch has finished. Return the total time. Write `batch_total_time(n, prerequisites, times)` with labels from 1, where course `i` takes `times[i - 1]`.
3. **One prerequisite is enough (source):** A course may start as soon as any one of its prerequisites has finished. Return the total time. Write `any_prerequisite_time(n, prerequisites, times)` with labels from 1.
4. **Choose the batches (added for this bank, discussion only):** The batch boundary stays, but you may hold a ready course back for a later batch. Can the total get smaller?

The first row comes from the source, and the source gives the batch total and the total without batches. Everything else in this table is mine.

| prerequisites | times | with batches | no batch boundary | any one prerequisite |
|---|---|---|---|---|
| `[[1,2],[3,4]]` | `[1,10,10,1]` | 20 | 11 | 11 |
| `[[3,1],[3,2],[4,2],[5,3]]` | `[1,4,5,6,2]` | 12 | 11 | 10 |

In the first row, courses 2 and 4 form the first batch, and courses 1 and 3 form the second one. Each batch takes 10. The pairs must be reversed before they go into `minimum_time`.

## Assumptions

- **Cycles:** They must be detected. `can_finish` returns `False`, and `find_order` returns an empty list. `unit_total_time`, `batch_total_time` and `minimum_time` raise `ValueError`, because no total exists.
- **Cycles when one prerequisite is enough:** The source speaks only of graphs without cycles. Here a cycle is harmless if some course in it can start from outside. The function raises `ValueError` only when some course can never start.
- **Courses without prerequisites:** They start at time 0 in every form.
- **All courses count:** The total runs until the last of all the courses ends, even one that nothing else needs.
- **Batch rule:** A batch holds every ready course, so nobody chooses the batches in follow-up 2. Follow-up 4 drops this rule.
- **Touching times:** A course can start at the exact moment when the course before it ends.
- **Zero durations:** They are allowed, and such a course ends at the moment when it starts. Negative and non-integer durations raise `ValueError`.
- **Pair direction in `minimum_time`:** The source does not state it. `[u, v]` with `u` first follows the public problem.
- **Index base of `times`:** The source shows the list once with an unused first slot and once without it. This bank uses the plain list, so course `i` takes `times[i - 1]`.
- **Zero courses:** They can be finished, their order is empty, and every total is 0.
- **Repeated pairs:** They have no extra effect. A pair `[a, a]` is a cycle of one course.
- **Bad input:** A course count that is negative or not an integer, a label outside the range, a label that is not an integer, a pair without exactly two labels, or a `times` list of the wrong length raises `ValueError`. `True` does not count as 1.
- **Failure rule:** `did_fail` is called exactly once after each attempt, and its answer is final for that attempt. A course unlocks others only after it succeeds, so it never has to run again later.
- **Failure limit:** The source does not say what happens when a course keeps failing. Here the run stops with `RuntimeError` when one course has failed `max_attempts` times. A `max_attempts` that is not an integer of at least 1 raises `ValueError` before the first attempt, and `True` does not count as 1.
- **Bad course objects:** `run_courses` raises `ValueError` before the first attempt for a cycle, a repeated id or an unknown previous course. The list of previous courses holds ids.
