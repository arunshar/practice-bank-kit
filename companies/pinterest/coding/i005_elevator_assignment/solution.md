# i005: solution

**Clarifying questions:**

1. Who wins when two eligible elevators are equally close? I use the lowest index.
2. Does an elevator on the passenger's floor count when it moves the wanted way? I say yes, with distance 0.
3. For the timed part, does a request hold a destination or only a direction?
4. What is the state of an elevator while it drives to a pickup, and when does it become idle?
5. What happens to a passenger whom no elevator may take?
6. Are the timestamps sorted, and can two requests share one?

**Brute force:** For the base problem, walk each elevator floor by floor until it meets the passenger. This costs $O(E \cdot F)$ for $E$ elevators and $F$ floors. For the timed part, advance a global clock one second at a time and move every elevator by one floor. This costs $O(T \cdot E)$ for a last timestamp $T$, plus $O(nE)$ for the $n$ selections. The test file uses this method as its reference.

**Optimal approach:** The base problem needs one pass. Split it into two small checks, which are eligibility and distance.

- An idle elevator is eligible.
- A rising elevator is eligible when the passenger wants to go up and `floor >= car_floor`.
- A falling elevator is eligible when the passenger wants to go down and `floor <= car_floor`.

Keep the smallest distance. Replace the best one only when the new distance is strictly smaller, so the lowest index keeps a tie.

The timed part reuses this selector. The key insight is that nothing needs to happen between two requests. An elevator moves in a straight line until its next turn or stop, so its position at any time follows from simple arithmetic. For each request, do three steps:

1. Advance every elevator to the timestamp, but never past its last stop.
2. Run the base selector on the current floors and states.
3. Update the plan of the chosen elevator.

The plan is short. In variant 1, all pickups of a moving elevator lie ahead of it, so one number is enough, which is the farthest stop. In variant 3, the plan holds at most two turning points. An elevator may first go down to a pickup and then up to the destination. New riders can join only the current run, so they change only its end.

**Why it is optimal:** Assume that every elevator read so far is ineligible or at least one floor away. An unread elevator could be idle on the passenger's floor, and then it would be the answer. A correct program must therefore read all $E$ elevators on such an input, so one pass over unsorted input is optimal in the worst case. The timed scan is correct because eligibility depends only on the current floor and state, and the three steps compute both exactly at each timestamp. The scan is not the fastest method for many requests, and variant 4 improves it.

**Complexity:**

| Part | Time | Extra space |
|---|---|---|
| Base problem | $O(E)$ | $O(1)$ |
| Variant 1 | $O(nE)$ | $O(n + E)$ |
| Variant 2 | $O(nE)$ | $O(E)$ |
| Variant 3, lost calls | $O(nE)$ | $O(n + E)$ |
| Variant 3, waiting calls | $O((n + E)(1 + W)E)$ for a longest line of $W$ calls | $O(n + E)$ |
| Variant 4 | $O(E \log E)$ to build. All $n$ requests need $O((n + E) \log (n + E))$ comparisons with a balanced tree. | $O(n + E)$ |

The $O(n)$ part of the space in variants 1 and 3 comes from a checked copy of the input. The code also builds a small snapshot list for each selection, which keeps the selector unchanged.

**Variants:**

1. **Timed requests:** `last_server_timed` uses the three steps above. In the example with `[1, 10]`, car 0 leaves floor 1 at time 0 for floor 5. At time 2 it is on floor 3 with state up, and it is five floors from floor 8. Car 1 is idle on floor 10 and only two floors away, so it wins. At time 7 car 0 has stopped on floor 5 and car 1 on floor 8. Car 1 is one floor from floor 9 and wins again.
2. **Calls from floor 1:** Every elevator is idle when a call comes, so the nearest one always takes it. `last_server_sequential` keeps only the floor of each elevator and sets it to the destination.
3. **Overlapping calls:** `last_server_overlapping` uses the same engine with destinations. An elevator that becomes idle or turns around at time $t$ already has its new state at $t$. With `wait=True`, the engine also has to look at the times when an elevator turns or stops, because only these moments can make a waiting call eligible. Taking a call never helps another waiting call, since an idle elevator accepts everything and a moving one accepts less.
4. **Fast lookup:** `ElevatorDispatcher` keeps three sorted groups, for idle, rising and falling elevators.
   - The current floor of a moving elevator changes every second, so it is a bad sort key. A rising elevator that left floor $f_0$ at time $t_0$ is on floor $(f_0 - t_0) + t$. The key $f_0 - t_0$ stays the same for the whole trip.
   - For a rising request on floor $p$, the closest eligible elevator has the largest key that is at most $p - t$.
   - A falling elevator has the key $f_0 + t_0$. Its closest match is the smallest key that is at least $p + t$.
   - For idle elevators the key is the floor, and the two neighbors of $p$ are enough.
   - A heap of arrival times says which elevators must move to the idle group before each request. A longer trip gets a new heap entry, and the old entry is skipped when it comes out.

   Each request adds at most one heap entry and one trip, so the updates cost $O(\log (n + E))$ each on average over all requests. My Python code uses a sorted list with `bisect`. Its search is logarithmic, but an insert or a delete still shifts up to $E$ entries in memory. A balanced tree or a skip list removes that shift. In one local run with random floors, 20,000 requests on 20,000 elevators took about 0.1 seconds. The plain scan needed about 0.2 seconds for the first 50 of those requests.

**Follow-ups:**

1. **Which rules must you settle first?** I ask for the content of a request, the state on the way to a pickup, the moment an elevator becomes idle, the order of events within one second, the tie rule and the fate of a lost passenger. Each one can change the answer. For example, an elevator that arrives at time 6 can take an opposite call at time 6 only if arrivals come before requests.
2. **What about a passenger whom nobody may take?** The base problem returns -1, so my simulation drops the passenger. A real building keeps the call. I then hold a line, and I try it again, oldest first, whenever an elevator turns or becomes idle. With a finite list of calls, every trip ends. Some elevator then becomes idle and takes the oldest waiting call, so every call is served when there is at least one elevator. An endless stream of calls ahead of a moving elevator could still make a caller behind it wait without a bound, so a real system needs a limit on the wait.
3. **What goes wrong with a plain move by elapsed time?** The elevator runs past its last stop. With start floors `[1, 20]` and requests `(5, "up", 0)` and `(7, "up", 10)`, a careless program puts car 0 on floor 11 at time 10. It then picks car 1, but car 0 has been idle on floor 5 since time 4. The move must stop at each turning point.
4. **Is the nearest elevator the best choice?** It gives this one passenger the shortest pickup among eligible elevators when stops take no time. It does not minimize the total wait. It can also pull the only idle elevator away from the next caller. It ignores a busy elevator that would finish close by very soon. A better cost is the estimated pickup time of each elevator plus the delay for its riders. I would compare the rules on recorded traffic, with the average and the 95th percentile wait.
5. **What about door time, seats and floor limits?** Door time adds a pause at each stop, so the plan must hold every stop and not just the turning points. Seats make a full elevator ineligible, and it needs a rider count at each stop. The fixed keys of variant 4 then need an update after each pause. Floor limits only add an input check, because an elevator never moves past a floor that somebody asked for.

**Pitfalls:**

- Do not accept an elevator on the passenger's floor before you check its direction.
- Do not use `<=` in the distance comparison, because it gives a tie to the highest index.
- Do not replace the last stop with a new pickup that is closer. The trip must keep its farther end.
- Do not start a new passenger's trip from the old position. Advance the elevators first.
- Do not treat the wanted direction as the state of an elevator that is still on its way to the pickup.
- Do not check only one car per side without the tie rule. Several cars can share a floor.
- Do not start coding the timed part before the rules are agreed, because the source says that they are left open.

**Time plan:** The source suggests about five minutes to agree on the open rules before any pseudocode for the timed part. It also reports that the interviewer approved of a shared clock that moves the elevators and then calls the base selector again. Trace one short sequence by hand, and include a request that comes after an elevator has reached its stop.

**How to say it in the interview:**

1. "I will first restate who is eligible: idle cars, and cars that move the wanted way with the passenger ahead. I will break ties by the lowest index, if that is fine."
2. "One pass over the cars is enough. I will write eligibility as its own helper, because the follow-up will probably reuse it."
3. "I will test a car on the same floor that goes the other way, a tie, and a case where the answer is -1."
4. "For the timed version I need a few rules. I propose that a job ends at the pickup, that the state is the way the car moves, and that a car is idle in the second it arrives."
5. "At each request I advance every car to the timestamp, stop it at its last floor, and call the same selector. That is $O(nE)$."
6. "To go faster, I sort rising cars by floor minus time and falling cars by floor plus time. Those keys stay fixed during a trip, so each lookup is a binary search."
