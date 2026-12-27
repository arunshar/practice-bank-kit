# w017: Solution

**Clarifying questions:**

- May the tank reach exactly 0 on arrival? I assume yes, both on the way and at the end.
- Is the answer unique, as in the source, or should I handle several valid stations? My code returns the smallest valid index.
- Is the tank unlimited? The source says yes. A limited tank is variant 2.
- Can a value be negative, or can the lists be empty? I assume no, and I raise `ValueError`.

**Brute force:** Try every station as the start and drive the whole circle, which takes up to $n$ steps per start. This costs $O(n^2)$ time and $O(1)$ extra space. With $n = 10^5$ it can take about $10^{10}$ steps, which is too slow.

**Optimal approach:** Let `net[i] = gas[i] - cost[i]`. Scan once from left to right and keep three numbers: the current candidate `start`, the fuel `tank` since that candidate, and the `total` over all stations.

The key insight is about failure. Suppose the car leaves `start` and first drops below zero on the drive out of station `i`. Take any station `k` between them, with `start < k <= i`. The car from `start` reached `k` with 0 or more units. A car that begins at `k` has exactly 0 units there, so it is never better off, and it also fails by station `i`. One failure therefore rules out the whole block, and the next candidate is `i + 1`.

At the end, a negative `total` means that the circle burns more than it offers, so the answer is `-1`. Otherwise the last candidate is the answer.

**Why it is optimal:**

*The answer is correct.* Let $P_j$ be the sum of `net[0..j-1]`, with $P_0 = 0$. Each reset happens at the first point where the prefix sum falls below its value at the current candidate. The last candidate $s$ therefore has $P_s < P_j$ for every $j < s$, and $P_s \le P_j$ for every $j > s$. Let $T = P_n$ be the total, with $T \ge 0$. Starting from $s$, the tank is $P_j - P_s \ge 0$ before the wrap and $T + P_j - P_s \ge 0$ after it. The loop works. If $T < 0$, every loop ends with $T$ units in the tank, so no start works.

*Linear time is needed.* Consider `gas = [1, 0, ..., 0]` and `cost = [0, ..., 0, 1]`. The total is 0 and station 0 is the only answer (for $n = 1$, both lists are `[1]`). Suppose an algorithm answers 0 without reading some `cost[i]`. Raising that cost by 1 makes the total negative, so the right answer becomes `-1`, but the algorithm still says 0. Every correct algorithm must read all $n$ costs on this input, so $\Omega(n)$ time is a lower bound.

**Complexity:** The scan takes $O(n)$ time and $O(1)$ extra space. The text form takes $O(n)$ space to hold the numbers.

**Variants:**

1. **Every valid start:** With $T \ge 0$, station $s$ works when $P_s \le P_j$ for all later $j$, and $P_s \le T + P_j$ for all earlier $j$. A suffix minimum answers the first test and a running prefix minimum answers the second. This takes $O(n)$ time and $O(n)$ space.
2. **Limited tank:** The total no longer decides the answer, because fuel that does not fit is lost. The skipping argument still holds. The update `min(capacity, tank + gas) - cost` never gives more fuel to a car that arrives with less. The code drives from each candidate and jumps past the failure point. A failed drive from $s$ that ends at point $e$ costs $e - s + 1$ steps, and the next drive begins at $e + 1$. The last candidate is at most $n - 1$, so all drives together take fewer than $2n$ steps. The time is $O(n)$ and the extra space is $O(1)$. In example 1, capacity 7 fails because station 4 needs room for 8 units and the loop has no surplus.
3. **Spare fuel:** Drive one loop from `start` and let the tank go negative. The answer is the size of the lowest value, or 0 if it never goes below zero. This takes $O(n)$ time and $O(1)$ space. Spare fuel moves every tank level up by the same amount, so this amount is enough and nothing smaller is.

**Follow-ups:**

1. **Correctness proof:** I give the two parts above. A failure at `i` rules out every station from `start` to `i`, because the car arrived at each of them with at least 0 units. The last candidate sits at the lowest prefix sum, so the tank stays at 0 or more when the total is not negative.
2. **Several valid stations:** The function returns the smallest index. Every station before the final candidate lies in a block that failed, so none of them is valid.
3. **Uniqueness:** When $T = 0$, the valid stations are exactly those where $P_s$ equals the minimum of $P_0, \ldots, P_{n-1}$. The answer is unique when that minimum occurs once. When $T > 0$, a station can also work with $P_s$ above the minimum, as long as it passes both tests of variant 1. Variant 1 lists them all.
4. **Either direction:** Driving backward from `i` to `i - 1` burns `cost[i - 1]`. I build `gas2[j] = gas[(n - j) % n]` and `cost2[j] = cost[(n - j - 1) % n]`, run the same function, and map the result `j` back to `(n - j) % n`. The total is the same in both directions, so a loop exists backward exactly when one exists forward. The start station can differ.
5. **Frequent changes:** I would keep a segment tree over `net`. Each node stores its sum, its lowest prefix sum before any of its stations, and the first index where that occurs. A leaf stores its value, 0 and its own index. A parent takes the left child's lowest value, or the left sum plus the right child's lowest value if that is strictly smaller. One update costs $O(\log n)$. The root answers in $O(1)$: its index is the start if its sum is not negative, and otherwise the answer is `-1`. I have not coded or tested this version here.

**Pitfalls:**

- Resetting when `tank <= 0` is wrong, because arriving with 0 units is allowed. On all-zero input it would move the start past the end.
- Moving the candidate to `start + 1` after a failure brings back the $O(n^2)$ time.
- Returning `start` without checking `total` can return `n`, which is not a station.
- The `total` check alone is not enough for a limited tank.
- Picking the station with the largest `net` value is wrong. For `gas = [2, 3, 0, 1]` and `cost = [0, 0, 5, 1]`, station 1 has the largest net value, but only stations 0 and 3 allow a full loop.

**How to say it in the interview:**

1. "I will confirm the rules first. Arriving with exactly zero is fine, the tank has no limit, and I return -1 when no station works."
2. "The brute force tries each start and drives the loop. That is $O(n^2)$, which is too slow for $10^5$ stations."
3. "If I start at `s` and first fail after station `i`, every station in between fails too, because I reached each one with at least zero fuel. I can jump to `i + 1`."
4. "If the total fuel covers the total cost, the last candidate works, because it sits at the lowest point of the running sum. If not, no start works."
5. "I will code one loop with `start`, `tank` and `total`, and then trace the given example. The candidate moves to 1, 2 and 3, the total is 0, and the answer is 3."
6. "I will test one station, a total of exactly zero, and a start at the last station. The time is $O(n)$ and the extra space is $O(1)$."
