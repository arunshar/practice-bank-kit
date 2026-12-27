# s070: solution

**Clarifying questions:**

- Does a stop between two runs count twice? In the base problem it does, because each run includes both of its ends.
- Which position wins a tie? The smallest one wins.
- What happens when there is only one value? No run happens, so the answer is 1.
- Can two neighbors be equal? I assume they can, and that run visits the position once.
- How large are `n` and `k`? Both reach 200000, so a solution that walks every run is too slow.

**Brute force:** Keep one counter for each position and walk every run step by step. One run can touch all $n$ positions, so the time is $O(nk)$ and the space is $O(n)$. At the limits this is about $4 \times 10^{10}$ steps.

**Optimal approach:** A run adds 1 to every position in one block from `low` to `high`. The total changes in only two places as you move along the track. It goes up by 1 when you enter the block at `low`, and it goes down by 1 when you leave the block at `high + 1`.

1. Create an array `changes` with $n + 2$ zeros.
2. For each run, let `low` be the smaller end and `high` the larger end. Add 1 to `changes[low]` and subtract 1 from `changes[high + 1]`.
3. Walk from position 1 to `n` and keep a running sum. The sum at position `p` counts the runs that have started at or before `p` and have not ended before `p`. Those are the runs that cover `p`.
4. Replace the best position only when the sum is strictly higher. The first position with the highest total then stays, and it is the smallest one.

This array is called a difference array, and the running sum is its prefix sum.

On the source example the runs are [2, 4], [1, 4] and [1, 3]. The changes at positions 1 to 5 are 2, 1, 0, -1 and -2. The running sums are 2, 3, 3, 2 and 0, so the answer is 2.

**Why it is optimal:** Any correct method must read at least half of the input values in the worst case. Take `n >= 2` and the list 1, 2, 1, 2 and so on. Every run covers both positions, so they tie and the answer is 1. Now change any single 1 to a 2. Position 1 loses at least one visit and position 2 loses none, so the answer becomes 2. A method that skips one of the 1 values cannot tell these two inputs apart. This proves a lower bound of $\Omega(k)$. The method here takes $O(n + k)$, so it meets the bound up to a constant factor when $n$ is at most a constant times $k$. When $n$ is far larger than $k$, the first variant is better.

**Complexity:** The time is $O(n + k)$ and the extra space is $O(n)$. The Python code also copies `sprints` once when it pairs neighbors, which adds $O(k)$ space. Indexing the pairs would avoid that copy.

**Variants:**

- **Very long track:** An array of size $n$ does not fit when $n$ is $10^{18}$. The total changes at no more than $2(k - 1)$ positions, so I store only those changes in a dictionary, sort the positions, and sweep over them. The total is constant between two stored positions, so the first position with the highest total is a stored one. The time is $O(k \log k)$ and the space is $O(k)$. With no runs the dictionary is empty, and the code returns its starting value of 1.
- **One unbroken trip:** The base counts are too high by exactly 1 at each inner stop, because two runs counted that stop. I subtract 1 at every value of `sprints` except the first and the last, and then I do the same walk. A run from a position to itself adds 1 and its inner stop removes 1, so standing still adds nothing. The time is still $O(n + k)$.

**Follow-ups:**

1. **An answer after every run:** Use a segment tree that supports adding 1 to a range and reading the overall maximum. Each node stores the maximum of its range and the smallest position that reaches it, and it prefers the left child on a tie. Each run then costs $O(\log n)$, and the current answer sits at the root. The simple array would need a new $O(n)$ walk after every run.
2. **A circular track:** A run from `a` to `b` with `a <= b` is still one block. When `a > b`, the run covers `a` to `n` and then 1 to `b`, so it becomes two blocks. The rest of the method is unchanged. I would ask whether equal neighbors mean no movement or one full lap.
3. **Size of a total:** Each run visits a position at most once, so a total is at most $k - 1$, which is below 200000. A 32-bit integer is enough. The sum of all totals can reach about $4 \times 10^{10}$ and would need 64 bits, but the method never computes it.

**Pitfalls:**

- Subtracting at `high` in place of `high + 1` drops the last position of every run.
- An array of size $n + 1$ fails when a run ends at `n`, because the code writes to index $n + 1$.
- Forgetting to order the two ends breaks every run that moves down the track.
- Using `>=` in the final walk returns the largest tied position.
- Starting the best total at zero with no default answer returns nothing when `k = 1`.
- A position of 0 or below would not fail by itself in Python. A negative index counts from the end of the list, so the code checks the values first.

**How to say it in the interview:**

1. "Each pair is a block of positions that gets one visit. I will confirm that both ends count and that the smallest position wins a tie."
2. "Walking every block takes n times k steps, which is about 40 billion at the limits, so I need constant work for each run."
3. "A block changes the total only where it begins and just after it ends. I record plus one and minus one at those two places."
4. "One walk along the track adds the changes up and gives the exact total at each position. I update the answer only on a strictly higher total."
5. "On the sample the running totals are 2, 3, 3, 2 and 0, so I return 2."
6. "The time is n plus k and the space is n. I will test one value, a run that ends at n, a run that moves down, and a tie."
