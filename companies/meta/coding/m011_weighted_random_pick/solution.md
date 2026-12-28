# m011 solution: Pick a random index in proportion to its weight

**Clarifying questions:**

- Are the weights positive integers, and can any of them be zero?
- How large can the sum get? This decides the integer width in C++ or Java.
- Do the weights change after construction?
- How many draws will run for each set of weights? The answer decides between the two solutions below.
- Are draws with replacement? The reports say yes.

**Brute force:** Write index $i$ into a list $w_i$ times, then pick a uniform position. Let $W = \sum w_i$. This costs $O(W)$ time and space to build, and $W$ can reach $2 \cdot 10^{14}$ here. A second simple version draws a ticket and subtracts weights from left to right until the ticket fits. It uses $O(1)$ extra space, but each draw costs $O(n)$.

**Optimal approach:** Lay the weights end to end on a number line. Index $i$ owns an interval of length $w_i$, so a uniform integer ticket in $[0, W)$ lands in that interval with probability $w_i / W$. The running sums are the right ends of the intervals. They increase strictly because every weight is positive.

1. Build `ends`, where `ends[i]` is $w_0 + \dots + w_i$.
2. Draw a uniform integer ticket with $0 \le t < W$.
3. Return the first $i$ with `ends[i] > t`. In Python this is `bisect_right(ends, t)`.

For `[1, 3]`, `ends` is `[1, 4]`. Ticket 0 gives index 0, and tickets 1, 2 and 3 give index 1.

**Why it is optimal:** The constructor must read every weight, because changing one unread weight would change the required probabilities. So the build takes $\Omega(n)$ time. For a draw that only compares the ticket with stored numbers, each comparison has two outcomes. All $n$ indices must be reachable, so the decision tree has at least $n$ leaves and its worst path has at least $\lceil \log_2 n \rceil$ comparisons. Binary search meets this bound up to a constant. The bound covers comparison-only draws, and the first follow-up beats it because it uses the random number as an array index.

**Complexity:**

| Version | Build | One draw | Space |
|---|---|---|---|
| Running sums and binary search | $O(n)$ | $O(\log n)$ | $O(n)$ |
| Alias table | $O(n)$ | $O(1)$ | $O(n)$ |

These counts treat one arithmetic operation or one random integer as constant time.

**Variants:**

- **City by population:** Keep the names in a parallel list and return `cities[index]`. Nothing else changes.
- **City draws as text:** Parse the input, then look up each ticket. The total time is $O(n + q \log n)$ plus the input size and the output size. The output can be much longer than the input, because one long name can be printed up to $q$ times, so the space also grows with the output size. The fixed tickets replace the random generator so that the output can be checked. In a live interview, draw the ticket yourself.

**Follow-ups:**

1. **Millions of draws:** Use Walker's alias method. Make $n$ buckets that each hold capacity $W$, and scale every weight to $n \cdot w_i$, so the total mass fills the buckets exactly. Repeatedly take a bucket below capacity and top it up with mass from a bucket at or above capacity. Each bucket then holds at most two indices, its own and one alias. A draw picks a bucket uniformly, then an offset in $[0, W)$. The draw returns the bucket's own index when the offset is below `keep[bucket]`, and the alias otherwise.

   The build works because the open buckets average exactly $W$ at every step. If one of them is below $W$, another one is above it, so a donor exists. Each step closes one bucket, so there are at most $n - 1$ steps. The code uses integers only, so every share is exact, and the tests count the tickets to check this.

   For `[1, 3, 4, 2]`, the capacity is 10 and the scaled weights are `[4, 12, 16, 8]`. The code takes donors from the end of its list:

   | Step | Bucket closed | Donor | Donor's mass after |
   |---|---|---|---|
   | 1 | 3 keeps 8 | 2 gives 2 | 14 |
   | 2 | 0 keeps 4 | 2 gives 6 | 8 |
   | 3 | 2 keeps 8 | 1 gives 2 | 10 |
   | 4 | 1 keeps 10 | none | 10 |

   The result is `keep = [4, 10, 8, 8]` and `alias = [2, 1, 1, 2]`. As a check, index 2 owns $8 + 6 + 2 = 16$ of the 40 tickets, which is $4/10$. A different donor order gives a different table with the same probabilities.

2. **When the faster draw is worth it:** It can pay when $n$ is large, the weights are fixed and the number of draws is high. Binary search on a large array makes about $\log_2 n$ probes, and many of them can miss the cache. An alias draw reads one bucket's threshold and sometimes its alias. For small $n$, the search takes only a few steps and its build is cheaper, so I would keep it. The source calls the alias method the version for production use, but that depends on the workload.

   I timed `solution.py` on an arm64 laptop with Python 3.14.6, with five repeats of 200,000 draws. The table gives the range over the repeats and the best of three builds.

   | n | Binary search, one draw | Alias, one draw | Build, search | Build, alias |
   |---|---|---|---|---|
   | 10 | 0.45 to 0.52 µs | 0.42 to 0.70 µs | 0.02 ms | 0.02 ms |
   | 1,000 | 0.41 to 0.59 µs | 0.50 to 0.73 µs | 0.07 ms | 0.23 ms |
   | 200,000 | 0.84 to 1.67 µs | 0.81 to 0.95 µs | 12 ms | 48 ms |

   The alias table shows no clear gain in this Python code, even at $n = 200{,}000$. Python's `bisect` runs in C, the alias step runs in Python, and the random draw and the checks add the same kind of cost to both. An earlier run on a busy machine showed a gap of about two times at the largest size, so these numbers depend on the load. My conclusion is that $O(1)$ is the better growth rate, but I would measure in the production language before I pay for the larger build.

3. **A weight can change:** Running sums need $O(n)$ work for one update, and so does a full alias rebuild. A Fenwick tree stores partial sums and supports both an update and a draw in $O(\log n)$. If updates come in batches, rebuild the alias table in the background and swap it in.

4. **A stream of unknown length:** Keep one candidate and the sum so far. When weight $w$ arrives, add it to the sum $S$ and replace the candidate with probability $w / S$. Item $i$ is chosen with probability $w_i / S_i$ and survives each later item $j$ with probability $S_{j-1} / S_j$. The product telescopes to $w_i / W$. This uses $O(1)$ space and gives one draw for each pass.

5. **Zero or float weights:** With zeros, `ends` has repeated values. `bisect_right` skips them, so a zero weight is never drawn, but the sum must still be positive. With floats, draw `rng.random() * total`, accept small rounding error, and clamp the result to the last index with positive weight. A float alias build also needs a rule for leftovers: rounding can empty one list early, so set every remaining bucket to full.

**Pitfalls:**

- `bisect_left` is wrong here. For `[1, 3]` it sends ticket 1 to index 0, and index 0 then has probability 1/2.
- `randint(0, total)` includes `total`, so it creates one ticket that nobody owns. Use `randrange(total)`, or draw from 1 to `total` and use `bisect_left`.
- A running sum can reach $2 \cdot 10^{14}$, which overflows a 32-bit integer.
- The product $n \cdot W$ can reach $4 \cdot 10^{19}$, which overflows even an unsigned 64-bit integer. Python handles it. In C++, draw the bucket and the offset separately, and scale with a wider type.
- `random.choices(range(n), weights)` rebuilds the running sums on each call unless you pass `cum_weights`. Expect the interviewer to ask for your own version anyway.
- A negative ticket would silently return index 0, so the code rejects it.

The source examples are all consistent with this solution.

**How to say it in the interview:** The source suggests that you practice until the binary-search version takes less than 5 minutes.

1. "I will confirm that the weights are positive integers, that they are fixed, and that draws are with replacement."
2. "Each index owns an interval as long as its weight. A uniform ticket lands in it with the right probability."
3. "The running sums are the right ends. I need the first one strictly greater than the ticket, and binary search finds it."
4. "I will trace `[1, 3]` with tickets 0, 1 and 3, because ticket 1 is the boundary case."
5. "The build is linear, a draw is logarithmic, and space is linear."
6. "For millions of draws on fixed weights, I would build an alias table. Each bucket holds at most two indices, so a draw takes constant time. For small lists I would keep binary search, and I would measure before I switch."
