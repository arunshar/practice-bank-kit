# j064: Solution

**Clarifying questions:**

- Is availability fixed for one run, or can it change between requests?
- Is the history counted per (country, currency) group, or per bank across all groups?
- Are the weights integers, and do they add up to 100?
- What should happen for a bank or group with no weight?
- When the mode says round-robin, do you want strict turns or the fewest requests?

**Brute force:** For each request, scan the earlier answers of the same group and recount every bank. Then apply the rule. With $N$ requests and $k$ banks in the group, this costs $O(N^2 k)$ in the simplest form. It is a good test oracle, and the tests use it.

**Optimal approach:** Start with the simple router. Keep a dictionary of counts per group, and scan the available banks on each request. This is `PartnerRouter`, and it costs $O(k)$ per request.

The key insight for the fixed-availability case is that the picks of a group repeat. With equal turns, they repeat after $k$ requests. With weights, they repeat after $P = W / g$ requests, where $W$ is the total available weight and $g$ is the greatest common divisor of the weights. So `route_requests` computes at most one period per group and then reads the answer by position.

All arithmetic uses integers. The score $w_i n - c_i W$ is the target $n w_i / W$ minus the count $c_i$, multiplied by $W$. So the rule picks the bank that is furthest behind its target.

**Why it is optimal:** Any program must read the input and write $N$ answers, so it needs time at least linear in $N$ plus the input size. The batch version adds only the cost of one period per group.

- When the weights of each group add up to 100, $P \le 100$. The extra work is then at most $100 \cdot 1000 = 10^5$ bank checks.
- With equal turns, the extra work is at most $\sum k_g^2 \le 10^6$.
- When the weights are huge and share no divisor, the period can exceed $N$. The cost is then $O(Nk)$, and I do not claim that this case is optimal.

**Why the picks repeat:** Let $c_i$ be the counts before request $n$ while availability is fixed. The counts add up to $n-1$. So the scores add up to $Wn - W(n-1) = W > 0$. The largest score is therefore positive.

1. The picked bank has $c_i < n w_i / W$. After the pick, its count is below $n w_i / W + 1$. So no bank is ever a full request or more ahead of its target.
2. At $n = P$, each count is below $w_i / g + 1$. Counts are integers, so each is at most $w_i / g$. Both sides add up to $P$, so every count equals $w_i / g$.
3. At request $P + m$, each score is $w_i (P + m) - (w_i/g + c'_i) W = w_i m - c'_i W$. Here $c'_i$ counts only the picks after request $P$. This is the score at request $m$, so the sequence starts again.

**Complexity:** Let $S$ be the size of the input maps and $k_g$ the number of banks in group $g$.

| Version | Time | Extra space |
|---|---|---|
| `PartnerRouter.route` | $O(k_g)$ per request | one counter per bank and group |
| `route_requests` | $O(S + N + \sum_g \min(N_g, P_g) k_g)$ | $O(S + N)$ |
| `RotatingRouter.route` | $O(k_g)$ worst case per request | one position per group |

**Variants:**

- **Banks go down and come back:** The stored picks are no longer valid, because the counts can now be uneven. `PartnerRouter` scans on every request. A bank with weight 0 still gets nothing while the total is positive. The reason is that the available counts add up to at most $n-1$, so the scores still have a positive sum.
- **A clean start after a change:** `ResetOnChangeRouter` drops the counts of each affected group. The split is then correct from the change onward, and the old imbalance is never repaid.
- **Turns in list order:** `RotatingRouter` stores the position after the last pick. With fixed availability it gives the same answers as Part 1. After a bank goes down or returns, the two can differ.

**Follow-ups:**

1. **Is it really round-robin?** The two rules give the same answers while the set of available banks is fixed, as in the given input. They differ after a change, because the fewest-requests rule remembers the past and strict turns do not.
2. **A bank returns after an hour:** Under the literal rule, it receives every new request until it catches up. For example, two equal banks and 1,000 requests during the outage give the returning bank the next 1,000 requests. That is risky for a bank that just recovered. I would reset the group's counts, or use a running credit per bank. In the credit method, you add $w_i$ to each available bank's credit, pick the largest credit, and subtract $W$ from the winner. It gives the same picks as the score rule while availability is fixed. A bank that is down collects no credit, so its state does not depend on the length of the outage. This credit method is not in `solution.py`.
3. **Drift:** With fixed availability, no bank is a full request or more ahead of $n w_i / W$. The deviations add up to 0, so with $k \ge 2$ banks no bank is $k-1$ or more requests behind. The counts match the weights exactly after every $P$ requests.
4. **Many banks per group:** For equal turns, a queue of the available banks gives $O(1)$ per request. For weights, the stored period gives $O(1)$ per request after the first pass. If availability changes often, the scores grow at different rates as $n$ grows, so a plain heap keyed on the score goes stale. With at most 1,000 banks, I would keep the scan and measure first.
5. **Many processes:** One option is a shared atomic counter per group, such as an increment in a data store. Each process reads the next position and looks it up in the same stored period. Another option is for each process to apply the split on its own. Each process is then close to the target, and the total error can grow with the number of processes. Availability changes need a version number, so that all processes switch to the same period.
6. **Weight changes:** Build a new table with a version number and swap it in one step. Restart the group's counts, so that the old weights do not cause a burst.
7. **Rejection or timeout:** A clear rejection can be retried on another bank of the group. A timeout is different, because the first bank may have processed the payment. I would query its status with an idempotency key before sending the payment elsewhere. I would also count the failure, and mark the bank unavailable after repeated failures.

**Pitfalls:**

- One count per bank across all groups is wrong. `bank_of_america` appears in two US groups, and each group has its own history.
- A string such as `"false"` is truthy in Python. The code accepts only real booleans.
- Floating-point percentages can break exact ties. Keep the score in integers.
- Using `>=` while searching for the maximum gives the tie to the later bank.
- Including an unavailable bank's weight in $W$ changes the split.
- The `weights` key is `"US:USD"`, while `partners` is nested by country and then currency.
- A zero total needs its own branch. Otherwise every score is 0 and the first bank takes everything.

**Working with the assistant in an AI-enabled round:** The report names this round type. State the rules and the tie rule yourself before you prompt. Ask for Part 1 first with a test from the example. Read the diff, and check the per-group counts and the tie direction. Then ask for Part 2 with a hand-traced 70 to 30 case. Say what you accept, what you change and why.

**How to say it in the interview:**

1. "I will treat each (country, currency) pair as its own group with its own counts, and ties go to the earlier bank."
2. "Part 1 is a filter for available banks followed by a minimum over counts. I will write that and run the example."
3. "Part 2 keeps the same loop and changes only the score. The score shows how far a bank is behind its target, in integers."
4. "I will test a 70 to 30 split by hand, an unavailable bank, a zero total and a group with no bank."
5. "Each request costs one scan of the group. If availability is fixed, the picks repeat, so I can store one period."
6. "In production I would ask about recovery bursts, shared counters across processes and retries after timeouts."
