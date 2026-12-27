# u038 solution: Cheapest round trip with a minimum stay

**Clarifying questions:**

- Must the return be strictly later than the departure? I assume yes, so a same-day return is not legal.
- Does a stay of exactly `gap` days count? I assume yes, because the rule is $j \ge i + gap$.
- Do you want only the total, or also the two days? The base question wants the total.
- What should I return when no trip is legal? The source says `-1`, which is safe because prices are positive.

**Brute force:** Try every departure day $i$ and every return day $j \ge i + gap$, and keep the lowest sum. This takes $O(n^2)$ time and $O(1)$ extra memory. With $n = 2 \cdot 10^5$ and `gap = 1` it checks about $2 \cdot 10^{10}$ pairs, which is too slow.

**Optimal approach:** Fix the departure day $i$. Its price is then a constant, so the best partner is the cheapest return among days $i + gap$ to $n - 1$. These days form a suffix of the return list.

The key insight is that the suffix grows by one day when $i$ moves one day earlier. One comparison therefore updates its minimum.

1. If `gap >= n`, return `-1`.
2. Start at the last departure with a legal return, which is day $n - gap - 1$. Its only return day is $n - 1$.
3. Move $i$ down to 0. At each step, let `inbound[i + gap]` compete for the cheapest return.
4. Compare `outbound[i]` plus the cheapest return with the best total.

The source example with `gap = 1` gives this trace:

| $i$ | New return price | Cheapest return | Total | Best |
|---|---|---|---|---|
| 3 | 9 (day 4) | 9 | 12 | 12 |
| 2 | 7 (day 3) | 7 | 15 | 12 |
| 1 | 9 (day 2) | 7 | 11 | 11 |
| 0 | 8 (day 1) | 7 | 12 | 11 |

The page's main solution stores all suffix minimums in an array first and then reads entry $i + gap$ for each $i$. For the example, that array is `[6, 7, 7, 7, 9]`. It gives the same answer with $O(n)$ extra memory. The page also notes that a scan from right to left removes the array, and `solution.py` does that.

**Note on the report:** The candidate described the minimum over $j \ge i$ and then the lowest value of $A[i] + C[i]$, where $C$ holds the suffix minimums. On the page's example that formula gives $3 + 7 = 10$ from a same-day trip on day 3. The correct answer under the strict rule is 11, so the lookup must start at $i + 1$. The page's example itself is right.

**Why it is correct:** When the loop evaluates day $i$, the running value is the minimum of `inbound` over exactly the legal return days for $i$. The sum is therefore the cheapest trip that departs on day $i$. The loop covers every departure day with a legal return, so the lowest of these sums is the answer.

**Why it is optimal:** Take $gap < n$. The usable prices are the first $n - gap$ outbound prices and the last $n - gap$ return prices. Suppose that every price is 2, so the answer is 4. If an algorithm skips one usable price, change that price to 1. The answer becomes 3, but the algorithm has read the same values and still says 4. Every correct algorithm therefore reads all $2(n - gap)$ usable prices on this input. The scan reads each of them once, so its main loop matches the bound up to a constant factor.

**Complexity:** The scan takes $O(n)$ time and $O(1)$ extra memory. The input check in `solution.py` is one more linear pass. `solve_text` also stores the parsed numbers, which takes $O(n)$ memory.

**Variants:**

1. **Stay of at least 3 days:** Call the same function with `gap = 3`. Only the offset in the lookup and the starting day change. The source example then gives 12.
2. **Return the days, with an optional longest stay:** With a longest stay, the legal departures for return day $j$ are days $j - \text{max}$ to $j - \text{min}$. This is a sliding window, and a single running minimum fails because the cheapest day can expire. I keep a deque of days whose prices never fall from front to back.
   - A new day removes every strictly more expensive day from the back. Those days are older and cost more, so they cannot win again.
   - Equal prices stay, because the earlier day wins ties.
   - The front leaves when it is too old. The new front is the earliest cheapest legal departure.
   - Each day enters once and leaves at most once, so the time is $O(n)$. The deque holds $O(\min(n, \text{max} - \text{min} + 1))$ days.

**Follow-ups:**

1. **Improve the double loop:** The inner loop finds the minimum of a suffix again for every $i$. Neighboring suffixes differ by one day, so one pass from the right maintains the minimum in $O(1)$ per day. The total falls from $O(n^2)$ to $O(n)$.
2. **At least 3 days apart:** The first legal return day moves from $i + 1$ to $i + 3$, and nothing else in the argument changes. I make the offset a parameter, so any minimum stay works. I also check for $gap \ge n$ to handle a calendar that is too short.
3. **Avoid the extra array:** Each suffix minimum is used once, right after it can be computed. Scanning from the right creates and uses it in the same step, so one variable is enough.
4. **Prices arrive one day at a time:** Scan forward and fix the return day. Keep the cheapest outbound price among days up to $j - gap$. When day $j$ arrives, move the outbound price of day $j - gap$ into that minimum, and then evaluate `inbound[j]`. The last `gap` outbound prices wait in a queue, so each day costs $O(1)$ time and the memory is $O(gap)$.
5. **Single prices change often:** Pair `outbound[k]` with `inbound[k + gap]` at position $k$, for $k$ from 0 to $n - gap - 1$. A trip is legal exactly when the outbound position is at most the return position. Build a segment tree in which each node stores its lowest outbound price, its lowest return price and its best total.
   - A leaf's best total is the sum of its two prices.
   - A merge takes the lowest of three values: the left best, the right best, and the left outbound minimum plus the right return minimum.
   - One price change takes $O(\log n)$ time, and the root holds the answer. The same merge lets several machines process separate blocks.
6. **Best Sightseeing Pair:** That problem maximizes $v[i] + v[j] + i - j$ for $i < j$. The sum splits into $v[i] + i$, which depends only on $i$, and $v[j] - j$, which depends only on $j$. Here the split is already given as two lists. Both problems fix one side and carry the best value of the other side in one pass.

**Pitfalls:**

- Adding the lowest outbound price to the lowest return price ignores the order of days. `[8, 6, 1]` with `[2, 9, 7]` breaks it.
- Reading the suffix minimum at $i$ allows a same-day trip. It gives 10 on the source example.
- Looping over all $n$ departure days reads past the end of the list. The last legal departure is day $n - gap - 1$.
- A `gap` of 0 or less must be rejected. In Python, a negative index silently reads from the end of the list.
- Returning infinity when no trip is legal breaks the contract, which asks for `-1`.
- In C++ or Java, two prices of $10^9$ fit in a signed 32-bit sum because $2 \cdot 10^9 < 2^{31}$. A start value of the largest 32-bit integer overflows when a price is added to it, so a 64-bit total is safer.

**How to say it in the interview:**

1. "I will confirm the rules first. The return is strictly later, a stay of exactly `gap` days counts, and I return `-1` when no trip fits."
2. "The direct version tries all pairs in $O(n^2)$ time. I can use it later to check the fast version."
3. "If I fix the departure day, I only need the cheapest return from day $i + gap$ onward, and that is a suffix minimum."
4. "When I scan departures from right to left, each step adds one return day. One variable holds the minimum, so this takes $O(n)$ time and $O(1)$ extra memory."
5. "I will trace the example. The best trip leaves on day 1 and returns on day 3, for a total of 11."
6. "For a stay of at least 3 days I pass `gap = 3`. I would test the shortest legal calendar, a gap that is too long, and a case where the cheapest prices fall on the same day."
