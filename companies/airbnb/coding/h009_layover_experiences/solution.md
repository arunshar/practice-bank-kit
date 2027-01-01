# h009 solution: Layover experiences that exactly fill the time

**Clarifying questions:**

- Must the total be exact, or is a shorter booking allowed? I assume exact for the base problem.
- Can one experience be booked more than once? The question says yes.
- Do all inputs have at most one decimal place? I assume yes and reject anything else.
- Does 0 stand for both "no exact fill" and "a layover of 0 hours"? The question says yes, and I would point out that the caller cannot tell them apart.
- How long can the layover be? The table below grows with the layover, so this decides the method.

**Brute force:** Try every experience as the next booking and recurse on the hours that are left. Let $T$ be the layover in tenths of an hour, $n$ the number of distinct durations, and $m$ the shortest duration in tenths. The recursion goes up to $T/m$ levels deep with $n$ choices at each level, so the time is $O(n^{T/m})$. It solves the same remaining time again and again.

**Optimal approach:** First multiply every value by 10 and round, so that all the math uses integers. Then use dynamic programming over the total time.

The key insight is that only the time left matters, and not how it was reached. Let $best[t]$ be the fewest bookings that total $t$ tenths. The last booking has some duration $e$, and the bookings before it must fill $t - e$ in the fewest ways. This gives

$$best[0] = 0, \qquad best[t] = 1 + \min_{e \le t} best[t - e].$$

A total that cannot be reached holds a marker. The code uses $T + 1$, because each booking takes at least one tenth and so no plan needs more than $T$ bookings.

For durations 3.0 and 2.0 and a layover of 7.0, the totals that matter are these. All other totals up to 70 are unreachable.

| $t$ | 0 | 20 | 30 | 40 | 50 | 60 | 70 |
|---|---|---|---|---|---|---|---|
| $best[t]$ | 0 | 1 | 1 | 2 | 2 | 2 | 3 |

**Why it is optimal:** The proof is by induction on $t$. Take a smallest plan for $t > 0$ and remove one booking $e$. The rest fills $t - e$, so it has at least $best[t - e]$ bookings, and the plan has at least $1 + best[t - e]$. The recurrence tries every $e$, so $best[t]$ is not larger than the true minimum. Each value in the table also comes from a real plan, so it is not smaller either. This proves that the answer is right. I do not claim that the running time is the best possible, and Follow-up 2 beats it for long layovers.

**Complexity:** The table has $T + 1$ entries and each one checks at most $n$ durations. The time is $O(nT)$ and the space is $O(T)$. Removing duplicates and sorting adds $O(N \log N)$ time and $O(n)$ space for a list of $N$ durations. At 1000 hours, $T$ is 10,000.

**Variants:**

- **Variant A, at most the layover:** Say first that the literal minimum is 0. Then agree on the goal of filling as many hours as possible. The table is the same. Start at $T$, walk down to the largest reachable $t^*$, and return $t^*/10$ and $best[t^*]$. The walk stops because $best[0] = 0$. For durations 3.6 and 2.0 and a layover of 7.5, the answer is 7.2 hours with 2 bookings.

**Follow-ups:**

1. **Return the bookings:** Store $last[t]$, the duration that gave $best[t]$ its value. Start at $T$, record $last[t]$, move to $t - last[t]$, and stop at 0. Check that $T$ is reachable before the walk. Each step uses at least one tenth, so the walk takes at most $T$ steps. The source reports that candidates make small index errors here even when their count is right. A quick check is that the plan sums to the layover and has $best[T]$ entries. A recursive search with a memo on the time left also works, but its depth can reach $T/m$. Python's default recursion limit is 1000, so the loop is safer.
2. **Very long layovers:** The table is fine for thousands of hours, and the cost to mention is the factor of 10 from the scaling. For a billion hours the table would need ten billion entries, so the layover has to shrink first.
   - Let $M$ be the longest duration and $S$ the second longest, both in tenths. I claim that a smallest plan has at most $M - 1$ bookings other than $M$.
   - Suppose it had $M$ of them. Among the $M + 1$ running sums from 0, two have the same remainder modulo $M$. So some nonempty group of $j$ bookings has a sum that is a multiple of $M$.
   - Each booking in the group is shorter than $M$, so the sum is below $jM$. Fewer than $j$ copies of $M$ replace the group, and the plan was not smallest.
   - The other bookings therefore cover at most $(M - 1)S$ tenths, and copies of $M$ must cover the rest. The code removes those forced copies and runs the table on what is left.
   - The table then has at most $(M - 1)S + M$ entries, so the time is $O(nM(S + 1))$ and does not grow with the layover. With only one distinct duration, take $S = 0$.
3. **Separate the two meanings of 0:** Return `None` or raise an error when no exact fill exists, and keep 0 for an empty layover. If the interface is fixed, the caller can check whether `total_hours` is 0.
4. **Each experience once:** Process one experience at a time and loop over the totals from high to low. Then $best[t - e]$ does not include the current experience yet. Repeated durations are now separate experiences, so do not remove duplicates. The cost stays $O(NT)$ time and $O(T)$ space.

**Pitfalls:**

- Subtracting floats fails. In Python, `0.3 - 0.1 - 0.1 - 0.1` gives about `-2.8e-17`, so a test for 0 misses an exact fill.
- `int(x * 10)` cuts off float noise in the wrong direction. The value `0.7 + 0.1` is `0.7999999999999999`, and `int` turns ten times that into 7. Use `round`.
- Taking the longest experience first is wrong. For 4.0, 3.0, 1.0 and a layover of 6.0 it books three, but 3.0 + 3.0 needs two. For 4.0 and 3.0 it gets stuck after the 4.0.
- Returning the closest lower fill answers Variant A, and it is wrong for the base problem.
- Returning the marker value when the layover is unreachable is a common slip. Convert it to 0.
- A duration of 0 adds a booking and no time, so it never helps. It could also trap a recursive search in a loop. The code rejects it.

**Preparation (from the source):** Aim to write the integer version in under 15 minutes. Practice explaining the scaling step before you code, because many candidates lose accuracy with floats. The menu bundle question (h010) is a good partner, because both build a table toward a target.

**How to say it in the interview:**

1. "I want the fewest bookings that sum to exactly the layover, with repeats allowed. No exact fill returns 0. Is that right?"
2. "The values have one decimal place, so I multiply by 10 and round to integers. I do not want to compare float sums."
3. "Taking the longest first fails on 4, 3, 1 with a target of 6, so I use dynamic programming over the time."
4. "`best[t]` is one plus the smallest `best[t - e]`, and `best[0]` is 0. The time is the number of experiences times the layover in tenths."
5. "I will test an exact fit, no exact fit, one experience repeated, and a layover of 0."
6. "To return the bookings, I store the last choice for each total and walk back from the target. For the 'at most' version, I first agree on the goal, and then I scan down to the largest reachable total."
