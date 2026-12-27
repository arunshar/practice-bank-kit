# m018: Solution

**Clarifying questions:**

- What is a believable travel time? I need a smallest and a largest value, and I need to know whether the limits are included.
- When two dinosaurs compete for one crossing of line 2, who gets it? The earlier dinosaur could choose first, or the smallest gap overall could win.
- Are both lists sorted, and can two dinosaurs cross at the same instant?
- Does every dinosaur walk from line 1 to line 2, and can a sensor miss a crossing?
- What are the units of the distance, the times and the speed?

**Brute force:** For each crossing on line 1, scan all of line 2 and keep the unused crossing with the smallest gap inside the window. This costs $O(nm)$ time for $n$ and $m$ crossings, and $O(m)$ space for the used marks. The source names this quadratic scan as the common mistake.

**Optimal approach:** Keep one pointer into each sorted list.

1. Take the next start time $a$ from line 1.
2. Move the line 2 pointer forward while the gap $b - a$ is below `min_dt`.
3. If the gap is at most `max_dt`, record the pair and move past $b$. Otherwise, $a$ has no partner and $b$ stays available.

The key insight is that the line 2 pointer never needs to move back. A crossing that is too early for $a$ is also too early for every later start. The first crossing that is late enough has the smallest allowed gap, because line 2 is sorted.

The source also describes a binary search for the first crossing at or after $a$ + `min_dt`. That version gives the same pairs. It starts each search from the current pointer, so it also skips the used crossings.

**Why it is optimal:** Suppose $n = m$ and every crossing has a partner. The output then contains all $n + m$ times, so any algorithm must read all of them. This gives a lower bound of $\Omega(n + m)$, and two pointers meet it.

The base rule also makes as many pairs as any one-to-one matching can. Let $a$ be the first start with any allowed crossing left, and let $b$ be the earliest one. Take a largest matching.

- If it uses neither $a$ nor $b$, we could add the pair, so it was not a largest matching.
- If it uses only one of them, we can replace that pair with $(a, b)$ and keep the count.
- If it holds $(a, b')$ and $(a', b)$ with $a \le a'$ and $b \le b'$, we can swap them to $(a, b)$ and $(a', b')$. The gap $b' - a'$ is at least $b - a'$ and at most $b' - a$, so it stays inside the window.

Some largest matching therefore contains $(a, b)$, and the same argument applies to the crossings that remain.

**Complexity:**

| Function | Time | Extra space besides the output |
|---|---|---|
| `dinosaur_speeds` | $O(n + m)$ | $O(1)$ |
| `dinosaur_speeds_few_starts` | $O(n \log m)$ | $O(1)$ |
| `dinosaur_speeds_closest_first` | $O(n + m + p \log p)$ for $p$ pairs | $O(n)$ |
| Threshold filters | $O(n + m)$ | $O(n)$ for the pairs before the filter |

**Variants:**

1. **Smallest gap first:** A direct solution lists all allowed pairs and sorts them, which costs $O(nm \log(nm))$ in the worst case. A stack is faster. Walk through line 2 in time order. Before each crossing $b$, push every start that is at least `min_dt` older than $b$. The top of the stack is the latest such start, so it has the smallest gap. Match it when the gap is at most `max_dt`. If the top is too old, every start below it is at least as old, so $b$ has no partner.

   This works because it is bracket matching. Move every line 2 time back by `min_dt` and merge the two lists, with starts first on ties. A start acts as an opening bracket, and an end acts as a closing bracket. The smallest remaining gap joins two neighbors, and removing that pair leaves a smaller problem of the same form. The order in which we remove neighbors does not change the final brackets, so one pass gives the same pairs.
2. **A short first line and a very long second line:** Binary search costs $O(n \log m)$, which beats $O(n + m)$ when $n$ is much smaller than $m$. Checking that line 2 is sorted would read all of it, so this function trusts its caller.

The two pairing rules can disagree. For starts 0 and 10, ends 11 and 12, and a window of 1 to 12, the base rule gives gaps of 11 and 2. The other rule gives gaps of 1 and 12, which means that the second dinosaur overtook the first. With a largest gap of 11, the second rule finds only one pair, while the base rule still finds two.

**Follow-ups:**

1. **Speed threshold:** Pair first and filter afterward. A speed above $v$ means a travel time below $d / v$, so it is tempting to shrink `max_dt` before pairing. That changes the pairs. With starts 0 and 3, one end at 4 and a distance of 8, the base pair is $(0, 4)$ at speed 2, and a threshold of 3 removes it. A window shortened first would skip the start at 0 and report $(3, 4)$ at speed 8.
2. **Several dinosaurs between the lines:** The base code handles this case, because each end is used once and order is preserved. It assumes that nobody overtakes. The times alone cannot confirm that. If two pairings match the same starts and ends, the sum of the travel times is equal, because it is the sum of the ends minus the sum of the starts. To identify each animal, we would need another signal, such as foot size, weight or a third line.
3. **Faster than N mph:** One mile is 5,280 feet and one hour is 3,600 seconds, so mph equals $3600 d / (5280 \, \Delta t)$ for feet and seconds. The code compares $3600 d$ with $5280 \, \Delta t \cdot N$, which stays exact for whole numbers. A useful check is that 88 feet per second is exactly 60 mph.
4. **Live feed:** Keep a queue of unmatched starts. When any event arrives, drop the starts from the front that are more than `max_dt` older than it. Dropping on start events too keeps the queue small when line 2 goes silent. When the event is an end $b$, match the front if its gap is at least `min_dt`, and otherwise ignore $b$. This gives the same pairs as the base function when events arrive in time order. The queue holds only the starts of about the last `max_dt` time units. If events can arrive late, hold them in a small reorder buffer and process them after an agreed delay.
5. **Choosing the window:** Turn believable speeds into times. The limits are $d / v_{max}$ and $d / v_{min}$. A wide window pairs unrelated crossings, and a narrow one drops slow animals. I would check the share of unmatched crossings on each line and look for a change over time, which can reveal a broken sensor or a clock offset.
6. **Both directions:** If each sensor also reports a direction, split the events and run the same function twice, with the lines swapped for the return trip. Without a direction, each crossing could belong to either trip, so the times do not settle the answer. I would ask for a direction signal or agree on a rule, such as the smallest gap in either direction.

**Pitfalls:**

- Do not move the line 2 pointer when the gap is above `max_dt`. That end may belong to the next start.
- Move the pointer past an end after you use it, or two dinosaurs will share it.
- A `min_dt` of zero allows a division by zero.
- Decide whether both window limits are included, and test a gap exactly on each one.
- Floating-point times can fall just outside a limit. For example, `b - a` and `a + min_dt` round differently. The code uses `b - a` everywhere, and whole milliseconds avoid the problem.
- The `key` argument of `bisect_left` needs Python 3.10 or newer. On an older version, write the binary search by hand.

**How to say it in the interview:**

1. "The sensors do not identify the animal, so I need a rule. I will ask for a travel-time window and for the rule when two animals compete."
2. "The simple version checks every end for every start, which is quadratic."
3. "Both lists are sorted. An end that is too early for this start is too early for all later starts, so my pointer only moves forward."
4. "If the gap is too large, this start has no partner, and I keep the end for the next start."
5. "I will trace starts 1, 5, 10 and ends 2, 6, 12. The gaps are 1, 1 and 2, so the speeds are 100, 100 and 50."
6. "The time is linear. For a speed threshold, I filter after pairing, because an earlier filter would change the pairs. If animals can overtake, I would discuss the smallest-gap-first rule."
