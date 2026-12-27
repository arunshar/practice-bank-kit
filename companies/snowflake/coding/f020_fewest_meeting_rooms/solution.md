# f020 solution: Minimum meeting rooms, with a bus fleet variant

**Clarifying questions:**

- Can a meeting that starts at t use the room of a meeting that ends at t? The meeting version says yes.
- Is the input sorted, may it be empty, and is start strictly before end?
- Do you want only the count, or also a room for each meeting?
- For buses, can a bus that arrives at t leave again at t, or does it need some turnaround time?
- For stations, may a bus drive without passengers to another station, and how long does that take?
- For stations, can each bus start and end the day at any station, or is there a depot?

**Brute force:** The number of running meetings goes up only at a start, so the largest count is reached at some start time. For each of the $n$ starts, count the meetings with `s <= t < e`. This takes $O(n^2)$ time and $O(1)$ extra space. With $n = 500$ that is only 250,000 checks, so it would pass here. I would still give the sorted version, because it is just as short.

**Optimal approach:** The base question is LC 253. The key insight is that the answer is the largest number of meetings that run at one time. I do not need to know which end belongs to which start. At time t, the count is the number of starts at or before t minus the number of ends at or before t.

1. Sort all starts in one list and all ends in another list.
2. Walk through the starts in order, and count them in `opened`.
3. For each start, move past every end that is at or before it, and count those ends in `returned`.
4. The number of running meetings is `opened - returned`. Return the largest value seen.

**Trace of the first source example:** The starts are 0, 5, 15 and the ends are 10, 20, 40.

| Start | Ends passed | Opened | Returned | Running | Best |
|---|---|---|---|---|---|
| 0 | none | 1 | 0 | 1 | 1 |
| 5 | none | 2 | 0 | 2 | 2 |
| 15 | 10 | 3 | 1 | 2 | 2 |

**Why it is correct:** Let $d$ be the largest number of meetings that run at one time.

- **At least $d$ rooms are needed:** Those $d$ meetings overlap at one moment, so each one needs its own room.
- **$d$ rooms are enough:** Handle the meetings by start time, and open a new room only when every open room is taken. When a room is opened at time t, every room opened before holds a meeting that runs at t. The new meeting also runs at t. So the number of open rooms never goes above $d$.

**Why it is optimal:** The bound below holds for algorithms that learn about the times only by comparing them. Take $n$ meetings with a gap between each one and the next, so the answer is 1.

- Suppose that the algorithm never compares the end of one meeting with the start of the next one. These two times are neighbors in the sorted order of all $2n$ times. Swap their values. No other comparison changes, so the algorithm still answers 1. The two meetings now overlap, so the right answer is 2.
- So a correct algorithm must make all $n - 1$ of these comparisons, and their results fix the order of the meetings. The $n!$ possible orders must therefore reach $n!$ different leaves of the decision tree.
- A binary tree with $n!$ leaves has depth at least $\log_2(n!)$, which is $\Omega(n \log n)$. The method above matches this bound.

The times here are integers up to 1,000,000, so a counting array over the time line does not have to obey this bound. It takes $O(n + T)$ time and $O(T)$ space for a time line of length $T$. That is more work than sorting 500 meetings.

**Complexity:**

| Function | Time | Space |
|---|---|---|
| `min_meeting_rooms` | $O(n \log n)$ | $O(n)$ |
| `min_buses` | $O(t \log t)$ | $O(t)$ |
| `min_buses_with_stations` | $O(t \log t)$ | $O(t)$ |
| `min_buses_with_empty_moves` | $O(t^2 + t \cdot E)$, which is $O(t^3)$ at worst | $O(t + E)$, which is $O(t^2)$ at worst |
| `assign_rooms` | $O(n \log n)$ | $O(n)$ |

Here $t$ is the number of trips, and $E$ is the number of pairs of trips that one bus can run in a row. Checking every pair of trips for a link takes the $O(t^2)$ part, even when $E$ is 0. The table leaves out the pass that checks `travel_time`, which is linear in its size.

**Variants:**

1. **Bus fleet without stations:** A bus is a room, and a trip is a meeting that lasts until the bus is ready again. The code uses a min-heap here, so that the bank holds both standard forms.
   - Sort the trips by departure. Keep a heap of the times at which used buses are ready.
   - Before each departure, pop every ready time that is at or before it. Then push `arrival + turnaround`, and record the largest heap size.
   - The proof is the same as for rooms. Every trip in the heap left at or before the current departure, and its bus is not ready yet. So all of these trips need different buses.
   - With integer times, `turnaround = 0` is the test `arrival <= departure`, and `turnaround = 1` is the test `arrival < departure`.

**Follow-ups:**

1. **Stations:** I would first say that the largest overlap can be too small now, because a free bus may be at the wrong station. The trips A to B at 0 to 10 and A to B at 20 to 30 never overlap, but they need two buses if a bus cannot drive back empty. Then I would ask for the relocation rule, because it changes the algorithm.
   - **No empty moves:** Treat each station on its own. Every trip runs in any case, so I know in advance when a bus becomes ready at each station. At station $s$, take the largest value over time of departures so far minus ready buses so far, and never less than 0. The answer is the sum over the stations.
     - **At least this many:** Suppose that $D$ departures but only $R$ ready arrivals have happened at $s$ by some time. At least $D - R$ of those departures use a bus on its first trip of the day. Each bus has one first trip, so the needs of the stations add up.
     - **This many is enough:** Start that many buses at each station, and let any ready bus take the next departure. By the choice of the maximum, a bus is there each time.
     - **Link to the base problem:** The meeting problem is the case with one station.
   - **Empty moves allowed:** The stations are no longer separate. Draw a link from trip $i$ to trip $j$ if one bus can run $j$ right after $i$. This means `arrival_i + turnaround + travel <= departure_j`.
     - Each bus runs a chain of linked trips. With $t$ trips and $m$ chosen links there are $t - m$ chains, so I want as many links as possible.
     - Each trip can have at most one next trip and at most one previous trip. That is a maximum matching between "trips as earlier" and "trips as later". Links only go forward in time, so the chosen links cannot form a cycle.
     - The code grows the matching with one breadth-first search per trip. Hopcroft-Karp would lower the matching step from $O(t \cdot E)$ to $O(E \sqrt{t})$ when $E$ is at least $t$. The $O(t^2)$ step that finds the links stays.
     - Taking the first free bus can fail. Suppose that bus 1 can reach stations C and D, while bus 2 can reach only C. If bus 1 takes the trip from C, then the trip from D needs a third bus. A test covers this case.
2. **Room numbers:** Keep one heap of free room numbers and one heap of pairs (end time, room). Before each meeting, move every room that has been freed into the free heap. Take the lowest free number, or open a new room if there is none. The correctness argument above shows that this uses exactly $d$ rooms.
3. **Checking the answer:** I would compare two independent methods, such as the heap and the sorted sweep, on empty, nested, overlapping and disjoint schedules. I would run both equal-time rules. For small inputs, I would also try every way to split the trips among buses, because that check does not depend on the overlap argument. The tests here do this for all three bus functions.
4. **Live bookings:** If the meetings arrive in order of start, the heap handles each one in $O(\log n)$ amortized time. If they arrive in any order, keep a balanced tree from time to change in count, with 1 added at a start and 1 subtracted at an end. Each node stores the sum and the largest prefix sum of its subtree. Each booking then takes $O(\log n)$, and the root holds the answer.
5. **A depot:** Suppose that empty moves to and from the depot are allowed and there is enough time before the first trip and after the last one. Then the fleet size does not change, because each chain only gets one move added at each end. If empty moves cost money, the problem becomes a minimum-cost flow, where a link costs its empty distance and a new bus has a fixed cost. If empty moves are not allowed, a chain must start and end at the depot, and some schedules have no answer.

**Pitfalls:**

- Do not carry the touching rule of the meeting version over to buses. The report leaves it open, so ask.
- Choose the comparison from the tie rule. Using `<` where `<=` is needed gives two rooms for (3, 8) and (8, 12).
- Return the largest count, because the running count can fall later in the day.
- Popping only one ready bus per trip also gives the right number, because the heap size is then the number of buses ever opened. Popping all of them makes the heap size the number of buses in use. Say which one you mean.
- Do not use the total overlap for the station version. It is only a lower bound.
- Travel times can differ by direction, so look up (arrival station, departure station) in that order.
- The code allows one empty move between two trips and does not chain moves through a third station. If chained moves are allowed, compute all shortest travel times first.

**How to say it in the interview:**

1. "I will confirm the tie rule first. A meeting that ends at 8 frees the room for one that starts at 8."
2. "The answer is the largest number of meetings that run at once. We need that many rooms, and opening a room only when all are taken never uses more."
3. "I sort the starts and the ends separately and walk through both once. Starts seen minus ends passed is the number running."
4. "On (0, 40), (5, 10), (15, 20) the counts are 1, 2, 2, so the answer is 2. An empty list gives 0. The time is n log n and the space is linear."
5. "Buses are the same problem once we agree on the turnaround time. I add it to each arrival."
6. "With stations, I need one rule from you. If buses cannot drive empty, I count each station on its own and add the results. If they can, I link trips that one bus can run in a row and find the largest matching."
