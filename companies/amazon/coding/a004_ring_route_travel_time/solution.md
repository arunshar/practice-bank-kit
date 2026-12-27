# a004 solution: Total travel time around a ring of stops

**Clarifying questions:**

- Can the drone fly both ways, or only clockwise? The reports differ, and the answer changes the code.
- Does entry `i` join hub `i + 1` to the next hub clockwise, and does the last entry close the ring?
- Does an edge cost the same in both directions?
- What does a request for the current hub cost? I assume zero.
- With two hubs, are the two entries two separate edges? I assume that they are.
- Does the drone return to hub 1 at the end? I assume that it does not.
- How large are the ring, the route and the times? This decides whether walking the ring on each leg is fast enough, and whether a 32-bit total would overflow.

**Brute force:** For each leg, walk one edge at a time clockwise and then counter-clockwise, and keep the smaller sum. With $m$ hubs and $k$ requests, this takes $O(mk)$ time and $O(1)$ extra space. At $m = k = 10^5$ it can take about $10^{10}$ steps.

**Optimal approach:** Cut the ring open at hub 1 and give each hub a position, which is its clockwise time from hub 1. These positions are prefix sums: $P_1 = 0$ and $P_{h+1} = P_h + t_h$. Let $T$ be the time of one full loop.

1. The clockwise time from $a$ to $b$ is $P_b - P_a$ when $b \ge a$.
2. When $b < a$, the drone crosses the edge from hub $m$ to hub 1, so the clockwise time is $P_b - P_a + T$.
3. The two directions together use every edge once, so the counter-clockwise time is $T$ minus the clockwise time.
4. The leg costs the smaller of the two. Add it, move the current hub, and continue.

For `[3, 2, 4, 6]` the positions are 0, 3, 5, 9 and $T = 15$. The leg from hub 4 to hub 2 costs $3 - 9 + 15 = 9$ clockwise and $15 - 9 = 6$ counter-clockwise, so it adds 6.

**Why it is optimal:**

- **The answer is correct:** The order of visits is fixed, so each leg has fixed endpoints and no leg affects another. The minimum total is therefore the sum of the minimum legs. Within one leg, times are non-negative, so removing any backtracking or full loop never raises the cost. Only the two direct arcs remain, and the code compares both.
- **Every edge must be read:** Take one request that splits the ring into arcs of $p$ and $q$ edges. Give each edge on the first arc time $q$ and each edge on the second arc time $p$. Both arcs then cost $pq$. If an algorithm skips an edge, changing that edge to 0 lowers the answer, and the algorithm cannot notice.
- **Every request must be read:** Take a ring with all times 1 and a route that always requests hub 1, so the answer is 0. Changing one unread request to hub 2 makes the answer positive.
- These two arguments give a worst-case lower bound of $\Omega(m + k)$ time, and the solution matches it.

**Complexity:** The time is $O(m + k)$, from $O(m)$ to build the positions and $O(1)$ per leg. The extra space is $O(m)$ for the positions. The requests can be read one at a time.

**Variants:**

- **Clockwise only:** Use the clockwise time directly and do not compare it with $T$ minus that time. The check `end >= start` makes a repeated hub cost 0. A check of `end > start` would charge a full loop by mistake.
- **Stream of pairs:** Build the positions once and add the shortest time for each pair. The pairs are independent, so the current stop does not carry over from one pair to the next. This also takes $O(m + k)$ time, and the memory does not grow with the stream. To report each answer, emit the leg value as well as the total.

**Follow-ups:** The source shows none. These are my practice follow-ups.

1. **Return to hub 1:** Add one more leg from the last hub to hub 1. The easy way is to append 1 to the route. An empty route still costs 0.
2. **Different cost in each direction:** Keep a second list $r$, where $r_i$ is the counter-clockwise cost of the same edge, and build its own positions and its own loop total $R$. The counter-clockwise time from $a$ to $b$ is $R$ minus the sum of $r$ over the clockwise arc from $a$ to $b$. Return 0 directly when $a = b$, because that formula would give $R$. The time stays $O(m + k)$.
3. **Changing edge times:** One changed edge can shift $O(m)$ positions, so plain prefix sums cost $O(m)$ per update. A Fenwick tree over the edge times gives $O(\log m)$ per update and per query, and the loop total updates in $O(1)$. If updates are rare, rebuilding the positions is simpler. I would ask whether an update applies to a flight that is already in progress.

**Pitfalls:**

- The edge from hub $m$ back to hub 1 is the most reported bug. Use the same position arithmetic for it and do not write a separate path.
- Hub labels start at 1 and Python lists start at 0. Label 0 would silently read the last list entry, so validate the labels.
- The number of hops does not decide the cheaper direction, because edge times differ. In `[100, 1, 1, 1, 1]` the trip from hub 1 to hub 2 costs 4 over four edges.
- With two hubs, both edges join the same pair. The formula handles this without a special case. For `[5, 2]` the shortest leg is 2 in each direction of travel.
- Decide on wrapping by comparing labels. Times can tie when an edge costs 0.
- The start is hub 1, and it is not the first requested hub.
- In Java or C++ the total needs a 64-bit integer. Under my limits the base total can reach $5 \times 10^{18}$, which fits in a signed 64-bit value. The clockwise-only total can reach $9.9999 \times 10^{18}$, for example on the route $m, m-1, \ldots, 1$ with every edge at $10^9$. That is above the signed limit of about $9.22 \times 10^{18}$, so use an unsigned 64-bit or a big integer there.

**How to say it in the interview:**

1. "I will reduce the story to a ring, an ordered list of destinations and a time for each edge. First, may the drone fly both ways, or only clockwise?"
2. "The direct way walks the ring for each leg, which costs $O(mk)$. I can avoid the repeated walking."
3. "I give each hub its clockwise time from hub 1. A clockwise leg is then one subtraction, plus one full loop if the label goes down."
4. "The other direction is the full loop minus the clockwise time, so I take the smaller one. The visit order is fixed, so I can choose the best direction for each leg on its own."
5. "Let me trace a four-hub ring, including the leg that crosses from the last hub to hub 1, then a repeated hub and a ring of two hubs."
6. "This takes $O(m + k)$ time and $O(m)$ space. If only clockwise travel is allowed, I drop the comparison and keep everything else."
