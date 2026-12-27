# s028: solution

**Clarifying questions:**

- Does a line run in both directions? I assume yes, and the one-way case is variant 4.
- Is the answer 0 when the source equals the destination, even when no line serves that stop? I assume yes.
- Can a stop repeat inside one route, and can a route be empty? The code accepts both.
- How large is the input in total? The number of route-stop pairs drives the cost.
- When several shortest trips exist, is any of them fine? I assume yes.

**Brute force:** Try every ordered choice of distinct routes, from short to long. A choice works when the first route serves the source, the last serves the destination, and neighbors share a stop. With $R$ routes this can examine about $e \cdot R!$ choices. The tests use this method on small inputs.

A second slow method compares every pair of routes to build the full transfer graph. It takes $O(R^2)$ set intersections before the search even starts.

**Optimal approach:** The key insight is that the cost counts buses, so the nodes of the search should be routes. A search over stops that charges one step for each hop to the next stop answers a different question. Example 7 shows it: the direct line passes five hops and costs one bus, while three short lines pass three hops and cost three buses.

1. Return 0 when the source equals the destination.
2. Build a map from each stop to the routes that serve it.
3. Start a breadth-first search (BFS) with every route that serves the source. Each of them costs 1 bus.
4. Take a route from the queue and scan its stops. If the destination is there, return the cost of this route.
5. For each stop that is new, mark it as used and look at its routes. Every route that has no cost yet gets the current cost plus 1 and joins the queue.
6. Return -1 when the queue runs empty.

Step 5 marks a stop on its first scan. All routes through that stop have a cost after that scan, so a second look can add nothing.

**Why it is optimal:** The queue releases routes in order of cost. All routes of cost 1 enter first, and a route of cost $k$ only adds routes of cost $k+1$. By induction, each route gets the length of the shortest chain of routes that starts at the source and ends with it. The first released route that serves the destination therefore has the smallest cost among all routes that serve it.

The running time also matches a lower bound. Take one route that serves the source and does not serve the destination. A correct program must read every entry of it, because any unread entry could be the destination. So $\Omega(N)$ reads are needed, where $N$ is the number of route-stop pairs.

**Complexity:** Let $N$ be the number of route-stop pairs, which is the total length of all routes. Building the map takes $O(N)$ expected time with hashing. Each route is scanned once and each stop's route list is read once, and both sums equal $N$. The total is $O(N)$ expected time and $O(N)$ space.

The careful form that the source asks for uses $E$, the number of route-to-route links. A search that rereads a stop from every route follows all these links and takes $O(N + E)$. If $N/2$ routes share one hub, then $E$ is about $N^2/4$, so the strict worst case of that version is $O(N^2)$. The used-stop set removes this case. State the definition of $N$ first, give $O(N + E)$ with its worst case, and then explain how the used-stop set brings it down to $O(N)$.

**Variants:**

1. **Itinerary:** Keep two maps next to the search. `parent[r]` is the route that led to `r`, and `transfer[r]` is the stop where the passenger boards `r`. When the destination appears, walk back from the last route and reverse the list. The time stays $O(N)$.
2. **Printed itinerary:** Formatting is a separate function, so the search returns data and the text can change on its own. The function also checks that the rides connect.
3. **One source, every stop:** Let the search run to the end and record the cost of each stop when it first appears. The code alternates between stops and routes, rides each route once, and takes $O(N)$.
4. **One-way lines:** The position of boarding now matters, because boarding nearer the front reaches more stops. The search runs over stops and keeps, for each route, the first position that was already scanned. A later boarding scans only the part in front of that position. Each position is scanned at most once, so the time is still $O(N)$. Marking a whole route as used would be wrong here. In `[[1, 2, 5, 6], [6, 1]]` the trip from 5 to 2 boards route 0 twice.

**Follow-ups:**

1. **Print the itinerary:** I store the parent route and the transfer stop when a route first joins the queue. Example 1 prints `take route 0, 10 -> 30, transfer to route 1, 30 -> 50, transfer to route 2, 50 -> 70`.
2. **Why BFS gives the minimum:** Every bus costs exactly 1, so all edges between routes have equal weight. BFS settles all routes of cost $k$ before any route of cost $k+1$. The first route that contains the destination has the lowest cost.
3. **Unreachable destination:** The queue runs empty after the search has covered every route that connects to the source. The count is -1 and the itinerary is `None`. A source on no route gives an empty queue at the start, so it needs no special code.
4. **Source equals destination:** I return 0 before building anything. Without this check, the search would scan a route through the source and return 1.
5. **Returning the rides:** The loop stays the same. The cost map becomes the parent map, one transfer map is added, and the return line calls a small rebuild function. The count is then the number of rides.
6. **Exact cost and worst case:** With $N$ as the number of route-stop pairs, my version takes $O(N)$ because each stop is expanded once. A version that follows every route-to-route link takes $O(N + E)$, and $E$ can reach the order of $N^2$ at a hub.
7. **Fewest stops among the shortest trips:** I compare trips by the pair (buses, stops passed). A state is a position on a route, or a stop on foot. Moving to a neighboring position costs $(0, 1)$, boarding costs $(1, 0)$, and getting off costs $(0, 0)$. Dijkstra's algorithm with pairs compared in order solves it in $O(N \log N)$.
8. **Many questions on one network:** I build the stop-to-routes map once and share it, because it does not depend on the question. If many questions share a source, I run variant 3 once and look up each destination. If the set of sources is small, I cache one table for each source. Storing all pairs takes space that grows with the square of the number of stops, so I would do it only for a small network.
9. **A closed line:** I pass a set of closed routes to the search and skip them when they would join the queue. The shared map does not change. Cached tables can be wrong after the closure, so I drop them.
10. **Fastest trip:** Edges now have different weights, so BFS is no longer correct. I would use Dijkstra's algorithm over the states of question 7 with nonnegative times as weights. If buses follow a timetable, the state also needs the arrival time, and an earliest-arrival search fits better.

**Pitfalls:**

- Counting hops between stops solves a different problem. Explain why routes are the nodes before you write code, so the interviewer can follow.
- Waiting for the interviewer to ask about edge cases loses easy credit. Raise the four cases in examples 2 to 5 yourself.
- Marking only routes as visited leaves the answer correct, but a hub stop is then rescanned from every route through it.
- Missing the equal-stops check returns 1, or -1 when no line serves the stop.
- Setting the parent of a route again on a later visit breaks the itinerary. Set it only when the route first joins the queue.
- Changing the meaning of $N$ in the middle of the complexity answer confuses the interviewer.
- A recursive depth-first search does not give the minimum, and it would also hit Python's recursion limit of 1000 on a long chain. The solution uses loops only.

**Practice plan:** The source suggests writing this search from memory in less than 15 minutes, with the equal-stops check included. Then add the parent and transfer maps and reproduce the itinerary of example 1. Run the four edge cases, and say the complexity answer aloud, starting with the meaning of $N$.

**How to say it in the interview:**

1. "The cost is the number of buses, so my nodes are routes. Two routes are linked when they share a stop."
2. "Before I code, I want to settle the edge cases. Equal stops give 0, and an unreachable destination gives -1. A source on no route also gives -1."
3. "I build a map from stop to routes and run BFS from every route that serves the source."
4. "I mark each stop when I first scan it. With $N$ as the number of route-stop pairs, that gives $O(N)$. Without the mark, a hub makes it $O(N^2)$."
5. "BFS is right because every bus costs 1, so routes leave the queue in order of cost."
6. "For the itinerary I add a parent map and a transfer map, then walk back from the last route. Let me trace the example and get 10 to 30, 30 to 50, and 50 to 70."
