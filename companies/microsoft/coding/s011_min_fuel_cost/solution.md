# Solution for s011

**Clarifying questions:**

- How many cities, roads and distinct prices can there be? This decides whether a search over city and price pairs fits the time limit.
- Does the car start with an empty tank? I assume that it does.
- Can weights or prices be 0 or negative? I assume 0 or more.
- May the route visit a city twice? I assume that it may, and Example 3 needs it.
- Can there be parallel roads or roads from a city to itself? I accept both.
- Can the answer exceed 32 bits? I assume that it can. Python integers handle this, and Java needs `long`.

**Brute force:** Any plan is a list of purchase cities. First compute the least fuel between every pair of cities with Floyd-Warshall in $O(V^3)$ time. Then try every ordered list of distinct purchase cities between $A$ and $B$. Each leg costs the price at its left end times the fuel to the next stop. There are $O(V!)$ lists, so this works only for a handful of cities. The tests use it as the reference answer.

**Optimal approach:** The key insight is that a unit of fuel should come from the cheapest city seen so far. The tank has no limit, so you could have bought that unit when you were there. For a fixed route, the cost of a road with weight $w$ is therefore $w \cdot p$, where $p$ is the lowest price seen up to the start of that road.

The past matters only through $p$, so the state is the pair (city, $p$).

- The start is $(A, \text{arr}[A])$ with cost 0.
- A road from $u$ to $v$ with weight $w$ leads from $(u, p)$ to $(v, \min(p, \text{arr}[v]))$ and adds $w \cdot p$.
- Every added cost is 0 or more, so Dijkstra's algorithm works on these states.

Two rules make it fast in practice.

1. **Dominance:** States leave the heap in order of cost. If a city was already expanded with a price of $p$ or lower, a later state with price $p$ is no cheaper and no better for the future. Skip it. One number per city, `lowest[city]`, is enough for this check.
2. **Early stop:** Return the cost when the first state at $B$ leaves the heap.

I timed this on a random graph with 2,000 cities, 6,000 roads and up to 2,000 distinct prices. A search with a best-cost table for each (city, price) pair, but without the two rules, took 7.4 seconds, and `get_min_cost` took about 0.01 seconds. Both gave the same answer. That is one graph on one laptop, so treat it as an illustration. The reported timeout may have had another cause.

**Why it is optimal:** This is an argument that the answer is correct.

- *No plan beats the state cost.* Take any route. The fuel burned on a road was bought in some city visited before that road, so each unit cost at least $p$. The state cost is thus a lower bound for the route, and buying each unit at the cheapest city seen reaches that bound.
- *Dominance loses nothing.* Suppose states $(u, p_1)$ with cost $c_1$ and $(u, p_2)$ with cost $c_2$ satisfy $c_1 \le c_2$ and $p_1 \le p_2$. Follow the same roads from both. The lowest price in the first trip stays at or below the one in the second trip at every step. The first trip therefore never costs more.
- *The first arrival is the best.* The heap gives costs in increasing order, and no road lowers the cost.

Every solution must read the input in the worst case, which takes $\Omega(V + E)$ time. I do not claim that the bound below is the best one possible.

**Complexity:** Let $P \le V$ be the number of distinct prices.

- **Time:** Each city is expanded at most $P$ times, because its price must fall each time. That gives at most $2EP$ pushes, so the time is $O(EP \log V)$ on a graph with no parallel roads. The general form is $O(EP \log(EP))$.
- **Space:** The heap can hold $O(EP)$ entries, plus $O(V + E)$ for the graph. A table of best costs per (city, price) pair would skip some duplicate entries.

**Variants:**

1. **Text input:** `solve_text` checks the count of numbers and then calls the same function. It compares each character with the ten ASCII digits, because `str.isdigit` and `int` also accept other digits.
2. **Show the trip:** `get_trip_plan` stores each expanded state with the index of its parent. It walks the links back from $B$ to get the route. Then it walks forward and starts a new purchase whenever a strictly cheaper city appears.
3. **Low memory:** `get_min_cost_lean` keeps one label per city. The label is the least money that brings you to the city with an empty tank, when that city is the next place to buy.
   - Take the unfinished city with the lowest label. Run a fuel-distance Dijkstra from it, and pay its own price for every unit.
   - Do not go past a strictly cheaper city or past $B$. An optimal plan switches to the cheaper fuel there, so arriving empty is best.
   - Keep the unfinished cities in a plain set and scan it for the lowest label. A heap with outdated entries can grow to $O(V^2)$ here, because each inner search can improve the labels of many cities.
   - Each city starts at most one inner search. The scans cost $O(V)$ each, which the inner searches outweigh on a connected graph. The time is $O(V \cdot E \log V)$ on a connected graph with no parallel roads, and the space is $O(V + E)$.
4. **Limited tank:** The cheapest price seen is no longer enough, because the tank may have been too small to carry that fuel. The state becomes (city, fuel in the tank). Buying one unit costs the local price, and driving costs nothing but uses fuel. With capacity $C$ there are $V(C+1)$ states and at most $VC + 2E(C+1)$ moves. Whole units are enough because the weights and the capacity are whole numbers.

**Follow-ups:**

1. **Why one cost per city is not enough:** In Example 2, city 2 can be reached with cost 5 and price 5, or with cost 6 and price 1. City-only Dijkstra keeps the first and pays 55 in total. The second pays only 16. The same flaw affects a version that stores one (cost, price) pair per city and overwrites it. Such a version can still pass the source example, so that example does not expose the bug.
2. **Where the time comes from:** There are at most $V \cdot P$ states. Each city repeats its roads once per price, so the total number of moves is at most $2EP$. Each move may push onto a heap, which adds the log factor.
3. **Correct but too slow:** I would check these points in order.
   - The search stops at the first state of $B$.
   - Dominated states are skipped, and exact duplicates are not the only ones skipped.
   - The graph uses neighbor lists and not a matrix.
   - The heap is not searched or rebuilt inside the loop.
   - In Java, the comparator uses `Long.compare` and does not subtract.
4. **One-way roads:** Add each road to one neighbor list only. The argument never uses the return direction.
5. **Fuel at the start:** The free fuel $F$ should be used first, because using it early never costs more. Add the remaining free fuel to the state, or find the cities that are reachable within $F$. For each such city, the state also needs the free fuel left and the cheapest price seen while driving for free. The simple pair (city, price) is no longer enough until the free fuel is gone.
6. **Many questions on one map:** Precompute the fuel distance $d(u, v)$ for all pairs. Then build a graph where the edge from $u$ to $v$ costs $\text{arr}[u] \cdot d(u, v)$. One Dijkstra per start city on that graph answers every goal, in $O(V^2)$ time per start with an array. This needs $O(V^2)$ memory, so for a large map I would cache results by start city.
7. **Overflow:** The answer is at most $\text{arr}[A]$ times the least fuel distance from $A$ to $B$. That distance is at most $(V-1) \cdot w_{max}$. With $V = 10^5$ and both limits at $10^9$, the bound is about $10^{23}$, which does not fit in 64 bits. I would check the real limits before choosing the type.

**Pitfalls:**

- Pay for a road with the price before you arrive. Using the price of the next city charges for fuel that you could not have bought yet.
- Do not mark a city as visited after its first expansion. A later state can carry a lower price.
- Do not limit the search to simple paths. In Example 3, the best route goes to city 2 and comes back.
- The price at $B$ never matters.
- City labels start at 1 and the price list starts at index 0. In Python, a label of 0 reads the last price without an error, so the code checks the labels.
- Do not start an entire search for every city without the stop at cheaper cities, because it repeats work.

**How to say it in the interview:**

1. "I first want the limits on cities, roads and prices, and I want to confirm that the tank starts empty."
2. "The tank has no limit, so on any route each unit comes from the cheapest city seen so far."
3. "City alone is not a full state, because a dearer arrival can carry a lower price. I will use city plus cheapest price."
4. "Every road adds weight times that price, which is never negative, so I can run Dijkstra on these pairs."
5. "I skip a state when its city was already expanded with an equal or lower price, and I stop at the first state for the goal."
6. "I will test the sample, the same start and goal, an unreachable goal, and a detour that visits a city twice. The time is $O(EP \log V)$."
