# d017 solution: Slowest speed that still meets the deadline

The source compares this question to LeetCode 875 (Koko Eating Bananas). It gives no examples, so every example here is mine.

**Clarifying questions:**

- Can the dasher use the rest of an hour on another order? The source says no, and this rule decides the rounding, so confirm it first.
- Is `hours` at least the number of orders? If it may be smaller, I return `None`, because each order needs an hour of its own.
- Must the speed be a whole number? Yes, and the smallest speed I return is 1.
- Can a workload be zero? I reject it, because an empty order would take no hours and break the rule above.
- How large can the numbers get? This matters in languages with fixed-size integers.

**Brute force:** Try speed 1, then 2, and so on, and stop at the first speed that finishes in time. Each try adds up the hours of all $N$ orders. With $W$ as the largest workload, this takes $O(N \cdot W)$ time and $O(1)$ extra space. A workload of $10^{18}$ makes it useless.

**Optimal approach:** Use binary search on the answer. At speed $K$ an order of size $w$ takes $\lceil w/K \rceil$ hours, so the whole list takes

$$T(K) = \sum_i \lceil w_i / K \rceil$$

hours. The key insight is that a faster dasher never needs more hours, so $T(K)$ never rises as $K$ grows. The speeds therefore split into two groups. The slow speeds fail, and every speed from some point on works. We want the first speed that works.

1. Return 1 for an empty list, and return `None` when `hours` is below $N$.
2. Set `low = 1` and `high = W`. Speed $W$ finishes every order in one hour, so it takes $N$ hours and works.
3. Test the middle speed. If it works, set `high = middle`, because the answer may be `middle` itself.
4. If it fails, set `low = middle + 1`.
5. Stop when `low == high`. That speed is the answer.

Here is a trace of `[5, 9, 4, 12]` with 7 hours.

| low | high | middle | hours needed | next step |
|---|---|---|---|---|
| 1 | 12 | 6 | 1 + 2 + 1 + 2 = 6 | It works, so `high = 6`. |
| 1 | 6 | 3 | 2 + 3 + 2 + 4 = 11 | It fails, so `low = 4`. |
| 4 | 6 | 5 | 1 + 2 + 1 + 3 = 7 | It works, so `high = 5`. |
| 4 | 5 | 4 | 2 + 3 + 1 + 3 = 9 | It fails, so `low = 5`. |

The answer is 5.

**Why it is correct:** Two facts hold before every step. The speed `high` works, and every speed below `low` fails. Both updates keep these facts true because $T(K)$ never rises. When the two ends meet, that speed works and every smaller one fails.

**Why it is optimal:** Two separate arguments apply.

- Every workload must be read when `hours` is at least $N$. Suppose an algorithm skips one workload and returns $K$. Set that workload to $K \cdot H + 1$, where $H$ is `hours`. It alone now needs more than $H$ hours, so the answer is wrong. This gives a lower bound of $\Omega(N)$.
- Suppose the algorithm may only ask "does speed $K$ work?", and knows only that the answers switch once from no to yes among $W$ speeds. Each question has two outcomes, so telling $W$ cases apart takes at least $\lceil \log_2 W \rceil$ questions in the worst case. Binary search meets this bound.

These arguments do not prove that $O(N \log W)$ is the best possible for an algorithm that uses the workloads in some other way.

**Complexity:** The time is $O(N \log W)$ and the extra space is $O(1)$, counting each arithmetic step as one step. For $N = 100{,}000$ and $W = 10^{18}$ there are at most 60 rounds. The search can also start at $\lceil \sum w_i / H \rceil$, because no slower speed can clear the total. That often saves rounds, but it does not change the bound above.

**Variants:**

1. **No lost time:** The hours act like one long shift, so the dasher needs $K \cdot H \ge \sum w_i$. The answer is $\max(1, \lceil \sum w_i / H \rceil)$ in $O(N)$ time. This shows that the lost-hour rule is what makes the base problem need a search.
2. **Free sharing:** The team has $M \cdot H$ dasher-hours. An order uses $\lceil w/K \rceil$ of them, and any split over dashers and hours is allowed. A speed works exactly when the sum of these is at most $M \cdot H$. The time is $O(N \log W)$.
3. **Handoff only:** Two pieces of one order cannot run in the same hour, so each order also needs $\lceil w/K \rceil \le H$. The two conditions together are enough. Lay the orders end to end, then cut that line into $M$ shifts of $H$ hours. An order that crosses a cut ends one shift and starts the next. Its two pieces do not overlap in time, because the order is at most $H$ hours long. This is McNaughton's wrap-around rule. The time is $O(N \log W)$.
4. **One owner:** The check must now pack whole durations into $M$ shifts of $H$ hours. Asking whether speed 1 works is exactly the bin packing decision problem, so the variant is NP-hard. The code is exact for at most 12 orders. For each set of orders it stores the fewest closed shifts and then the least time used in the open shift. One check takes $O(N \cdot 2^N)$ time and $O(2^N)$ space. For larger inputs, a rule such as "longest order first, to the least busy dasher" gives a speed that works but may be higher than needed.
5. **One owner, fixed order:** Keep the time at which each dasher becomes free in a min-heap, and give the next order to the earliest one. One check takes $O(N \log M)$ time. Binary search still needs proof that a faster speed never hurts. Sort the free times of the slow and the fast run. If each fast time is at most the matching slow time, adding a shorter duration to the smallest one keeps that true. By induction the fast run never finishes later.

In variants 2 to 5 the largest workload is still a good upper limit. Every order then takes one hour, so a speed exists exactly when $N \le M \cdot H$.

**Follow-ups:**

1. **Why the largest workload is enough:** At speed $W$ every order already takes one hour, and an order can never take less than one hour. A higher speed therefore saves nothing, so the smallest working speed is at most $W$. The total workload is also a correct upper limit. It is looser, and since the total is at most $N \cdot W$, it costs about $\log_2 N$ extra rounds at most.
2. **Rounding up with whole numbers:** Use `(w + K - 1) // K`. Write $w = qK + r$ with $0 \le r < K$. If $r = 0$, adding $K - 1$ does not reach the next multiple, so the result is $q$. If $r \ge 1$, it does, so the result is $q + 1$. Do not use `math.ceil(w / K)`, because `/` goes through floating point. For $w = 2^{53} + 1$ and $K = 1$ it loses the last unit.
3. **Priority order:** With one dasher and one shared deadline, nothing changes. The total is a sum, and a sum does not depend on the order of its terms. Priority does change when each order finishes, so it matters once orders have their own deadlines (follow-up 5). It can also matter with several dashers when each order has one owner. In variant 5, `[1, 1, 2]` needs speed 2 but `[2, 1, 1]` needs only speed 1.
4. **Several dashers:** The binary search stays, and only the check changes. I first ask how an order may be shared. With free sharing, compare the sum with $M \cdot H$. With handoffs, also require each order to fit in $H$ hours. With one owner per order, the sum test is necessary but not sufficient. Three 2-hour orders have a sum of 6 and two dashers have 6 hours, yet each dasher can fit only one of them in a 3-hour shift. That case is bin packing.
5. **Own deadlines:** For one speed, do the orders by earliest deadline and check that each running total is in time. If a valid schedule has a later deadline directly before an earlier one, swapping the two keeps both in time. Repeating this gives the earliest-deadline schedule, so that schedule is enough to test. Sort once, then search. The time is $O(N \log N + N \log W)$. Here speed $W$ can also fail, so test it first and return `None` if it does.
6. **Fixed-size integers:** Three sums can overflow a 32-bit type: `w + K - 1`, `low + high` and the total hours. Use 64-bit integers, write `low + (high - low) / 2`, and stop adding as soon as the total passes `hours`. With my limits of $10^{18}$, the running total then stays at or below $2 \cdot 10^{18}$, which fits. Two values in the variants can still pass 64 bits: the total workload in variant 1 and the product $M \cdot H$ for a team. Use a wider type for those. `(w - 1) / K + 1` also avoids the first overflow when $w \ge 1$. Python integers do not overflow.

**Pitfalls:**

- Dividing the total workload by `hours` solves variant 1, which is a different problem.
- Searching from speed 0 leads to a division by zero.
- Writing `high = middle - 1` in this loop form can skip the answer.
- Forgetting the case of fewer hours than orders makes the search return $W$, although $W$ fails.
- Using the plain sum test for several dashers is wrong when an order cannot be shared.

**How to say it in the interview:**

1. "I want to confirm one rule first. If an order finishes early, is the rest of that hour lost? Then each order's hours round up on their own."
2. "I also want to confirm that there are at least as many hours as orders. Otherwise no speed works, and I will return `None`."
3. "A higher speed never needs more hours, so the speeds are failing up to some point and working after it. I can binary search for the first one that works."
4. "The range is 1 to the largest order, because at that speed every order already takes the minimum of one hour."
5. "I will write the check with integer rounding, then trace a small case and test one order, hours equal to the number of orders, and very large workloads."
6. "The time is $O(N \log W)$ with constant extra space. For several dashers I keep the search and change only the check, and the new check depends on whether an order can be shared."
