# Solution for c005: Stock buy and sell profit in rising levels

The source confirms the three levels, the follow-up probes and the fee and cooldown variants. It gives no numeric example, so there is no source output to dispute.

**Clarifying questions:**

- May I make no trade, so that the answer is never negative? I assume yes.
- May I sell and buy again on the same day? I assume yes, unless a cooldown applies.
- Does `k` count completed trades or single orders? I count a purchase plus its sale as one trade.
- Is the fee charged once per trade or once per order? I charge it once per trade, at the sale.
- After a sale on day `i`, is `i + 2` the first day on which I can buy? I assume yes for a one-day cooldown.
- Are prices integers, and how large can `n` and `k` be?

**Brute force:** For level 1, compare every pair of days in $O(n^2)$ time and $O(1)$ extra memory. For the other levels, try every list of trades that do not overlap. The number of lists grows exponentially with $n$. The test file uses this search as its reference on lists of up to 8 days.

**Optimal approach:** The key insight is that the future does not care how you earned your money. Only three facts matter at the end of a day: the day, the number of trades started, and whether you hold a share. For each combination, keep the best cash balance.

Name the state first. Let $F[i][j]$ be the best cash after day $i$ with no share and at most $j$ trades. Let $H[i][j]$ be the best cash after day $i$ with one share, where the current purchase is at most trade number $j$. With price $p_i$ the rules are:

$$F[i][j] = \max(F[i-1][j],\; H[i-1][j] + p_i)$$

$$H[i][j] = \max(H[i-1][j],\; F[i-1][j-1] - p_i)$$

The base case is $F[0][j] = 0$ and $H[0][j] = -p_0$ for $j \ge 1$. $F[i][0]$ stays 0. The answer is $F[n-1][k]$.

Each level is a special case of these two lines:

- **Level 1:** Set $k = 1$. Then $F[i-1][0] = 0$, so $H$ is minus the lowest price so far. The table becomes a running minimum and a best profit.
- **Level 2:** Without a limit, $j$ carries no information, so drop it. Two numbers remain, `free` and `hold`.
- **Level 3:** Keep $j$ and drop the day, because each day reads only the day before. Two arrays of length $k + 1$ remain.

**Why it is optimal:**

- **Correctness of the state rules:** On each day you either act or do nothing. A best plan that ends in a state must have used a best plan for the state before it. Otherwise you could swap in the better earlier plan and gain money. Induction on the day covers every plan.
- **Lower bound for levels 1 and 2:** Any correct method must read all $n$ prices when $n \ge 2$. Suppose it skips day $i$ and returns $A$. If $i \ge 1$, raise $p_i$ until it exceeds $p_0 + A$, and the true answer now exceeds $A$. If $i = 0$, lower $p_0$ in the same way. The method would still return $A$, so it is wrong. Time $O(n)$ therefore matches the lower bound.
- **Level 3:** I do not claim a matching lower bound for the $O(nk)$ table. A faster method exists for large $k$, and it appears below.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `max_profit_one_trade` | $O(n)$ | $O(1)$ |
| `max_profit_any_trades` | $O(n)$ | $O(1)$ |
| `max_profit_at_most_k` | $O(nk)$ when $k < \lfloor n/2 \rfloor$, else $O(n)$ | $O(k)$ or $O(1)$ |
| `max_profit_at_most_k_large` | $O(n \log n)$ | $O(n)$ |
| `max_profit_with_rules` | the same as level 2 without a binding limit, or level 3 with one | the same |

**Variants:**

- **Fee:** Subtract the fee at the sale, so the sale becomes $H[i-1][j] + p_i - \text{fee}$. No state is added. Summing the daily rises no longer works, because a long rise should pay the fee once.
- **Cooldown:** A purchase on day $i$ must use the balance from day $i-2$, so $F[i-1][j-1]$ becomes $F[i-2][j-1]$ in the second rule. In code this adds one remembered value, `free_before`. You can also draw it as a third state called "sold today", which turns into "free to buy" one day later.
- **Everything together:** The two changes touch different terms, so they combine without extra cases. `max_profit_with_rules` holds all of them.
- **C++ version of level 3:** I compiled this function with `c++ -std=c++17 -Wall -Wextra` and checked it on the example list for `k` from 0 to 4. Use `long long`, because the total profit can exceed the range of a 32-bit integer.

```cpp
#include <algorithm>
#include <cstddef>
#include <vector>

long long maxProfitAtMostK(const std::vector<int>& prices, std::size_t k) {
    if (prices.empty()) return 0;
    k = std::min(k, prices.size() / 2);  // more trades cannot help
    std::vector<long long> freeCash(k + 1, 0);
    std::vector<long long> hold(k + 1, -static_cast<long long>(prices[0]));
    for (std::size_t day = 1; day < prices.size(); ++day) {
        const long long price = prices[day];
        for (std::size_t j = k; j >= 1; --j) {
            freeCash[j] = std::max(freeCash[j], hold[j] + price);
            hold[j] = std::max(hold[j], freeCash[j - 1] - price);
        }
    }
    return freeCash[k];
}
```

This version caps `k` and skips the separate level 2 branch, so a huge `k` costs $O(n^2)$ time. Add the branch if the interviewer cares about that case.

**Follow-ups:**

1. **Why is one remembered value enough at level 1?** Fix the sale day. The best purchase for it is the lowest earlier price, and nothing else about the past matters. Checking each sale day once therefore covers all pairs. A two-pointer sweep that moves the left pointer to each new low does the same work, because the left pointer only marks the lowest price so far.
2. **Constant memory at level 2:** Each day reads only the day before, so two numbers replace the table. Adding every positive daily change gives the same answer. Any plan earns the sum of the daily changes on the days it holds, so it cannot beat the sum of the positive ones. Holding through exactly those rises reaches that sum. I prefer the two-state form because it extends to level 3.
3. **Which dimension can go at level 3?** The day can go, and the holding flag becomes two arrays. The whole table takes $O(nk)$ memory, and the rolling form takes $O(k)$. The table method needs the trade count $j$ when the limit binds, since $F[\cdot][j]$ reads $F[\cdot][j-1]$. A different method can drop $j$ too. Let $G(c)$ be the level 2 answer with a fee of $c$ per trade. The level 3 answer is the smallest value of $G(c) + ck$ over integers $c \ge 0$. This works because each extra trade adds no more than the one before, as the sorted gains in follow-up 5 show. A binary search on $c$ up to the price range $R$ takes $O(n \log R)$ time and $O(1)$ memory. The tests use this formula as a second check, and trying every fee there is enough.
4. **Does the update order matter in place?** Run $j$ downward and update `free[j]` before `hold[j]`. Each line then reads yesterday's values, and the code matches the formulas. The source warns about double counting here. In the plain problem the other order still returns the right answer, because it only adds a purchase and a sale on the same day, which earn 0. With a cooldown, a sale and a new purchase on the same day break the rule, so clean ordering matters.
5. **Cost for large $k$:** The table costs $O(nk)$ time, which reaches $O(n^2)$ just below $k = n/2$. `max_profit_at_most_k_large` avoids this. It splits the list into (low, high) pairs from each valley to the next peak and keeps open pairs on a stack. If a new pair has a low no higher than the old one, the old pair is finished and its gain is recorded. If the new pair has a higher low and a high at least as high, the two join. One trade spans both, and the dip between them, `old_high - new_low`, is recorded as the extra gain of a second trade. That extra gain is never larger than the gain of the joined trade, so taking gains from largest to smallest never uses an extra before its base. The answer is the sum of the $k$ largest gains. Each pair enters and leaves the stack once, and sorting dominates. Only the sum of the $k$ largest gains is needed, so a selection algorithm such as quickselect would bring the expected time down to $O(n)$. This is a sketch of the argument and not a full proof. Seeded tests compare it with the brute force and with the table. The two tie comparisons may be strict or not. Both forms gave the same answer on every list of up to 8 days with prices from 0 to 3.
6. **What happens when $k \ge n/2$?** The limit stops mattering, and the problem becomes level 2. If one trade ends on the day the next one starts, join them. The profit stays the same and the count falls. After joining, $t$ trades use $2t$ different days, so $t \le \lfloor n/2 \rfloor$. The bound is tight, because `[1, 5, 2, 6, 3, 7]` needs exactly 3 trades. A fee makes joining even better. A cooldown already forces different days, so the same cutoff is safe there too.
7. **How do the fee and the cooldown change the machine?** The fee changes one term. The cooldown changes which day the purchase reads from.

**Pitfalls:**

- Setting `hold` to 0 at the start gives you a free share. It must start at minus the first price.
- Returning `hold` or the maximum of both states is wrong with negative prices, because the position is still open.
- Allocating arrays of size $k + 1$ before checking for a huge `k` can exhaust memory.
- Counting a trade at both the purchase and the sale halves the limit.
- Charging the fee at both the purchase and the sale doubles it.
- Reading `free` from yesterday under a cooldown allows a purchase one day too early.
- Rewriting the solution from zero at level 3 wastes time. The source names this as the common failure.

**How to say it in the interview:**

1. "At the end of a day, three things matter: the day, how many trades I have started, and whether I hold a share. I store the best cash for each combination."
2. "There are two moves. I sell from the holding state, or I buy from the free state with one trade fewer. Doing nothing keeps the old value."
3. "I start with zero cash when free and minus the first price when holding. The answer is the free state on the last day."
4. "Level 1 is this machine with $k = 1$, which reduces to the lowest price so far. Level 2 drops the trade count and leaves two numbers."
5. "Level 3 keeps the count and drops the day, so it takes $O(nk)$ time and $O(k)$ memory. When $k$ is at least $n/2$ I switch to level 2, because $t$ joined trades need $2t$ different days."
6. "A fee subtracts one term at the sale. A cooldown makes the purchase read the free balance from two days ago. I will test an empty list, a falling list, and $k = 0$."
