# p112: solution

**Clarifying questions:**

- What does one route look like: a list of first departures with fixed travel times, or a full table of times per stop?
- Do all buses of a route need the same time between stops? This decides whether a later bus can overtake an earlier one.
- Can I board a bus that leaves at the exact minute of my arrival? Does a change take time?
- Is there one query or many on the same timetable?
- Does the timetable repeat every day, and can a bus run past midnight?
- Do you want only the time, or the trip as well?

**Brute force:** Write out every bus as single legs with a departure and an arrival time. Then keep the earliest known time for each stop, and apply all legs again and again until nothing improves. With $S$ stops and $M$ legs this takes $O(SM)$ time in the worst case. The tests use this method. The source notes that such a plain scan can be enough for a small input. With 100 routes, 50 stops and 200 departures, $M = 100 \cdot 49 \cdot 200 = 980{,}000$.

**Optimal approach:** Search the stops in order of their earliest arrival time. This is Dijkstra's algorithm with arrival times in place of distances.

Two facts make it work.

1. Being at a stop earlier is never worse, because the rider can wait there. So each stop needs only one number, its earliest arrival time.
2. A bus never arrives before it leaves, so times never go down along a trip. When the smallest time leaves the heap, it is final.

A third fact makes it fast. All buses of a route have the same travel times, so they never overtake each other. From one stop, only the next bus of each route matters. I store each route as offsets from its first departure. If the bus leaves the first stop at $d$, it leaves stop $i$ at $d + \text{leave}_i$. A rider who is ready at time $t$ needs the first departure $d \ge t - \text{leave}_i$. One binary search in the sorted departures finds it.

The search then works like this.

1. Put the start into a heap with the departure time.
2. Take the stop with the smallest time. If it is the end, return the time.
3. For every route that leaves this stop, find the next bus and compute when it reaches the next stop.
4. If that is earlier than the known time of the next stop, store it and push it.

Staying on a bus needs no special case. The bus leaves the next stop no earlier than it arrives there, so the rider can board the same bus again.

In example 1, A leaves the heap at 0. Route 0 gives B at 10, and route 2 gives E at 30. B leaves at 10. Route 0 gives C at 27, and route 1 leaves at 11 and gives E at 16. E leaves at 16, and the same bus gives D at 24. D is the next stop in the heap, so the answer is 24.

**Why it is optimal:** The result is correct because of the facts above. For the running time I claim only a weak lower bound. If no trip exists and one route was not read, that route could be a direct bus. So every correct method must read something of every route in the worst case. I have no proof that the logarithmic factors are needed.

**Complexity:** Let $P$ be the total number of stop entries over all routes, $B$ the total number of departures and $D$ the largest number of departures on one route. I count the hashing of a stop name as one step.

| Function | Time | Extra memory |
|---|---|---|
| Building `TripPlanner` | $O(P + B \log D)$ | $O(P + B)$ |
| One query on the planner | $O(P (\log D + \log P))$ | $O(P)$ |
| `earliest_arrival` | the sum of the two rows above | $O(P + B)$ |
| `earliest_arrival_daily` | the same as `earliest_arrival` | $O(P + B)$ |
| `earliest_arrival_limited` | $O(P + B \log D + RP \log D)$ for $R$ rounds | $O(P + B)$ |
| `earliest_arrival_by_legs` | $O(M \log M)$ for $M$ legs | $O(M)$ |

Each stop is settled once, so each route position is used at most once in a query. At the practice limits, $P = 5000$ and $D = 200$, so a query makes at most 4,900 binary searches of about 8 steps each. The buses are never written out as 980,000 legs.

**Variants:**

1. **Repeated queries:** The constructor does the checks, the sorting and the offsets once. Each query reuses them. To return the trip, I store for each stop which route, position and bus brought the rider there. Walking back from the end gives the trip, and neighboring parts on the same bus are joined into one ride.
2. **Limited changes:** One time per stop is no longer enough, because a later arrival with fewer buses can be the useful one. I work in rounds, and round $r$ gives the earliest times with at most $r$ buses. A round drives along each route once and remembers the earliest bus that the rider could have boarded so far. It reads the times of the last round and writes new ones, so one round adds only one bus. With $S$ stops, a best trip needs at most $S - 1$ buses. One more round can find that nothing improves, so $R \le \min(\text{max changes} + 1, S)$.
3. **Overnight schedule:** Only the search for the next bus changes. I split the bound $t - \text{leave}_i$ into a day and a minute. If no bus is left on that day, I take the first bus of the next day. A negative bound points to the day before, and this finds the bus that is still on the road after midnight.
4. **Delays and uneven speeds:** Now a later leg can arrive first, so looking at the next bus alone is wrong. I sort the legs of each stop by departure and try every leg that leaves late enough. Each stop is still settled once, so each leg is tried at most once.

**Follow-ups:**

1. **Many queries:** Build the index once, as in variant 1. If the same start is asked for again and again, one search without an early stop gives the times for all ends. If queries are far more common than timetable changes, I would measure first. A next step is to store the answers for popular pairs.
2. **Few changes:** Use the rounds of variant 2. They also give the best time for each number of buses, so the rider can choose between an early arrival and fewer changes.
3. **Past midnight:** Store times as minutes from a fixed midnight and repeat the timetable, as in variant 3. Real timetables differ by weekday and holiday, so each route also needs a calendar. Daylight saving changes need absolute timestamps.
4. **Live delays:** If a whole bus is late by a fixed amount, shift its departure and sort that route again. The buses still do not overtake. If the delay grows during the trip, each part needs its own time, so I switch the affected routes to legs as in variant 4. Each query should read one fixed version of the timetable. I would build a new version in the background and then swap it in.
5. **First tests:** I would test the same start and end, a stop that nobody serves, a bus at the exact minute, and a bus that left one minute earlier. Then I would test a slow early bus against a fast later one, a one-way route, a circular route and a change at the exact minute. Random small timetables against the brute force complete the set.
6. **Time to change:** Staying on a bus and changing now have different rules, so one time per stop is no longer enough. In the rounds of variant 2, I add the change time to the stored time before I look for the next bus, except at the start. A rider who stays seated is handled inside the same round and pays nothing.
7. **Walking:** Add an edge between two nearby stops with a fixed duration. It can be used at any time, so the search stays correct. In the rounds version, I apply the walks after each round. If the rider may walk from stop to stop to stop, the list must also hold the combined walks.
8. **Latest departure:** Run the same search backward from the end with the required arrival time. For each stop, keep the latest time at which the rider may still be there, and search for the last bus that arrives in time.

**Pitfalls:**

- A plain search over stops ignores time and finds trips that cannot be made.
- Taking the route with the smallest travel time is wrong, because the wait for the next bus also counts.
- Looking for a departure strictly after the current time misses the bus at the exact minute.
- Forgetting the time a bus stands at a stop makes the later stops too early.
- Searching only the departures at the first stop with the current time is wrong. The bound must be shifted by the offset of the stop.
- On a circular route, a stop name does not identify a position. Work with positions.
- The shortcut of looking only at the next bus fails as soon as buses can overtake each other.

**How to say it in the interview:**

1. "Let me fix the input first: ordered stops, travel times, and the departures at the first stop. I also need to know if I can board at the exact minute."
2. "Arriving earlier never hurts, because I can wait. So I keep one earliest time per stop."
3. "Times only go up along a trip, so I can search with a heap, as in Dijkstra's algorithm."
4. "From a stop, I need the next bus of each route. The departures are sorted, so I use binary search with a shifted bound."
5. "I walk through a small case with one change, and then I test the exact minute, no trip, and a slow bus that leaves first."
6. "A query costs about the number of route positions times a logarithm. For many queries I build the index once."
7. "If there is a limit on changes, I go round by round, with one more bus in each round."
