# l049: AI Coding: roller coaster boarding simulation

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** Senior, applications track | **Round:** onsite AI Coding | **Reported month:** Sep to Oct 2026 (the interview was in mid-September) | **Mentions:** 1 report, also listed in the trends report

**Source:** a reported LinkedIn interview (Sep to Oct 2026). Only a short summary was available. The candidate said that the problem text was very long and that they had forgotten part of the group rule and other details.

**What the source confirms:**

- The inputs are the seats in each row, the number of rows, the ride duration, and the time that people need to get off and on between rides.
- The inputs also hold the number of waiting groups, the size of each group, and a rule that each group must follow while riding.
- The questions ask for the number of rides, the total time, the seat utilization and more.

**Round notes from the source:** A Codex 5.x assistant was available, and its thinking level could be changed. The candidate picked a fairly low level to get more tries. The interviewer allowed any amount of help if the final code passed the tests, and wanted the task treated like normal work.

Everything else below is my own reconstruction. That covers the exact group rule, the function names, the extra outputs, the limits, all examples, all variants and all follow-ups.

## Problem

A roller coaster has one train with `rows` rows, and each row has `seats_per_row` seats. One ride lasts `ride_time`. Between two rides, people need `turnaround_time` in total to get off and on.

Groups wait in a line, and `groups[i]` is the number of people in group `i`. All of them are waiting at time 0. The operator follows these rules:

1. Groups board in line order, and no group may pass another group.
2. All members of a group ride on the same train.
3. A group sits in its own rows. A row that holds members of one group holds nobody else, even when some of its seats stay empty.
4. The train leaves when the next group in line does not fit, or when the line is empty.

Write `simulate(coaster, groups)`, where `coaster` is a `Coaster(seats_per_row, rows, ride_time, turnaround_time)`. It returns a `Report` with these fields:

- `rides` holds, for each ride, the indices of its groups in boarding order.
- `ride_starts` holds the start time of each ride.
- `ride_count` is the number of rides.
- `total_time` is the time at which the last ride ends.
- `seat_utilization` is the number of people carried divided by the number of seats offered over all rides.
- `wait_times` holds, for each group, the time from its arrival to the start of its ride.

Invalid input raises `ValueError`. A group that can never fit on the train is invalid input.

## Examples

The source shows no examples, so all of these are mine. They use 4 seats per row, 3 rows, a ride time of 5 and a turnaround time of 2.

```text
groups = [5, 3, 4, 2, 6, 1]

rides            = ((0, 1), (2, 3), (4, 5))
ride_starts      = (0, 7, 14)
ride_count       = 3
total_time       = 19
seat_utilization = 21 / 36 = 0.5833...
wait_times       = (0, 0, 7, 7, 14, 14)
```

In the second ride, group 2 takes one row and group 3 takes one row. Group 4 needs two rows and only one is left, so it waits.

```text
groups = [4, 8]   -> ride_count = 1, total_time = 5
groups = [5, 8]   -> ride_count = 2, total_time = 12
groups = [12]     -> ride_count = 1, seat_utilization = 1.0
groups = []       -> ride_count = 0, total_time = 0, seat_utilization = 0.0
groups = [1, 13]  -> ValueError
```

## Constraints

The source gives no limits. These are mine:

- `seats_per_row`, `rows`, `ride_time` and every group size are integers of at least 1.
- `turnaround_time` is an integer of at least 0.
- The line holds up to $10^5$ groups.

## Variants

The source shows no variants. The first one matters most, because the real group rule is unknown.

1. **Other group rules:** `simulate(coaster, groups, rule)` accepts one of four rules.
   - `"own_rows"` is the base rule.
   - `"share_rows"` keeps a group on one train, but its members may take any free seats.
   - `"same_row"` puts the whole group in one row, and groups may share a row. The loader fills rows from front to back and never returns to an earlier row. A group larger than one row is invalid.
   - `"split"` lets a group continue on the next ride, and every ride except the last is full. Any group size of at least 1 is valid.
2. **Passing in line:** `simulate_with_skipping(coaster, groups)` uses the base row rule. For each ride, the operator walks the line once from the front and seats every group that still fits.
3. **Arrival times:** `simulate_with_arrivals(coaster, groups, arrivals)` says when each group joins the line. A ride starts as soon as the train is ready and at least one group is waiting.
4. **Free order:** `min_rides_any_order(coaster, groups)` returns the fewest rides when groups may board in any order. It accepts at most 16 groups.
5. **Rejoining the line:** `riders_with_rejoin(coaster, groups, ride_limit)` sends the groups of each ride to the back of the line in the same order. It returns the total number of riders over `ride_limit` rides, and `ride_limit` can be as large as $10^{15}$.
6. **Time accounting:** `total_time(ride_count, ride_time, turnaround_time, charge_every_ride)` supports both readings of the turnaround time.

These examples are mine:

```text
4 seats, 3 rows, ride 5, turnaround 2:
simulate([5, 3, 4, 2, 6, 1], "share_rows")  -> rides ((0, 1, 2), (3, 4, 5)), total_time 12, utilization 21/24
simulate_with_skipping([8, 8, 4, 4])        -> rides ((0, 2), (1, 3)); the strict line needs 3 rides
simulate_with_arrivals([5, 3, 4], [0, 3, 20]) -> ride_starts (0, 7, 20), total_time 25
riders_with_rejoin([5, 3, 4, 2, 6, 1], 4)   -> 29

4 seats, 2 rows: simulate([3, 2, 1, 2], "same_row") -> rides ((0, 1, 2), (3,))
2 seats, 2 rows: simulate([3, 6, 1], "split")       -> rides ((0, 1), (1,), (1, 2))
1 seat, 4 rows:  min_rides_any_order([1, 2, 3, 2])  -> 2; skipping needs 3
total_time(3, 5, 2) -> 19, and total_time(3, 5, 2, True) -> 21
```

## Follow-ups

The source shows no follow-ups. These are mine:

1. Does letting groups pass ever make the ride count worse, or make any group wait longer?
2. How would you raise the seat utilization without angering the people in line?
3. What changes when there are several trains and one platform?
4. How would you handle a line that never ends, where groups keep arriving?
5. How would you test this code when an AI assistant wrote most of it?

## Assumptions

- **Group rule:** The source rule is only partly remembered. I chose one train per group and no shared rows, because this rule gives the seats per row a purpose.
- **Order:** The line is strict in the base problem. The train leaves when the front group does not fit, even if a later group would fit.
- **Exact fit:** A group boards when it needs exactly the rows that are left.
- **Turnaround:** The time is counted only between two rides, because the report says "between rides". The first boarding and the last exit cost nothing. So $n$ rides take $n \cdot \text{ride} + (n - 1) \cdot \text{turnaround}$, and zero rides take 0.
- **Utilization:** The value is a float, and seats left empty in a group's own row count as offered but unused. With no rides the value is 0.0.
- **Waiting time:** It ends when the ride starts. Under `"split"`, it ends when the ride with the last member starts.
- **Arrivals:** Arrival times never decrease and are at least 0. A group that arrives exactly at the start of a ride may board. The train does not wait for more groups. The clock starts at 0, so `total_time` includes idle time.
- **Rejoining:** A group rides at most once per ride, even when the train has free rows. The groups rejoin before the next ride boards. A person who rides twice counts twice.
- **Zero values:** A group of size 0 raises `ValueError`. A turnaround time of 0 is valid.
- **Types:** Booleans, floats and strings raise `ValueError` where an integer is expected.
