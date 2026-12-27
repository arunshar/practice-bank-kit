# c031: Wait or go at the lights of a grid

**Clarifying questions:**

- Does red allow a right move? A left move cannot lead to the target, so I assume right.
- Do I see the time left, or only the color? The report says that I see it.
- Is each color equally likely on arrival? I assume yes, and I keep the probability as a parameter.
- Is each light independent of the earlier ones? The report says that the time is sampled when I look at it.
- Do you want the average cost, the rule, or both? I return both.

**Brute force:** Write a recursion from $(i, j)$ that averages the better of the two choices over many sampled values of $t$. Without stored results, it visits a cell once for every path that reaches it. The number of full paths is $\binom{2(n-1)}{n-1}$, so the time is exponential in $n$. With $S$ samples of $t$ at each visit, the cost is multiplied by $S$, and the answer is only approximate.

**Optimal approach:** Let $V_{i,j}$ be the smallest expected remaining wait on arrival at $(i, j)$, before the light is seen. The past does not matter, because each light is fresh and independent. So one number per cell is enough.

Write $D = V_{i+1,j}$ for the value below and $R = V_{i,j+1}$ for the value to the right.

- On green, going now costs $D$ and waiting costs $t + R$. You wait only when $t < D - R$.
- On red, going now costs $R$ and waiting costs $t + D$. You wait only when $t < R - D$.

The key insight is that the rule is one threshold per cell, and the threshold is the gap between the two neighbor values. At most one color has a positive threshold. If the light already allows the better direction, you go.

The expected cost needs one formula. Let $F(a, b) = E[\min(a, t + b)]$ and let $x = a - b$. Waiting saves $x - t$ when $t < x$, and it saves nothing otherwise. The average saving is $\int_0^x (x - t)\,dt = x^2/2$ for $0 < x < 1$.

$$F(a,b) = \begin{cases} a & x \le 0 \\ a - x^2/2 & 0 < x < 1 \\ b + 1/2 & x \ge 1 \end{cases} \qquad V_{i,j} = \tfrac12 F(D, R) + \tfrac12 F(R, D)$$

The target has $V = 0$. A move that leaves the grid gets the value $\infty$. The third case then handles the walls with no special code. On the bottom row it gives $V_{n-1,j} = V_{n-1,j+1} + 1/4$, because half of the lights force an average wait of $1/2$. The last column works in the same way.

Fill the table from the bottom right to the top left. This is the full result for $n = 3$:

| | $j=0$ | $j=1$ | $j=2$ |
|---|---|---|---|
| $i=0$ | 23/64 | 23/64 | 1/2 |
| $i=1$ | 23/64 | 1/4 | 1/4 |
| $i=2$ | 1/2 | 1/4 | 0 |

At $(0, 1)$ we have $D = 1/4$ and $R = 1/2$. Green goes down at once. Red waits when $t < 1/4$. The value is $\frac12 \cdot \frac14 + \frac12\left(\frac12 - \frac{1}{32}\right) = \frac{23}{64}$.

**Why it is optimal:** Use induction on the number of moves left. The target costs 0. Suppose that $D$ and $R$ are the smallest expected costs from the two next cells. After you see the color and $t$, every plan first goes in one of the two directions. The cheapest way to use the open direction is to leave now, and the cheapest way to use the other one is to leave at the first switch. The best plan therefore costs $\min(D, t + R)$ on green and $\min(R, t + D)$ on red. Averaging over the light gives $V_{i,j}$, so no plan does better.

An algorithm that returns the full table must write $n^2$ numbers, so $O(n^2)$ time is the best possible for that output. I do not claim a lower bound for the single number $V_{0,0}$.

**Complexity:** The table takes $O(n^2)$ time and $O(n^2)$ memory. The value at the start alone needs one stored row, which is $O(n)$ memory. `drive` builds the table once and then takes $2(n-1)$ steps. `should_wait` builds the table for a single answer, so a program with many queries should keep the table.

**Variants:**

- **Uneven grid and uneven lights:** Replace the two weights $\frac12$ with $p$ and $1 - p$. For $t$ uniform on $(0, T)$, the middle case becomes $a - x^2/(2T)$ and the last case becomes $b + T/2$. Every wait scales with $T$, so the code solves the case $T = 1$ and multiplies the result by $T$. This also avoids an overflow of $x^2$ for a huge $T$. The code keeps one row, and it mirrors the grid when the columns are the longer side. A mirror swaps down with right, so $p$ becomes $1 - p$. The time is $O(rc)$ and the memory is $O(\min(r, c))$ for $r$ rows and $c$ columns.
- **Hidden timer:** You compare $D$ with $R + \frac12$, because the average wait is $\frac12$.
  - **Giving up early does not help:** Suppose that you plan to give up after time $s$, and let $x$ be the gap in favor of waiting. This plan changes the cost by $s(1 - x) - s^2/2$. The expression is concave in $s$, so its smallest value on $[0, 1]$ is at $s = 0$ or $s = 1$. You either go now or wait to the end.
  - **Waiting pays only at a wall:** Waiting away from a wall needs a gap above $\frac12$. The gap never gets that large. Assume that it is below $\frac12$ on one diagonal of cells. Then every inner cell on the next diagonal is the plain average $(D + R)/2$, and two inner neighbors there differ by half of the sum of two old gaps. That is below $\frac12$. A wall cell has value $a + \frac14$, where $a$ is the wall cell before it. Its inner neighbor has value $(a + b)/2$, so they differ by at most $\frac14 + \frac12|a - b| < \frac12$. The first diagonal has gap 0, so the induction holds.
  - **Closed form:** The best plan goes at once until it meets a wall. Let $m = n - 1$ and take $2m$ fair coin flips, one per move. When the driver meets a wall with $k$ steps left, one direction leads the other by exactly $k$. The remaining flips have mean zero, and they cannot reverse the lead. So $E[k]$ equals the mean absolute difference between heads and tails after $2m$ flips, which is $2m\binom{2m}{m}/4^m$. Each of the $k$ steps costs $\frac14$, and the answer is $m\binom{2m}{m}/2^{2m+1}$. The code builds the product in $O(n)$ time, so it never forms a huge integer.

**Follow-ups:**

1. **Two switches or a partial wait:** Neither helps. The second switch opens the direction that was open on arrival, so you pay time for a move that was free. A partial wait tells you nothing new, because the countdown is already known. It only adds cost.
2. **The rule in words:** Stay near the main diagonal, because a wall takes away your choice. On the diagonal the two neighbors are equal by symmetry, so you go at once. Above the diagonal you go down at once on green, and on red you wait for a short enough timer. Below the diagonal the roles swap. I checked this pattern in the computed tables for $n = 40$, $100$ and $400$, and I have not proved it for every $n$. The threshold away from a wall stays below 1, which has a proof:
   - Let $g(x) = x - x^2/2$. When every gap on a diagonal is below 1, the cell value is the smaller neighbor plus $\frac12 g(\text{gap})$.
   - Let $a, b, c$ be neighbors on that diagonal. The next two values differ the most when $b$ is above $c$ by some $r < 1$ and $a$ is at or above $b$. The difference is then below $\frac14 + r - \frac12 g(r) = \frac14 + \frac r2 + \frac{r^2}{4}$, which is below 1.
   - A wall cell adds exactly $\frac14$ to its predecessor, so the same bound covers it.
3. **Checking the numbers:** I use three checks. The first is a recursion that averages over a fine grid of times and uses no formula. The second is a simulation of the rule with random lights, which should match $V_{0,0}$ within its standard error. The third is hand arithmetic for $n = 2$ and $n = 3$. The tests include all three. The source page suggests the same recurrence as this file, and the first check supports it without using the formula.
4. **Another distribution:** The threshold stays $D - R$ or $R - D$, because the choice is made after $t$ is seen. Only the average changes. For any nonnegative $t$ with distribution function $G$, we have $F(a, b) = b + \int_0^x (1 - G(s))\,ds$ when $x > 0$. For an exponential time with rate $\lambda$ this is $b + (1 - e^{-\lambda x})/\lambda$. If no formula exists, I would store the integral in a table or use quadrature.
5. **Closed streets and driving times:** Add the driving time of a street to the value at its far end, and give a closed street the value $\infty$. If both directions are $\infty$, the cell itself is $\infty$, and the code must test for that before it subtracts. The order of the computation stays the same, because every move still goes down or right. With moves in all four directions the graph has cycles. The values then need a method such as value iteration, or a variant of Dijkstra's algorithm.
6. **The worth of the timer:** Compare the two versions.

   | $n$ | Timer visible | Timer hidden |
   |---|---|---|
   | 3 | 0.3594 | 0.3750 |
   | 10 | 0.6529 | 0.8346 |
   | 100 | 1.2110 | 2.8033 |
   | 400 | 1.5542 | 5.6331 |

   The hidden version grows like $\frac12\sqrt{n/\pi}$, by Stirling's formula. The visible version grows much more slowly. From $n = 800$ to $n = 1600$ it rises by 0.1729, and $\frac14 \ln 2$ is 0.1733. This suggests growth like $\frac14 \ln n$. That is a numerical observation and not a proof.
7. **Risk of a long trip:** The mean alone is no longer enough. One option is to minimize $E[e^{\theta W}]$ for the total wait $W$ and some $\theta > 0$. The waits multiply inside the exponential, so one number per cell still works. A limit on $P(W > w)$ needs the time already spent as part of the state.

**Pitfalls:**

- Taking the minimum of the averages gives the wrong value. You see $t$ first, so the average goes outside the minimum: $E[\min(\cdot)]$.
- At a wall, the average added per step is $\frac14$ and not $\frac12$, because half of the lights are already open.
- A table filled from the top left has no known neighbors to use. The values flow back from the target.
- The names are easy to swap. Green compares $D$ with $t + R$, and red compares $R$ with $t + D$.
- Subtracting two infinite values gives NaN. Only the target has two walls, so set it to 0 before the formula runs.
- Plain recursion can exceed Python's default limit of 1000 frames when $n$ is above about 500. The loops avoid this.
- Do not spend the interview on a search for a closed form. A reader of the report doubted that one exists, and I know of none for the visible timer. The table is the answer.

**How to say it in the interview:**

1. "First I want to confirm the rules. Green is down, red is right, I see the timer, and only waiting costs time."
2. "Each light is fresh, so my state is only my position. I define $V$ as the expected remaining wait before I see the light."
3. "On green I compare $D$ with $t + R$. That gives a threshold on $t$, which is the gap between the two neighbors. Red is the mirror image."
4. "The average of the minimum has a short formula. Waiting saves $x^2/2$ on average when the gap $x$ is between 0 and 1."
5. "I treat moves off the grid as infinite, fill the table from the target backward in $O(n^2)$, and keep one row if you only need the start."
6. "I will run $n = 2$, which should give 0.25, and $n = 3$, which should give 23/64. Then I will simulate the rule as an independent check."
