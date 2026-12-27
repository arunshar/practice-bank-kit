# g001 solution: Meeting Rooms and the interval scheduling family

## Clarifying questions

**Clarifying questions:**

1. Are intervals half-open? If one meeting ends at 10 and another starts at 10, can they share a room?
2. Is the input sorted, and can it be empty? What is the largest N and the largest time value?
3. Do you want only the count, or also the room for each meeting?
4. Can a meeting cross midnight, and does the schedule repeat every day?
5. Is there a cap on rooms or cars, and what should happen when the cap is too small?
6. Does the data fit on one machine, or is it spread across shards?

## Brute force

**Brute force:** Compare every pair of meetings and build a conflict graph, then try to color it. Coloring is expensive in general. A simpler brute force checks every distinct start time and counts how many meetings contain it. The count at a start time is the number of rooms needed at that instant, and the maximum over all starts is the answer. This costs $O(n^2)$ time and $O(1)$ extra space.

## Optimal approach

**Optimal approach:** The answer equals the largest number of meetings active at one instant. The count of active meetings only changes at a start or an end, so you only need to look at those $2n$ event times.

There are two standard ways to compute it.

The sweep line turns each meeting into a +1 event at its start and a -1 event at its end. Sort the events by time and put ends before starts at the same time, which encodes the half-open rule. Walk the events, keep a running count, and record the maximum.

The min-heap version sorts meetings by start and keeps the end times of busy rooms in a min-heap. For each meeting, if the earliest ending room ends at or before the new start, that room is reused. Otherwise a new room opens. The heap size at the end is the answer. This version extends directly to the assignment follow-up, because each heap entry can carry a room id.

## Why it is optimal

**Why it is optimal:** At the busiest instant, $k$ meetings overlap pairwise, so any valid schedule needs at least $k$ rooms. The greedy uses at most $k$ rooms, because it opens a new room only when every open room is busy at the new start. At that moment all open rooms plus the new meeting overlap at one instant, so the count never exceeds $k$. Interval graphs are perfect, so the chromatic number equals the largest clique.

For running time, the problem includes element distinctness as a special case in the comparison model. Decide whether any two of $n$ numbers are equal by turning each number $x$ into the interval $[x, x+1)$. The answer is 1 only when all numbers are distinct, so $\Omega(n \log n)$ comparisons are needed. The sort is therefore the bottleneck, and the sweep after it is linear.

## Complexity

**Complexity:** Both versions take $O(n \log n)$ time for the sort, plus $O(n \log n)$ heap work in the heap version. Space is $O(n)$ for events or for the heap. With small integer times bounded by $T$, a difference array gives $O(n + T)$ time.

## Variants

**Variants:**

1. **Parking-lot capacity:** This is the same peak computation with arrivals and departures. Use `peak_concurrency`.
2. **Cyclic 24-hour time:** Split a meeting that crosses midnight into two pieces, [s, 24) and [0, e). A meeting of 24 hours or more becomes [0, 24). Then run the normal sweep. There is one subtle point. If rooms can change from day to day, the peak on the circle is the exact answer, because the unrolled timeline is an ordinary interval graph. If each meeting must keep the same room every day, the problem becomes coloring a circular-arc graph, which can need more than the peak and is NP-hard in general. Say this out loud and confirm which model the interviewer wants. For huge N, keep only the $2n$ event times, sort them, and sweep. With minute-level times, a difference array of size 1440 gives $O(n)$ time.
3. **Daily recurring server jobs:** Project each job onto the 24-hour circle. A job of 24 hours or more covers the whole circle. Merge the pieces that belong to one job, so a job never counts twice when copies overlap. The peak over the circle is the server count, and a long job takes a server of its own by construction.
4. **On-call rotation consolidation:** Group events by time. At each distinct time apply every start and end, then emit the segment from this time to the next event time when the active set is not empty. Merge a segment into the previous one when they touch and have the same set. Use a counter per person so two overlapping shifts of one person do not break the set.
5. **On-call with employee metadata:** Use the same sweep with (id, name) labels. The cost is $O(E \log E)$ to sort $E$ events plus $O(\sum_s |A_s| \log (|A_s| + 1))$ to sort and print the active set $A_s$ of each segment $s$. Name each symbol when you state the bound, because interviewers press on this.
6. **Gate entry and exit:** Sort people by (arrival, index) and keep two min-heaps of indices, one for enter and one for exit. At each tick, add everyone who has arrived. Pick the side that matches the previous tick's action, falling back to the other side when that side is empty. When both queues are empty, jump to the next arrival and reset the priority to exit. Time is $O(n \log n)$.
7. **Common free time:** Clip all busy intervals of the required people to the window, merge them, and output the gaps. Time is $O(B \log B)$ for $B$ busy intervals.
8. **Car-rental assignment:** Sort requests by pickup. Keep a min-heap of (return time, car id) for busy cars and a min-heap of free car ids. Before each pickup, move every car with return time at most the pickup into the free heap. Reuse the smallest free id, or open a new car. Return -1 when a new car is needed but N are already in use. Store results by input index so the output follows input order.
9. **Exact concurrency:** Build a map from time to net delta. Walk the sorted times, apply the whole delta for one time, and then read the count. When the count equals X, emit [t, next time) and merge it into the previous range if they touch. Applying the whole delta at once handles the case where one meeting ends exactly when another starts.
10. **Maximum-profit job scheduling:** Sort jobs by end. Let best[k] be the best profit using the first k jobs. For job k, binary search for the last job whose end is at most its start. Then best[k] = max(best[k-1], best[j] + profit). Time is $O(n \log n)$.
11. **CPU task completion time:** Sort start times and keep a min-heap of CPU free times. Each task begins at max(planned start, earliest free time) and finishes after the duration. Because every task has the same length, a heap-free version also works. With sorted starts, finish[i] = max(start[i], finish[i-k]) + duration.
12. **Meeting Rooms III:** Keep a min-heap of free room numbers and a min-heap of (end, room) for busy rooms. Free all rooms that end by the meeting's start. If a room is free, take the smallest number. Otherwise pop the earliest (end, room), and the delayed meeting runs from that end for its original length. Count bookings per room and return the most-booked room with the smallest number.

## Follow-ups

**Follow-ups:**

1. **Assignment:** Carry a room id in each heap entry. When a room is freed, push its id into a free-room heap, so the smallest id is reused. This keeps the count minimal and the output deterministic. See `assign_rooms`.
2. **Sharding across regions:** Each shard turns its meetings into a sorted list of (time, net delta) and ships that list, which is often much smaller than the raw meetings. The coordinator does a k-way merge of the sorted streams and sweeps once. Per-shard peaks cannot simply be added or maxed, because the shards may peak at different times. If time ranges are partitioned instead, each worker also needs the count of meetings already active at its left boundary, which is a prefix sum over the earlier partitions. See `min_rooms_sharded`.
3. **Huge N:** The work is dominated by the sort. With bounded integer times, a counting sort or a difference array gives linear time. For a stream that does not fit in memory, sort externally and sweep in one pass with $O(1)$ state. If only an approximate peak is needed, bucket time into fixed windows.
4. **Fleet cap of K cars:** The simple contract returns -1 at the first request that needs car K+1, and the greedy is exact for that question because the peak decides feasibility. If the business wants to serve as many requests as possible, the problem changes. Process requests by end time. Give each request to the car whose last return is the latest one that is still at or before the pickup, and reject the request when no car fits. This greedy maximizes the number of served requests for any K. Report the rejected request ids alongside the assignment.
5. **Final fleet size:** It equals the number of distinct car ids in the map, which also equals the peak overlap.
6. **Metadata complexity:** State $O(E \log E)$ for sorting events, $O(E \log P)$ for heap or counter updates with $P$ people, and $O(\text{output})$ for printing details. Store each employee's details once and refer to them by id.

## Pitfalls

**Pitfalls:**

- Ends must sort before starts at equal times. Otherwise touching meetings are counted as overlapping and the answer is too large.
- In the heap version, compare with `<=` against the earliest end. Using `<` breaks the half-open rule.
- Empty input should return 0 rooms and 0 completion time.
- Identical intervals each need their own room.
- In the exact-concurrency variant, read the count only after applying every event at one time. Otherwise a zero-length false segment appears.
- In the on-call variant, a person with two overlapping shifts must stay active until both end, so use a count per person and not a set.
- In Meeting Rooms III, a delayed meeting keeps its length and does not keep its original end.
- In the car variant, results must follow input order, so store them by original index.
- In the cyclic variant, do not drop intervals of 24 hours or more, and do not count one recurring job twice.

## How to say it in the interview

**How to say it in the interview:**

1. Confirm the half-open rule, the input size, and whether the interviewer wants a count or an assignment.
2. State the key fact: the number of rooms equals the largest number of meetings active at one instant, and that number only changes at starts and ends.
3. Describe the heap version, with sorting by start and a min-heap of end times, and give $O(n \log n)$ time and $O(n)$ space.
4. Argue optimality: the busiest instant forces $k$ rooms, and the greedy never opens a room unless all open rooms are busy.
5. Walk through [[0,30],[5,10],[15,20]] and show the heap reaching size 2.
6. Offer the extensions before they ask: room ids in the heap for the assignment, and per-shard delta streams merged at a coordinator for scale.
