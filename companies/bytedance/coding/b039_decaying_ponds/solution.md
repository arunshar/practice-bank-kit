# b039: Best total catch from ponds that shrink each hour (solution)

**Clarifying questions:**

1. Does only the pond that I fish lose a fish, or do all ponds lose one every hour? The example settles it, because the second reading gives 5050.
2. Can a yield go below zero? I will stop at zero.
3. Can `K` be larger than the number of useful hours? I will allow it, and the extra hours catch nothing.
4. How large can `N`, `M[i]` and `K` be? The answer decides whether a loop over the hours is acceptable and whether 64 bits are enough.
5. Do you want only the total, or also the hours per pond?

**Brute force:** Put all yields in a max-heap. In each hour, take the largest yield, add it to the total, and put it back one lower. The cost is $O(N + K \log N)$ time and $O(N)$ space. It can stop early when every pond is empty. This is `max_fish_heap`. The answer is correct, but the time grows with `K`, and the interviewer does not accept it as the final answer.

**Optimal approach:** Think of a pond with yield $m$ as a list of catches $m, m-1, \dots, 1$. The answer is the sum of the $K$ largest catches over all ponds.

The key insight is that the best plan lowers the highest ponds together, like a falling water level. All ponds above the level are cut down to it, and the ponds below it are not touched. The level falls through many hours in one step, so the code can add a whole block of hours with one formula.

1. Sort the yields from high to low.
2. When the first $c$ ponds stand at level $a$ and the next pond has yield $b$, the block between them holds $c(a-b)$ hours. Treat the level below the last pond as 0.
3. If the whole block fits in the remaining hours, add $c \cdot (a + (a-1) + \dots + (b+1))$ and subtract the hours. The next pond then joins the group.
4. If the block does not fit, write the remaining hours as $q \cdot c + r$ with $0 \le r < c$. Add $q$ full rounds over the $c$ ponds. Then add $r$ more catches of $a - q$ fish and stop.

A series that starts at $a$ and has $t$ terms has the sum $t(2a - t + 1)/2$.

This is the trace of the source example, with `M = [90, 100]` and `K = 100`:

```text
sorted: 100, 90
block 1: c = 1, level 100 -> 90, 10 hours, all fit
         100 + 99 + ... + 91 = 955                 90 hours left
block 2: c = 2, level 90 -> 0, 180 hours, too many
         90 = 45 * 2 + 0, so q = 45 and r = 0
         2 * (90 + 89 + ... + 46) = 2 * 3060 = 6120
total: 955 + 6120 = 7075
```

**Why it is optimal:** There are two claims to support.

- **The total is the largest one:** If a plan spends $h$ hours at a pond, it collects the first $h$ entries of that pond's list. Any plan therefore collects at most $K$ entries from the combined lists, so its total cannot exceed the sum of the $K$ largest entries. The lists only go down, so the $K$ largest entries can be chosen as a prefix of each list. A plan can collect these prefixes, so it reaches the bound. The sweep adds exactly these entries.
- **The running time is good, but the sort is not required:** When $K \ge 1$, a method must read every yield, because an unread pond could hold the largest one. That gives a lower bound of $\Omega(N)$ time. The sorted sweep costs $O(N \log N)$ and meets the interviewer's target. `max_fish_linear` reaches $O(N)$ expected time, so it matches the lower bound in expectation.

**Complexity:** Let $S$ be the sum of the yields. Each arithmetic operation counts as one step.

| Function | Time | Extra space |
|---|---|---|
| `max_fish_heap` | $O(N + \min(K, S) \log N)$ | $O(N)$ |
| `max_fish` | $O(N \log N)$ | $O(N)$ for the sorted copy |
| `max_fish_binary_search` | $O(N \log \max(M))$ | $O(1)$ |
| `max_fish_linear` | $O(N)$ expected | $O(N)$ |
| `fishing_plan` | $O(N \log \max(M))$ | $O(N)$ for the result |
| `max_fish_must_fish` | $O(N \log N)$ | $O(N)$ |
| `max_fish_with_drops` | $O(N \log \max(M))$ | $O(1)$ |

**Variants:**

1. **Return a plan (`fishing_plan`):** Find the smallest level $T \ge 0$ for which $\sum_i \max(0, M_i - T) \le K$. Pond $i$ gets $\max(0, M_i - T)$ hours. When $T > 0$, the spare hours each catch $T$ fish, and they go to the first ponds with $M_i \ge T$. There are enough of these ponds. Lowering the level from $T$ to $T-1$ needs one hour at each of them, and $T$ is the smallest level that fits, so their number is larger than the spare hours. When $T = 0$, the spare hours catch nothing and are left out.
2. **No floor at zero (`max_fish_must_fish`):** The sweep is the same, but the last block has no lower end. All $N$ ponds share the remaining hours, and the series formula also works for negative numbers. For `M = [2, 1]` and `K = 7`, the catches are 2, 1, 1, 0, 0, -1 and -1, so the total is 2. If the yields could go below zero but hours could be left idle, the answer would equal the base answer.
3. **Different drops (`max_fish_with_drops`):** The $K$ largest catches are still the answer, because each list still goes down. The falling-level picture with equal steps no longer holds, so use a binary search on the level. A pond with $M_i > T$ has $\lceil (M_i - T)/d_i \rceil$ catches above $T$. Find the smallest $T \ge 0$ for which the total count is at most $K$, add these catches with the series formula, and use the spare hours at $T$ fish each.

**Follow-ups:**

1. **From $O(K \log N)$ to $O(N \log N)$:** "The heap lowers one pond by one fish at a time. After the top pond reaches the second one, the two go down together, and then three go down together. So I sort the yields and handle each gap between neighbors as one block of $c(a-b)$ hours. Each block is an arithmetic series, so it costs constant time. There are at most $N$ blocks, and the sort dominates."
2. **Why the greedy choice is correct:** "Each pond is a list that only goes down, and I must take its entries from the front. The sum of the $K$ largest entries is an upper bound for any plan. Taking the best pond in every hour collects exactly those entries, because the largest remaining entry is at the front of some list." This argument fails if a yield can rise again, for example when a pond recovers while it is left alone.
3. **Avoiding the sort:** "I only need the final level, and I can binary search for it. For a level $T$, one pass counts the hours needed to reach it. That costs $O(N \log \max(M))$ time and constant extra space. I can also pick random pivots, as in quickselect. If all catches above the pivot fit, I add the higher ponds to a running count and sum, and I keep only the lower ones. If they do not fit, I drop the pivot and everything below it. This takes $O(N)$ expected time."
4. **Overflow and the modulo:** "With $10^5$ ponds of $10^9$ fish, the total is about $5 \cdot 10^{22}$, which does not fit in 64 bits. I would ask for the limits, and use 128-bit integers or the modulo if they are this large. The hours need 64 bits as well, because $c(a-b)$ can reach $10^{14}$. For the modulo, I compute $t(2a-t+1)$ in 64 bits, divide it by 2, reduce it, and then multiply by $c$ and reduce again. The division must come before the reduction. The hours are never reduced, because the code compares them." The source compares this problem to LeetCode 1648, which asks for the modulo version.
5. **New ponds arrive while fishing:** "Taking the best available pond in every hour is still right. Suppose a best plan makes another choice now. I can swap that choice with the best available catch, whether the plan uses it later or never, and the total does not fall. The heap handles an arrival with one push. If arrivals are rare and the gaps between them are long, I run the plan function up to the next arrival, lower the yields by the plan, and add the new pond."

**Pitfalls:**

- The block from $a$ to $b$ adds the values $a$ down to $b+1$. Including $b$ counts that level twice.
- The last block needs a lower end of 0. Without it, extra hours produce negative catches.
- The partial round adds $r(a-q)$, because the ponds have already lost $q$ fish. Using $a$ gives a total that is too high.
- The group width is the number of ponds at the current level, so it is the index plus one.
- Equal yields give a block of 0 hours. The formula handles this case, so it needs no special branch.
- Dividing `K` evenly over all ponds from the start is wrong, because a low pond may deserve no hours. With `M = [100, 1]` and `K = 2`, the best total is 199.
- Division with `/` in Python returns a float and loses digits for large totals. Use `//`.
- In the binary search, the spare hours are worth the final level each. Forgetting them loses fish whenever `K` falls inside a round.

**How to say it in the interview:**

1. "I will confirm that only the fished pond shrinks, that a yield stops at zero, and that `K` may exceed the useful hours."
2. "A max-heap is correct, because each pond's catches only go down. It costs $O(K \log N)$." Say this in one minute and move on, because the source says that candidates needed hints to reach the second idea.
3. "The heap repeats the same work, since the top ponds go down together. I sort the yields and lower the top group from one yield to the next in one block."
4. Write the loop with four names: the width, the level, the next level and the hours left. State the series formula before you code it.
5. "I will trace `[90, 100]` with 100 hours." Say 955, then 6120, then 7075.
6. "This costs $O(N \log N)$ and does not depend on `K`. I would test it against the heap on small random inputs. If you want to avoid the sort, I can binary search on the final level."

**Notes on the source and the tests:** The source example is correct, and all four versions return 7075. The code uses loops only, so Python's recursion limit does not matter.

The comparisons `<=` and `<` give the same total when a block uses up exactly the remaining hours. The last block then ends with full rounds and no partial round. The same holds for the binary search, because the spare hours fill the missing round. A reviewer who changes one of these signs will therefore see no test fail.
