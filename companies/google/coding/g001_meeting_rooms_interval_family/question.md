# g001: Meeting Rooms and the interval scheduling family (LC 253 and its disguises)

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE, MLE, FDE warm-up | level intern, L3 to L5 | round phone screen, R1 coding, R2 onsite coding | reported Nov 2025 to Nov 2026 (last asked 1 Nov 2026) | mentions 8

**Source note:** This is a reported Google interview family (Sep 2026 for the base version, with variants from Apr 2026 to Dec 2026). It was the most frequently reported Google coding question in the Aug to Oct 2026 window. The source links 19 related reports. That number covers every month, so it is not comparable with the mention count, which covers only the Aug to Oct 2026 window. The oldest links date from Nov 2025, and one of them is an intern phone screen.

## Problem

You receive a list of time intervals, and each one is a pair (start, end). An interval can stand for a meeting, a car rental, a server job, or an on-call shift. Intervals are half-open, so [start, end) includes start and excludes end. Two intervals that only touch at one point do not conflict.

The base question asks for the smallest number of rooms that lets every meeting run with no two overlapping meetings in the same room. Interviewers often extend it in two directions. The first extension asks which room each meeting gets. The second asks a quick yes or no question about whether two single intervals overlap.

## Examples

**Minimum rooms:** The input [[0,30],[5,10],[15,20]] needs 2 rooms.

**Minimum rooms:** The input [[7,10],[2,4]] needs 1 room.

**Single overlap check:** The intervals [1,5] and [4,7] overlap, so the answer is true.

**On-call consolidation:** The shifts A[10,50], B[20,60], C[30,40] and D[30,40] produce five segments. They are [10,20) with A, [20,30) with A and B, [30,40) with A, B, C and D, [40,50) with A and B, and [50,60) with B.

**Long-running daily job:** A daily job that runs for 36 hours cannot fit inside one day under the cut-at-midnight rule, so it needs a server of its own.

**Car rental:** There are N=2 cars and four requests given as (pickup, return, id): (1,5,101), (5,8,102), (2,6,103) and (8,10,104). One valid answer uses 2 cars and prints "101 1", "102 1", "103 2" and "104 1" in input order.

**Exact concurrency:** The meetings (1,5), (2,6) and (5,8) with X=2 give one range, [2,6). Two meetings are active on [2,5) and a different two are active on [5,6), so the touching pieces merge.

**CPU pool:** Start times {1, 4, 6}, duration 5 and k=2 CPUs give finish times 6, 9 and 11, so the answer is 11.

**Meeting Rooms III:** The input n=2 with meetings [[0,10],[1,5],[2,7],[3,4]] returns room 0.

## Variants

1. **Parking-lot capacity:** Each car has an arrival and a departure time. Report the largest number of cars in the lot at the same moment.
2. **Cyclic 24-hour time:** A meeting can cross midnight and continue into the next day, and the schedule repeats daily. The interviewer then asks how to handle a very large N and expects a sweep-line discussion.
3. **Daily recurring server jobs:** The same jobs run every day. A job that does not finish by midnight is cut at midnight and resumes the next day. Copies of the same job may overlap on one machine, but two different jobs need separate servers. A job that runs for a day or longer needs a dedicated server.
4. **On-call rotation consolidation:** Each rotation is (name, start, end). Output every maximal segment where the set of people on call does not change. Skip times when nobody is on call. Sort segments by start and list the active names in each one.
5. **On-call with employee metadata:** Each record holds an employee ID, a name, a start time and an end time. For each segment, return how many people are on call and who they are. The fully specified table version is catalogued separately as g033.
6. **Gate entry and exit:** Each person i arrives at time arrival[i] and wants to enter or exit. One person uses the gate per tick. If the gate was used to enter on the previous tick, enter wins. If it was used to exit, exit wins. If it was idle, exit wins. Inside the winning group the smaller index goes first. Return the time each person passes.
7. **Common free time:** Given each person's busy intervals and a list of required attendees, return every range in which all required attendees are free.
8. **Car-rental assignment:** Assign each rental order to a car so that no car has two overlapping orders and the fleet is as small as possible. Return the car for each order and each car's full order list. The detailed version fixes N cars numbered 1 to N. It prints -1 when N cars are not enough, and otherwise prints the number of cars used and then "id carId" for each request in input order. Constraints are 1 <= N, M <= 2*10^5 and 0 <= pickup < return <= 10^9, and ids are distinct. A car returned at time t can be picked up again at time t. A newer phrasing returns a map from reservation id to car id and asks for the final fleet size as a follow-up.
9. **Exact concurrency:** Report the largest number of meetings active at once. For a target X, also return every maximal half-open range in which exactly X meetings are active, sorted by start, with touching ranges merged. Constraints are 1 <= M <= 2*10^5, 1 <= X <= M and 0 <= start < end <= 10^9. Print the count K of ranges first and then one "l r" line per range. Handle start and end events, the order when one meeting ends as another starts, and the merging of touching ranges.
10. **Maximum-profit job scheduling (LC 1235):** Each job has a start, an end and a profit. Pick jobs that do not overlap so the total profit is as large as possible. This is a dynamic programming problem that the family page groups here. It was the first question of an L4 onsite round, and an unrelated range-query problem followed in the same slot.
11. **CPU task completion time:** Tasks have planned start times, all tasks take the same duration, and k CPUs run in parallel. A task may not start before its planned time, and a task that arrives while every CPU is busy waits for the earliest free CPU. Return the finish time of the last task, or 0 with no tasks. Constraints are 0 <= n <= 10^5, start times up to 10^9, 1 <= duration <= 10^9 and 1 <= k <= 10^5.
12. **Meeting Rooms III (LC 2402):** There are n rooms numbered 0 to n-1 and meetings with distinct start times. A meeting takes the free room with the smallest number. If no room is free, it waits for the earliest room to free up and keeps its original length. Waiting meetings go in order of original start. Return the room that hosted the most meetings, breaking ties by the smaller number. An L5 round used a modified version with delayed meetings, and the report did not give the changed rules.

## Follow-ups

1. Return the assignment that says which room, car or server got each interval.
2. Scale the computation across many shards or regions.
3. Explain the optimization when N is huge.
4. Cap the fleet at K cars, and define how the allocator detects and reports requests that cannot be served.
5. After returning the reservation-to-car map, report the final fleet size.
6. For the metadata variant, give a complexity bound that counts heap operations, stored details and output size separately.

## Assumptions

**Assumptions:**

- Every interval is half-open, [start, end). A meeting that ends at t and one that starts at t can share a room, a car or a CPU.
- Times are integers. Every interval has start < end, except in the cyclic variant described below.
- In the cyclic variant, start lies in [0, 24). An end at or before start means the meeting crosses midnight. An interval of 24 hours or more covers the whole day. Rooms may be reassigned from one day to the next, so the answer is the peak overlap on the 24-hour circle.
- In the daily jobs variant, each job is (job_id, start_hour, duration). A job counts once at any instant, even if yesterday's copy still runs, and a job lasting 24 hours or more covers the whole day.
- In the on-call variants, names inside a segment are sorted, and two touching segments with the same set of people merge into one segment.
- In the gate variant, a tick is one integer time unit. The tick before the first arrival counts as idle, so exit wins at the start. Any idle tick resets the priority to exit.
- In the free-time variant, the search runs inside a caller-given window [lo, hi). A person with no calendar entry is free all day.
- In the car variant, the smallest free car id is reused first. Any valid answer is accepted, and this choice reproduces the example output.
- For the fleet cap follow-up, the allocator returns -1 as soon as one request cannot be served. The partial-service alternative is discussed in solution.md.
- The Meeting Rooms III code follows the standard LC 2402 rules because the modified interview rules were never reported.
