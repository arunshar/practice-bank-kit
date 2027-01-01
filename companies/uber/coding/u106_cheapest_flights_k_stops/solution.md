# u106 solution: Cheapest flight route with at most k stops

**Clarifying questions:**

- Does a stop mean a city between the two ends? If so, $k$ stops allow $k + 1$ flights.
- What do I return when `src` equals `dst`, and when no trip fits? The source gives $-1$ for no trip and does not mention equal ends.
- Can prices be zero or negative? The source's limits start at 1.
- Can two flights join the same pair of cities?
- Do you want only the price, or the route as well?

**Brute force:** Start at `src`, follow every flight, and stop each branch after $k + 1$ flights. Keep the lowest total that ends at `dst`. If a city has up to $d$ outgoing flights, the search can follow about $d^{k+1}$ trips. This is correct but exponential in $k$. The tests use it as the reference on small inputs.

**Optimal approach:** Let `best[c]` be the lowest price to reach city $c$ with at most $r$ flights. For $r = 0$, only `src` is reachable, at price 0. To go from $r$ to $r + 1$, look at every flight $(a, b, p)$ once. Reaching $b$ through this flight costs `best[a] + p`. This is Bellman-Ford with a fixed number of rounds.

The key insight is that one round means one more flight. A round must therefore read the old row and write a new row. If it wrote into the same row, a trip could gain two flights in one round and break the stop limit.

After $k + 1$ rounds, `best[dst]` is the answer. Two shortcuts are safe:

- Prices are not negative, so removing a loop from a trip never makes it more expensive. A cheapest trip therefore exists with at most $n - 1$ flights, and I run $R = \min(k + 1, n - 1)$ rounds.
- If a round changes nothing, the next round would read the same row and change nothing either, so I stop.

This trace uses the source's network from `src = 0`:

| Flights allowed | City 0 | City 1 | City 2 | City 3 |
| --- | --- | --- | --- | --- |
| 0 | 0 | none | none | none |
| 1 | 0 | 100 | none | none |
| 2 | 0 | 100 | 200 | 700 |
| 3 | 0 | 100 | 200 | 400 |

With $k = 1$ there are 2 flights, so the answer is 700. With $k = 2$ there are 3 flights, so the answer is 400.

**Correctness:** I use induction on $r$. A cheapest trip to $c$ with at most $r + 1$ flights either uses at most $r$ flights, which the copied row covers, or it has a last flight $(a, c, p)$. In the second case the part before that flight reaches $a$ with at most $r$ flights, and `best[a]` already holds its lowest price.

**Why it is optimal:** Every correct method must read all $E$ flights in the worst case. Suppose that the current answer is more than 1 and one flight was not read. That flight could be a direct one from `src` to `dst` at price 1, and then the answer would be wrong. This proves a lower bound of $\Omega(E)$. For a fixed small $k$ on a network with $E \ge n$, the method matches this bound up to a constant factor. For large $k$, I have no proof that the factor $R$ is needed, so I call this the standard solution and I do not claim that it is the fastest possible one.

**Complexity:** Let $E$ be the number of flights and $R = \min(k + 1, n - 1)$.

| Function | Time | Extra space beyond the input |
| --- | --- | --- |
| `find_cheapest_price` | $O(n + E + R(n + E))$ | $O(n)$ for two rows |
| `find_cheapest_price_repaired` | $O(n + E + RE \log(RE + 2))$ | $O(n + E + RE)$ |
| `find_cheapest_route` | $O(n + E + R(n + E))$ | $O(Rn + E)$ |
| `cheapest_prices_by_stop_limit` | $O(n + E + R(n + E) + K)$ for the largest limit $K$, with $R = \min(K + 1, n)$ | $O(n)$ plus the output |
| `find_cheapest_price_exact_stops` | $O(n + E + (k + 1)(n + E))$ | $O(n)$ |
| `add_flight` | $O(R(n + E))$ at worst, and less when few cities improve | $O(Rn + E)$ for the whole tracker |

The usual short form for the base function is $O(k \cdot E)$ time and $O(n)$ space. The code also keeps a checked copy of the flight list, which adds $O(E)$. Validating in place would remove it. With the source's limits, $n = 100$ and $E = 4{,}950$, the main loop does at most $99 \cdot 4{,}950 = 490{,}050$ flight checks.

**Variants:**

1. **Return the trip:** I fill a table backward from `dst`, where row $r$ holds the lowest price to `dst` with exactly $r$ flights. I choose the lowest price for `src` and the smallest $r$ that reaches it. Then I walk forward and take the smallest next city that keeps the total. The backward table makes this tie rule easy, because each step knows which choices still lead to the best total. A single parent array is risky. A later round can overwrite the parent of a middle city, and the rebuilt trip can then break the stop limit.
2. **Every stop limit at once:** The row after round $i + 1$ already answers the limit $i$. I record `best[dst]` after each round, so one run answers all limits.
3. **Exact number of stops:** The new row starts empty, and the old row is not copied, so shorter trips do not carry over. The $n - 1$ cap must go, because the trip may need a loop to use up its flights.
4. **Flights arrive one at a time:** The tracker keeps one row for each number of flights. A new flight can improve its destination in each row. Any city that improved in one row is then used to update the next row. Cities that did not improve cost nothing.

**Follow-ups:**

1. **Fixing each city once:** Plain Dijkstra fixes the cheapest price of a city and ignores later arrivals. Here a more expensive arrival with fewer flights can be the only one that may continue. In example 4, city 2 is first reached for 110 with two flights, and nothing is left for the last leg. The arrival for 150 with one flight gives the correct 220, while the plain version returns 350.

   The repair is to use the pair (city, flights used) as the state. `find_cheapest_price_repaired` takes trips from a heap in order of price. It skips an arrival when an earlier arrival at the same city used no more flights, because the earlier one was also not more expensive. Each city is then handled at most $R + 1$ times, so the heap receives $O(RE)$ entries in total. It can stop as soon as `dst` leaves the heap. In the worst case it is slower than the base function by the logarithm.
2. **An input that exposes too many stops:** The usual fault is one row of prices that changes while the round reads it. The source's own first example shows it. With $k = 1$ and the flights in the given order, the first round sets city 1 to 100. The same round then sets city 2 to 200 and city 3 to 400. The result is 400, which belongs to a trip with two stops. The correct answer is 700. The smallest case is the two flights `(0, 1, 1)` and `(1, 2, 1)` with $k = 0$, where one list returns 2 and the correct answer is $-1$. The fault depends on the order of the flights, so a test should try both orders.
3. **Less memory:** Two rows of $n$ numbers are enough for the price. I do not know a constant-space method with the same running time. One row works if I first collect the improvements of the round in a list and apply them afterwards, but that list can also hold many entries. The enumeration needs only the current trip, so it uses $O(k)$ memory and exponential time.
4. **Very large $k$:** The cap of $n - 1$ rounds handles it. Without a useful stop limit, this is an ordinary shortest-path problem, and Dijkstra's algorithm with a heap solves it in $O((n + E) \log n)$ time.
5. **Stream of flights:** I use the tracker from variant 4. Adding a flight can only lower prices, so the old rows stay valid as upper limits. Removing a flight or raising a price breaks this, and the simple answer is to recompute. If queries are rare, I store the flights and run the main function for each query.
6. **Several threads:** Inside one round, all reads go to the old row, so the flights can be checked in parallel. I group the flights by destination and give each thread its own cities, so no two threads write the same cell and no lock is needed. A barrier ends each round. The rounds themselves stay in order. In CPython with the global interpreter lock, threads do not speed up this pure Python loop, so I would use processes, native code or a free-threaded build.
7. **Times:** A flight is usable only if it leaves after the previous one lands. The state must then include the arrival time. I would treat each flight as a state, sort flights by departure, and keep for each city the lowest price for each number of flights among arrivals so far. I would ask about the minimum connection time first.
8. **Testing:** I start with the limits 0, 1 and 2 on one small network where the answer changes each time. Then I add no route, equal ends, parallel flights, a loop, a zero price and a line of cities at the exact limit. Finally I compare random small networks with the full enumeration.

**Pitfalls:**

- Writing into the row that the round is reading gives wrong answers, as follow-up 2 shows.
- Running $k$ rounds instead of $k + 1$ mixes up stops and flights.
- A visited set on cities alone drops the arrivals that save flights.
- In Python, a negative city label silently reads from the end of the list, so the code checks labels.
- Returning infinity instead of $-1$ is easy to do by mistake.
- Adding a price to a float infinity raises `OverflowError` in Python when the price is a huge integer. The code skips cities that are not reached yet.
- The $n - 1$ cap relies on prices that are not negative, and it does not hold for the exact variant.

**How to say it in the interview:**

1. "I want to confirm that a stop is a city in between, so $k$ stops means at most $k + 1$ flights."
2. "The brute force follows every trip up to $k + 1$ flights, and that is exponential."
3. "I only need the lowest price to each city for a given number of flights. One pass over all flights extends every trip by one flight."
4. "I read from the old row and write to a new one, so a pass cannot add two flights. I do at most $k + 1$ passes, and never more than $n - 1$."
5. "I will trace your network. Two flights give 700 and three flights give 400, so the answers for one and two stops are 700 and 400."
6. "The time is about $k$ times the number of flights, and the memory is two rows. I would not use plain Dijkstra, because it throws away an arrival that costs more but leaves flights to spare. If you want Dijkstra, I put the number of flights used into the state."

**Practice:** Write the version with two rows and trace both source examples. Then write down a case where a single row gives an answer that breaks the stop limit.
