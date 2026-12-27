# l050: solution

The source gives no examples, so there is no source example to check. The examples in question.md are ours, and the tests cover all five.

**Clarifying questions:**

- Are the landing and departure values durations or clock times? In part 1, does an aircraft hold one runway for both?
- In which order are aircraft served, and who wins when two ask at the same time?
- If several runways are free already, do I take the one that has been free longest or the smallest id?
- In part 2, do departures share the runways with landings? Is a later landing request allowed to go before an earlier aircraft's departure?
- Does an aircraft hold its runway or gate while it waits for the next resource?
- May a new use start at the same minute in which the old one ends?

**Brute force:** Keep all open requests in a list. At each step, scan the list for the smallest `(time, aircraft_id)`, then scan all resources of the right type for the smallest `(free time, id)`. With $n$ aircraft, $R$ runways and $G$ gates, this takes $O(n(n + R + G))$ time. The tests use this version as the reference.

**Optimal approach:** Every scan above asks for a minimum, so a heap replaces each one.

1. Keep one heap per resource type with entries `(free_time, id)`. Tuple order gives the reported choice rule directly.
2. To book, read the top entry. The start is `max(ready, free_time)`. Replace the entry with `(start + duration, id)`.
3. For part 1, sort the aircraft by `(arrival, aircraft_id)` and book them in that order.
4. For part 2, keep a third heap of open requests with entries `(time, aircraft_id)`. Pop a request, book its resource, and push the next request of the same aircraft.

The key insight is that a request can be settled for good at the moment it is popped. A new request is never earlier than the one that created it, because all durations are at least 0. So popped times never go down, and no later step can produce a request that should have been served first. The free time of a resource is therefore final after each booking, and the code needs no separate "resource released" events.

**Why it is optimal:** The first claim is about each single booking. Given the earlier bookings, and with new uses added only after the latest booking of a resource, a request can start on resource $r$ no earlier than $\max(ready, free_r)$. This value does not decrease when $free_r$ grows, so the smallest free time gives the earliest start. This says nothing about the best total plan, and follow-up 1 shows that the total can be worse.

The second claim is about running time. Take one runway, arrival 0 for all aircraft, and a total duration of 1. The start times are then the ranks of the aircraft ids, so the output describes the sorted order. There are $n!$ possible orders, and a binary comparison tree needs depth $\Omega(n \log n)$ to tell them apart. Part 1 meets this bound in the comparison model when $R \le n$. We do not claim a matching bound for the $\log R$ and $\log G$ terms alone.

**Complexity:** Part 1 takes $O(R + n \log n + n \log R)$ time. Part 2 has exactly $3n$ requests and takes $O(R + G + n(\log n + \log R + \log G))$ time. The space is $O(n + R + G)$. The check for repeated ids uses hash sets, so its linear cost is an expected cost.

**Variants:**

1. **Whole visits booked one at a time:** `schedule_trip_by_trip` sorts the aircraft and makes three bookings for each one. It needs no request heap. The code is shorter, but a departure far in the future moves the runway's free time forward, so later landings wait behind an idle runway. In example 4, aircraft 2 lands at 11, although the runway is idle from 2 to 9. Example 3 lands it at 2.
2. **Gate sizes:** `schedule_with_gate_sizes` keeps one gate heap per distinct size. A request looks at the top of each heap whose size is large enough and books the smallest `(free_time, id)`. With $K$ distinct sizes, a gate request costs $O(K + \log G)$. If $K$ is large, sort the gates by size and keep a segment tree of minimum `(free_time, id)`, so that a suffix query costs $O(\log G)$. The rule can put a small aircraft at a large gate, as example 5 shows, and a large aircraft then waits. A better policy takes the smallest free gate that fits, but that changes the stated rule.

**Follow-ups:**

1. **Is the plan the best one?** It is not in general. With one runway and two aircraft that arrive at 0 with lengths 10 and 1, serving the long one first gives a total delay of 10. The other order gives 1. With two runways and lengths 1, 1 and 2 at time 0, the rule finishes at 3, and the best plan finishes at 2. The rule is still useful because it is simple, fair by request time and easy to explain. If the goal is total delay or the last finish, I would ask for that goal and compare against a search or an integer program on small cases.
2. **Runways for no waiting:** For uses of positive length, the answer is the largest number of intervals `[arrival, arrival + landing_time + departure_time)` that overlap at one moment. Fewer runways fail, because that many aircraft need a runway at the same moment. That many are enough, because an arriving aircraft finds at most that number minus one runways busy. Sort the start and end events, put an end before a start at equal times, and track the running count. This takes $O(n \log n)$ time.
3. **Gate held until the departure runway is ready:** The end of a gate use is now unknown when the use starts, so a free time in a heap no longer works. I would run a full event simulation. It keeps a heap of free gates, a first-come queue of aircraft that wait for a gate, and an explicit "gate released" event. A release event at time `t` must be processed before new gate requests at `t`, or the touching rule breaks.
4. **Runway held until a gate is free:** The system can deadlock. Take one runway and one gate. Aircraft 1 is at the gate and needs the runway to leave. Aircraft 2 has landed and stays on the runway until the gate is free. Neither can move. One fix is to let an aircraft land only after it has reserved a gate. Then an aircraft on the runway never waits for a gate, so the circle of waiting cannot form.
5. **Live updates:** Split the plan at the current time. Uses that have started are fixed, and everything later is recomputed from the saved free times and the open requests. One full run is $O(n \log n)$, so a recompute per update is often cheap enough. Show staff a changed gate only when the gain is large, because frequent gate changes are costly for them.
6. **Safety gap:** Store `start + duration + gap` as the free time, and still report `start + duration` as the end. If the gap depends on the pair of aircraft types, then the start depends on which runway is chosen. A single heap is no longer enough, and I would scan the runways, since an airport has few of them.
7. **Checking the assistant's code:** I write the tie rules down before I prompt. I then check three things: a tiny trace by hand, a random comparison with the slow scan version, and the invariants. The invariants are that no resource has overlapping uses, that no step starts before the aircraft is ready, and that every start equals either the ready time or the old free time.

**Pitfalls:**

- The code takes the smallest id among the free runways. The stated rule compares free times first, and example 2 separates the two rules.
- The new free time is computed as `free_time + duration`. It must use `max(ready, free_time)`.
- Part 2 is solved aircraft by aircraft without saying so. That is a different problem, as example 4 shows.
- The request heap holds no aircraft id, so ties depend on insertion order.
- Ids are used as list indices. A negative id would then read from the end of the list. The code uses dictionaries and rejects negative ids.
- The taxi time is added only once, or the delay from the gate is not passed on to the departure.
- Time is advanced minute by minute. That works on small inputs but depends on the size of the time values.

**How to say it in the interview:**

1. "I will restate the rules first: earliest free resource, then smallest id, and an aircraft waits if that resource is busy. I need to confirm what the durations mean and who goes first on a tie."
2. "Part 1 is a sort by arrival plus a heap of free times. Let me trace four aircraft on two runways by hand before any code is written."
3. "I will ask the assistant for one small `book` operation and for part 1, with my tie rules in the prompt. I will read the code line by line and run my trace against it."
4. "For part 2, each aircraft becomes a chain of three requests. I serve requests in time order with one more heap. This is safe because a new request is never earlier than the one that caused it."
5. "I will add a slow scan version and compare the two on random small inputs, and then check that no resource is used twice at once."
6. "The cost is $O(n \log n)$ plus a logarithmic factor for the resources. I will move to part 3 now, because a reply in the report says that finishing more parts matters in this round. I will ask first whether an aircraft holds a resource while it waits."
