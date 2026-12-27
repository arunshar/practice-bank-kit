# Solution: i008 Reconstruct Itinerary

**Clarifying questions:**

- Is the start city fixed at `JFK`, or do I have to find it? One phone variant removes the fixed start.
- Is a valid trip promised? If not, should I raise an error or return an empty list?
- Can the same ticket appear twice? I assume yes, and I use each copy.
- Does dictionary order compare joined strings or city by city? The two rules agree when all codes have three letters.
- How large can the input be? The standard bound is 300 tickets, but a long chain can still break a recursive solution.

**Brute force:** Sort the destinations of each city, walk from `JFK`, and try the smallest unused ticket first. When the walk gets stuck with tickets left over, undo the last ticket and try the next one. The first complete route is the smallest, because the search tries routes in dictionary order. The search makes at most $d$ choices at each of $E$ steps, so for $d \ge 2$ it explores $O(d^E)$ partial routes, where $E$ is the number of tickets and $d$ is the largest number of tickets that leave one city.

The source writes this bound as $O(E^d)$, and that form is not a valid worst case. For a fixed $d$ it is a polynomial in $E$, but the search can grow exponentially at a fixed $d$. Here is a family with $d = 3$ that shows it. City $C_i$ has a round trip to $X_i$, a round trip to $Y_i$, and one ticket to $C_{i+1}$, with $C_0$ = `JFK`. The search always leaves $C_i$ too early first, and it has five ways to leave. Each extra stage adds 5 tickets and makes the search about 5 times longer. My run made 1,017 recursive calls on 20 tickets and 634,769 calls on 40 tickets. In the interview, say "exponential, at most $d^E$", and explain the reason.

**Optimal approach:** Treat each city as a node and each ticket as a directed edge. The task is to find an Eulerian path, which is a path that uses every edge once. Hierholzer's algorithm does this in one pass.

1. Check the ticket counts. In a closed trip, every city has as many departures as arrivals. In an open trip, the start has one extra departure and exactly one other city has one extra arrival.
2. Sort the tickets in reverse order and group them by departure city. The smallest destination is then at the end of each list, so `pop()` returns it in $O(1)$.
3. Keep the current walk on a stack. If the city on top has an unused ticket, take the smallest one and push its destination.
4. If the city on top has no unused ticket, pop it and append it to the output.
5. Reverse the output at the end. If its length is not $E + 1$, some tickets were unreachable, so raise an error.

The key insight is that a city is written down only when nothing is left to do there. When the walk first gets stuck, it is at the true last city of the trip. A smaller choice that leads to a dead end is therefore placed at the end of the route, and no choice has to be undone.

Here is the trace for `JFK→KUL, JFK→NRT, NRT→JFK`:

| Step | Stack | Output so far |
|---|---|---|
| Take `KUL` | JFK, KUL | |
| `KUL` is stuck | JFK | KUL |
| Take `NRT`, then `JFK` | JFK, NRT, JFK | KUL |
| Pop everything | | KUL, JFK, NRT, JFK |

The reversed output is `JFK, NRT, JFK, KUL`.

**Why the result is the smallest route:** We use induction on the number of tickets. Let $s$ be the current city and let $v$ be its smallest unused destination. We remove the ticket $s \to v$ and look at the tickets that remain. There are two cases.

- **The remaining tickets form one connected piece with $v$, or none remain:** The degree counts still allow a path from $v$ that uses all of them. A route that starts with $s \to v$ exists, and no route can start with a smaller city. By induction, the algorithm finds the smallest route for the rest.
- **The remaining tickets split into two pieces:** One piece holds $v$ and the end of the trip (it can be the single city $v$). The other piece holds $s$, and it is a closed loop. Once the traveler goes to $v$, there is no way back to $s$. Every valid route must therefore finish the loop first, then take $s \to v$, and then finish the piece of $v$. The algorithm emits exactly this order after the reversal. By induction, both parts are the smallest possible. The loop part has a fixed length, so joining the two smallest parts gives the smallest whole route.

**Why it is optimal:** The output has $E + 1$ cities, so any solution needs $\Omega(E)$ time. The sorted order adds a stronger bound for solutions that only compare city names. Take the tickets $JFK \to x_i$ and $x_i \to JFK$ for $n$ different cities $x_i$. Every valid trip is a list of round trips, and the smallest one visits the $x_i$ in sorted order. The function therefore sorts $n$ names, which needs $\Omega(n \log n)$ comparisons. Here $E = 2n$, so the $O(E \log E)$ method matches the bound. With fixed three-letter codes, a radix sort avoids comparisons and brings the time down to $O(E)$.

**Complexity:** The time is $O(E \log E)$ for the sort, because the walk itself pushes and pops each city visit once. The space is $O(E)$. A min-heap per city has the same bound. The source writes it as $O((V + E) \log E)$, and this is the same bound here because every city other than the start appears on a ticket, so $V \le 2E + 1$. These bounds treat one name comparison as constant work.

**Variants:**

- **The start city is not given:** Compute departures minus arrivals for each city. If one city has an extra departure, the trip must begin there. If all cities are balanced, the trip is closed and can begin at any city on a ticket, so we pick the smallest one. We then run the base function, which rejects piles that have no valid trip. Finding the origin takes $O(E)$ time, and the whole variant takes $O(E \log E)$.

**Follow-ups:**

1. **Cycles:** The algorithm marks tickets as used and never marks cities as visited, so it can return to a city as often as needed. Each ticket is removed when it is taken, so the walk ends after $E$ moves. A greedy walk without backtracking is already wrong on the base problem. On Example 4 it goes to `KUL` and stops with two unused tickets.
2. **Iterative form:** `solution.py` is already iterative. The recursive form below is shorter, and the test suite checks it against the iterative one on 500 random piles that have a valid trip. It skips the checks for bad input. It can recurse once per ticket. Python's default limit is 1000 frames, so 300 tickets are safe but a chain of several thousand cities raises `RecursionError`. The test suite runs the iterative form on a chain of 50,000 tickets.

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

3. **Backtracking cost:** It is exponential in the worst case, at most $O(d^E)$ partial routes, against $O(E \log E)$ here. Backtracking often passes the public tests because they are small and most cities have few tickets. That does not make it safe on a bad input.
4. **Why the order is correct:** A city is appended after all of its remaining tickets are used, so everything that follows it in the trip is already in the output. The output is the trip written backward, and one reversal fixes it. Appending and reversing once costs $O(E)$, but inserting at the front of a Python list costs $O(E)$ each time.
5. **Finding the origin:** Every middle visit to a city uses one arrival and one departure. Only the first city of an open trip can have an extra departure. The answer is forced in an open trip, and it is a tie-break choice in a closed trip.

**Pitfalls:**

- A greedy walk that appends cities as it reaches them fails on Example 4.
- A visited set on cities breaks every route that returns to a city.
- A set of destinations loses repeated tickets.
- Checking only the output length misses some bad piles. For `JFK→A, JFK→B`, the walk emits three cities for two tickets, but no real trip exists. The degree check catches this.
- Checking only the degrees also misses some bad piles. A separate loop `B→C, C→B` is balanced but unreachable, and the length check catches it.
- `list.pop(0)` and `insert(0, ...)` cost linear time on each call.

**How to say it in the interview:**

1. "I will confirm that the start is `JFK`, that a valid trip exists, and that repeated tickets are possible."
2. "Cities are nodes and tickets are edges, so I need a path that uses every edge once. This is an Eulerian path."
3. "Backtracking works but it can be exponential. A plain greedy walk is wrong, and I can show a dead end with `KUL` and `NRT`."
4. "I will use Hierholzer's algorithm. I take the smallest ticket each time, I write a city down only when it has no tickets left, and I reverse the result."
5. "I will code it with an explicit stack, so a long route cannot hit the recursion limit. Then I will trace `JFK, A, B, A, C` by hand."
6. "It takes $O(E \log E)$ time and $O(E)$ space. If the start is unknown, I pick the city with one extra departure, or the smallest city when the trip is a loop."
