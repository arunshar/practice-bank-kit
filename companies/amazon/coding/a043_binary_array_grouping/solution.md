# a043: solution

Here $n$ is the length, $z$ is the number of 0s and $o$ is the number of 1s. $I$ is the number of pairs in which a 1 sits somewhere before a 0.

**Clarifying questions:**

- May the 0s end up at either end, or must they come first? Here both orders are allowed.
- Does a move exchange neighbors only? It does here, and the answer changes a lot if any two positions may swap.
- Do you want only the count, or also the moves?
- How long can the array be, and can it be empty?

**Brute force:** Run a breadth-first search over arrays, where each step is one adjacent swap, and stop at the first grouped array. There are $\binom{n}{z}$ arrangements, and each has up to $n - 1$ neighbors that cost $O(n)$ to build. The time is $O\left(\binom{n}{z} \cdot n^2\right)$, which only works for very short arrays. The tests use this search as the reference. A simpler improvement counts the wrongly ordered pairs with two loops in $O(n^2)$ time.

**Optimal approach:** The key insight is that a move changes the order of only one pair. So we can count pairs that are in the wrong order, and no moves have to be simulated.

1. Scan from left to right and keep the number of 1s seen so far.
2. At each 0, add that number to $I$. This 0 has to pass each of those 1s if the 0s go first.
3. After the scan, the cost with the 0s first is $I$.
4. There are $z \cdot o$ pairs of one 0 and one 1. A pair that is wrong for one final order is right for the other, so the cost with the 1s first is $z \cdot o - I$.
5. Return $\min(I, z \cdot o - I)$.

For `[0, 1, 0, 1]`, the second 0 has one 1 before it, so $I = 1$. The other order costs $2 \cdot 2 - 1 = 3$. The answer is 1, which matches the source.

**Why it is optimal:** The argument covers the order with the 0s first, and the other order is the same with the two values exchanged.

- **Lower bound on the moves:** Swapping two neighbors changes the relative order of those two elements and of no other pair. So one move lowers $I$ by at most 1. The target has $I = 0$, so at least $I$ moves are needed.
- **The bound is reached:** If $I > 0$, then some 1 comes before some 0. Walking from that 1 to that 0, the value must change from 1 to 0 between two neighbors. Swapping them lowers $I$ by exactly 1. Repeating this takes exactly $I$ moves.
- **Lower bound on the time:** Take an array of all 0s with $n \ge 3$, whose answer is 0. If an algorithm skips an inner position, a 1 could be there, and the answer would be at least 1. So a correct algorithm must read at least $n - 2$ positions on that array, which is $\Omega(n)$.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `min_moves`, `min_moves_fixed_order` | $O(n)$ | $O(1)$ |
| `move_plan` | $O(n + \text{answer})$ | $O(\text{answer})$ for the output |
| `min_moves_to_gather_ones` | $O(n)$ | $O(1)$ |
| `running_min_moves` | $O(n)$ | $O(n)$ for the output |
| `min_any_distance_swaps` | $O(n)$ | $O(1)$ |

The code validates the input in a separate pass, which keeps the time linear.

**Variants:**

1. **Fixed final order:** Return $I$ when the 0s must come first and $z \cdot o - I$ when the 1s must come first. There is no minimum to take.
2. **Return the moves:** Choose the cheaper order, then bring each front value left to the next free place, in the order in which they appear. The elements that it passes are all the other value, so every move fixes one wrong pair. The list therefore has exactly the minimum length. It can hold up to 1,250,000,000 entries at $n = 100{,}000$, so ask whether the caller really wants the full list.
3. **The 1s may stop anywhere:** Each 0 must end up on the left or on the right of the whole block. It has to pass all the 1s on one side of it, so it costs at least the smaller of the two counts. One move makes at most one 0 pass one 1, so these costs add up to a lower bound. The bound is reached because the count of 1s on the left never falls during the scan. The 0s that leave by the left therefore all come before the 0s that leave by the right, and they do not get in each other's way. The base problem is stricter because every 0 must leave by the same side.

**Follow-ups:**

1. **Integer width:** The product $z \cdot o$ reaches $50{,}000^2 = 2{,}500{,}000{,}000$ at $n = 100{,}000$, and $I$ can reach the same value. That is more than the signed 32-bit limit of 2,147,483,647, so both need a 64-bit type. The final answer is at most $z \cdot o / 2 = 1{,}250{,}000{,}000$, which does fit in 32 bits. This makes the bug easy to miss, because the return type looks fine while the values inside overflow. In C++, `long long total = zeros * ones;` still overflows when both counts are `int`, so the counts need the wide type too. Python integers do not overflow.
2. **Elements arrive one at a time:** The scan already keeps $z$, $o$ and $I$. After each element, compute $\min(I, z \cdot o - I)$. Each update takes $O(1)$ time, and only three counters are stored.
3. **Swaps at any distance:** With the 0s first, the first $z$ positions must hold only 0s. Count the 1s there and call the count $m$. The other $o$ positions then hold $m$ misplaced 0s, so $m$ swaps fix everything. One swap removes at most one 1 from the front region, so fewer than $m$ swaps cannot work. Do the same for the 1s first, using the first $o$ positions, and return the smaller count.
4. **More than two values:** For a fixed order of the groups, the same argument holds. The cost is the number of pairs in the wrong order, because equal labels never need to pass each other. Count $c[a][b]$, the number of pairs with label $a$ before label $b$, in one scan that takes $O(nk)$ time. If $b$ goes before $a$ in the final order, the pair of labels costs $c[a][b]$. For small $k$, try all $k!$ orders, or build the order from left to right with a table over subsets in $O(2^k \cdot k^2)$ time. With $k = 2$ this becomes the base solution. The bank has no code for this follow-up.

**Pitfalls:**

- Some solutions compute only the cost with the 0s first. `[0, 1, 0, 0]` catches this, because that order costs 2 and the answer is 1.
- Counting misplaced positions solves follow-up 3 and gives wrong answers here. For `[1, 0, 1, 0, 1]`, it gives 1, and the correct answer is 3.
- Simulating the swaps takes time equal to the answer, which can be more than a billion steps.
- A 32-bit counter overflows inside the scan even though the answer fits.
- The median method for gathering 1s solves variant 3, where the block may stop in the middle. It is a different problem.

**How to say it in the interview:** The report places this question in an online assessment, so put the short version of these steps in the code comments. Use the full talk track if it comes up in a live round.

1. "I want to confirm two points. Only neighbors can swap, and either final order is fine."
2. "I will first solve it with the 0s in front. A swap of neighbors changes the order of one pair, so I count the pairs where a 1 comes before a 0."
3. "That count is a lower bound. I can reach it, because while a wrong pair exists there are two neighbors in the wrong order, and swapping them fixes exactly one pair."
4. "Every pair of a 0 and a 1 is wrong for exactly one of the two final orders. So the other order costs zeros times ones minus the first count, and I return the smaller one."
5. "This is one pass with three counters, so it takes $O(n)$ time and $O(1)$ space. I would use 64-bit counters, because the product reaches 2.5 billion at the largest length."
6. "I will check `[0, 1, 0, 1]`, which gives 1, then an array that is already grouped, and then `[0, 1, 0, 0]`, where the 1s should go first."
