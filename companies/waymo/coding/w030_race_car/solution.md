# w030 solution: Race car with the fewest instructions

**Clarifying questions:**

- Does the car have to stop on the target, or is driving over it enough? I assume that it must stand there after an instruction.
- Does the final speed matter? I assume that it does not.
- Can the target be 0 or negative? I return 0 for 0 and reject negative values.
- How large can the target be? I assume about $10^4$, and this decides whether a plain search is fast enough.
- Do you want only the count, or also the program?

**Brute force:** Try every string of `A` and `R` in order of length, and stop at the first one that ends on the target. With an answer of length $L$, this costs up to $O(2^L)$ programs. It is useful as a test for small targets. It works for any target without a position limit.

**Optimal approach:** Start from a full run. After $k$ `A`s from speed size 1, the car has moved $f(k) = 2^k - 1$. Every `R` resets the speed size to 1, so a program is only a list of run lengths with an `R` between neighbors.

Let $C(t)$ be the answer for distance $t$, and let $n$ be the bit length of $t$. This means that $2^{n-1} \le t \le 2^n - 1$.

- **Direct hit:** If $t = 2^n - 1$, then $C(t) = n$.
- **Overshoot:** Drive $n$ `A`s past the target and reverse. The car now faces the target from the other side, so the cost is $n + 1 + C(2^n - 1 - t)$.
- **Stop short:** Drive $n - 1$ `A`s and reverse. Back up with $m$ `A`s, where $0 \le m < n - 1$, and reverse again. The cost is $n + 1 + m + C(t - 2^{n-1} + 2^m)$.

$C(t)$ is the smallest of these choices. The key insight is that after each opening the car has speed size 1 and faces the target. The rest is the same problem with a smaller distance. The code first collects the distances that can come up, and then solves them in rising order. It uses no recursion.

The second method is breadth-first search (BFS) over states (position, speed). Each instruction is one edge of cost 1. The code keeps only positions from $0$ to $2t$.

**Why it is optimal:** The two openings are legal, so the recurrence never goes below the true minimum. The harder part is that no better opening exists. Here is a full proof, and a short interview version comes after it.

*Setup.* Number the runs from 0. Runs with an even number move right, and runs with an odd number move left. Let $P$ be the lengths of the right runs and $N$ the lengths of the left runs. Zero lengths are allowed, because two `R`s in a row surround an empty run. Then $t = \sum_P f - \sum_N f$, and $|P| - |N|$ is 0 or 1. The cost is $\sum_P (p+1) + \sum_N (q+1) - 1$. Call the two sums without the $-1$ the weight. The order inside $P$ and inside $N$ changes neither the end point nor the cost. We can therefore replace some lengths by others when both $t$ and $|P| - |N|$ stay the same. Write $\{a \mid b\}$ for right run $a$ and left run $b$. Every swap below also holds with the two sides exchanged.

1. No length is in both $P$ and $N$, because deleting both copies is cheaper.
2. No length $k \ge 1$ appears three times on one side. $\{k,k,k \mid\}$ can become $\{k+1,k-1,k-1 \mid\}$, and this saves 1.
3. No length $k \ge 5$ appears twice on one side. $\{k,k \mid\}$ can become $\{k+1,0,0 \mid 1\}$. The weight changes from $2k+2$ to $k+6$.
4. For $L \ge 4$, $L$ and $L-1$ are not on opposite sides. $\{L \mid L-1\}$ can become $\{L-1,1 \mid 0,0\}$. The weight changes from $2L+1$ to $L+4$.
5. For $L \ge 8$, $L$ is not opposite both $L-2$ and $L-3$. $\{L \mid L-2,L-3\}$ can become $\{L-1,L-3,2 \mid 0,0,0,0\}$. The weight changes from $3L-2$ to $2L+5$.
6. For $n \ge 11$, one side does not hold all of $n-2$, $n-3$ and $n-4$. $\{n-2,n-3,n-4 \mid\}$ can become $\{n-1,0,0,0,0 \mid n-4,2\}$. The weight changes from $3n-6$ to $2n+4$.

*No run is too long.* Suppose that the longest run $L$ in an optimal program has $L \ge \max(n+1, 8)$. The other side must sum to at least $f(L) - t \ge 2^{L-1}$. By facts 1, 4 and 5, the other side has no $L$, no $L-1$, and not both of $L-2$ and $L-3$. By facts 2 and 3, only lengths 1 to 4 can appear twice, which adds at most 26. The sum is then at most $2^{L-2} + 2^{L-3} + 27 - L$, and this is below $2^{L-1}$ when $L \ge 8$. This is a contradiction, so no run is longer than $\max(n, 7)$.

*Some right run is long enough.* Let $n \ge 11$, and suppose that every right run is at most $n-2$. By facts 2, 3 and 6, the right runs sum to at most $2^{n-1} - n + 26 - f(n-4)$. This is below $2^{n-1} \le t$, which is a contradiction. So the longest right run is $n$ or $n-1$.

*The openings follow.* If $n$ is in $P$, put it first. What remains is an overshoot, or nothing at all. If it is not, put $n-1$ first. $N$ is not empty unless $t = f(n-1)$, and that value is too small. By fact 4, $n$ is not in $N$, and by fact 1, $n-1$ is not in $N$. Any left run $m$ is then below $n-1$, and it can go second. Another right run must follow, because $f(n-1) - f(m)$ is still below $t$. This is the stop-short opening. The direct hit is optimal too. Splitting $k$ `A`s into several runs never reaches farther than $f(k)$, so distance $2^n - 1$ needs at least $n$ `A`s.

*Small targets.* The proof above covers $n \ge 11$. For $n \le 10$, run lengths up to 10 with at most two copies per side are enough. That is a finite set, and a test in `test_solution.py` checks all of it against the code for every target below 1024.

*Short version for the interview.* For BFS, every edge costs 1, so the first time a position is reached is with the fewest instructions. For the recurrence, say that runs on the same side can be reordered, and that swaps like 1 and 4 remove wasteful runs. Then confirm it against BFS. Be honest that the short version is a sketch.

**Complexity:** Let $T$ be the target.

- **Recurrence:** There are at most $T + 1$ distances with $O(\log T)$ choices each. This gives $O(T \log T)$ time as an upper bound. The rising-order pass also sorts at most $T+1$ distances, which fits the same bound. The memory is $O(T)$ entries. The code also builds each opening as a string of $O(\log T)$ letters, which adds a factor of $\log T$ in letters copied. Storing only $m$ avoids that.
- **BFS:** There are $O(T)$ positions and $O(\log T)$ speeds, so time and memory are both $O(T \log T)$.

The bounds look alike, but the state counts from real runs of `work_counts` differ a lot.

| Target | Answer | States, recurrence | States, BFS |
|---|---|---|---|
| 10 | 7 | 7 | 40 |
| 100 | 19 | 41 | 1,166 |
| 1,000 | 23 | 250 | 4,110 |
| 10,000 | 45 | 729 | 180,231 |
| 100,000 | 66 | 5,807 | 2,457,084 |

**Variants:**

1. **Return a program:** Store the best opening next to each cost. Then walk from the target through the distances that are left, and join the openings. No letter needs to be swapped after an overshoot, because `A` and `R` work the same way in both directions.
2. **Solve it twice:** `min_instructions_cross_check` is the BFS, and `work_counts` returns the sizes in the table above.

**Follow-ups:**

1. **Global minimum:** BFS explores states in order of instruction count, and all edges cost 1. The first arrival is therefore the cheapest one, as long as the window keeps some optimal program. The recurrence needs the exchange argument above, which shows that some optimal program begins with one of the listed openings.
2. **Which states are enough:** Positions from 0 to $2T$ are enough. Follow the recurrence. An overshoot stops at $2^n - 1 \le 2T - 1$. A stop-short opening stays between 0 and $T$. The remaining distance $T'$ is smaller than $T$, and by induction it uses a stretch of length at most $2T' - 1$, measured from the car toward the target. After an overshoot this stretch ends at $2^n - 1 - (2T' - 1) = T - T' + 1 > 0$. After a stop-short opening it ends at $T + T' - 1 < 2T$. The source suggests the wider window from $-T$ to $2T$. That window is also correct, and it stores more states. Speeds are powers of two, and a move inside the window has size at most $2T$, so the stored speeds have size at most $4T$.
3. **Growth:** Both methods have the bound $O(T \log T)$. In practice the recurrence touches only a small share of the distances. BFS becomes heavy near $10^5$ in Python. I have not proved a tighter bound for the recurrence.
4. **Negative target:** Do not answer $1 + C(|t|)$, because the car faces the wrong way and can use its first run. Target $-6$ takes 5 instructions with `ARAAA`, and $1 + C(6)$ gives 6. The exact rule tries each first run $p \ge 0$ and takes the smallest $p + 1 + C(|t| + 2^p - 1)$. BFS handles this case if the window is mirrored and widened. The proof of the window above does not cover it.
5. **Many targets:** Fill one table of $C$ from 0 up to the largest target $M$. That costs $O(M \log M)$ once, and each answer is then one lookup.

**Pitfalls:**

- The remaining distance in the stop-short case is $t - (2^{n-1} - 1) + (2^m - 1)$. The two ones cancel, and it is easy to keep only one of them.
- $m = 0$ is a real choice. It means `RR`, which resets the speed without moving. Target 4 needs it.
- The stop-short opening has two `R`s. Its cost is $(n-1) + 1 + m + 1 = n + 1 + m$.
- Do not treat driving over the target as reaching it.
- Without a window, the state space is infinite. BFS still reaches the target, but it stores states that cannot help. State the window before you code it.
- Do not mark a state by position alone. The speed is part of the state.
- `True` is an `int` in Python, so the check for bad input must name `bool`.

**How to say it in the interview:**

1. "I want to confirm that the car must stop on the target, and that the final speed is free."
2. "This is a shortest path problem where each instruction costs 1. BFS over position and speed is correct, and a window keeps the state space finite."
3. "Runs of `A`s move $2^k - 1$, and each `R` resets the speed. So I can think in runs, and there are only two sensible openings: just past the target, or just short of it."
4. "After each opening I face the target at speed 1 with a smaller distance, so I can store and reuse the answers."
5. "I will test 3, 6, 2 and 4 by hand. Target 4 checks the `RR` case, and target 6 checks the overshoot."
6. "The bound is $O(T \log T)$. I would run both versions against each other on small targets before I trust the recurrence."
