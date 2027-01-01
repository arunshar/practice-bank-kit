# p126 solution: Slowest eating speed that finishes every banana pile in time

I write $N$ for the number of piles, $p_i$ for the size of pile $i$, $W$ for the largest pile and $h$ for the hours. The source limits are $N \le 10^4$, $W \le 10^9$ and $h \le 10^9$.

**Clarifying questions:**

- Can Koko use the rest of an hour on another pile? The source says no, and this rule decides the rounding.
- Is `h` at least the number of piles? The source says yes. Without that promise, I return `None`.
- Must the speed be a whole number? Yes, and the smallest speed I return is 1.
- Can a pile be empty? The source says that each pile has at least one banana.

**Brute force:** Try speed 1, then 2, and so on, and stop at the first speed that finishes in time. Each try adds up the hours of all $N$ piles. This takes $O(N \cdot W)$ time and $O(1)$ extra space. At the source limits that is up to $10^4 \cdot 10^9 = 10^{13}$ steps, which is far too slow.

**Optimal approach:** Use binary search on the answer. At speed $k$ a pile of size $p$ takes $\lceil p/k \rceil$ hours, so all the piles take

$$T(k) = \sum_i \lceil p_i / k \rceil$$

hours. The key insight is that a faster eater never needs more hours, so $T(k)$ never rises as $k$ grows. The speeds therefore split into two groups. The slow speeds fail, and every speed from some point on works. We want the first speed that works.

1. Return 1 for an empty list, and return `None` when $h < N$.
2. Set `low = 1` and `high = W`. Speed $W$ finishes every pile in one hour, so it takes $N$ hours and works.
3. Test the middle speed. If it works, set `high = middle`, because the answer may be `middle` itself.
4. If it fails, set `low = middle + 1`.
5. Stop when `low == high`. That speed is the answer.

Here is a trace of the first source example, `[3, 6, 7, 11]` with 8 hours.

| low | high | middle | hours needed | next step |
|---|---|---|---|---|
| 1 | 11 | 6 | 1 + 1 + 2 + 2 = 6 | It works, so `high = 6`. |
| 1 | 6 | 3 | 1 + 2 + 3 + 4 = 10 | It fails, so `low = 4`. |
| 4 | 6 | 5 | 1 + 2 + 2 + 3 = 8 | It works, so `high = 5`. |
| 4 | 5 | 4 | 1 + 2 + 2 + 3 = 8 | It works, so `high = 4`. |

The answer is 4. Speeds 4 and 5 need the same number of hours, so the search must keep going left after a speed that uses exactly $h$ hours.

Two facts hold before every step. The speed `high` works, and every speed below `low` fails. Both updates keep these facts true because $T(k)$ never rises. When the two ends meet, that speed works and every smaller one fails.

In the code, `min_eating_speed` calls `min_speed_shared` with one eater, because the base problem is that case.

**Why it is optimal:** Two separate arguments apply.

- Every pile must be read when $h \ge N$ and the pile sizes have no upper limit. Suppose an algorithm skips one pile and returns $k$. Set that pile to $k \cdot h + 1$. It alone now needs more than $h$ hours, so the answer is wrong. This gives a lower bound of $\Omega(N)$.
- Suppose the algorithm may only ask "does speed $k$ work?", and knows only that the answers switch once from no to yes among $W$ speeds. Each question has two outcomes, so telling $W$ cases apart takes at least $\lceil \log_2 W \rceil$ questions in the worst case. Binary search meets this bound.

These arguments do not prove that $O(N \log W)$ is the best possible for an algorithm that uses the pile sizes in some other way.

**Complexity:** The time is $O(N \log W)$ for $W \ge 2$ and the extra space is $O(1)$, counting each arithmetic step as one step. At the source limits there are at most 30 rounds of $10^4$ divisions, so about 300,000 divisions. The search can also start at $\lceil \sum p_i / h \rceil$, because no slower speed can clear the total. That often saves rounds, but it does not change the bound above.

**Variants:**

1. **No lost time:** The hours act like one long meal, so Koko needs $k \cdot h \ge \sum p_i$. The answer is $\max(1, \lceil \sum p_i / h \rceil)$ in $O(N)$ time and $O(1)$ space. The base problem needs a search only because the rest of an hour is lost.
2. **Several eaters:** With $M$ eaters there are $M \cdot h$ eater-hours. A pile uses $\lceil p/k \rceil$ of them, and any split over eaters and hours is allowed. A speed works exactly when the sum of these is at most $M \cdot h$. The bounds stay $O(N \log W)$ time and $O(1)$ space.
3. **A deadline for each pile:** For one speed, eat the piles by earliest deadline and check that each running total is in time. This order is enough to test. If a valid schedule has a later deadline directly before an earlier one, swapping the two keeps both in time, and repeating this gives the earliest-deadline order. Sort once, then search. The time is $O(N \log N + N \log W)$ and the sorted copy takes $O(N)$ space. Speed $W$ can also fail here, so the code tests it first and returns `None` if it does.

**Follow-ups:**

1. **Why the largest pile is enough:** At speed $W$ every pile already takes one hour, and a pile can never take less than one hour. A higher speed therefore saves nothing, so the smallest working speed is at most $W$. The total is also a correct upper limit. It is at most $N \cdot W$, so it costs about $\log_2 N$ extra rounds at most.
2. **Rounding up with whole numbers:** Use `(p + k - 1) // k`. Write $p = qk + r$ with $0 \le r < k$. If $r = 0$, adding $k - 1$ does not reach the next multiple, so the result is $q$. If $r \ge 1$, it does, so the result is $q + 1$. Avoid `math.ceil(p / k)` as a habit, because `/` goes through floating point. It fails for large values such as $p = 2^{53} + 1$ and $k = 1$, where it loses the last unit.
3. **Order of the piles:** It does not matter in the base problem. The total is a sum, and a sum does not depend on the order of its terms. She may even switch between piles, as long as each pile gets its $\lceil p/k \rceil$ hours. The order matters in variant 3.
4. **Limits on sharing:** The binary search stays, and only the check changes.
   - **One eater per pile in any hour:** Two hours of one pile can no longer overlap, so each pile also needs $\lceil p/k \rceil \le h$. This condition and the sum test together are enough. Lay the piles end to end and cut the line into $M$ shifts of $h$ hours. A pile that crosses a cut ends one shift and starts the next, and the two pieces do not overlap in time. This is McNaughton's wrap-around rule.
   - **One owner per pile:** The check must pack whole durations into $M$ shifts of $h$ hours. Asking whether speed 1 works is the bin packing decision problem, so this version is NP-hard. The sum test is then necessary but not sufficient. Three piles of 2 hours have a sum of 6, and two eaters have 6 hours in 3-hour shifts, yet each eater can finish only one pile.
5. **Fractional speed:** A pile of size $p$ takes at most $j$ hours exactly when $k \ge p/j$. So $T(k)$ changes only at speeds of the form $p_i / j$, and the smallest working speed is one of them with $1 \le j \le h$. A binary search on real numbers gives an approximation. To get the exact fraction, shrink the interval until it holds only one candidate $p_i / j$, and return that candidate.
6. **Fixed-size integers:** At the source limits, `p + k - 1` and `low + high` are below $2^{31}$, but the total hours can reach $10^4 \cdot 10^9 = 10^{13}$ at speed 1. That overflows a 32-bit sum, so use a 64-bit total or stop adding as soon as it passes $h$. Writing `low + (high - low) / 2` and `(p - 1) / k + 1` is a good habit when the limits may grow. Python integers do not overflow.

**Pitfalls:**

- Dividing the total by `h` solves variant 1, which is a different problem.
- Starting the search from speed 0 can lead to a division by zero.
- Writing `high = middle - 1` in this loop form can skip the answer.
- Returning the first speed that uses exactly `h` hours is wrong. In the first example, speed 5 also uses 8 hours.
- If `h` can be below the number of piles, a search without that check returns $W$, although $W$ fails.

**How to say it in the interview:**

1. "I want to confirm one rule. If a pile ends early, is the rest of that hour lost? Then each pile's hours round up on their own."
2. "A higher speed never needs more hours, so the speeds are failing up to some point and working after it. I can binary search for the first one that works."
3. "The range is 1 to the largest pile, because at that speed every pile already takes the minimum of one hour."
4. "I will write the check with integer rounding, then trace the first example."
5. "I also want to test one pile, hours equal to the number of piles, and hours equal to the total."
6. "The time is $O(N \log W)$ with constant extra space. That is about 30 rounds over 10,000 piles."
