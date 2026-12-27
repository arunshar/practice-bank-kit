# g033: Employee shift coverage timeline table

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE AI/ML (PhD new grad) and SWE L4, level PhD new grad and L4, round onsite coding round 2 of a PhD new grad loop and round R2.2 of an L4 onsite, reported Apr to Jun 2026, mentions 1.

**Source:** A reported Google interview (Apr 2026 to Jun 2026), seen in two separate loops.

## Problem

You get m shift records. Each record holds an employee ID, an employee name, a start time and an end time. A shift covers the half-open interval [start, end), so the employee is on duty at start but not at end.

Collect every start and end time and sort them. Each pair of neighboring times t and next_t forms a piece [t, next_t) of the timeline. For every piece where at least one employee is on duty, output one line with four fields. The fields are the piece start, the piece end, the number of employees on duty, and the roster as comma-separated "id:name" pairs sorted by employee ID.

Pieces where nobody is on duty produce no output. The input guarantees start < end for every record, and two shifts of the same employee never overlap.

**Input format:** The first token is m. Then m lines follow, each "employee_id employee_name start end". IDs and names contain no spaces, and times are integers.

**Output format:** One line per covered piece, written as "start end count id1:name1,id2:name2,...".

**Constraints:** The count m is between 1 and 2 * 10^5, and every time satisfies 0 <= start < end <= 10^9.

## Example

Input shifts:

| employee_id | employee_name | start | end |
|---|---|---|---|
| E1 | Alice | 1 | 5 |
| E2 | Bob | 3 | 7 |
| E3 | Carol | 5 | 8 |

Expected output:

```text
1 3 1 E1:Alice
3 5 2 E1:Alice,E2:Bob
5 7 2 E2:Bob,E3:Carol
7 8 1 E3:Carol
```

At time 5 Alice leaves and Carol joins, so the piece [5, 7) lists Bob and Carol only.

## Variants

1. **V1 on-call consolidation:** Return only the merged spans of time where anyone is on duty, with no counts or rosters. The example gives the single span [1, 8). This is the same task family as the on-call variants in g001.
2. **V2 compressed timeline:** Merge neighboring pieces that touch and have exactly the same roster, so a handoff from an employee to the same employee does not split a line.
3. **V3 counts only:** Report each covered piece with its count but no roster, or report only the maximum number on duty at once. This is the Meeting Rooms II shape.
4. **V4 point queries:** After preprocessing, answer many queries of the form "who is on duty at time t".
5. **V5 heap formulation:** Produce the same output with a min-heap of end times. One candidate used this approach in the round.

**Note on the source:** The record gives the statement, the format, the constraints, the example, the heap approach (V5) and the link to the on-call family in g001 (V1). Variants V2, V3 and V4, and follow-ups 3 and 4, were added for this bank. One L4 candidate recognized the problem from another prep source and believed the round passed.

## Follow-ups

1. State the time and space complexity, and define every variable in the bound. The interviewer gave a bound of the shape O(n + k + h) as an example of the expected precision. For this solution the answer is O(m log m + S), with S the total output size.
2. Explain exactly how many heap pushes and pops happen, and what each one costs.
3. Explain why removals at time t must happen before additions at time t.
4. Explain how the roster stays sorted by ID without re-sorting the full roster at every piece.

## Assumptions

1. **A1 half-open handoff:** A shift ending at t and a shift starting at t do not overlap. The shift ending at t leaves before the new shift joins, which matches the hint in the record.
2. **A2 same employee back to back:** If one employee has shifts [1, 3) and [3, 5), the output prints two pieces, [1, 3) and [3, 5). The base task splits at every event time, and V2 merges such pieces.
3. **A3 ID order:** IDs compare as strings in lexicographic order, so "E10" sorts before "E2". The code takes an optional key function, so the caller can pass int for numeric IDs.
4. **A4 names:** Each ID maps to one name. If records disagree, the name from the active record is printed.
5. **A5 empty input:** An input with m = 0 or no tokens prints nothing, even though the stated constraint starts at m = 1.
6. **A6 invalid records:** A record with start >= end raises an error, because the input promises it never happens.
7. **A7 trailing format:** Every covered piece has at least one employee, so the roster field is never empty.
