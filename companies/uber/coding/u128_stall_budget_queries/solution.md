# u128: Most items a budget can buy from a starting stall, solution

**Clarifying questions:**

- Do positions count from 1? The statement says yes.
- May I spend the whole budget exactly? The statement says yes, and the second query of the first example depends on it.
- Can I walk past a stall, and can I buy at most one item at each stall? Yes to both.
- Are the prices guaranteed to be non-decreasing? The statement promises it, and my code checks it.
- Can a price be 0 or negative? I allow 0 and reject negative prices.
- How large are `n` and `q`? The source gives no upper limit, so I avoid work that grows with $n \cdot q$.

**Brute force:** For each query, walk right from the starting stall and buy each item until the next one costs more than the money that is left. This is correct, for the reason given below. It takes $O(n)$ time per query and $O(nq)$ in total. For $n = q = 200{,}000$ that can reach $4 \times 10^{10}$ steps.

**Optimal approach:** Two facts make each query fast.

1. **Buy from the start without gaps:** Suppose the best plan buys $m$ items. Replace them with the first $m$ stalls from the start. The $j$-th stall from the start is never more expensive than the $j$-th item of the plan, because prices do not go down. The new plan costs no more, so it also fits the budget.
2. **The cost of a block is one subtraction:** Let `prefix[r]` be the total price of stalls 1 to $r$, with `prefix[0] = 0`. Stalls `start` to $r$ cost `prefix[r] - prefix[start - 1]`.

So I need the largest $r$ with `prefix[r] <= prefix[start - 1] + budget`. Prices are not negative, so `prefix` is non-decreasing, and a binary search finds $r$. In Python, `bisect_right(prefix, limit, lo=start)` returns the first index whose value is above the limit, and $r$ is one less. The answer is $r - (\text{start} - 1)$.

This is the first source example. The totals are `prefix = [0, 3, 7, 12, 17, 24]`.

| Start | Budget | Limit | Largest $r$ with `prefix[r] <= limit` | Answer |
|---|---|---|---|---|
| 2 | 10 | 3 + 10 = 13 | 3, because 12 fits and 17 does not | 3 - 1 = 2 |
| 1 | 24 | 0 + 24 = 24 | 5, because 24 fits exactly | 5 - 0 = 5 |
| 5 | 5 | 17 + 5 = 22 | 4, because 24 does not fit | 4 - 4 = 0 |

**Why it is optimal:** Reading the prices takes $\Omega(n)$ time in the worst case. Take the prices $2, 4, \dots, 2n$, one query from stall 1, and the budget $n(n+1)$, which is their exact sum. The answer is $n$. Suppose a method never reads price $j$. Raise that price from $2j$ to $2j + 1$. The list is still in order, the sum is now over the budget, and the right answer drops to $n - 1$. The method sees no difference, so it is wrong on one of the two inputs. Writing the answers takes $\Omega(q)$ time as well. My method matches $\Omega(n + q)$ up to the logarithmic factor of the search. I do not claim that this factor is needed.

**Complexity:** The time is $O(n + q \log (n + 1))$. This covers the input checks, the running totals, and one binary search per query. The extra space is $O(n)$ for the totals, and the output holds $q$ numbers. These bounds count one addition or comparison as one step.

**Variants:**

1. **No walking past:** The cost of a block of neighboring stalls does not depend on the order of the prices. The same totals and the same search give the answer, and only the check for sorted prices goes away. Both functions share one helper, `_buy_in_a_row`.
2. **Prices in any order:** The best plan now buys the cheapest items among the stalls from `start` to $n$. I answer the queries from the largest start to the smallest, and I add one stall at a time. Each stall has a rank, which is its place in the list sorted by price. Two Fenwick trees over the ranks store how many added stalls fall in a range and what they cost. A Fenwick tree is an array in which each entry sums a block of entries, so one update touches at most $\lfloor \log_2 n \rfloor + 1$ entries. For a query, I walk down the tree from the largest block size. I take a block when the remaining money can pay for all of it, and then I halve the block size. The time is $O((n + q) \log (n + 1))$ and the extra space is $O(n + q)$.

**Follow-ups:**

1. **Exact budget:** The choice between `bisect_right` and `bisect_left` decides it. With `bisect_left`, the search stops at the first total that is equal to the limit, so a purchase that uses the whole budget is lost. In the first example, the second query would return 4. Free items have the same problem, because they create equal totals. `bisect_right` goes past all of them, and that is what I want.
2. **Integer types:** Use 64-bit integers for the running totals and for the limit. For example, $10^5$ stalls with a price of $10^5$ each cost $10^{10}$, which is above $2^{31} - 1$. If a budget can be close to the 64-bit maximum, the sum `prefix[start - 1] + budget` can overflow as well. Comparing `prefix[r] - prefix[start - 1] <= budget` avoids that sum.
3. **Smallest budget for `m` items:** The answer is `prefix[p - 1 + m] - prefix[p - 1]`, which takes $O(1)$ time after the setup. If `p - 1 + m` is larger than `n`, no budget is enough.
4. **Unlimited stock:** The starting stall is one of the cheapest stalls that the query can reach, so buy only there. The answer is `amount[i] // prices[pos[i] - 1]`. A price of 0 makes the count unlimited, so I would ask what to return. No totals and no search are needed.
5. **Changing prices:** Store the prices in one Fenwick tree over the stalls. A price change costs $O(\log n)$. A query first adds the total before the start to the budget, which costs $O(\log n)$. It then walks down the tree to find the largest $r$ whose total fits, which also costs $O(\log n)$. This works while the prices stay in non-decreasing order.
6. **Negative prices:** With non-decreasing prices the method still gives the right count. Fact 1 never uses the sign of a price. The cost of the first $m$ stalls falls while prices are negative and rises afterwards. It starts at 0 for $m = 0$, which fits every budget. The counts that fit therefore form one unbroken range that begins at 0, and the binary search finds its end. The totals are no longer sorted, so I would write the search as a yes-or-no test and explain this. Variant 1 breaks, because its prices may come in any order and the cost can rise above the budget and then fall again.

**Pitfalls:**

- Positions count from 1 and Python lists from 0. With `prefix[0] = 0`, the total before the start is `prefix[start - 1]`.
- Searching from index `start - 1` also works, because that total is never above the limit. Searching from `start + 1` returns 1 in place of 0 when nothing is affordable.
- Subtracting `start` in the last step, and not `start - 1`, makes each answer one too small.
- Slicing the price list for each query costs $O(n)$ per query, even when the slice is never used in full.
- The greedy rule needs non-decreasing prices. For `[6, 1, 1]` and a budget of 3, buying in a row gives 0 items, and the best plan gives 2.
- In variant 2, give equal prices different ranks. The code sorts stall numbers, so each stall has its own rank.

**How to say it in the interview:** This problem is rated easy, so aim to finish it quickly and leave time for the rest of the assessment.

1. "Prices never go down, so the cheapest items are the ones nearest to the start. I can swap any plan for the first stalls without spending more."
2. "So each query asks how far I can walk before the total passes the budget. A walk per query costs $n$ times $q$."
3. "Running totals turn the cost of a block into one subtraction. The totals never go down, so I can binary search for the last one that fits."
4. "An exact match must count, so I use `bisect_right` and subtract one."
5. "I will trace the second query of the first example, which spends all 24, and the third, which buys nothing."
6. "The time is $n$ plus $q \log n$, and the totals need 64-bit integers in C++ or Java."
