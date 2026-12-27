# l087: Solution

**Clarifying questions:**

- Does a block's limit count only the blocks above it, or its own weight too?
- Is a load exactly equal to the limit allowed?
- May I leave blocks out, and may I reorder them freely?
- Can a weight or a limit be zero? Are all values non-negative integers?
- How large is $n$? Do you want the count only, or the tower too?

**Brute force:** Try every ordered subset and keep the longest valid one. There are about $e \cdot n!$ ordered subsets, and each check costs $O(n)$. The total is $O(n \cdot n!)$, which works only for very small $n$.

**Optimal approach:** Give each block the key $d_i = A_i + B_i$. This is the most that the block and everything above it may weigh together. Then build the tower from the top downward.

1. **The order:** Suppose block $x$ sits directly above block $y$, the pair is valid, and $d_x > d_y$. Let $W$ be the weight above the pair. Validity of $y$ says $W + B_x \le A_y$, so $W + B_x + B_y \le d_y < d_x$. So $x$ can go under $y$, because $W + B_y \le A_x$. Block $y$ moves up and only carries less. The other blocks see no change. So some best tower has $d$ non-decreasing from top to bottom.
2. **The choice:** Visit blocks by increasing $d$ and place each one under the current tower.
3. **The repair:** If the total weight now exceeds $d_i$, remove the heaviest chosen block, which may be the new one. A max-heap finds it.

This is the Moore-Hodgson rule from scheduling. A weight is a job length, $d_i$ is a deadline, and the goal is the most jobs finished on time.

**Why it is optimal:** After each step the chosen set has the largest possible size $k$ among the blocks seen. It also has the smallest $j$-block weight for every $j \le k$, in the sense that its $j$ lightest blocks weigh no more than any valid set of $j$ seen blocks.

This invariant is easiest to see through a table. Let $f[j]$ be the smallest weight of a valid tower with $j$ levels. In the order of $d$, block $i$ gives $f[j] = \min(f[j], f[j-1] + B_i)$ when $f[j-1] + B_i \le d_i$.

- **Table correctness:** Step 1 shows that towers ordered by $d$ are enough, and the lightest smaller tower leaves the most room.
- **Match with the greedy set:** Suppose $f[j]$ is the sum of the $j$ lightest chosen blocks before block $i$. After block $i$, the $j$ lightest of the old set plus $B_i$ have weight $\min(f[j], f[j-1] + B_i)$.
- **Effect of the limit:** For $j \le k$, the new value is at most $f[j]$, which fit under an earlier and smaller $d$. So the only entry that can break the limit is $j = k+1$. Its weight is the whole new set, and the repair removes the heaviest block exactly then.

The table costs $O(n^2)$ and needs only the two points above. It is a safe first answer for $n \le 2000$.

**Complexity:** $O(n \log n)$ time and $O(n)$ space. Reading the input already needs $\Omega(n)$. I have not proved that $O(n \log n)$ is required, so I do not claim it.

**Variants:**

- **Return the tower:** Keep block indices in the heap. The survivors, listed by decreasing $d$, form the tower from bottom to top (`tallest_tower`).
- **The limit includes the own weight:** Use $d_i = A_i$ and keep everything else. A block with $B_i > A_i$ never stays in the tower (`max_levels_own_weight_counts`).
- **Maximize total height:** The order by $A_i + B_i$ still holds, but dropping the heaviest block is no longer right. Keep the (weight, height) pairs that no other pair beats (`max_total_height`). The list holds at most $2^n$ pairs, and also at most one pair per distinct weight.

**Follow-ups:**

1. **Why is it correct?** I give the swap argument for the order. Then I show that the greedy set carries the whole "smallest weight per size" table.
2. **$n = 10^5$?** The $O(n^2)$ table needs billions of steps in the worst case. The heap version needs about $n \log n$, which is under two million basic steps. The tests run it at this size.
3. **Zero weights?** Adding a zero-weight block does not change the total, and the old total already fit under a smaller or equal $d$. So it never triggers a repair.
4. **Total height?** The problem becomes NP-hard. Take a knapsack with weights $w_i$, values $v_i$ and budget $W$, and drop items with $w_i > W$. Set $B_i = w_i$, $A_i = W - w_i$ and $H_i = v_i$. Every $d_i$ equals $W$, so a set is a valid tower exactly when its total weight is at most $W$. A pseudo-polynomial table over weight still works when weights are small integers.
5. **Blocks arriving online?** A new block can have any $d$, so it may belong in the middle of the order. The simple answer keeps the blocks sorted and reruns the pass in $O(n \log n)$ per arrival. A faster method needs a more complex tree structure, which I have not built.

**Pitfalls:**

- Sorting by $A_i$ alone is wrong. Take $A = [2, 1]$ and $B = [1, 5]$. Ordering by $d = (3, 6)$ puts block 0 on top and gives 2 levels. Ordering by $A$ puts block 1 on top and gives only 1.
- Sorting by $B_i$ alone ignores the limits, so it can also fail.
- The bottom block's own weight does not count against its limit.
- Use $\le$ and not $<$ for the limit.
- Weights can sum to about $2 \cdot 10^{12}$, so C++ or Java needs 64-bit integers.
- When the tower is too heavy, remove the heaviest block and not always the newest one.

**How to say it in the interview:**

1. Restate the rule, and confirm that the own weight does not count and that equality is allowed.
2. Say that the problem has two parts, which are the order and the choice of blocks.
3. Prove the order with a two-block swap, which gives the key $A_i + B_i$.
4. Offer the $O(n^2)$ table of the smallest weight for each tower size.
5. Improve it to the heap rule, and name the link to scheduling with deadlines.
6. Code it, dry run `[3, 1, 0]` and `[1, 1, 2]`, and mention the zero and equality cases.

For that dry run, $d = (4, 2, 2)$. Block 1 enters with total 1. Block 2 enters with total 3, which exceeds 2, so block 2 leaves. Block 0 enters with total 2, which is at most 4. The answer is 2.
