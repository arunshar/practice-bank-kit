# g033: Employee shift coverage timeline table

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE AI/ML (PhD new grad) and SWE, level PhD new grad and L4 for version A and L3 or L4 for version B, round onsite coding (45 minutes for version B, round 2 of a PhD new grad loop, and round R2.2 of an L4 onsite), version A reported from loops in Apr to Jun 2026, version B last asked Nov 2026, mentions 2, frequency label low and new, difficulty medium.

**Source:** reported Google interviews (Apr to Jun 2026, Sep 2026 and Nov 2026). The page for version B links two reports, an L4 onsite (Sep 2026) and an L3 interview (Nov 2026).

## Problem

Two versions of this question are reported. They use the same kind of input, and they disagree on what to do when nobody is on duty. Ask which one the interviewer wants.

### Version A: covered pieces with counts

You get m shift records. Each record holds an employee ID, an employee name, a start time and an end time. A shift covers the half-open interval [start, end), so the employee is on duty at start but not at end.

Collect every start and end time and sort them. Each pair of neighboring times t and next_t forms a piece [t, next_t) of the timeline. For every piece where at least one employee is on duty, output one line with four fields. The fields are the piece start, the piece end, the number of employees on duty, and the roster as comma-separated "id:name" pairs sorted by employee ID.

Pieces where nobody is on duty produce no output. The input guarantees start < end for every record, and two shifts of the same employee never overlap.

**Input format:** The first token is m. Then m lines follow, each "employee_id employee_name start end". IDs and names contain no spaces, and times are integers.

**Output format:** One line per covered piece, written as "start end count id1:name1,id2:name2,...".

**Constraints:** The count m is between 1 and 2 * 10^5, and every time satisfies 0 <= start < end <= 10^9.

### Version B: the full timeline with gaps

You get a roster, which is a list of shifts. Each shift is `[name, start, end]`, and there is no employee ID.

Return a list of segments in the form `[left, right, names]`, where `names` lists the people on shift from `left` to `right`. The first segment begins with the first shift, and the last segment ends when the last worker leaves. Every start time and every end time in the roster cuts the timeline. When nobody works between two neighboring times, that segment still appears, with an empty list. There is no count field.

A shift that ends at t and a shift that starts at t do not overlap. They must not produce a segment of length zero, and the two people must not appear together because of that shared time.

The function is `roster_timeline(roster)`. The source gives no size limits.

## Examples

**Version A example (source):** The input holds these shifts.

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

**Version B example (source):** The input roster and the expected result are below.

```text
roster = [
    ["Mary", 10, 40],
    ["John", 30, 50],
    ["Peter", 50, 80],
    ["Crystal", 100, 150],
    ["Jane", 120, 180],
]

result = [
    [10, 30, ["Mary"]],
    [30, 40, ["Mary", "John"]],
    [40, 50, ["John"]],
    [50, 80, ["Peter"]],
    [80, 100, []],
    [100, 120, ["Crystal"]],
    [120, 150, ["Crystal", "Jane"]],
    [150, 180, ["Jane"]],
]
```

John ends at 50 and Peter starts at 50, so they never share a segment. Nobody works from 80 to 100, and that gap is part of the expected result.

**Version B tie example (mine):** The roster `["Zoe", 1, 4], ["Amy", 1, 3]` gives `[1, 3, ["Zoe", "Amy"]], [3, 4, ["Zoe"]]`. Both start at 1, so they keep their input order.

## Variants

These variants belong to version A.

1. **V1 on-call consolidation:** Return only the merged spans of time where anyone is on duty, with no counts or rosters. The example gives the single span [1, 8). This is the same task family as the on-call variants in g001.
2. **V2 compressed timeline:** Merge neighboring pieces that touch and have exactly the same roster, so a handoff from an employee to the same employee does not split a line.
3. **V3 counts only:** Report each covered piece with its count but no roster, or report only the maximum number on duty at once. This is the Meeting Rooms II shape.
4. **V4 point queries:** After preprocessing, answer many queries of the form "who is on duty at time t".
5. **V5 heap formulation:** Produce the same output with a min-heap of end times. One candidate used this approach in the round.

**Note on the source:** For version A, the source gives the statement, the format, the constraints, the example, the heap approach (V5) and the link to the on-call family in g001 (V1). Variants V2, V3 and V4, and follow-ups 3 and 4, were added for this bank. Follow-ups 5 and 6 come from the advice on the page for version B.

## Follow-ups

1. State the time and space complexity, and define every variable in the bound. The interviewer gave a bound of the shape O(n + k + h) as an example of the expected precision.
2. Explain exactly how many heap pushes and pops happen, and what each one costs.
3. Explain why removals at time t must happen before additions at time t.
4. Explain how the roster stays sorted by ID without re-sorting the full roster at every piece.
5. For version B, in what order should the names inside a segment appear? In the source example, the person who started first comes first. Version A sorts by employee ID.
6. How does this question differ from the Meeting Rooms family, which asks for the largest overlap?

## Assumptions

Assumptions A1 to A7 are for version A, and A1 also holds for version B.

1. **A1 half-open handoff:** A shift ending at t and a shift starting at t do not overlap. The shift ending at t leaves before the new shift joins, which matches the hint in the source.
2. **A2 same employee back to back:** If one employee has shifts [1, 3) and [3, 5), the output prints two pieces, [1, 3) and [3, 5). The base task splits at every event time, and V2 merges such pieces.
3. **A3 ID order:** IDs compare as strings in lexicographic order, so "E10" sorts before "E2". The code takes an optional key function, so the caller can pass int for numeric IDs.
4. **A4 names:** Each ID maps to one name. If records disagree, the name from the active record is printed.
5. **A5 empty input:** An input with m = 0 or no tokens prints nothing, even though the stated constraint starts at m = 1.
6. **A6 invalid records:** A record with start >= end raises `ValueError`, because the input promises it never happens.
7. **A7 trailing format:** Every covered piece has at least one employee, so the roster field is never empty.
8. **B1 name order:** Names in a segment appear in order of start time. Shifts with the same start keep their input order.
9. **B2 repeated names:** Each row is one shift. If two rows with the same name overlap, the code treats them as two people and lists the name twice. If two rows with the same name only touch, the timeline still splits at the shared time and lists the name once in each segment.
10. **B3 empty and invalid input:** An empty roster gives an empty list. A shift with start >= end raises `ValueError`.
