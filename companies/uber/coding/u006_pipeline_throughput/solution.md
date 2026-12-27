# u006 solution: Maximize pipeline throughput under a scaling budget

The source gives no examples, so every example here is mine. The source also makes two claims that need care. Follow-ups 1 and 2 explain them.

**Clarifying questions:**

- Does one scaling step add the starting throughput, or does it double the current one? The formula `t[i] * (1 + x)` says that it adds `t[i]` each time.
- Are the scale counts whole numbers? Yes, and zero is allowed.
- Can a cost be zero? The source does not say. I allow it, and I raise an error when every cost is zero, because then no largest answer exists.
- Can a starting throughput be zero? I reject it, because such a service could never move.
- How large are `n`, the costs and the budget? This decides the integer type in Java or C++.

**Brute force:** Try every plan. Service $i$ can take from 0 to $B / c_i$ steps, where $B$ is the budget and $c_i$ is its cost. The number of plans is about $\prod_i (1 + B / c_i)$, which grows exponentially with the number of services. Checking one plan takes $O(n)$ time. The test file uses this method on tiny inputs.

**Optimal approach:** Use binary search on the answer. It is hard to choose all the counts at once, but it is easy to check one target throughput $T$. Service $i$ must reach at least $T$, so it needs exactly this many steps at the least:

$$x_i = \lceil T / t_i \rceil - 1 = \lfloor (T - 1) / t_i \rfloor$$

The cheapest bill for $T$ is $\sum_i x_i c_i$. The key insight is that a higher target never needs fewer steps, so this bill never falls as $T$ grows. The targets therefore split into an affordable group and an unaffordable group, and we want the last affordable one.

1. Set `low = min(t)`. This target needs no steps, so it is affordable.
2. Set `high` to the smallest value of $t_i (1 + \lfloor B / c_i \rfloor)$ over the services with a positive cost. Service $i$ cannot pass its own value even with the whole budget, so the pipeline cannot pass the smallest one.
3. Test the middle target, rounded up. If it is affordable, set `low = middle`. If it is not, set `high = middle - 1`.
4. Stop when `low == high`. That target is the answer.

Here is a trace of `t = [4, 2, 7]`, `cost = [3, 1, 6]` and `budget = 10`. The three caps are 16, 22 and 14, so `high` starts at 14.

| low | high | middle | bill | next step |
|---|---|---|---|---|
| 2 | 14 | 8 | 3 + 3 + 6 = 12 | It is too expensive, so `high = 7`. |
| 2 | 7 | 5 | 3 + 2 + 0 = 5 | It is affordable, so `low = 5`. |
| 5 | 7 | 6 | 3 + 2 + 0 = 5 | It is affordable, so `low = 6`. |
| 6 | 7 | 7 | 3 + 3 + 0 = 6 | It is affordable, so `low = 7`. |

The answer is 7.

**Why it is correct:** Two facts hold before every step. The target `low` is affordable, and every target above `high` is unaffordable. Both updates keep these facts true because the bill never falls. The final `low` is also reached exactly. If the cheapest plan for `low` gave a pipeline throughput above `low`, then `low + 1` would be affordable too, which contradicts the second fact.

**Why it is optimal:** Any correct method must read every starting throughput. Take a budget of 0 and a list of 2s, where the answer is 2. If a method skips one entry, that entry could be 1, and the answer would then be 1. So $\Omega(n)$ time is needed in the worst case. The binary search adds a factor of $\log U$, where $U$ is the size of the search range. I do not claim that this factor is necessary, but it is about 60 for 64-bit values.

**Complexity:** The time is $O(n \log U)$, with $U \le \min_i t_i (1 + \lfloor B / c_i \rfloor)$ over the services with a positive cost. The extra space is $O(1)$.

**Variants:**

1. **Return the plan:** Find the best target $T$ first, and then return $\lfloor (T - 1) / t_i \rfloor$ for each service. Every plan that reaches $T$ needs at least these counts, so this plan is the cheapest and has no wasted step. It takes $O(n)$ extra time.
2. **Price of a target:** This is the check itself without the early exit. It takes $O(n)$ time.
3. **Scaling limits:** Change the cap of service $i$ to $t_i (1 + \min(L_i, \lfloor B / c_i \rfloor))$, where $L_i$ is its limit. A free service uses $L_i$ alone. Any target up to the smallest cap needs at most $L_i$ steps from each service, so the check stays the same.

**Follow-ups:**

1. **Spending on the slowest service:** The answer depends on the exact rule. Spending the whole budget on the first bottleneck fails, because another service becomes the slowest. For `[2, 4]` with costs `[1, 1]` and budget 10, that plan stops at 4, and the best is 16 with 7 and 3 steps. The source says that a greedy on the bottleneck does not work at all, but this is too strong. A greedy that finds the slowest service again after every single step is correct. To beat the current minimum, every service at the minimum must take one more step, so each step it buys is forced. The tests compare this version with the brute force. Its real problem is speed. With a heap it takes $O(n + S \log n)$ time for $S$ steps, and $S$ can be close to the budget when the costs are small.
2. **Safe upper limit:** The source suggests `max(t) + budget` or any other safe bound, and the formula it names is not safe. Each step multiplies the starting value, so for `t = [10]`, `cost = [1]` and `budget = 5` the answer is 60, while the suggested limit is 15. The smallest cap $t_i (1 + \lfloor B / c_i \rfloor)$ is safe. Even $\min(t) \cdot (1 + B)$ is safe when every cost is at least 1.
3. **Rounding:** Use `(target - 1) // t[i]`. For `t[i] = 5` it gives 0 steps for target 5, 1 step for targets 6 to 10, and 2 steps for target 11. The plain `target // t[i]` gives one step too many at an exact multiple. For any target of at least 1 the formula also gives 0 when the target is below `t[i]`, so no special case is needed. Avoid floating-point `ceil`, because it loses accuracy above $2^{53}$.
4. **Fixed-size integers and speed:** Use 64-bit integers, because with my limits a cap can reach about $10^{18}$. Compute the middle as `low + (high - low + 1) / 2`, so that the sum cannot overflow. The tight cap also helps here. No target in the range needs more than $\lfloor B / c_i \rfloor$ steps from service $i$, so one product never passes $B$. If the loop stops as soon as the sum passes the budget, the sum stays at or below $2B$. The early stop also saves time on targets that are too high.
5. **Zero cost:** A free service never limits the answer, so it is left out of the cap. This also avoids a division by zero. If every service is free, the throughput has no largest value.
6. **A different gain per step:** Service $i$ now needs $\lceil (T - t_i) / g_i \rceil$ steps when $T > t_i$, and 0 steps otherwise. Here the check for $T \le t_i$ is required. The cap becomes $t_i + g_i \lfloor B / c_i \rfloor$. This needs $g_i \ge 1$. The bill still never falls as $T$ grows, so the same search works.

**Pitfalls:**

- The upper limit `max(t) + budget` gives answers that are too small.
- Rounding the middle down with `low = middle` can loop forever when `high = low + 1`.
- Spending exactly the budget is allowed, so the check fails only when the bill is strictly larger.
- `target // t[i]` counts one step too many when the target is a multiple of `t[i]`.
- Dividing the budget by a cost of zero crashes the cap calculation.

**Related practice:** The source lists LeetCode 410, 875 and 1011, which all search over the answer in the same way. It also advises writing the middle both as `(low + high) / 2` and in the form that cannot overflow.

**How to say it in the interview:**

1. "The pipeline is as fast as its slowest service, so I want to maximize a minimum under a budget."
2. "I first ask about zero costs, whole-number steps and the size of the numbers."
3. "Choosing the counts directly is hard, but for a fixed target the count for each service is forced. It is the target divided by the start, rounded up, minus one."
4. "The total price never falls as the target grows, so I can binary search for the last affordable target."
5. "For the upper limit I give each service the whole budget and take the smallest result. The time is $O(n \log U)$ with constant extra space."
6. "I test an exact multiple, a budget that is spent exactly, a budget of zero, and a single service with a large answer."
