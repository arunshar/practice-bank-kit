# b131: solution

**Clarifying questions:**

- Is the relay list sorted, and can it hold repeats?
- May I skip a relay point, or must I use the next one?
- Can I use a relay point at the exact spot where the drone lands?
- What happens when no relay point is left before the target?
- Does a drone that passes the target end the trip at no extra cost?

**Brute force:** Walk one unit at a time, and check at each position whether it is a relay point. With a set of relay points this takes $O(n + T)$ time for target $T$, which is slow when $T = 10^9$. A search that tries to use or skip each relay point takes up to $O(2^n)$ time.

**Optimal approach:** Sort the relay points. Keep your current position and the distance walked. Scan the points from left to right. Skip a point that is behind you. Otherwise add the gap to the walked distance and move to the point plus 10. Stop when your position or the next point reaches the target. At the end, add any distance still left.

The key insight is that you only move forward. A point that falls behind you never becomes useful again, so one pass over the sorted list is enough.

**Why it is optimal:** The rule in the problem also gives the least possible walking, even if skipping were allowed. Every ride covers a stretch of length 10, the stretches do not overlap, and walking equals $T$ minus the covered part of $[0, T)$.

- Let $g_i$ be the start of the $i$-th ride under the rule, and let $o_i$ be the start in any other valid plan with $k$ rides that begin before $T$.
- The rule takes the first point it can, so $g_1 \le o_1$. If $g_i \le o_i$, then $o_{i+1} \ge o_i + 10 \ge g_i + 10$. The point $o_{i+1}$ is still usable under the rule, so $g_{i+1} \le o_{i+1}$.
- The other plan covers $10(k-1) + \min(10, T - o_k)$. The rule has a $k$-th ride with $g_k \le o_k$, so it covers at least $10(k-1) + \min(10, T - g_k)$, which is no smaller.

**Complexity:** The time is $O(n \log n)$ for the sort and $O(n)$ for the scan. The extra space is $O(n)$ for the sorted copy. Sorted input needs only the $O(n)$ scan. The running time does not grow with $T$. I do not claim that sorting is necessary. An array indexed by position gives $O(n + T)$, which can be better when $T$ is small.

**Variants:**

- **Charging stations:** The source uses this name in its summary and gives no separate rules. I would ask whether anything differs from the drone version.
- **Fewest steps:** This is my reconstruction of the one-line December 2025 item. Sort the spots and add the target. From the current position, go to the furthest spot within 10 units. Return -1 when the next spot is more than 10 units from that furthest one. It is optimal because after each step this choice is at least as far along as any other plan with the same number of steps. It runs in $O(n \log n)$ time. The code is `fewest_steps`.

**Follow-ups:**

1. **May skipping help:** No. The argument above compares the rule with every plan, including plans that skip points.
2. **Other jump length:** Replace 10 with `jump`. The argument only needs all rides to have the same length.
3. **Which points were used:** Record each point when you take it. The code is `relays_used`.
4. **Sorted stream:** Keep only the position and the walked total. Read one point at a time, and stop at the first point at or past the target. The space is $O(1)$.
5. **Huge target:** The scan visits relay points only, so the time does not depend on $T$.
6. **Different ride lengths:** Taking the first usable point can now be far from the best. Take a ride of 2 at point 0, a ride of 100 at point 1 and a target of 101. Using the first ride costs 99 in walking. Walking 1 unit and using the second ride costs 1. I would sort the points and let $f(i)$ be the least walking from point $i$. At each point I either use it or walk past it. A binary search finds the first point at or after the landing spot, so the dynamic program takes $O(n \log n)$.

**Pitfalls:**

- Do not forget the final walk after the last relay point.
- Do not add a negative final walk when the drone passes the target. Take $\max(0, T - \text{position})$.
- Use `<` for "behind you", so that a point exactly at the landing spot still counts.
- Do not walk to a relay point that sits at or past the target.
- Sort first. The problem does not promise sorted input.

**How to say it in the interview:**

1. I restate the rule and confirm the landing spot, the skipped points and the case with no point left.
2. I say that walking one unit at a time works but depends on the size of the target.
3. I sort the points and scan them once, keeping the position and the walked total.
4. I trace `[3, 5, 20]` with target 30 by hand and get 10.
5. I code it and test target 0, an empty list and a point at the landing spot.
6. I state $O(n \log n)$ time, and I offer the argument that taking the first usable point is best.
