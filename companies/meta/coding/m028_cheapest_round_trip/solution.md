# m028 solution: Cheapest round trip from departure and return prices

**Clarifying questions:**

- Must the return be strictly later, or may both flights be on the same day? The phone screen report says strictly later. The onsite summary does not say.
- Do you want the two days or only the total? The phone screen wants the days, so the tie rules matter.
- Which tie rule goes first? I apply the earliest departure first and then the latest return.
- What should I return when there are fewer than two days? I assume `None`.
- Are prices integers? I assume so, because exact ties are not reliable with rounded floats.

**Brute force:** Try every departure day $i$ and every return day $j > i$. Keep the best total. On an equal total, replace the answer only when the departure day is the same, because $j$ is then later. This takes $O(n^2)$ time and $O(1)$ extra memory. The interviewer asks for this version first, so write it quickly and move on.

**Optimal approach:** I scan the return days from left to right and remember one departure day.

The key insight is that a fixed return day $j$ makes $R[j]$ a constant. The best partner is then the lowest departure price among days $0$ to $j - 1$. That set grows by one day when $j$ moves forward, so I can update its minimum in constant time.

The invariant is this: when I evaluate return day $j$, `cheapest_day` is the earliest day with the lowest departure price among days $0$ to $j - 1$.

1. Start with the only pair for $j = 1$, which is $(0, 1)$.
2. For each later $j$, first let day $j - 1$ compete for `cheapest_day`. Use a strict `<`, so an equal price keeps the earlier day.
3. Compute $D[\text{cheapest\_day}] + R[j]$.
4. Take the new pair if its total is lower. Also take it if the total is equal and the departure day is unchanged, because the return is then later.

Step 4 needs no other tie case. `cheapest_day` never moves back, so an equal total with a different departure day has a later departure and loses.

The source example gives this trace:

| $j$ | `cheapest_day` | Total | Best pair |
|---|---|---|---|
| 1 | 0 (price 10) | 14 | (0, 1) |
| 2 | 1 (price 7) | 17 | (0, 1) |
| 3 | 1 (price 7) | 14 | (0, 1) |
| 4 | 3 (price 3) | 8 | (3, 4) |

At $j = 3$ the total ties at 14, but the departure day is later, so the pair stays $(0, 1)$.

**Why it is correct:** Order all legal pairs by total, then by $i$, then by $-j$. For a fixed $j$, the first pair in this order uses the earliest cheapest departure before $j$, and that is `cheapest_day`. The answer is the first of these $n - 1$ candidates, and step 4 compares them in exactly this order.

**Why it is optimal:** Take $n \ge 3$ and suppose an algorithm skips one usable price, for example $D[i]$ with $i \le n - 2$. Fix all other prices. If $D[i]$ is low enough, every cheapest pair departs on day $i$. If $D[i]$ is high enough, no cheapest pair does, because another departure day exists. The algorithm sees the same data in both cases, so it is wrong in one of them. The same argument covers $R[j]$ with $j \ge 1$. A correct algorithm therefore reads $2(n - 1)$ prices, which is $\Omega(n)$ time, and the scan matches it.

**Complexity:** The scan takes $O(n)$ time and $O(1)$ extra memory. The input check in `solution.py` is one more linear pass.

**Variants:**

1. **Cost only:** The same scan keeps a price in place of a day, and the tie rules disappear. The order of two steps decides the same-day rule. If today's departure is added before today's return is evaluated, same-day trips count. If it is added after, they do not. This takes $O(n)$ time and $O(1)$ extra memory.
2. **Limits on the stay:** For return day $j$, the legal departures are days $j - \text{max}$ to $j - \text{min}$. This is a sliding window, and one running minimum is not enough because the cheapest day can expire. I keep a deque of days whose prices never fall from front to back.
   - A new day removes every strictly more expensive day from the back. Those days are older and cost more, so they can never win again.
   - Equal prices stay, because the earlier day wins ties.
   - The front leaves when it is too old. The front is then the earliest cheapest legal departure.
   - Each day enters once and leaves at most once, so the time is $O(n)$. The deque holds at most $\min(n, \text{max} - \text{min} + 1)$ days between steps.

**Follow-ups:**

1. **From quadratic to linear:** The inner loop of the baseline repeats work. If I fix the return day, I only need the minimum of a prefix, and a prefix minimum updates in $O(1)$. State the invariant above aloud before you code.
2. **Tests for the tie rules:** I use one test per rule and one test where they conflict. `[3, 3, 9]` with `[9, 9, 2]` checks the earliest departure. `[1, 9, 9]` with `[9, 4, 4]` checks the latest return. `[5, 2, 9]` with `[9, 1, 4]` checks the order of the rules. I add two days, all equal prices, and a random comparison with the baseline on a small price range, because small ranges create many ties.
3. **Conflict between the rules:** They can conflict. For `[5, 2, 9]` and `[9, 1, 4]`, the pairs $(0, 1)$ and $(1, 2)$ both cost 6, and $(0, 2)$ costs 9. The earliest departure belongs to the first pair and the latest return to the second. No cheapest pair has both, so the interviewer must say which rule goes first. This can only happen when the second trip departs on or after the first one returns. If the trips overlap in time, swapping partners shows that the two departure prices are equal, so one pair satisfies both rules.
4. **Prices arrive one day at a time:** The scan already works this way. Keep `cheapest_day`, its price, the best total and the best pair. When day $j$ arrives, evaluate its return price first and then let its departure price compete. Each day costs $O(1)$ time, and no history is stored.
5. **Single prices change often:** Use a segment tree over the days. Each node stores its earliest cheapest departure, its latest cheapest return and its best pair. To merge two halves, compare the left best pair, the right best pair, and the left departure joined with the right return. Choose by total, then earlier departure, then later return. One change takes $O(\log n)$ time, and the root holds the answer. The same merge also lets several machines process separate blocks of days.

**Pitfalls:**

- Taking the lowest departure and the lowest return separately ignores the order of days. `[8, 6, 1]` with `[2, 9, 7]` breaks it.
- Updating the departure minimum with day $j$ before using $R[j]$ allows a same-day trip by accident.
- Using `<=` for the departure minimum picks a later day on equal prices and breaks the first tie rule.
- Accepting every equal total picks a later departure in the conflict case. Rejecting every equal total misses the latest return.
- Starting with `best_total = 0` or with an index of $-1$ hides the case with no legal trip. In Python, index $-1$ silently reads the last day.
- In C++ or Java, two large 32-bit prices can overflow when added, so use a 64-bit total.

**How to say it in the interview:**

1. "I will confirm the rules first. The return is strictly later, ties go to the earliest departure and then to the latest return, and fewer than two days gives no answer."
2. "The baseline tries all pairs with $i < j$ in $O(n^2)$ time. I will write it first and use it later to check the fast version."
3. "If I fix the return day, its price is a constant. I only need the cheapest departure before it, and I can carry that along in one pass."
4. "My invariant is that `cheapest_day` is the earliest cheapest departure strictly before day $j$. I update it with day $j - 1$ before I use day $j$."
5. "On an equal total I update only if the departure day is the same, because that makes the return later without making the departure later."
6. "I will trace the given example to $(3, 4)$ with a total of 8, and then test two days, equal prices and the conflict case. The cost is $O(n)$ time and $O(1)$ extra memory."
