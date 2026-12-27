# i016: Solution

**Clarifying questions:**

- Must I use all `k` stops, or may I leave some unused? The report says that all of them are used.
- Can a stop go only between segments, with at most one per gap? The problem card says yes.
- Are all times positive integers? The card says yes, and the method depends on it.
- How large are `n` and the times? With $n = 10^5$ and times up to $10^9$, the total can reach $10^{14}$.
- Do you want only the value, or also where the stops go? The card asks for the value.

Below, $S$ is the sum of `times` and $M$ is the largest single time.

**Brute force:** Try every choice of $k$ gaps out of $n - 1$. With running sums, one choice costs $O(k + 1)$ to check, so the total is $O\left(\binom{n-1}{k}(k+1)\right)$ after $O(n)$ setup.

Dynamic programming is the usual next step. Let `best[j][i]` be the answer for the first `i` segments with `j` stops. The last stretch starts at some `p`, so `best[j][i]` is the minimum over `p` of `max(best[j-1][p], prefix[i] - prefix[p])`. This takes $O(k n^2)$ time and $O(n)$ space with one row. For non-negative times the best `p` only moves right as `i` grows, so a moving pointer lowers the time to $O(kn)$. That is still up to $10^{10}$ steps here.

**Optimal approach:** The key insight is to turn the question around. Finding the best value directly is hard, but it is easy to check whether a given limit is possible.

1. Fix a limit that is at least $M$. Walk along the trail and keep adding segments to the current stretch. When the next segment would push the sum above the limit, place a stop before it and start a new stretch. This uses the fewest stops for that limit.
2. The limit works when that count is at most $k$.
3. A larger limit never needs more stops, so the answers to "does this limit work?" go from no to yes once. Binary search finds the first yes.
4. Search from $M$ to $S$. The answer cannot be below $M$, because some stretch holds the largest segment. The limit $S$ works with no stops.

For `[7, 2, 5, 10, 8]` and `k = 2`, the search range is 10 to 32:

| Limit tried | Stretches | Stops | Works |
|---|---|---|---|
| 21 | `[7, 2, 5]`, `[10, 8]` | 1 | yes |
| 15 | `[7, 2, 5]`, `[10]`, `[8]` | 2 | yes |
| 12 | `[7, 2]`, `[5]`, `[10]`, `[8]` | 3 | no |
| 14 | `[7, 2, 5]`, `[10]`, `[8]` | 2 | yes |
| 13 | `[7, 2]`, `[5]`, `[10]`, `[8]` | 3 | no |

The range closes at 14, which is the answer.

**Why it is optimal:** The result is correct for three reasons.

- **Greedy uses the fewest stops:** Compare greedy with any other plan that respects the limit. By induction, the $j$-th stop of greedy is at least as far along the trail as the $j$-th stop of the other plan. If greedy starts a stretch at or after the other plan does, then the other plan's stretch end is also within reach for greedy, because dropping positive times from the front only lowers the sum. So greedy never needs more stops.
- **"At most k" gives "exactly k":** If a limit needs fewer than $k$ stops, add stops in unused gaps. There are $n - 1 \ge k$ gaps, so enough exist. Cutting a stretch of positive times gives two smaller sums, so the limit still holds. In the other direction, a plan with exactly $k$ stops is also a plan with at most $k$ stops.
- **The search ends on the smallest limit that works:** All times are integers, so the best value is an integer in the range from $M$ to $S$.

Any correct method needs $\Omega(n)$ time in the worst case, because with $k = 0$ the answer is the sum and every time affects it. This method is above that bound by the factor for the binary search. Linear-time methods for this path partition problem exist in the research literature, but they are much harder to write, and I would not try one in an interview.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `minimize_longest_hike` | $O(n \log S)$ | $O(1)$ |
| `minimize_longest_hike_up_to` | $O(n \log S)$ | $O(1)$ |
| `place_rest_stops` | $O(n \log S)$ | $O(k)$ for the result |
| `minimize_largest_sum_any_sign` | $O(n + k n^2)$ | $O(n)$ |
| `solve_text` | $O(n \log S)$ | $O(n)$ for the parsed text |

At the stated limits $S \le 10^{14}$, so the search makes at most 47 passes over the list.

The range can also be made smaller. The answer is at most $\lfloor S/(k+1) \rfloor + M$. To see this, use that value as the limit and suppose that greedy places at least $k + 1$ stops. Each of the first $k + 1$ stretches was closed because its sum plus the next segment passed the limit, so each sum is above $\lfloor S/(k+1) \rfloor$. The sums are integers, so each one is above $S/(k+1)$, and together they pass $S$. That contradicts the total. With $M$ as the lower end, the range is then at most $S/(k+1)$ wide. The code keeps the simpler range from $M$ to $S$.

**Variants:**

1. **Return the stops:** First find the best limit, and then run greedy once more to record the stops. Greedy may use too few, so the code also stops when the number of gaps left equals the number of stops still owed. From that point each remaining segment is its own stretch, which is within the limit because the limit is at least $M$.
2. **At most k stops:** For positive times this has the same answer as exactly $\min(k, n - 1)$ stops, because an extra stop never makes the longest stretch longer. The check "needs at most $k$ stops" is already the right one, and a large `k` needs no special case.
3. **Zero and negative values:** Two facts break when values can be negative. A longer stretch can have a smaller sum, so greedy is no longer safe, and an extra cut can make the result worse. For `[5, -4]`, no cut gives 1 and one cut gives 5. The dynamic program makes no assumption about signs, so the code uses it. Zeros alone cause no trouble for the binary search, because adding a zero never lowers a sum.

**Follow-ups:**

1. **Proof and "exactly":** Greedy reaches at least as far as any other plan after each stop, so its count is the minimum. Spare stops go into any unused gaps, and with positive times that never raises the maximum. The promise $k < n$ makes sure that enough gaps exist.
2. **Recursion with memoization:** The candidate in the report took the task as dynamic programming, tried this route and ran out of time. There are about $n(k+1)$ states, and each one tries up to $n$ places for the next stop. That is $O(k n^2)$ time and $O(kn)$ memory. With $n = 10^5$ and $k = 5 \times 10^4$, there are billions of states before counting the choices. Recursion by segment also passes Python's default depth of 1,000. I would present it as a correct first step and then say why the limits rule it out.
3. **Number sizes:** The sum can reach $10^{14}$, which does not fit in 32 bits. I use `long` in Java and `long long` in C++ for the sum, the limits and the running total. I also write `low + (high - low) / 2` out of habit. Python integers do not overflow.
4. **Many queries with small k:** I store running sums once in $O(n)$. Times are positive, so the running sums increase, and binary search finds the end of each greedy stretch. One check costs $O(k \log n)$ and can stop early after $k + 1$ stretches, so a query costs $O(k \log n \log S)$. The plain scan is better when $k \log n$ is larger than $n$. If queries repeat, I cache the answer for each `k`.
5. **Only some gaps allowed:** Segments with no allowed gap between them must stay together, so I add them into one block. Then I solve the same problem on the blocks. If there are fewer allowed gaps than `k`, no valid plan exists.
6. **Decimal times:** If the times have a fixed number of decimal places, I scale them to integers and keep an exact answer. Otherwise I search on real numbers for a fixed number of rounds and return a value within a stated tolerance. I can also run greedy at the final working limit and report its longest stretch, which is a value that a real plan reaches. It is exact when the tolerance is smaller than the gap between different stretch sums.
7. **Longest shortest stretch:** I search for the largest limit such that at least $k + 1$ stretches each reach it. Greedy now closes a stretch as soon as its sum reaches the limit. The test is "at least $k + 1$ stretches", because extra stretches can be merged, and leftover segments join the last stretch.

**Pitfalls:**

- Starting the search below $M$ breaks the greedy check, because one segment can be larger than the limit and the count then means nothing.
- Comparing the number of stretches with `k` is off by one. There are `k` stops but `k + 1` stretches.
- Using `>=` where the sum equals the limit rejects a stretch that fits.
- Testing for exactly `k` stops in the check is wrong. A generous limit needs fewer stops and still works.
- Returning greedy's stops without the spare ones gives fewer than `k` positions.
- Cutting the trail near equal shares of $S$ looks natural, but one large segment can make those cuts poor.

**How to say it in the interview:**

1. "I will restate it: I cut a list of positive times into `k + 1` non-empty runs and make the largest run as small as possible."
2. "A direct solution is dynamic programming over the position and the stops used. It is correct, but it costs $O(kn^2)$, and `n` can be 100,000."
3. "The reverse question is easier. If you give me a limit, I can walk once and count the fewest stops that respect it."
4. "A larger limit never needs more stops, so I can binary search between the largest segment and the total."
5. "I accept a limit when it needs at most `k` stops. Spare stops only split runs, so exactly `k` is also possible."
6. "I will trace the first example, then test `k = 0`, `k = n - 1` and equal times. The time is $O(n \log S)$ with constant extra space."
