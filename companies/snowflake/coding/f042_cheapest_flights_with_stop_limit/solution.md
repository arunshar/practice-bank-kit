# f042: Solution

The source gives only a title and a one-line summary. Its listing tags name a graph, shortest paths, Bellman-Ford and breadth-first search. The guide says that the interviewer modified the problem, without saying how. Ask about the change first, and expect to write your own tests.

**Clarifying questions:**

- Does a stop mean a city between the two ends? If so, $k$ stops allow $k + 1$ flights.
- What do I return when `src` equals `dst`, and when no trip fits?
- Can prices be zero or negative? I assume that they are not negative.
- Can two flights join the same pair of cities?
- Do you want only the price, or the route as well?
- How is this version different from the well-known one?

**Brute force:** Start at `src`, follow every flight, and stop each branch after $k + 1$ flights. Keep the lowest total that ends at `dst`. If a city has up to $d$ outgoing flights, the search can follow about $d^{k+1}$ trips. This is correct but exponential in $k$. The tests use it as the reference on small inputs.

**Optimal approach:** Let `best[c]` be the lowest price to reach city $c$ with at most $r$ flights. For $r = 0$, only `src` is reachable, at price 0. To go from $r$ to $r + 1$, look at every flight $(a, b, p)$ once. Reaching $b$ through this flight costs `best[a] + p`. This is Bellman-Ford with a fixed number of rounds.

The key insight is that one round means one more flight. A round must therefore read the old row and write a new row. If it wrote into the same row, a trip could gain two flights in one round and break the stop limit.

After $k + 1$ rounds, `best[dst]` is the answer. Two shortcuts are safe:

- Prices are not negative, so removing a loop from a trip never makes it more expensive. A cheapest trip therefore exists with at most $n - 1$ flights, and I run $R = \min(k + 1, n - 1)$ rounds.
- If a round changes nothing, the next round would read the same row and change nothing either, so I stop.

**Correctness:** I use induction on $r$. A cheapest trip to $c$ with at most $r + 1$ flights either uses at most $r$ flights, which the copied row covers, or it has a last flight $(a, c, p)$. In the second case the part before that flight reaches $a$ with at most $r$ flights, and `best[a]` already holds its lowest price.

**Why it is optimal:** Every correct method must read all $E$ flights in the worst case. Suppose that the current answer is positive and one flight was not read. That flight could be a direct one from `src` to `dst` at price 0, and then the answer would be wrong. This proves a lower bound of $\Omega(E)$. For a fixed small $k$ on a network with $E \ge n$, the method matches this bound up to a constant factor. For large $k$, I have no proof that the factor $R$ is needed, so I call this the standard solution and I do not claim that it is the fastest possible one.

**Complexity:** Let $E$ be the number of flights and $R = \min(k + 1, n - 1)$.

| Function | Time | Extra space beyond the input |
| --- | --- | --- |
| `find_cheapest_price` | $O(n + E + R(n + E))$ | $O(n)$ for two rows |
| `find_cheapest_route` | $O(n + E + R(n + E))$ | $O(Rn + E)$ |
| `cheapest_prices_by_stop_limit` | $O(n + E + R(n + E) + K)$ for the largest limit $K$, with $R = \min(K + 1, n)$ | $O(n)$ plus the output |
| `find_cheapest_price_exact_stops` | $O(E + (k + 1)(n + E))$ | $O(n)$ |
| `add_flight` | $O(R(n + E))$ at worst, and less when few cities improve | $O(Rn + E)$ for the whole tracker |

The code also keeps a checked copy of the flight list, which adds $O(E)$. Validating in place would remove it. With $n = 100$ and all 9,900 flights, the main loop does at most $99 \cdot 9900 \approx 980{,}000$ flight checks.

**Variants:**

1. **Return the trip:** I fill a table backward from `dst`, where row $r$ holds the lowest price to `dst` with exactly $r$ flights. I choose the lowest price for `src` and the smallest $r$ that reaches it. Then I walk forward and take the smallest next city that keeps the total. The backward table makes this tie rule easy, because each step knows which choices still lead to the best total. A single parent array is risky. A later round can overwrite the parent of a middle city, and the rebuilt trip can then break the stop limit.
2. **Every stop limit at once:** The row after round $i + 1$ already answers the limit $i$. I record `best[dst]` after each round, so one run answers all limits.
3. **Exact number of stops:** The new row starts empty instead of as a copy, so shorter trips do not carry over. The $n - 1$ cap must go, because the trip may need a loop to use up its flights.
4. **Flights arrive one at a time:** The tracker keeps one row for each number of flights. A new flight can improve its destination in each row. Any city that improved in one row is then used to update the next row. Cities that did not improve cost nothing.

**Follow-ups:**

1. **Stream of flights:** I use the tracker from variant 4. Adding a flight can only lower prices, so the old rows stay valid as upper limits. Removing a flight or raising a price breaks this, and the simple answer is to recompute. If queries are rare, I store the flights and run the main function for each query.
2. **Several threads:** Inside one round, all reads go to the old row, so the flights can be checked in parallel. I group the flights by destination and give each thread its own cities, so no two threads write the same cell and no lock is needed. A barrier ends each round. The rounds themselves stay in order. In CPython with the global interpreter lock, threads do not speed up this pure Python loop, so I would use processes, native code or a free-threaded build.
3. **Less memory:** Two rows of $n$ numbers are enough for the price. I do not know a constant-space method with the same running time. One row alone fails because of the double-step problem. One row works if I first collect the improvements of the round in a list and apply them afterwards, but that list can also hold up to $n$ entries. The enumeration needs only the current trip, so it uses $O(k)$ memory and exponential time.
4. **Very large $k$:** The cap of $n - 1$ rounds handles it. Without a useful stop limit, this is an ordinary shortest-path problem, and Dijkstra's algorithm with a heap solves it in $O((n + E) \log n)$ time.
5. **Fixing each city once:** Plain Dijkstra fixes the cheapest price of a city and ignores later arrivals. Here a more expensive arrival with fewer flights can be the useful one. In example 2, city 2 is first reached for 110 with two flights, and nothing is left for the last leg. The arrival for 150 with one flight gives the correct 220, while the plain version returns 350. The repair is to use the pair (city, flights used) as the state. That version takes $O(RE \log(RE))$ time in the worst case, and it can stop early when `dst` leaves the heap.
6. **Times:** A flight is usable only if it leaves after the previous one lands. The state must then include the arrival time. I would treat each flight as a state, sort flights by departure, and keep for each city the lowest price for each number of flights among arrivals so far. I would ask about the minimum connection time first.
7. **Testing:** I start with the limits 0, 1 and 2 on one small network where the answer changes each time. Then I add no route, equal ends, parallel flights, a loop, a zero price and a line of cities at the exact limit. Finally I compare random small networks with the full enumeration.

**Pitfalls:**

- Writing into the row that the round is reading gives wrong answers. With the flight order of the examples, it returns 180 for example 1, but the right answer is $-1$.
- Running $k$ rounds instead of $k + 1$ mixes up stops and flights.
- A visited set on cities alone drops the arrivals that save flights.
- In Python, a negative city label silently reads from the end of the list, so the code checks labels.
- Returning infinity instead of $-1$ is easy to forget.
- Adding a price to a float infinity raises `OverflowError` in Python when the price is a huge integer. The code skips cities that are not reached yet.
- The $n - 1$ cap relies on prices that are not negative, and it does not hold for the exact variant.

**How to say it in the interview:**

1. "I want to confirm that a stop is a city in between, so $k$ stops means at most $k + 1$ flights. Is anything else different from the usual version?"
2. "The brute force follows every trip up to $k + 1$ flights, and that is exponential."
3. "I only need the lowest price to each city for a given number of flights. One pass over all flights extends every trip by one flight."
4. "I read from the old row and write to a new one, so a pass cannot add two flights. I do at most $k + 1$ passes, and never more than $n - 1$."
5. "I will write it, and then test the limits 0, 1 and 2 on a small network where all three answers differ."
6. "The time is about $k$ times the number of flights, and the memory is two rows. If you want the route, the exact stop count or a stream of flights, I can extend the same table."
