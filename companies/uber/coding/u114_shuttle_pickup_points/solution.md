# u114: solution

**Clarifying questions:**

- May a pickup location be anywhere, or only at riders or intersections? It may be anywhere in the base task. Variant 3 covers a fixed list.
- Is the goal the smallest total distance, or the smallest longest walk? It is the total. The longest walk would be a different problem, called k-center.
- Do shuttles have a limited number of seats? The task names no limit, so each rider goes to the nearest location.
- Do you expect the exact best answer? For `k = 1` I can give it. For `k > 1` I would offer a practical method and say what it guarantees.
- How large are $N$ and $K$? This decides between restarts, sampling and a distributed version.

**Formulation:** Choose locations $c_1, \dots, c_K$ that minimize $\sum_{i=1}^{N} \min_j \, \text{dist}(p_i, c_j)$. This is the K-median problem under the L1 distance. There are two decisions, which are the group of each rider and the location of each group. Each one is easy when the other one is fixed.

**Brute force:** Some best solution uses only x values and y values of riders, because a median of each group has this form. That leaves at most $N^2$ candidate locations. Trying every choice of $K$ of them and scoring each choice takes $O(N^{2K} \cdot N K)$ time. The tests do this for at most six riders and two locations.

**Optimal approach:** Here "optimal" means the answer that I would give in the interview. It is an iterative K-medians method, and it does not promise the best total for $K > 1$.

1. Start with $K$ locations. My base version takes the first $K$ riders.
2. Put each rider in the group of its closest location. On a tie, the lower index wins.
3. Move each location to the median x and the median y of its riders. A location with no riders stays where it is.
4. Stop when no location moved, or after `max_iters` rounds. Otherwise go back to step 2.

This is the L1 version of K-means, with the median in place of the mean.

**Why the median is right:** Take one group and one coordinate, with sorted values $v_1 \le \dots \le v_m$. Pair the smallest value with the largest, the second smallest with the second largest, and so on. For a pair $a \le b$ and any location $c$, we have $|c - a| + |c - b| \ge b - a$, and equality holds exactly when $c$ lies between $a$ and $b$. A median lies between the two values of every pair, so it reaches the lower bound for all pairs at once. If $m$ is odd, the middle value is left over, and the median has distance 0 to it. In two dimensions the group cost is the sum of an x part and a y part, and each part has its own free choice. The pair of medians is therefore a best location for the group.

For an even group size, every point between the two middle values is equally good. My code takes the upper one, so the result has integer coordinates.

**What it guarantees:**

- For $K = 1$ there is only one group, so the first round gives an exact answer.
- The total never goes up. Step 2 gives each rider the nearest location, and step 3 gives each group a best location.
- When the loop stops because nothing moved, every location that has riders is a median of them. That is the stable result that the task asks for.
- For $K > 1$ the result can be a poor local optimum. The general problem in the plane is known to be NP-hard when $K$ is part of the input, so I would not claim an exact and fast method.

**Why it is optimal:** I claim this only for two cases. For $K = 1$ the answer is exact by the proof above, and variant 2 is exact on a line for every $K$. For $K = 1$ the code sorts, which takes $O(N \log N)$ time. A selection algorithm would find the medians in $O(N)$ time, and every rider must be read because one rider can change the total.

**Complexity:** Let $R \le$ `max_iters` be the number of rounds.

| Function | Time | Extra space |
|---|---|---|
| `total_distance` | $O(NK)$ | $O(N + K)$ |
| `k_shuttle_pickups` | $O(R (NK + N \log N))$ | $O(N + K)$ |
| `better_pickups` with $S$ random starts (`effort`) | $O((S + 1) \cdot R (NK + N \log N))$ | $O(N + K)$ |
| `pickups_on_a_line` | $O(N \log N + K N^2)$ | $O(KN)$ |
| `pickups_from_allowed` with $M$ allowed locations | $O(R (NK + NM) + M)$ | $O(N + M)$ |

**Variants:**

1. **Better totals:** The result depends on the start. `better_pickups` runs the base version first, and then it runs the same loop from `effort` random starts. It keeps the smallest total. Each random start uses different rider positions when there are at least $K$ of them, because two equal starting points waste a location. A better start chooses each next location with a probability that grows with the distance to the locations chosen so far, as in K-means++.
2. **Riders on one street:** Sort the positions. In a best answer each location serves a block of neighboring riders, because each rider goes to the nearest location. Let `best[g][j]` be the smallest total for the first $j$ riders with $g$ blocks. Then `best[g][j]` is the minimum over $i$ of `best[g-1][i] + cost(i, j)`. Here `cost(i, j)` is the cost of serving riders $i$ to $j - 1$ from their median. Prefix sums give each cost in $O(1)$ time. The code stores the best cut for each state, so it can rebuild the locations. Using exactly $K$ blocks is safe, because splitting a block never raises its cost. For large $N$, the best cut never has to move left as $j$ grows, so a divide and conquer version takes $O(K N \log N)$ time after the sort. I have not coded that version.
3. **Only some locations are allowed:** Keep the loop and change step 3. Each location tries every allowed spot and takes the one with the smallest group cost. The current spot wins a tie. Moving the median to the nearest allowed spot is not the same. For riders at x = 0, 2 and 2 on one street and allowed spots at 3 and 0, the median is 2 and the nearest spot is 3. Its cost is 5, but the spot at 0 costs only 4.

**Follow-ups:**

1. **Proof for $K = 1$:** I give the pairing argument above, first for one coordinate and then for the sum of two coordinates.
2. **A poor local optimum:** Take the riders $(0,0), (0,2), (10,0), (10,2)$ with $K = 2$. The code starts at the first two riders. Both are on the left, so the riders split by y and not by x. The upper medians are $(10,0)$ and $(10,2)$, and the total is 20. No rider wants to change the group, so the loop stops. The best total is 4, with one location on each side. `better_pickups` finds it with the default arguments.
3. **A location without riders:** It keeps its place, so the code never takes the median of an empty list. A common improvement moves it to the rider with the longest walk. That rider's distance drops to 0, and no other distance goes up because nobody used the old place.
4. **Cost and promise:** One round takes $O(NK)$ for the assignment and $O(N \log N)$ for the medians. With selection in place of sorting, the medians take $O(N)$ on average. For $K > 1$ I promise a stable result and a total that never rises. I do not promise the best total.
5. **Stopping without a limit:** The loop always ends. If the total drops, the same state cannot return. If the total stays equal, each rider is still at one of its nearest locations after the move. The new assignment takes the lowest index among them, so no rider's index goes up. If no index changes, the next medians are the same and the loop stops. Otherwise the sum of the indexes drops. The pair (total, sum of indexes) therefore gets smaller in every round before the last. Only finitely many pairs exist, because every location is a starting point or the median of some group of riders. This argument needs the fixed tie rule.
6. **Choosing $K$:** The best total never rises as $K$ grows, and it reaches 0 once every rider position has its own location. The total alone therefore gives no useful $K$. I would add a cost for each open location, or fix the longest or average walk that is acceptable. Then I would take the smallest $K$ that meets it.
7. **Limited seats:** The nearest location may be full, so step 2 becomes an assignment problem with capacities. For fixed locations, a minimum-cost flow solves it exactly. Step 3 does not change.
8. **Ten million riders:** Riders at the same street corner can be merged into one point with a weight, and the median becomes a weighted median. The assignment step runs in parallel over the riders. Exact medians over many machines can need several passes, so I would use weighted histograms or quantile sketches per group. I would also split the work by city, because riders in different cities do not share locations. A random sample is often enough to find good starting locations.
9. **Another distance:** For the straight-line distance, the best center of a group is the geometric median. It has no simple formula, and an iterative method such as Weiszfeld's algorithm finds it. For squared straight-line distance it is the mean, which gives K-means. For real walking times there is no formula, so I would use variant 3 with a matrix of travel times.

**Pitfalls:**

- Using the mean minimizes squared straight-line distance. For L1 a single far rider then pulls the location away from everyone else.
- Saying that the loop finds the best answer is wrong for $K > 1$. Name it a local search.
- Taking the median of an empty group crashes. Example 5 reaches this case, because the first two riders stand at the same point.
- Starting with the first $K$ riders is easy to code, but riders that are listed together may stand together.
- Treating a pair of medians as a rider's position is wrong. The point $(\text{median } x, \text{median } y)$ may have no rider.
- In variant 2, a block must not be empty, so the range of cuts has to start at `groups - 1`.

**How to say it in the interview:**

1. "This is K-median under L1. Given the locations, each rider takes the nearest one. Given the groups, each location is the median x and the median y."
2. "For one location this is exact, and I can prove it by pairing the smallest and the largest value."
3. "For more locations the exact problem is hard in the plane, so I will use an iterative method and say clearly that it is a local search."
4. "I start from K riders, assign, move to the medians, and repeat until nothing moves. A location with no riders stays."
5. "One round costs $O(NK)$ plus sorting. The total never goes up, and with a fixed tie rule the loop ends."
6. "A bad start can trap it. Four riders on a wide rectangle show this, so I would run several random starts and keep the best total."
7. "If all riders are on one street, I can solve it exactly with dynamic programming over sorted riders. If only some locations are allowed, I replace the median by the best allowed spot."
