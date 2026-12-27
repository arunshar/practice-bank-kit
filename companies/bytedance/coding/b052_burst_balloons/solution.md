# b052: Best order for bursting a row of balloons, solution

**Clarifying questions:**

1. Does a burst pay the product of three numbers, the balloon and its two current neighbors? I assume yes, as in the standard problem.
2. Does a missing neighbor count as 1? I assume yes.
3. Must I burst every balloon? I assume yes.
4. Can a number be 0 or negative? The limits say 0 to 100, so zeros occur and negative numbers do not.
5. How long is the row? With $n \le 300$, a cubic method is fast enough.
6. Do you want only the total, or also the order? I return the total first and offer the order as a follow-up.

**Brute force:** Try every order. There are $n!$ orders, and playing one takes $O(n)$ steps with a linked list, so the cost is $O(n \cdot n!)$. A better version remembers the best total for each set of remaining balloons. It has $2^n$ sets with up to $n$ choices each, which is still far too slow for $n = 300$. The tests use both versions on small rows as the reference answers.

**Optimal approach:** Put a 1 at each end of the row and call the new list $a$, with positions $0$ to $n+1$. The two added ones are borders that never burst.

Let $best[l][r]$ be the most coins from bursting every balloon strictly between positions $l$ and $r$, while $l$ and $r$ both stay in place.

The key insight is to choose the balloon $k$ that bursts last in the range. When it bursts, everything else between $l$ and $r$ is gone, so its neighbors are exactly $l$ and $r$. Its payment is $a_l \cdot a_k \cdot a_r$. Before that moment $k$ stands between the two halves, so a burst on one side never changes a payment on the other side. The halves are therefore independent, and each one is a smaller problem of the same form:

$$best[l][r] = \max_{l < k < r} \left( best[l][k] + best[k][r] + a_l \, a_k \, a_r \right)$$

If nothing lies between $l$ and $r$, the value is 0. Both halves are shorter than the full range, so I fill the table by growing gap $r - l$. The answer is $best[0][n+1]$.

Here is the part of the table that gives the answer for `[3, 1, 5, 8]`. The padded list is `[1, 3, 1, 5, 8, 1]`.

| Range $(l, r)$ | Balloons inside | Best last balloon | Calculation | Value |
|---|---|---|---|---|
| $(1, 3)$ | 1 | 1 | $3 \cdot 1 \cdot 5$ | 15 |
| $(1, 4)$ | 1, 5 | 5 | $15 + 0 + 3 \cdot 5 \cdot 8$ | 135 |
| $(0, 4)$ | 3, 1, 5 | 3 | $0 + 135 + 1 \cdot 3 \cdot 8$ | 159 |
| $(0, 5)$ | 3, 1, 5, 8 | 8 | $159 + 0 + 1 \cdot 8 \cdot 1$ | 167 |

**Why it is optimal:** The proof that the total is the maximum uses induction on the number of balloons in the range.

- **No order earns more:** Take any order for the range $(l, r)$, and let $k$ be its last balloon. While $k$ stands, the balloons on its left see only the borders $l$ and $k$, and the balloons on its right see only $k$ and $r$. Their payments therefore total at most $best[l][k] + best[k][r]$ by induction. The last burst pays exactly $a_l a_k a_r$. The recurrence considers this $k$, so its value is at least the total of this order.
- **The value can be reached:** For the best $k$, play a best order for the left half, then one for the right half, and then burst $k$. This earns exactly the value in the recurrence.

This proves that the answer is correct. I do not claim that cubic time is the fastest possible, and follow-up 6 says more about that.

**Complexity:** The table has $O(n^2)$ entries, and each entry tries up to $n$ last balloons. The exact number of $(l, k, r)$ choices is $\binom{n+2}{3}$, which is 4,545,100 for $n = 300$. The time is $O(n^3)$ and the space is $O(n^2)$. My local runs with 300 random numbers took between 0.2 and 0.7 seconds in Python.

| Function | Time | Extra space |
|---|---|---|
| `max_coins` | $O(n^3)$ | $O(n^2)$ |
| `best_burst_order` | $O(n^3)$ | $O(n^2)$ |
| `coins_for_order` | $O(n)$ | $O(n)$ |

**Variants:** The source shows no variant. The same "choose the last one" idea also solves matrix chain multiplication, where the last product splits the chain into two independent parts.

**Follow-ups:**

1. **Return an order:** Store the winning $k$ for each range in a second table. The balloons inside $(l, k)$ and $(k, r)$ must burst before $k$. I visit each range before its two halves and write down $k$ each time, and then I reverse the list. For the source example this gives the positions `[1, 2, 0, 3]`. A stack replaces recursion here. `coins_for_order` plays the result as an independent check.
2. **Splitting on the first burst:** After the first burst, the balloons on its two sides become neighbors. A later burst on the left can then depend on what is still standing on the right. The two sides are not independent, so a pair $(l, r)$ no longer describes the state. We would need to remember which balloons are left, and that gives up to $2^n$ states.
3. **Greedy rules:** Both rules fail on the source example. Bursting the smallest number first earns $15 + 15 + 40 + 8 = 78$. Bursting the balloon that pays the most now can earn $40 + 24 + 24 + 8 = 96$, and no way of breaking ties does better. The best total is 167. A burst also changes later payments, and these rules do not look at that.
4. **Recursion or table:** Both do the same work. A recursive version with a cache is short to write, and each level shrinks the range by at least one position. Its depth is therefore about $n$, so 300 fits under Python's default limit of 1000, but a row of 1,000 balloons fails. A generator expression inside `max` uses two calls per level, and that form already failed at 600 balloons in my test. The table has no depth limit and avoids the cost of function calls, so I choose the table.
5. **Zeros and negative numbers:** With non-negative numbers, I can delete every 0 before I start.
   - **Deleting zeros loses nothing:** Bursting all zeros first pays 0 and leaves the shorter row, so the full row earns at least as much as the shorter one. In the other direction, take any order of the full row and skip its zeros. A payment that had a 0 beside it was 0 and cannot get smaller, and every other payment stays the same. The shorter row therefore earns at least as much too.
   - **Negative numbers:** The recurrence still holds, because the proof never uses the sign. Two details change. The running maximum must start at minus infinity instead of -1, and zeros must stay in the row. In `[0, -2, 0]` the zeros let the -2 burst for 0, but alone it pays -2. My code rejects negative numbers, because the constraints exclude them.
6. **Longer rows:** I would first delete zeros, and then move the inner loop to C++ or to array operations. That improves only the constant.
   - **A common shortcut fails:** Knuth's speed-up needs the best split to move right, or stay, when the range moves right. For `[1, 2, 1, 3]` the only best last balloon in the range $(0, 3)$ is position 2, but in the wider range $(0, 4)$ it is position 1. The split moved left, so limiting the search in this way is not safe.
   - **A related problem:** Draw the $n + 2$ padded positions as corners of a convex polygon. Each burst then matches one triangle, so we want the triangulation with the largest sum of corner products. The version that asks for the smallest sum is matrix chain multiplication, and Hu and Shing gave an $O(n \log n)$ algorithm for it. I have not checked whether it carries over to the largest sum, so I would say that openly.

**Pitfalls:**

- Do not include the borders in the range. The balloons lie strictly between $l$ and $r$, so $k$ runs from $l + 1$ to $r - 1$.
- Multiply by $a_l$ and $a_r$, the borders of the range. The original neighbors $a_{k-1}$ and $a_{k+1}$ are already gone when $k$ bursts last.
- Fill the table by gap size. A plain loop with $l$ and $r$ both increasing reads $best[k][r]$ before it is ready.
- Read the answer at $best[0][n+1]$ in the padded list. The index $n - 1$ or $n$ belongs to a shorter range.
- In C++, the total fits in a signed 32-bit integer. Each of at most 300 bursts pays at most $100^3$, so the total is at most $3 \cdot 10^8$.
- Subtract 1 from each padded position when you return an order.

**How to say it in the interview:**

1. "I will confirm the rule first. A burst pays the product of the balloon and its two current neighbors, and a missing neighbor counts as 1."
2. "Trying every order takes factorial time. If I split on the first burst, the two sides become neighbors and affect each other, so the parts are not independent."
3. "I will split on the last burst instead. When balloon k is the last one in a range, its neighbors are the two borders, and the two sides never affect each other."
4. "I add a 1 at each end. The table entry for l and r is the best total strictly between them, and I try every k as the last balloon."
5. "I fill the table from short gaps to long gaps, and the answer is the entry for the two outer borders. This takes cubic time and quadratic space, which is about 4.5 million steps for 300 balloons."
6. "I will trace 3, 1, 5, 8 by hand and expect 167. Then I can add a second table that returns the order itself."
