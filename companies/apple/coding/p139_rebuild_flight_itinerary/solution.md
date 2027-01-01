# p139: Solution

The task, the first two examples and the limits come from the source. The variant and the follow-ups are mine. The answer is reused from the pinterest bank (i008).

**Clarifying questions:**

- Is the start fixed at `JFK`? The source says yes.
- Is a valid trip promised? The source says yes. If it were not, should I raise an error or return an empty list?
- Can the same ticket appear twice? The source does not say. I assume yes, and I use each copy.
- Does dictionary order compare joined strings or airport by airport? The two rules agree when all codes have three letters.
- How large can the input be? The source allows 300 tickets, but a much longer chain would break a recursive solution.

**Brute force:** Sort the destinations of each airport, walk from `JFK`, and try the smallest unused ticket first. When the walk gets stuck with tickets left over, undo the last ticket and try the next one. The first complete route is the smallest, because the search tries routes in dictionary order. Let $E$ be the number of tickets, and let $d$ be the largest number of tickets that leave one airport. The search makes at most $d$ choices at each of $E$ steps, so for $d \ge 2$ it explores $O(d^E)$ partial routes.

The exponential cost is real, even when few tickets leave each airport. Here is a family with $d = 3$ that shows it. Airport $C_i$ has a round trip to $X_i$, a round trip to $Y_i$, and one ticket to $C_{i+1}$, with $C_0$ = `JFK`. The search always leaves $C_i$ too early first, and it has five ways to leave. Each extra stage adds 5 tickets and makes the search about 5 times longer. My run made 1,017 recursive calls on 20 tickets and 634,769 calls on 40 tickets. In the interview, say "exponential, at most $d^E$", and explain the reason.

**Optimal approach:** Treat each airport as a node and each ticket as a directed edge. The task is to find an Eulerian path, which is a path that uses every edge once. Hierholzer's algorithm does this in one pass.

1. Check the ticket counts. In a closed trip, every airport has as many departures as arrivals. In an open trip, the start has one extra departure and exactly one other airport has one extra arrival.
2. Sort the tickets in reverse order and group them by departure airport. The smallest destination is then at the end of each list, so `pop()` returns it in $O(1)$.
3. Keep the current walk on a stack. If the airport on top has an unused ticket, take the smallest one and push its destination.
4. If the airport on top has no unused ticket, pop it and append it to the output.
5. Reverse the output at the end. If its length is not $E + 1$, some tickets were unreachable, so raise an error.

The key insight is that an airport is written down only when nothing is left to do there. When the walk first gets stuck, it is at the true last airport of the trip. A smaller choice that leads to a dead end is therefore placed at the end of the route, and no choice has to be undone.

Here is the trace for `JFK→KUL, JFK→NRT, NRT→JFK`:

| Step | Stack | Output so far |
|---|---|---|
| Take `KUL` | JFK, KUL | |
| `KUL` is stuck | JFK | KUL |
| Take `NRT`, then `JFK` | JFK, NRT, JFK | KUL |
| Pop everything | | KUL, JFK, NRT, JFK |

The reversed output is `JFK, NRT, JFK, KUL`.

**Why the result is the smallest route:** We use induction on the number of tickets. Let $s$ be the current airport and let $v$ be its smallest unused destination. We remove the ticket $s \to v$ and look at the tickets that remain. There are two cases.

- **The remaining tickets form one connected piece with $v$, or none remain:** The degree counts still allow a path from $v$ that uses all of them. A route that starts with $s \to v$ exists, and no route can start with a smaller airport. By induction, the algorithm finds the smallest route for the rest.
- **The remaining tickets split into two pieces:** One piece holds $v$ and the end of the trip (it can be the single airport $v$). The other piece holds $s$, and it is a closed loop. Once the traveler goes to $v$, there is no way back to $s$. Every valid route must therefore finish the loop first, then take $s \to v$, and then finish the piece of $v$. The algorithm emits exactly this order after the reversal. By induction, both parts are the smallest possible. The loop part has a fixed length, so joining the two smallest parts gives the smallest whole route.

**Why it is optimal:** The output has $E + 1$ airports, so any solution needs $\Omega(E)$ time. The sorted order adds a stronger bound for solutions that only compare airport names. Take the tickets $JFK \to x_i$ and $x_i \to JFK$ for $n$ different airports $x_i$. Every valid trip is a list of round trips, and the smallest one visits the $x_i$ in sorted order. The function therefore sorts $n$ names, which needs $\Omega(n \log n)$ comparisons. Here $E = 2n$, so the $O(E \log E)$ method matches the bound. With fixed three-letter codes, a radix sort avoids comparisons and brings the time down to $O(E)$.

**Complexity:** The sort takes $O(E \log E)$ time. The walk pushes and pops each airport visit once, so it takes $O(E)$ time. The total is $O(E \log E)$ time and $O(E)$ space. A min-heap per airport has the same bound. These bounds are for $E \ge 1$, and they treat one name comparison as constant work.

**Variants:**

- **The start airport is not given:** Compute departures minus arrivals for each airport. If one airport has an extra departure, the trip must begin there. If all airports are balanced, the trip is closed and can begin at any airport on a ticket, so we pick the smallest one. We then run the base function, which rejects piles that have no valid trip. Finding the origin takes $O(E)$ time, and the whole variant takes $O(E \log E)$.

**Follow-ups:**

1. **Cycles:** The algorithm marks tickets as used and never marks airports as visited, so it can return to an airport as often as needed. Each ticket is removed when it is taken, so the walk makes at most $E$ moves. A greedy walk without backtracking is already wrong on the base problem. On Example 4 it goes to `KUL` and stops with two unused tickets.
2. **Iterative form:** `solution.py` is already iterative. The recursive form below is shorter, and the test suite checks it against the iterative one on 500 random piles that have a valid trip. It skips the checks for bad input. It can recurse once per ticket. Python's default limit is 1000 frames, so the 300 tickets of the source are safe but a chain of several thousand airports raises `RecursionError`. The test suite runs the iterative form on a chain of 50,000 tickets.

```python
def find_itinerary_recursive(tickets, start="JFK"):
    unused = defaultdict(list)
    for origin, destination in sorted(tickets, reverse=True):
        unused[origin].append(destination)
    route = []

    def visit(city):
        while unused[city]:
            visit(unused[city].pop())
        route.append(city)

    visit(start)
    return route[::-1]
```

3. **Backtracking cost:** It is exponential in the worst case, at most $O(d^E)$ partial routes, against $O(E \log E)$ here. Backtracking is often fast on small piles where few tickets leave each airport. That does not make it safe on a bad input.
4. **Why the order is correct:** An airport is appended only after all of its remaining tickets are used. Everything that follows it in the trip is therefore in the output already. The output is the trip written backward, and one reversal fixes it. Appending and reversing once costs $O(E)$, but inserting at the front of a Python list costs $O(E)$ each time.
5. **Finding the origin:** Every middle visit to an airport uses one arrival and one departure. Only the first airport of an open trip can have an extra departure. The answer is forced in an open trip, and it is a tie-break choice in a closed trip.

**Pitfalls:**

- A greedy walk that appends airports as it reaches them fails on Example 4.
- A visited set on airports breaks every route that returns to an airport.
- A set of destinations loses repeated tickets.
- Checking only the output length misses some bad piles. For `JFK→A, JFK→B`, the walk emits three airports for two tickets, but no real trip exists. The degree check catches this.
- Checking only the degrees also misses some bad piles. A separate loop `B→C, C→B` is balanced but unreachable, and the length check catches it.
- `list.pop(0)` and `insert(0, ...)` cost linear time on each call.

**How to say it in the interview:**

1. "I will confirm that the start is `JFK`, that a valid trip exists, and that repeated tickets are possible."
2. "Airports are nodes and tickets are edges, so I need a path that uses every edge once. This is an Eulerian path."
3. "Backtracking works but it can be exponential. A plain greedy walk is wrong, and I can show a dead end with `KUL` and `NRT`."
4. "I will use Hierholzer's algorithm. I take the smallest ticket each time, I write an airport down only when it has no tickets left, and I reverse the result."
5. "I will code it with an explicit stack, so a long route cannot hit the recursion limit. Then I will trace `JFK, BOS, DEN, BOS, LAX` by hand."
6. "It takes $O(E \log E)$ time and $O(E)$ space. If the start is unknown, I pick the airport with one extra departure, or the smallest airport when the trip is a loop."
