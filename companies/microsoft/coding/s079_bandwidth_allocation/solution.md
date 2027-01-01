# s079 solution: Serve the most requests within a bandwidth limit

**Clarifying questions:**

- Is an endpoint all or nothing, or can it run on part of its bandwidth?
- Can I start an endpoint more than once?
- Is the limit inclusive, and can one endpoint need more than the whole server has?
- How large are $n$ and the total bandwidth? The table below depends on their product.
- Do you want only the total, or the chosen endpoints too?

I use $B$ for the total bandwidth, $w_i$ for the need of endpoint $i$, and $v_i$ for its requests.

**Brute force:** I try every subset of endpoints, skip the ones that need more than $B$ units, and keep the best total. There are $2^n$ subsets, and each takes $O(n)$ to add up. The time is $O(n \cdot 2^n)$ and the extra space is $O(n)$. This works for about 20 endpoints, and the assessment allows 100.

**Optimal approach:** This is the 0/1 knapsack problem. Bandwidth is the weight, and requests are the value. The key insight is that many subsets leave the same amount of bandwidth, and the endpoints still to come care only about that amount. So one best total per amount is enough.

1. Let `best[c]` be the most requests from the endpoints processed so far when they may use at most $c$ units. It starts at 0 everywhere.
2. For each endpoint, visit $c$ from $B$ down to $w_i$ and set `best[c] = max(best[c], best[c - w_i] + v_i)`.
3. Return `best[B]`.

The first option leaves the endpoint off, and the second one switches it on. The downward order matters. The cell `best[c - w_i]` has not been updated for this endpoint yet, so the endpoint cannot count twice. The code also lowers $B$ to the sum of all needs, because more bandwidth than that cannot be used.

**Trace:** Take capacity 4 with (weight, value) pairs (2, 3), (1, 2), (3, 4).

| After item | `best[0..4]` |
|---|---|
| start | 0, 0, 0, 0, 0 |
| (2, 3) | 0, 0, 3, 3, 3 |
| (1, 2) | 0, 2, 3, 5, 5 |
| (3, 4) | 0, 2, 3, 5, 6 |

The last value comes from `best[1] + 4 = 6`.

**Why it is correct:** I use induction on the number of endpoints processed. A best choice from the first $i$ endpoints within $c$ units either leaves endpoint $i$ off or switches it on. In the first case, its total is the old `best[c]`. In the second case, the rest is a choice from the first $i-1$ endpoints within $c - w_i$ units. That rest must be a best one, because a better one would improve the whole choice. The update takes the larger of the two cases.

**Why it is optimal:** The answer is the exact maximum by the argument above. For the running time, I can prove only that a correct method must read every request count in the worst case. If every endpoint fits alone, has 1 request and needs all $B$ units, the answer is 1. Changing one unread request count to 2 changes the answer, so $\Omega(n)$ reads are needed. The table takes more time than that, and I do not claim that it is the fastest possible method. The 0/1 knapsack problem is NP-hard, so no algorithm that is polynomial in the number of input digits is known. The $O(nB)$ time is called pseudo-polynomial, because $B$ is a number in the input and not its length. Here $nB$ is at most $10^7$, which tells me that the table is the expected answer.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `get_max_requests`, `max_total_value` | $O(nB)$ | $O(B)$ |
| `choose_endpoints` | $O(nB)$ | $O(nB)$ bytes |
| `max_requests_partial` | $O(n \log n)$ | $O(n)$ |
| `max_requests_with_copies` | $O(nB)$ | $O(B)$ |
| `get_max_requests_wide` | $O(2^{n/2})$ | $O(2^{n/2})$ |

The table counts one arithmetic operation as one step. The largest stated bandwidth case needs $10^7$ cell updates, and the largest generic case needs $2 \cdot 10^7$.

**Variants:**

1. **Generic form:** It is the same problem with other names, so `get_max_requests` calls `max_total_value`. The generic limits promise that every item fits alone. The bandwidth wording does not, and Example 2 has an endpoint of 500 units with a limit of 200. The loop range is empty for such an endpoint, so the code needs no special case.
2. **Text input:** `solve_text` splits the text, checks that every token has only ASCII digits, and checks that the number of tokens is $2 + 2n$. The weights are then every second token from position 2, and the values are every second token from position 3.

**Follow-ups:**

1. **Return the endpoints:** For each endpoint and each $c$, I save one byte that says whether the endpoint raised `best[c]`. Then I walk from the last endpoint to the first, starting at $c = B$. When the byte is 1, I keep the index and subtract its need. The byte table takes about 10 MB for 100 endpoints and $B = 10^5$, and single bits would take one eighth of that.
2. **Most requests per unit first:** This is wrong when endpoints are all or nothing. On Example 1, that order takes the endpoints of 50, 100, 100 and 200 units and serves 725 requests. The best answer is 763. The rule leaves 50 units unused, and it cannot undo an early choice.
3. **Partial endpoints:** Now the ratio order is right. Suppose a plan gives units to an endpoint with a lower ratio while one with a higher ratio is not full. Moving a small amount of bandwidth to the higher ratio does not lower the total and raises it when the ratios differ. So I sort by $v_i / w_i$, fill in that order, and cut the last endpoint. Example 1 gives $725 + 450/7$, about 789.3. This number is also an upper bound for the all-or-nothing problem, which helps a branch and bound search.
4. **Many copies:** I run the inner loop upward. The cell `best[c - w_i]` may then already include this endpoint, and that is now allowed. I do not lower $B$ to the sum of the needs, because copies have no fixed total need.
5. **Huge bandwidth, at most 40 endpoints:** A table with $10^{15}$ cells is too large. I split the endpoints into two halves of at most 20. For each half, I list the (bandwidth, requests) totals of its subsets and drop every total that costs at least as much as another one without serving more. Merging one endpoint at a time keeps the list sorted, and the list has at most $2^{20}$ entries. Then I walk the left list upward and the right list downward, and I pair each left total with the best right total that fits. The work is $O(2^{n/2})$, because the list sizes at most double at each merge and the final walk is linear.
6. **Huge bandwidth, hundreds of endpoints:** When the request counts are small, I swap the two roles. Let $V$ be the sum of all requests. I store `least[t]`, the smallest bandwidth that serves exactly $t$ requests, and I return the largest $t$ with `least[t]` at most $B$. The time is $O(nV)$. When the requests are huge too, I accept an approximate answer. I drop the endpoints that do not fit alone, and I return 0 if no requests are left. Let $v_{\max}$ be the largest remaining request count. I divide all requests by $K = \varepsilon v_{\max} / n$, round down, and run the same table. Each chosen endpoint loses less than $K$, so the total loss is at most $\varepsilon v_{\max}$. The best answer is at least $v_{\max}$, so the result is at least $(1 - \varepsilon)$ of it. The scaled total is at most $n^2 / \varepsilon$, so the time is $O(n^3 / \varepsilon)$.

**Related problems:** The source links this question to "Partition Equal Subset Sum" and "Ones and Zeroes". The first asks whether a subset reaches exactly half of the total. The second is the same table with two limits, one for zeros and one for ones.

**Pitfalls:**

- An upward inner loop uses an endpoint twice. With needs 2 and 3, requests 7 and 1, and limit 4, it returns 14 where 7 is correct.
- The inner loop must include $c = w_i$, because an exact fit is allowed.
- An endpoint can need more than the whole server has. A table that assumes $w_i \le B$ reads a wrong cell or fails.
- The total can reach $100 \cdot 10^9 = 10^{11}$, which overflows a 32-bit integer. In Java or C++, the table needs a 64-bit type.
- A two-dimensional table of 64-bit numbers takes about 80 MB at the largest bandwidth size, and one row takes less than 1 MB.
- A weight of 0 or below would read the current cell or a cell past it, so the code rejects it.

**How to say it in the interview:**

1. "Each endpoint is on or off, it costs bandwidth and it earns requests. I want the most requests within the limit, so this is a 0/1 knapsack."
2. "Trying every subset takes $2^n$, and $n$ can be 100. Sorting by requests per unit fails too. On the first example it gives 725, and the answer is 763."
3. "I keep `best[c]`, the most requests within $c$ units so far. For each endpoint I take the better of leaving it off and switching it on."
4. "I go through the capacities downward, so that each endpoint counts at most once."
5. "This takes $O(nB)$ time, about ten million steps, and $O(B)$ space. I use 64-bit totals, because the sum can reach $10^{11}$."
6. "I would test an exact fit, an endpoint that is too large, and a single endpoint with room for two copies."
