# l051: Solution

**Clarifying questions:**

- Do you need the answer for one landing location or for every location?
- Do all routes have the same length, and can each one be used in both directions?
- What should I return when no supply can be reached? I will use `-1`.
- Can the parachute land on a supply? The answer is then 0.
- May I use the assistant for the algorithm, or only for the code? Does the same rule hold for the later parts?

**Brute force:** Run one breadth-first search (BFS) from every location and stop at the first supply. BFS visits locations in order of distance, so the first supply it meets is a closest one. Each search costs up to $O(n + m)$, so the total is $O(n(n + m))$. One search per supply, with the minimum kept for each location, costs $O(k(n + m))$. With $n = 2 \cdot 10^5$, $m = 4 \cdot 10^5$ and $k$ close to $n$, both need about $10^{11}$ steps.

**Optimal approach:** Search from the supplies toward the locations, and start from all the supplies at once.

1. Build a list of neighbours for each location.
2. Set every distance to `-1`, which also means "not visited yet".
3. Give every supply the distance 0 and put all of them in a first-in, first-out queue.
4. Take a location from the queue. Give each unvisited neighbour the current distance plus 1, and add that neighbour to the queue.
5. Stop when the queue is empty. Locations that were never visited keep `-1`.

The key insight is an imaginary extra location that is joined to every supply. The distance from it to a location is exactly 1 more than the distance from that location to its closest supply. A search from this one extra location therefore answers the whole question. Starting with all supplies in the queue is the same search after its first step.

The first visit gives the right distance because the queue holds distances in non-decreasing order. The queue starts with only zeros. Taking out a location at distance $d$ adds only entries at $d + 1$, so the queue never holds more than two different values, and the smaller ones come first.

For one landing, `landing_distance` searches outward from the landing and returns when a supply leaves the queue.

**Why it is optimal:** The answer has $n$ numbers, so writing it takes $\Omega(n)$ time. Reading the routes cannot be skipped in the worst case either. Take $n \ge 2$, and suppose the only supply is an isolated location 0 while all $m$ routes join other locations. This is possible when $m \le \binom{n-1}{2}$. Every other answer is `-1`. If an algorithm skips one route, that route could have been $(0, x)$, and the answer for $x$ would then be 1. The algorithm cannot tell the two inputs apart, so it is wrong on one of them. For every such $m$, the worst case needs $\Omega(n + m)$ time, and the search matches that bound.

**Complexity:** The time is $O(n + m)$, because each location enters the queue at most once and each route is looked at twice. The space is $O(n + m)$ for the neighbour lists, plus $O(n)$ for the distances and the queue.

**Source example:** The expected output `1 0 1 2 1 0` is correct. Location 3 is two steps from both supplies.

**Variants:**

**Variant 1, critical routes (my practice version):** The reported question is unknown apart from the hint that the graph becomes a tree. The task here uses one common way to do that.

1. A route is a bridge when removing it splits its connected part. A route is critical for some pair exactly when it is a bridge.
2. Run one depth-first search. For each location, keep the lowest visit number that its subtree can reach without the route to its parent. The parent route is a bridge when the subtree reaches nothing above itself.
3. Merge all locations that are joined without bridges into one group. The groups and the bridges form a tree, or one tree for each connected part. A cycle of groups would give each bridge on it a second way around, so no such cycle exists.
4. The critical routes between $a$ and $b$ are the tree edges between their groups. If $c$ is the lowest common ancestor of the two groups, the count is $depth(a) + depth(b) - 2 \cdot depth(c)$.
5. Find $c$ with a table of jumps of length $1, 2, 4, \dots$ up the tree.

The cost is $O(n + m + n \log n)$ to prepare and $O(\log n)$ per query. The brute force removes each route and checks each pair again, which costs $O(m(n + m))$ per query. The code compares route numbers and not parent labels, so a second copy of a route counts as a backup. The depth-first search uses its own stack, because a chain of locations would pass Python's recursion limit.

Other tasks can also turn a graph into a tree. A shortest-path tree keeps one route per location toward the supplies. A maximum spanning tree answers which way has the strongest weakest route. If the interviewer gives only a vague prompt, ask what must be preserved: the distances, the connections or the strongest way.

**Follow-ups:**

1. **No AI for the second question:** Ask at the start which parts allow the assistant, and ask again before each part. State the algorithm, the reason it works and the complexity yourself before you write any prompt, even when AI is allowed. The interviewer then sees that the design is yours, and the switch costs you little. After the switch, go back to a small example on paper. Say what property you need to keep, name the brute force, and then improve it. Ask for a hint before you ask for the assistant. In the report, the candidate asked to use AI again and expected a poor evaluation.
2. **Which supply, and which way:** `supply_directions` runs the same search and then goes through the locations in visit order. Each location looks at its neighbours that are one step closer. It takes the smallest pair (supply, neighbour). Every closest supply of a location is also a closest supply of some closer neighbour, so the smallest label is passed along correctly. The cost stays $O(n + m)$. Following the next stops from any location leads to its supply along a shortest way.
3. **Routes with lengths:** The queue order breaks, because a way with more routes can be shorter. Use Dijkstra's algorithm with every supply in the heap at distance 0. The cost is $O((n + m) \log n)$ in total. Lengths must not be negative. If the lengths are only 0 and 1, a double-ended queue brings the cost back to $O(n + m)$.
4. **One landing or many:** For one landing, search outward from it and stop early. This touches only the area around the landing once the neighbour lists exist. For many landings on a fixed map, prepare the full list once and answer each landing in $O(1)$.
5. **One-way routes:** The parachutist travels from the location to the supply. The search from the supplies goes the other way, so it must follow each route backward. Build the neighbour lists with `v` pointing to `u` for a route from `u` to `v`. The search from a single landing follows the routes forward.
6. **New supplies arrive:** Set the new supply to 0 and search from it, but continue only through locations whose distance gets smaller. One update costs at most $O(n + m)$, and it often touches a small area. A supply that runs out is harder, because distances grow. Keep the closest supply of each location, as in follow-up 2. Reset the locations whose recorded supply was the lost one, and fill them again from the border with the other locations. The border locations have different distances, so process them from the smallest distance up, for example with a heap. A full recomputation is simpler and is fine when removals are rare.
7. **A huge map:** Split the locations across machines and run the search in rounds. In each round, a machine expands its part of the frontier and sends the new locations to their owners. The number of rounds is the largest finite distance plus 1, so a map with long chains is slow. For a real road map, split by area to keep most messages local.

**Pitfalls:**

- Searching from each supply in turn is correct but too slow when there are many supplies.
- Mark a location when it enters the queue. Marking it when it leaves lets the same location enter many times.
- A negative label reads from the end of a Python list without an error, so check every label.
- Add each route to both neighbour lists.
- The second input line can hold any number of labels, so read the text as one stream of values. Check that the count matches.
- Do not use recursion on a graph of this size.
- An assistant may answer with one search per location or with recursion. Check for both when you review its code.

**How to say it in the interview:**

1. "I will restate this without the story. It is an undirected graph with routes of length 1, and I need the distance from a location to the closest marked location, or -1."
2. "For one landing I would search outward level by level and stop at the first supply. Doing that for every location costs $n$ searches, which is too slow for $2 \cdot 10^5$ locations."
3. "I can turn it around and start from all supplies at once at distance 0. This equals one search from an extra location that is joined to every supply."
4. "The queue holds distances in order, so the first visit is the shortest. Time and space are $O(n + m)$, and I have to read every route anyway."
5. "Now I will write it, or prompt the assistant with this exact plan. I will then review the marking step, the label checks and the unreachable case."
6. "I will test the given example, a location that cannot reach a supply, a landing on a supply, and small random maps against a brute force."
