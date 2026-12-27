# Solution for j048: Cheapest flights within K stops

The source gives a title and the keywords graph, dynamic programming and Dijkstra. This answer covers both methods. `find_cheapest_price` uses dynamic programming, and `cheapest_price_by_code` uses the Dijkstra version.

**Clarifying questions:**

- Does `k` count the airports in between, so that `k` stops means `k + 1` flights?
- Are flights one-way, and can two airports have several flights between them?
- Can a price be zero or negative?
- What do I return when there is no route, and when the start equals the goal?
- Do you want only the price, or also the route?
- How large are `n`, the number of flights and `k`?

**Brute force:** Follow every route of at most $K+1$ flights and keep the cheapest one that ends at the goal. If each airport has up to $d \ge 2$ departures, there are $O(d^{K+1})$ routes, so this is exponential in $K$.

**Optimal approach:** The price alone is not enough to compare two ways of reaching an airport. A cheap way may have used up the flights that are needed later. The key insight is to include the number of flights in the state.

Let $P_r[a]$ be the lowest price to reach airport $a$ with at most $r$ flights. At the start, $P_0[\text{src}] = 0$ and every other entry is infinite. A route with at most $r$ flights either has at most $r-1$ flights already, or it ends with one flight $(u, a, w)$:

$$P_r[a] = \min\left(P_{r-1}[a],\ \min_{(u,a,w)} P_{r-1}[u] + w\right).$$

One round scans every flight once. After $K+1$ rounds, $P_{K+1}[\text{dst}]$ is the answer. This is the Bellman–Ford algorithm stopped after a fixed number of rounds. Only the previous row is needed, so two lists are enough.

The rounds stop early in two cases. Prices are not negative, so removing a cycle never raises the price, and a cheapest route needs at most $n-1$ flights. Also, once a round changes nothing, no later round can change anything.

**Why it is optimal:** Correctness follows by induction on $r$. Remove the last flight from a cheapest route to $a$ with at most $r$ flights. The rest is a route to $u$ with at most $r-1$ flights, and it costs at least $P_{r-1}[u]$. The recurrence tries every last flight, so it reaches the minimum. Every value it produces also belongs to a real route.

For the running time, every correct algorithm must read a number of flights that is linear in $E$ in the worst case. Take $K=1$ and many routes of the form src, $m$, dst, where every price is 1. The answer is 2, but changing any one unread price to 0 would make it 1. The method therefore matches this $\Omega(E)$ bound when $K$ is a constant and $E \ge n$. I do not claim that the factor $K$ is necessary for large $K$.

**Complexity:** $E$ is the number of flights and $R = \min(K+1, n-1)$.

| Function | Time | Extra space |
| --- | --- | --- |
| `find_cheapest_price` | $O(R(n+E))$ | $O(n)$ |
| `cheapest_route` | $O(R(n+E))$ | $O(Rn + E)$ |
| `prices_by_stop_limit` | $O(R(n+E) + K)$ | $O(n + K)$ |
| `price_with_exact_stops` | $O(K(n+E))$ | $O(n)$ |
| `cheapest_price_by_code` | $O(n + RE \log(RE))$ | $O(n + RE)$ |

Here $K$ is the largest limit in the third row and the exact count, plus one, in the fourth row. Input checks add $O(E)$ time and space.

**Variants:**

1. **Return the route:** Compute the table backward from the goal, so entry $(r, a)$ is the lowest price from $a$ to the goal with at most $r$ flights. Find the smallest $r$ that reaches the best total. Then walk forward from the start and take the smallest next airport that keeps the total. This gives the fewest flights first and the smallest airport list second. The total is matched exactly because prices are integers.
2. **Price for every limit:** The value after round $k+1$ is the answer for the limit $k$. One run gives the whole list, and the last value repeats once a round changes nothing.
3. **Exact number of stops:** Start each round from a blank row, because keeping the old value means taking no flight. The cap of $n-1$ rounds no longer holds, since cycles are now useful. For a very large count, repeated squaring of a min-plus matrix takes $O(n^3 \log K)$ time.
4. **Airport codes:** Build a dictionary of departures. The code runs Dijkstra on pairs of airport and flights used, and it stops when the goal leaves the heap. It never scans flights from airports it does not reach.

**Follow-ups:**

1. **Can Dijkstra run unchanged?** It cannot, because it settles each airport once at its lowest price. In Example 2 with `k = 1`, it settles airport 1 at price 2 with two flights and drops the arrival at price 5 with one flight. No flight is left to reach the goal, so it returns -1, and the right answer is 6. The fix is to expand an airport again when it is reached with fewer flights. Skipping is safe when an earlier visit used no more flights, because the heap order means that it also cost no more.
2. **What happens when `k` is one billion?** The loop runs at most $n-1$ rounds. At that point the limit has no effect, so plain Dijkstra would also be correct and usually faster.
3. **What do you store for many users?** One run from a start airport fills $P_r[a]$ for every goal and limit. Keep the whole table of $O(Rn)$ numbers for that start, and each question becomes one lookup. Clear the table when a price changes, or attach a version number to it.
4. **Does a negative price work?** The round-by-round method still works if I remove the $n-1$ cap, because the limit itself bounds the number of flights. The cheapest route may then use a cycle more than once, so I would ask whether the coupon can be used twice. A single-use coupon needs a used or unused flag in the state. The Dijkstra version is no longer valid, because a later step can lower the price.
5. **How do times change it?** An airport alone no longer describes the state, because the arrival time decides which flights can follow. Make each flight a state. Flight $f$ can follow flight $e$ when $f$ leaves from the airport where $e$ lands, at least 45 minutes later. Let $C_r[f]$ be the lowest price of a trip that ends with flight $f$ and has at most $r$ flights. At each airport, sort arrivals and departures by time and keep a running minimum over the arrivals that are early enough. Each round is then linear after one sort. Store times in UTC.
6. **How would you test it?** Compare small random networks with a full list of routes. Use small prices to create ties. Add shuffled flight order, repeated flights, zero prices, a limit that is exactly enough, a limit that is one too small, and bad airport numbers.

**Pitfalls:**

- Updating one list in place lets a round use two flights in a row. In Example 1 with `k = 0`, that returns 300, and the right answer is 500. Some flight orders hide this bug.
- Running `k` rounds is an off-by-one error, because `k` stops means `k + 1` flights.
- Marking an airport as finished on its first visit breaks the Dijkstra version, as Follow-up 1 shows.
- Parent pointers stored once per airport can be overwritten by a later round, and the rebuilt route may then break the limit. Keep the rows of the table instead.
- A negative airport number reads from the end of a Python list without an error, so check every label.
- A depth-first search with memoization can go $n$ levels deep, and Python's default recursion limit is 1,000. The code here uses loops.

**How to say it in the interview:**

1. "I will confirm that `k` stops means `k + 1` flights, that flights are one-way, and that no route returns -1."
2. "The price alone is not a complete state, because a cheap arrival may have used too many flights. I will track the number of flights too."
3. "I keep the lowest price to every airport with at most `r` flights. Each round scans all flights once and allows one more flight."
4. "I read from the old list and write to a copy, so one round cannot chain two flights. After `k + 1` rounds I read the goal."
5. "This takes $O(K(n+E))$ time and $O(n)$ space. I cap the rounds at `n - 1` and stop when nothing changes."
6. "I will test a direct flight that costs more, a limit that is one too small, and an unreachable goal. Then I can return the route or show the Dijkstra version."
