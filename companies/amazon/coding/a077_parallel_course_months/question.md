# a077: Minimum months to finish all courses

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** L5 | **Round:** probably round 2 of 3, not confirmed | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Oct 2026). The candidate only said that round 2 was another directed graph problem, similar to working out what you need to make a cake, and compared it with public problem number 269. The source page guessed this public problem (number 2050) from the way the number was written. The statement, limits and first example below come from that page, so treat the match as unconfirmed. The hints and test cases were not available.

## Problem

A program has `n` courses with the labels 1 to `n`. You get a list called `relations`. A pair `[u, v]` in it means that course u must be finished before course v can start.

You also get a list called `time`. Course `i` takes `time[i - 1]` months. There is no limit on how many courses run side by side. A course has to wait until every one of its prerequisites is done. The relations never form a cycle.

Return the smallest number of months in which the student can finish every course.

```python
def minimum_time(n, relations, time) -> int: ...
```

The input arrives as one JSON line with the keys `n`, `relations` and `time`, and the output is one integer. Write `minimum_time_from_line(line)` for that format.

## Examples

The first example comes from the source. The other four were written for this bank.

| n | relations | time | Result | Reason |
|---|---|---|---|---|
| 3 | [[1,3],[2,3]] | [3,2,5] | 8 | Courses 1 and 2 start together. Course 3 starts at month 3 and ends at month 8. |
| 4 | [[1,2],[1,3],[2,4],[3,4]] | [2,6,1,3] | 11 | Course 4 waits for course 2, which ends at month 8. |
| 4 | [[1,2],[3,4]] | [1,9,9,1] | 10 | Course 2 runs from month 1 to 10, and course 4 runs from month 9 to 10. |
| 3 | [] | [4,7,2] | 7 | All three courses start at month 0. |
| 1 | [] | [5] | 5 | There is only one course. |

The first example as a JSON line is `{"n":3,"relations":[[1,3],[2,3]],"time":[3,2,5]}`.

## Constraints

- `1 <= n <= 50000`
- `0 <= len(relations) <= min(n * (n - 1) / 2, 50000)`
- `1 <= time[i] <= 10000`
- Every label is valid, all pairs are different, and there is no cycle.

## Variants

The source shows no variants. These four were written for this bank as practice.

1. **Full timetable:** Return the start and finish month of each course when it starts as early as it can. Write `earliest_times(n, relations, time)`. The first example gives [(0, 3), (0, 2), (3, 8)].
2. **Room for delay:** For each course, return how many months it alone can be delayed without changing the total. Write `spare_months(n, relations, time)`. The first example gives [0, 1, 0].
3. **Courses that must not slip:** Return each course that raises the total if it takes longer. Write `bottleneck_courses(n, relations, time)`. The first example gives [1, 3], and the third example gives [1, 2, 3, 4].
4. **Courses worth shortening:** Return each course that lowers the total by one month when it alone takes one month less. Write `courses_worth_shortening(n, relations, time)`. The first example gives [1, 3], and the third example gives an empty list.

## Follow-ups

The source shows no follow-ups. These are likely ones, written for this bank.

1. What should happen if the relations do contain a cycle?
2. What changes if the student can take at most k courses at the same time?
3. How would you show the interviewer one list of courses that explains the total?
4. The duration of one course changes often. How would you update the answer?

## Assumptions

- **Direction:** `[u, v]` means that u comes first. The source states this.
- **Touching months:** A course can start at the exact moment when its last prerequisite ends. The source example does this at month 3.
- **Month counting:** Time starts at 0, so a course with no prerequisites starts at month 0.
- **Uninterrupted courses:** A course that has started runs until it ends.
- **Bad labels:** A label outside 1 to `n` raises `ValueError`. Zero, negative and non-integer labels do too, and `True` is not accepted as 1.
- **Bad shapes:** A pair without exactly two labels raises `ValueError`. So does a `time` list whose length is not `n`.
- **Zero courses:** The source starts at `n = 1`, so `n = 0` raises `ValueError`.
- **Durations:** Each one must be an integer of at least 1, so a duration of zero raises `ValueError`.
- **Upper limits:** The code does not enforce the limits of 50000 and 10000.
- **Cycles:** The source rules them out. The code still raises `ValueError` when it meets one, including a pair `[a, a]`.
- **Repeated pairs:** The source rules them out. A repeated pair has no extra effect.
- **Bad JSON:** A line that is not a JSON object with the three keys raises `ValueError`. So does text that is nested too deeply to read.
- **Variant 4 at one month:** A course of one month may drop to zero months for this question only.
- **Output order:** Variants 3 and 4 return labels in increasing order.
