# q052: Solution

**Clarifying questions:**

- Does a battery that empties exactly at minute $t$ count? (I assume yes, and example 2 agrees.)
- Is a battery that becomes ready exactly on its turn usable at once? (I assume yes.)
- Does recharging start when the battery empties, and does a swap take zero time?
- Can a recharge time be 0?
- Do you want only the list, or also the real time that passed?

**Brute force:** Step real time one minute at a time. On each minute, either wait for the next battery or use one minute of the inserted one. The cost is $O(n + W)$, where $W$ is the real time at the finish. $W$ can be far larger than $t$. With $t = 10^4$, one battery of capacity 1 and recharge $10^4$, $W$ is about $10^8$.

**Optimal approach:** Simulate one insertion at a time, not one minute at a time.

- Keep `ready[i]`, the real time at which battery `i` is full again. Also keep one clock and the usage still needed.
- **Wait:** Set the clock to `max(clock, ready[i])`. This jumps over the whole off period in one step.
- **Run:** Use `min(capacity[i], left)` minutes.
- **Record:** If that equals `capacity[i]`, append `i` and set `ready[i] = clock + recharge[i]`. Otherwise the target was reached part way, and the loop ends.

The key insight is that the order is fixed. You never have to choose a battery, so no heap or greedy rule is needed. The source page tags the question with a heap, but the full statement does not call for one.

**Why it is optimal:** Let $U \le t$ be the number of insertions. Each one uses at least 1 minute, which gives the bound on $U$. All insertions except possibly the last appear in the output, so any correct program spends $\Omega(U)$ time writing the answer. The simulation does constant work per insertion, plus $O(n)$ to check the input and set up the array.

**Complexity:** $O(n + U)$ time with $U \le t$. The extra space is $O(n)$, and the output takes $O(U)$.

**Variants:**

- The one-line summary of the source speaks of choosing activities to get the most usable time or work. It gives no rules, so I did not implement it. Ask for the objective and the choices before writing any code.

**Follow-ups:**

These are my own practice additions. The source shows none.

1. **Finish time:** The simulation already holds it. Return the clock after the last run. The last run is followed by no wait, so do not add the recharge of any battery after it.

2. **Very large $t$:** A closed formula gives the start of any use, so no rounds are simulated. Let $S = \sum_i capacity[i]$ and $M = \max_i (capacity[i] + recharge[i])$. Let $P_j = \sum_{i<j} capacity[i]$ and $M_j = \max_{i \le j} (capacity[i] + recharge[i])$. Round 0 has no waits, so battery $j$ starts at $P_j$. In round $k \ge 1$ it starts at $P_j + \max(k M_j, (k-1)\max(S, M) + S)$.

   **Why the formula holds:** Each start time equals the longest chain of earlier events. A chain moves along the order, or it waits for one battery to recharge. Both a wait and a wrap past the end of the order carry it one round ahead. A chain that never wraps can only wait on batteries $0$ to $j$, which gives $k M_j$. A chain that wraps $w \ge 1$ times has visited every battery. It gains $wS + (k-w)M$, which is linear in $w$, so the best value is at $w = 1$ or $w = k$.

   **Use it:** Set $k = \lfloor (t-1)/S \rfloor$, so the last use falls in round $k$. Walk the batteries until the remaining $t - kS$ minutes are covered. The finish time is that battery's start time plus the minutes it runs. The count is $kn + j$, plus 1 if the last battery empties.

   **Cost:** The time is $O(n)$ and does not depend on $t$, and the extra space is $O(1)$. If you do not see the formula, compare the waiting times at the start of each round and skip once they repeat. That is correct, but it can take about $M$ rounds before they do.

**Extra points to raise:** These two are not listed in the question.

- **What limits the long-run speed?** One round needs at least $\sum_i capacity[i]$ minutes of real time. Two uses of battery $i$ are also at least $capacity[i] + recharge[i]$ apart. So a round cannot be shorter on average than $\max(S, M)$, and in the long run it is exactly that long.

- **What if you could skip a battery that is not ready?** The rule for picking the next one must be agreed first. With "take any ready battery, else wait for the first to be ready", you would keep the waiting batteries in a heap ordered by ready time. That is a different problem from this one.

**Pitfalls:**

- Counting the last battery when it is only partly used.
- Dropping the last battery when it empties exactly at $t$.
- Adding a wait after the target has been reached.
- Advancing usage time while the phone is off.
- Stepping minute by minute, which is slow when recharge times are long.
- In follow-up 2, using $k = \lfloor t/S \rfloor$. When $S$ divides $t$, this adds a round that never starts.

**How to say it in the interview:**

1. Restate the two clocks: usage time stops while the phone is off, and real time does not.
2. Confirm the two ties: ready exactly on its turn, and empty exactly at $t$.
3. Say that the order is fixed, so this is a simulation with one ready time per battery.
4. Explain the jump `clock = max(clock, ready[i])` and why it beats minute steps.
5. Trace example 1, and point out that the fourth use is partial.
6. State $O(n + U)$ with $U \le t$, then offer the closed formula if $t$ grows.
