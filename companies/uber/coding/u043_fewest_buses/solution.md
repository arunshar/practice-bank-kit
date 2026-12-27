# u043: Fewest buses between two stops (solution)

**Clarifying questions:**

- Does a bus drive in a loop, so that I can ride from any of its stops to any other? The source says yes.
- What should I return when source equals target? The source says 0, even before any setup.
- Can the source or target be a stop that no bus serves? I return -1 in that case, unless the two are equal.
- Can one route list the same stop twice? I allow it.
- How large can stop ids be compared with the number of stops? Ids go up to $10^6$ and there are at most $10^5$ entries, so I use a hash map keyed by stop.

**Brute force:** Compare every pair of routes to see whether they share a stop, and build a bus-to-bus graph. Then search that graph. With $R$ routes and $N$ total stop entries, checking all pairs with sets costs $O(R \cdot N)$ time, because each route is compared with all the others. For $R = 500$ and $N = 10^5$ that is about $5 \cdot 10^7$ set lookups. This may pass, but the pair comparison is not needed.

**Optimal approach:** The answer counts buses, so each step of the search should cost one bus. I treat a bus as a node. Two buses are neighbors when they share a stop.

1. Return 0 when source equals target.
2. Build a map from each stop to the buses that serve it.
3. Put every bus at the source in a queue with count 1, and mark it as boarded.
4. Take a bus from the queue and walk through its stops. If one is the target, return the count.
5. For each stop seen for the first time, add every bus there that is not yet boarded, with count plus 1.
6. Return -1 when the queue is empty.

The map replaces the pair comparison. Each stop hands over its list of buses once, and each bus walks through its route once.

On the first source example, bus 0 enters with count 1. It serves stops 1, 2 and 7. Stop 7 adds bus 1 with count 2, and bus 1 serves stop 6, so the answer is 2.

**Why it is optimal:** Breadth-first search takes buses from the queue in order of count. The first bus that serves the target therefore has the smallest possible count, which proves that the answer is correct.

The running time matches a lower bound. Take two routes with no common stop. The first route starts with the source, and the second route starts with the target. The correct answer is -1. Suppose that an algorithm skips one of the other entries. If the entry is on the first route, it could have been the target, which would make the answer 1. If it is on the second route, it could have been the source, with the same result. A correct algorithm must therefore read at least $N - 2$ entries of such an input, so $\Omega(N)$ time is needed.

**Complexity:** Building the map costs $O(N)$. The search reads each route once and each stop's bus list once, and both add up to $N$ entries. The total is $O(N)$ expected time with hashing, and $O(N)$ space. The source writes $O(N + S)$, where $S$ counts stop and route pairs. Those are the same entries counted twice, so the two bounds agree.

**Variants:**

- **Text input:** `solve_text` parses the lines, checks the format and calls the same function. It compares characters with the ten ASCII digits, because `str.isdigit` also accepts other digit characters.

**Follow-ups:**

1. **Show the trip:** For each bus I store the stop where I boarded it and the bus that took me there. When a bus serves the target, I follow these links back and reverse the list. The cost stays $O(N)$.
2. **Every destination:** `buses_to_all_stops` runs the same search without stopping early, and it records the count when a stop is first reached. One run answers every query with the same source in $O(1)$ each. For many different sources I group the queries by source and cache the results. With at most 500 buses, another choice is to precompute the distance between every pair of buses, which is a table of 250,000 numbers. That needs one search per bus, or $O(R \cdot N)$ time. A query then takes the minimum over the buses at the source and the buses at the target, plus 1.
3. **One-way buses:** A bus is no longer one node, because the stops I can reach depend on where I board. I search over stops instead. When I board bus $i$ at position $p$, I can reach all positions after $p$. For each bus I remember where the scanned end part begins, so a second boarding scans only the new part before it. Every position is scanned at most once, so the time stays $O(N)$. Marking the whole bus as used would be wrong. In `[[3,4,5,6],[5,3]]` from 5 to 4, bus 0 must be boarded a second time.
4. **Fares:** Steps now have different costs, so I use Dijkstra's algorithm with a heap of stops. Fares are not negative, so stops leave the heap in order of cost. The first time I board a bus is then also the cheapest time, and each bus is expanded once. Each entry pushes at most one heap item, so the time is $O(N \log N)$. When all fares are equal and positive, the cheapest trip also uses the fewest buses.
5. **Scale and change:** I would keep the stop-to-buses index as the main data structure. Adding or removing a route touches only the entries of that route. For long trips I would search from both ends and always expand the smaller side. For a whole country I would split the network by region and precompute the bus counts between the hubs that connect regions. A cached answer can become wrong after a route change, so I would tag the cache with a network version. A real trip planner also needs timetables, and then the goal becomes the earliest arrival time.

**Pitfalls:**

- A search over stops that links every pair of stops on a route creates a quadratic number of edges. A search over stops is still linear when each bus is expanded only once, and `buses_to_all_stops` works that way. The source warns against searching over stops, but the real problem is expanding a bus again.
- Keeping only the set of boarded buses gives the right answer, but the time is no longer linear. Every bus then reads the full bus list of a shared stop again. With 500 buses the waste is limited to about $R \cdot N = 5 \cdot 10^7$ steps. Without the limit on routes, 50,000 buses at one hub would cost about $2.5 \cdot 10^9$ steps. A set of seen stops removes this waste.
- The count starts at 1 for the buses at the source. Starting at 0 returns the number of changes, which is one too small.
- The check for equal stops must come first. Otherwise the answer is 1 when a bus serves the stop, and -1 when none does.
- Reading a missing key from a `defaultdict` adds it. I convert the map to a plain `dict` before the search.

**How to say it in the interview:**

1. "I will confirm three points first. Buses loop, equal stops cost 0, and an unreachable target returns -1."
2. "The answer counts buses, so I will make each bus a node. Two buses are neighbors when they share a stop."
3. "I will not compare all pairs of routes. A map from stop to buses gives me the neighbors directly."
4. "I run a breadth-first search from all buses at the source. I mark buses when I add them, and I read each stop's bus list only once."
5. "Every stop entry is read a constant number of times, so time and space are linear in the total number of stops."
6. "I will test the change at stop 7, an unreachable target and equal stops. After that I can return the trip itself or add fares."
