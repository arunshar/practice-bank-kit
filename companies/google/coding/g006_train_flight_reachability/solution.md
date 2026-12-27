# g006 solution: Train or flight schedule reachability with timed connections

## Clarifying questions

**Clarifying questions:** Ask these before writing code.

1. Can I board a train that departs at exactly the time I arrive, or must it leave strictly later?
2. Is there a start time at the source, and can I board a train that leaves at that exact moment?
3. Is there a minimum transfer time between arrival and the next departure?
4. Is the schedule sorted by departure, and can it contain duplicate trains or zero-duration trains?
5. Do you want only a yes or no answer, or also the earliest arrival time or the itinerary?
6. If the source equals the destination, should I return true?

## Brute force

**Brute force:** Run a DFS that tries every sequence of trains. From the current station and time, try each unused train that leaves from that station and departs late enough, then recurse. This explores every itinerary, so it can take $O(n!)$ time on $n$ trains in the worst case.

A slightly better brute force keeps a state per (station, arrival time) pair and runs BFS over those states. There can be one state for every train arrival, and each state may scan all trains, so it costs $O(n^2)$ time and $O(n)$ space. That is too slow for 200000 trains.

## Optimal approach

**Optimal approach:** Compute the earliest arrival time at every station with a Dijkstra-style search.

**Key insight:** Being at a station earlier is never worse. If I am at station $s$ at time $t$, every train I could catch from there is also catchable if I had arrived earlier. So for each station I only need to remember the earliest time I can be there, and this collapses the (station, time) state space down to one number per station.

The search runs like this.

1. Group trains by starting station, and sort each group by departure time.
2. Put the source in a min-heap with time start_time.
3. Pop the station $s$ with the smallest known arrival time $t$. That time is final, because every train arrives no earlier than it departs, so later pops can never improve it.
4. Compute the ready time. It is start_time at the source, and $t + c$ elsewhere, where $c$ is the minimum transfer time (0 in the base problem).
5. Binary search the sorted departures of $s$ for the first train with departure at least the ready time. Every train from that point on is catchable, so relax its arrival station with the train's arrival time.
6. Stop when the destination is popped, and return true. If the heap empties first, return false.

On Example 1, the source A pops at time 0. Both A to Y trains are catchable, so Y gets arrival 5 from the second train (the first gives 20, which is worse). Y pops at 5, and the Y to B train departs at 6, so B gets 9. B pops and the answer is true.

**Single-pass alternative:** Sort all trains by departure and scan them once, keeping the earliest arrival per station. A train is usable when its departure is at least the ready time of its starting station. This is the Connection Scan idea. It is also $O(n \log n)$, but zero-duration trains that depart at the same time can arrive in an order that breaks one pass. Dijkstra handles that case with no special code, so I use Dijkstra in solution.py.

## Why it is optimal

**Why it is optimal:** Any correct algorithm must look at every train at least once, because a single unread train could be the only link to the destination. That gives an $\Omega(n)$ lower bound. Our search costs $O(n \log n)$, and the log factor comes only from sorting and the heap. If the schedule arrives already sorted by departure, the single-pass scan reaches $O(n)$ on inputs without zero-duration ties, which matches the bound.

Correctness rests on two facts. First, earlier arrival dominates later arrival, as explained above. Second, arrival times never decrease along an itinerary, because every arrival is at least its departure. Those two facts are exactly what Dijkstra needs, with "distance" replaced by "arrival time".

## Complexity

**Complexity:** Time is $O(n \log n)$ for $n$ trains. Sorting costs $O(n \log n)$, each train is relaxed at most once because each station is settled once, and each heap operation costs $O(\log n)$. Space is $O(n + V)$, where $V$ is the number of stations.

## Variants

**Flight framing:** Nothing changes except the names of the fields.

**Strict connection rule:** Set the minimum transfer time $c = 1$ for integer times. The ready time becomes $t + 1$, and the rest of the search is the same. The function `can_reach_strict` does this.

**Start time:** The source's ready time is start_time. This is already part of the base code.

**Minimum transfer time:** Use ready time $t + c$ at every station except the source at the start. The dominance argument still holds, because a larger $t$ still means a later ready time.

**Earliest arrival and itinerary:** The popped time of the destination is the earliest arrival. To recover the itinerary, store for each station the index of the train that first set its best arrival, then walk back from the destination. The functions `earliest_arrival` and `earliest_itinerary` do this.

## Follow-ups

**Minimize total waiting:** The station-only state breaks here, because the dominance fact no longer holds. Arriving earlier can mean a longer wait for the next train, so an itinerary that arrives later may be better. In Example 1, the train that lands at 20 would be useless, but in other schedules a late arrival that connects with zero wait beats an early arrival that waits a long time. So the state must include the arrival time.

A strong answer builds a time-expanded graph.

1. For each station, collect the distinct times at which something can happen there: every departure from it, and every arrival into it plus $c$. Sort them into a timeline.
2. Join consecutive timeline nodes with a waiting edge whose weight is the gap between their times.
3. Give each train a 0-weight edge from its departure node to its own arrival node. The arrival node then links to the timeline node at arrival plus $c$, with weight $c$, because the transfer time also counts as waiting.
4. Set every source timeline node at or after start_time to distance 0, because waiting before the first train is free.
5. Run Dijkstra. The first arrival node into the destination that pops gives the minimum total wait.

All weights are non-negative, so Dijkstra is correct. The graph has $O(n)$ nodes and $O(n)$ edges, so this costs $O(n \log n)$ time and $O(n)$ space. The function `min_total_wait` implements it. On Example 1 the answer is 1, because the traveler lands at Y at 5 and leaves at 6.

**Equal departure and arrival:** Say out loud that the original wording says "after" and the practice version allows equality. Make the rule a parameter so the interviewer can pick either one.

**Dijkstra versus a sorted single pass:** Dijkstra needs no special care for ties and gives the itinerary for free. The single pass has a smaller constant and is very fast when the schedule is already sorted. Mention that zero-duration trains at the same departure time need care in the single pass.

## Pitfalls

**Pitfalls:** Watch for these edge cases and bugs.

- Station-level BFS returns true on Example 3, which is wrong.
- Forgetting that the schedule is unsorted, which matters for both the binary search and the single pass.
- Mixing up ">" and ">=" in the connection rule. Decide the rule early and test the equal-time case.
- Applying the transfer buffer at the source at the very start, which wrongly rules out a train that leaves at start_time.
- Zero-duration trains that chain at one instant, given in a scrambled order.
- Returning false when the source equals the destination.
- Cycles in the station graph. A "visited" set on stations is safe for earliest arrival, but not for the waiting follow-up.
- Large times up to $10^9$ are fine in Python, but in Java or C++ the sum of waits needs a 64-bit integer.

## How to say it in the interview

**How to say it in the interview:** Use this six-step talk track.

1. "Let me confirm the connection rule first. Is an equal-time transfer allowed, and is there a start time?"
2. "A plain BFS over stations is wrong, because a route can exist on the map but fail on timing. So I need to track the arrival time."
3. "Arriving earlier is never worse, since every train I could catch later I could also catch earlier. So I keep one earliest arrival per station."
4. "Arrival times never decrease along a trip, so Dijkstra on arrival time works. I sort each station's departures and binary search for the first catchable train."
5. "That costs $O(n \log n)$ time and $O(n)$ space. Let me trace the example: A at 0, Y at 5, B at 9, so the answer is true."
6. "For the waiting follow-up, earlier is no longer always better, so I switch to a time-expanded graph with waiting edges and run Dijkstra on total wait."
