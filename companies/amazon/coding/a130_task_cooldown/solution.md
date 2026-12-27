# a130: Task Scheduler with a cooldown, solution

Only the title was available in the source. The statement is the standard form of the problem, and the examples, variants and follow-ups are my own additions.

**Clarifying questions:**

- Does `n` count the units between two runs, or the distance between their start times? I assume the units between them, so two starts are at least $n+1$ apart.
- May I choose the order of the tasks? I assume yes.
- Do idle units after the last task count? I assume that they do not.
- Is the label set fixed, such as 26 letters? I assume that it is not.
- Do you need only the total time, or also the timeline? I start with the total.

**Brute force:** Search over timelines. In each unit, try every label that is ready, and also try staying idle. Keep the runs left and the remaining cooldown of each label as the state. With $k$ different labels there are up to $k+1$ choices per unit, so a plain search over $T$ units takes up to $(k+1)^T$ paths. Merging equal states helps, but the search still suits only tiny inputs. The tests use it as an oracle.

A practical middle step is a greedy simulation. A max-heap holds the ready labels by runs left, and a queue holds the cooling labels. Each unit runs the label with the most runs left. This takes $O(T \log k)$ time when the clock moves one unit at a time, and $T$ grows with $n$.

**Optimal approach:** Count the labels. Let $N$ be the number of tasks, $f$ the largest count, and $m$ the number of labels that have this count. The answer is

$$T = \max\big(N,\ (f-1)(n+1) + m\big).$$

The key insight is that the most frequent label sets the shape of the timeline. Its first $f-1$ runs each open a block of $n+1$ units. A final block holds its last run, together with the last run of every label that ties with it. The other tasks fill the gaps. If there are more tasks than gaps, the blocks grow longer and no idle unit is needed, so the answer is $N$.

For `X X X Y Y` with $n=2$, the counts are 3 and 2, so $f=3$ and $m=1$. The formula gives $\max(5,\ 2 \cdot 3 + 1) = 7$.

**Why it is optimal:** The proof has two parts.

*No timeline can be shorter.* The processor runs one task per unit, so $T \ge N$. Now look at the first $(f-1)(n+1)$ units. Split them into $f-1$ blocks of $n+1$ units. A label runs at most once in each block, because two runs start at least $n+1$ units apart. Each of the $m$ top labels therefore has at least one run after these units. Those $m$ runs need $m$ more units.

*This length can be reached.* Write the $T$ units in rows of $n+1$, so column $r$ holds the units $r,\ r+(n+1),\ r+2(n+1)$ and so on. Let $T = q(n+1) + s$ with $0 \le s \le n$. The first $s$ columns have $q+1$ units, and the others have $q$ units. Fill the long columns from right to left, then the short columns from right to left, and go down each column. Place the labels one after another and start with the largest count.

- Because $T \ge (f-1)(n+1) + m$ and $m \ge 1$, there are two cases. Either $q \ge f$, or $q = f-1$ and $s \ge m$. In the second case, the $m$ top labels fill the first $m$ long columns exactly. In both cases, every label fits the height of each column that it touches, so it uses at most two columns.
- Two runs in one column are a multiple of $n+1$ apart, so they are fine.
- Suppose a label with $c$ runs puts its first $a$ runs at the bottom of a column of height $h$ and the rest at the top of the next column. The bottom part uses rows $h-a$ and below. The top part uses rows $0$ to $c-a-1$. The row difference is at least $h-c+1 \ge 1$.
- When the next column is one step to the left, the distance is at least $(n+1)+1$, which is enough.
- One move is different, from column $0$ to column $n$. It goes to the right by $n$. Here $s \ge 1$, so $h = q+1$. The label has $c \le q$, because in the case $q = f-1$ the top labels fill whole columns and never cross. The row difference is then at least 2, and the distance is at least $2(n+1) - n = n+2$.

All $N \le T$ tasks are placed and every gap is legal, so $T$ is the smallest length.

*The running time cannot be sublinear.* Take $N \ge 2$ copies of `X` with $n=1$, where the answer is $2N-1$. If an algorithm skips one task, change that task to `Y`. The answer drops to $\max(N, 2N-3)$ for $N \ge 3$, or to 2 for $N=2$. The algorithm cannot notice the change, so a correct deterministic algorithm must read all $N$ tasks here.

**Complexity:** The time is $O(N)$ on average with a hash map, and the extra memory is $O(k)$ for $k$ different labels. Neither depends on $n$.

**Variants:**

1. **Return the timeline:** `build_schedule` fills the columns exactly as in the proof. It takes $O(T + k \log k)$ time and $O(T)$ memory, because the output has $T$ entries. The heap simulation is the more common interview answer and is also fine to code.
2. **Fixed order:** `least_time_in_order` stores the first unit in which each label may run again. Each task starts at the later of the current clock and that unit. Starting each task as early as possible is best, because a later start never lets a following task start earlier. The time is $O(N)$ and the memory is $O(k)$. For `X Y Y X` with $n=2$, the starts are 0, 1, 4 and 5, so the total is 6.
3. **Several workers:** With $w$ workers the answer is $\max\big(\lceil N/w \rceil,\ (f-1)(n+1) + \lceil m/w \rceil\big)$. The lower bound is the same argument with $w$ places per unit. For the construction, give every column $w$ copies and fill all copies of one column before moving to the next. In the case $q=f-1$, we have $s \ge \lceil m/w \rceil$, so the top labels fit the long copies. A move between two copies of one column keeps the distance a positive multiple of $n+1$. The rest of the proof is unchanged. For `X X Y Y Z Z` with $n=2$ and $w=2$, this gives $\max(3,\ 3+2) = 5$.

**Follow-ups:**

1. **Can you avoid walking through the timeline?** Yes, the formula needs only the counts. A cooldown of $10^9$ costs no more than a cooldown of 1.
2. **Can the tasks run with no idle unit?** They can exactly when $(f-1)(n+1) + m \le N$, because the answer is then $N$. This is the same as asking whether a string can be rearranged so that equal characters are at least $n+1$ places apart.
3. **What if each label has its own cooldown?** The formula becomes only a lower bound. Take three `X` with cooldown 1 and two `Y` with cooldown 3. Each label alone needs 5 units, and there are 5 tasks. In 5 units, `X` must take units 0, 2 and 4, and `Y` must take 0 and 4, so they collide. The true answer is 6, from `X Y X _ X Y`. I do not know a closed form for this version. I would use a priority heuristic for large inputs and a state search for small ones.
4. **What if tasks arrive while the processor is running?** The final counts are unknown, so the formula does not apply. I keep the ready labels in a heap by runs left and the cooling labels in a second heap by ready time. An arrival adds one to its label. Each choice uses only the tasks seen so far, so I would not promise the best total. Question a078 covers timed runs and cancellation.
5. **What if tasks take different amounts of time?** The unit blocks no longer line up, so the counting argument fails. I would first ask whether the cooldown starts at the start or at the end of a task. If a label always has the same length, I would adapt the simulation to jump from one event to the next, and I would present it as a heuristic.
6. **How would you test it?** I compare the formula with a full search on every small set of counts, and with the heap simulation on larger random inputs. For timelines, I check the length, the label counts and every gap, because many answers are correct. The edge cases are no tasks, $n=0$, a tie for the largest count, and a gap of exactly $n$.

**Pitfalls:**

- Using blocks of $n$ units is wrong. A block has the run itself plus $n$ units, so its length is $n+1$.
- Forgetting the maximum with $N$ gives an answer that is too small when many labels exist. `P P Q R S T` with $n=2$ would give 4, but there are 6 tasks.
- Forgetting ties gives an answer that is too small. `X X Y Y` with $n=2$ needs 5 units and not 4.
- Adding a cooldown after the last task makes the answer too large.
- An empty list has no largest count, so it needs its own return.
- Filling the free places row by row, one label at a time, puts equal labels side by side. The column order above avoids this problem.

**How to say it in the interview:**

1. "Let me confirm the gap rule. With a cooldown of 2, the same task can run in unit 0 and again in unit 3. Is that right, and may I reorder the tasks?"
2. "A direct solution simulates the clock with a heap of ready tasks and a queue of cooling tasks. It works, but it depends on the length of the timeline."
3. "The most frequent task sets the shape. Its first $f-1$ runs each need a block of $n+1$ units, and the tied labels share the final block."
4. "So the answer is the larger of the task count and $(f-1)(n+1)$ plus the number of tied labels. Both are lower bounds, and I can fill the timeline to reach the larger one."
5. "I will code it with a counter. Then I will check three `X` and two `Y` with a cooldown of 2, which gives 7, and one case with many labels, where the task count wins."
6. "It takes linear time and memory for the distinct labels. If you want the actual order, I can build it column by column or with the heap."
