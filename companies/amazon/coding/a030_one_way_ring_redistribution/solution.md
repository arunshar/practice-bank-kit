# a030: Solution

The source page was tagged prefix-sum, greedy, array, math and medium. Its short notes name the same method as the one below. It shows one example and no code.

**Clarifying questions:**

- May I choose the direction once, or is it given?
- What should I return when the total does not divide evenly?
- Does a product that crosses three edges cost 3?
- How large are the ring and the counts? This decides whether 64-bit integers are enough.

**Brute force:** In a cheapest one-way plan, at least one edge carries nothing (the proof is below). For each direction, you can try every edge as the unused one. Each choice turns the ring into a line, and one pass over the line gives the number of products on each edge. A choice is illegal if any edge would carry a negative number. This takes $O(n^2)$ time and $O(1)$ extra space.

**Optimal approach:** Count products per edge, and do not track single products.

Solve one fixed direction first, from $i$ to $i+1$.

1. Let $a_i$ be the counts and $q$ the average. Let $f_i$ be the number of products that leave warehouse $i$.
2. Warehouse $i$ must end with $q$, so $f_i = f_{i-1} + a_i - q$.
3. Define the running surplus $P_i = \sum_{j \le i} (a_j - q)$. Then $f_i = P_i + c$, where $c$ is the number that crosses the closing edge from the last warehouse to warehouse 0.
4. The key insight is that the whole plan has one free number, $c$. Changing it adds the same amount to every edge.
5. No edge may carry a negative number, so $c \ge -\min P$. The cost $\sum f_i$ grows with $c$, so the smallest legal value is best.

$$\text{cost} = \sum_i P_i - n \cdot \min_i P_i$$

For the other direction, a backward unit on edge $i$ is a forward unit with a negative sign. The backward edge counts are $\max P - P_i$, so

$$\text{backward cost} = n \cdot \max_i P_i - \sum_i P_i.$$

The answer is the smaller of the two costs. One pass gives the sum, the minimum and the maximum, so the second direction is almost free.

For the source example `[1, 11, 1, 1, 1]`, the average is 3 and $P = [-2, 6, 4, 2, 0]$. The sum is 10, the minimum is $-2$ and the maximum is 6. Both costs are 20, because $10 - 5 \cdot (-2) = 20$ and $5 \cdot 6 - 10 = 20$. For `[1, 0, 5]`, $P = [-1, -3, 0]$, and the two costs are 5 and 4.

**Why it is optimal:**

- **Lower bound on cost:** Fix a direction. Every legal plan satisfies the balance equation at each warehouse, so its edge counts equal $P_i + c$ for some integer $c$. They are never negative, so $c \ge -\min P$. The cost is therefore at least the formula above. The argument for the other direction is the mirror image, and only two directions exist.
- **The bound is reached:** With $c = -\min P$, some edge carries 0. Start at the warehouse just after that edge and work around the ring. Each warehouse first receives everything it is due. It then holds $a_i + f_{i-1} = f_i + q \ge f_i$ products, so it can send its share. The plan never needs stock that is not there.
- **Lower bound on time:** Take $n \ge 2$ and an input whose counts are all equal, so the answer is 0. If an algorithm skips one count, raising that count by $n$ keeps the total divisible by $n$ and makes the answer positive. The algorithm cannot tell the two inputs apart, so it must read all $n$ counts. Linear time is the best possible order.

**Complexity:** The time is $O(n)$. The code stores the running surplus and uses $O(n)$ space. The base problem needs only $O(1)$ extra space, because you can keep the running value, its sum, its minimum and its maximum. The two-way variant sorts and takes $O(n \log n)$ time, or $O(n)$ expected time with quickselect.

**Variants:**

1. **The direction is given:** Return $\sum P_i - n \cdot \min P$ and skip the backward cost. For `[1, 0, 5]` the answer is 5.
2. **Return the plan:** The edge counts are $P_i - \min P$. This plan is the only cheapest one in the given direction at unit cost, because a larger $c$ costs $n$ more per step.
3. **Edges with different costs:** The cost is $\sum w_i (P_i + c)$ with $w_i \ge 0$. It never falls as $c$ grows, so the same $c$ is best. For costs `[2, 1, 3]` the answer is $4 + 0 + 9 = 13$.
4. **Both directions allowed:** Edge $i$ now costs $|P_i + c|$. A median of $P$ minimizes a sum of absolute distances, so take $c = -\text{median}(P)$. For `[1, 0, 5]` the median is $-1$ and the cost is $0 + 2 + 1 = 3$. The median is one of the values in $P$, so one edge carries 0 and the flow cannot run in a full circle. Some warehouse with pending shipments is then waiting for nothing, so it can send first, and repeating this step finishes the plan.
5. **Warehouses on a line:** The closing edge does not exist, so $c = 0$. Edge $i$ must carry $|P_i|$ products in one direction or the other, and the answer is $\sum |P_i|$. For `[1, 11, 1, 1, 1]` it is $2 + 6 + 4 + 2 + 0 = 14$. This is a good warm-up to say out loud before you close the ring.

**Follow-ups:**

1. **Shortest path for each product:** It mixes the two directions, which the rules forbid. It solves Variant 4, so it can give a smaller number than any legal plan. On the source example it gives 12, and the right answer is 20.
2. **Do the directions agree:** They agree on the source example, where both cost 20. Only one warehouse has extra products there, and the others are alike, so the two directions mirror each other. They do not always agree, because `[1, 0, 5]` costs 5 one way and 4 the other. In general they agree exactly when $\max P + \min P$ equals twice the mean of $P$.
3. **Stock on hand:** Yes, in either direction. For the forward direction, start at the warehouse just after an unused edge, and let each warehouse receive before it sends. The proof above shows that it then holds enough. The tests confirm this with a search over real stock levels.
4. **Uneven total:** Take the direction as given. Write the total as $nq + r$, so exactly $r$ warehouses end with $q + 1$. The new decision is which ones get the extra product. Some edge is still unused in a cheapest plan, so try each edge as the cut.
   - Along the line, let $D_i$ be the running surplus over $q$, and let $K_i$ be the number of extras given out so far. Edge $i$ carries $D_i - K_i$, which must not be negative.
   - Hand out each extra as early as possible. That means $K_i = \min(K_{i-1} + 1, \min_{j \ge i} D_j)$, and it makes every $K_i$ as large as it can be. The cut is legal when all $D_i \ge 0$ and the last $K$ equals $r$.
   - This takes $O(n)$ per cut and $O(n^2)$ in total. I checked it on 20,000 small random rings against a search over every choice of the $r$ warehouses, but it is not part of `solution.py`. I have not proved that $O(n^2)$ is the best order.
5. **Limited edges:** In one direction, the cheapest plan already has the smallest possible number on every edge at once, because all plans differ only by $c$. Compare it with the limits. If it breaks a limit, no plan in that direction fits. Check both directions before you give up.
6. **Outside transfers:** Moving $x$ products from warehouse $i$ to a later warehouse $j$ keeps the average. It lowers $P_i, \dots, P_{j-1}$ by $x$. A segment tree with range add, global minimum and global maximum handles this in $O(\log n)$, and the sum changes by $-x(j - i)$. A transfer to an earlier warehouse raises the range in the same way. If the total changes, the average moves and every $P_i$ changes, so the simple answer is to recompute in $O(n)$.
7. **Overflow:** Python integers do not overflow. In Java or C++, 32-bit integers are too small, and signed 64-bit integers are enough for my limits.
   - Let $A$ be the largest allowed count. The surplus rises by at most $A - q$ per warehouse and falls by at most $q$. A rise over $s$ warehouses must be undone by the other $n - s$, so it is at most $\min(s(A - q), (n - s)q) \le nq(A - q)/A \le nA/4$.
   - No edge therefore carries more than $nA/4$, and the cost is at most $n^2 A / 4$. With my limits this is $10^{10} \cdot 10^9 / 4 = 2.5 \cdot 10^{18}$, which is below the signed 64-bit limit of about $9.22 \cdot 10^{18}$. The sum of the surpluses and $n \cdot \min P$ obey the same bound.
   - The bound is within a factor of 2. If half of the ring is full and the other half is empty, the cost is $n^2 A / 8 = 1.25 \cdot 10^{18}$. Ask for the real limits, because larger ones may need a wider type.

**Pitfalls:**

- Do not check only one direction. In `[1, 0, 5]` the two directions cost 5 and 4.
- Do not start at warehouse 0 and assume that nothing crosses the closing edge. In the forward plan for `[1, 0, 5]` three products cross it.
- Do not add only the positive deviations. That counts products and ignores how far they travel.
- Do not use the median in the one-way problem. The median would make some edges negative, which means moving backward.
- Reversing the list and reusing the forward function gives the correct backward cost in the base problem, because every edge costs 1. Take care when the edges have different costs or when you return the plan, because reversing the list renumbers the edges. Edge $i$ of the reversed ring is edge $(n - 2 - i) \bmod n$ of the original ring.
- Check that the total divides evenly before you use integer division.

**How to say it in the interview:**

1. "I will confirm that I choose one direction for the whole plan, and that each edge crossing costs 1."
2. "I will count how many products cross each edge. On a line, that count is forced, and it is the absolute running surplus."
3. "A ring adds one free number, the flow on the closing edge. Changing it shifts every edge equally."
4. "In one direction no edge may be negative, so I lower that number until the least-used edge carries zero. The other direction is the mirror image."
5. "The answer is the smaller of sum minus n times the minimum and n times the maximum minus sum. On `[1, 11, 1, 1, 1]` both are 20."
6. "It runs in linear time, and constant extra space is enough. I will test equal counts, one warehouse, a plan that wraps and an uneven total."
