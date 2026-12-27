# m061: Minimum hours to finish target courses

- **Kind:** coding
- **Topic:** graph traversal, topological order and union-find
- **Roles:** SWE
- **Level:** new grad
- **Round:** onsite, coding round 1, second of two problems
- **Reported month:** Aug 2026. The candidate's own timeline places the interview in October 2025.
- **Mentions:** 1
- **Difficulty:** hard, by the candidate's rating
- **Source:** a reported Meta interview (Aug 2026). Only a short summary was available. It has no input format, examples, limits or rule for studying courses at the same time.

## Problem

A school offers `n` courses, numbered `0` to `n - 1`. Course `c` takes `hours[c]` hours. Some courses have prerequisites, and a course cannot start until all of its prerequisites are finished. You also get a list of target courses that you want to finish.

Write `minimum_hours(hours, prerequisites, targets)`. It returns the fewest hours that can pass before every target course is finished. Each pair `(course, required)` in `prerequisites` says that `required` must be finished before `course` starts.

You may study any number of courses at the same time. A course that no target needs, directly or through other courses, should not affect the result. If the targets can never be finished because the needed courses wait on each other in a circle, return `-1`.

The source gives the goal, the hours, the prerequisites and the target list. The function format, the rule for studying at the same time and the `-1` result are my choices. Ask about the same-time rule first in a real interview, because it changes the answer.

## Examples

The source gives no examples. All of these are mine.

| `hours` | `prerequisites` | `targets` | Result | Reason |
|---|---|---|---|---|
| `[3, 2, 4, 1, 9]` | `[(2, 0), (2, 1), (3, 2)]` | `[3]` | `8` | Courses 0 and 1 run together for 3 hours. Course 2 then takes 4 hours, and course 3 takes 1. Course 4 is not needed. |
| `[2, 3, 50]` | `[(1, 0), (2, 0)]` | `[1]` | `5` | Course 2 also follows course 0, but the target does not need it. |
| `[1, 10, 10, 1]` | `[(1, 0), (3, 2)]` | `[1, 3]` | `11` | The two targets have separate prerequisites, and each target is finished at hour 11. |
| `[2, 3]` | `[(1, 0)]` | `[0, 1]` | `5` | One target is a prerequisite of the other. |
| `[1, 1]` | `[(0, 1), (1, 0)]` | `[0]` | `-1` | The two courses wait on each other. |
| `[4, 1, 1]` | `[(1, 2), (2, 1)]` | `[0]` | `4` | The circle does not involve any needed course. |
| `[5, 6]` | `[]` | `[]` | `0` | There is nothing to finish. |

## Constraints

The source gives no limits. I use these:

- There are up to 200,000 courses and 200,000 prerequisite pairs.
- A chain of prerequisites may include every course.
- Each course takes a whole number of hours, and zero is allowed.
- The solution should handle these sizes within a few seconds.

## Variants

The source shows no separate variants. The first one covers the other reading of its unclear rule. The other two are mine.

1. **One course at a time:** Write `minimum_hours_one_at_a_time(hours, prerequisites, targets)`. You can study only one course at any moment. The first example gives `10`, and the third gives `22`.
2. **Earliest schedule:** Write `earliest_schedule(hours, prerequisites, targets)`. Return a dictionary that maps each needed course to its earliest `(start, finish)` hours when any number of courses may run together. Leave out courses that are not needed, and return `None` when the targets can never be finished. The first example gives `{0: (0, 3), 1: (0, 2), 2: (3, 7), 3: (7, 8)}`.
3. **Some courses are already finished:** Write `minimum_hours_with_completed(hours, prerequisites, targets, completed)`. The courses in `completed` take no more time, and you do not need their prerequisites on their account. In the first example, `completed = [2]` gives `1`, and `completed = [0]` gives `7`.

## Follow-ups

The first follow-up comes from the source, where the interviewer accepted a spoken answer without code. The others are mine.

1. What happens when the graph is disconnected, so that the targets sit in separate parts?
2. How would you show the student which courses force the total to be this long?
3. You can study at most `k` courses at the same time. What changes?
4. The hours of one course go up. Can you update the answer without starting over?
5. The needed courses contain a circle. How would you report it?

## Assumptions

- **Studying at the same time:** The base problem allows any number of courses at once. The source does not confirm this. The wording of its trend listing fits this reading better, and variant 1 covers the other reading.
- **No fixed terms:** A course may start at any hour. Students do not wait for a shared semester to end.
- **Touching times:** A course may start at the exact hour when its last prerequisite finishes.
- **All prerequisites:** Every prerequisite of a course is required. None of them are alternatives.
- **Zero hours:** A course may take zero hours. Its prerequisites must still be finished first.
- **Circles:** A needed circle gives `-1`, or `None` for the schedule. This holds even if every course in it takes zero hours. A course that requires itself is a circle. A circle among courses that are not needed is ignored.
- **Completed courses:** A completed course can break a circle, because it no longer waits for anything. A completed target is already done.
- **Repeats:** Repeated targets, pairs and completed courses count once.
- **Empty input:** With no targets the result is `0`, and the schedule is `{}`.
- **Validation:** Every course number must be an integer from `0` to `n - 1`, and every hour value must be a nonnegative integer. A Boolean does not count as an integer. A bad value raises `ValueError`, even when it belongs to a course that is not needed.
