# k002 solution: choose transactions for a block by fee and size

**Clarifying questions:**

- Do you want the largest possible fee, or is a fast rule by fee per size accepted? This question matters most, because the two goals need different algorithms.
- Can a transaction depend on another one? Can it have several parents, and can the parent be in an older block already?
- How large are the pool, the block and the largest single transaction?
- How are ties broken, and does the output order matter?
- When a transaction does not fit, do I stop or try the smaller ones after it?

**Brute force:** Try every subset, drop those that are too big or miss a parent, and keep the best fee. This takes $O(2^n \cdot n)$ time. It is useful only as a test oracle for small pools.

**Optimal approach:** The word "optimal" needs care here. The reported expectation is a sort by fee per size, which interviewers treat as the right production choice. It is the best way to carry out the stated rule, but it does not always reach the largest fee.

For Part 1, room in the block is the scarce resource, so I rank each transaction by what it pays per unit of room. The rate of a transaction never changes, so one sort fixes the whole order. I then walk down the list and add everything that fits. I compare $f_a/s_a$ with $f_b/s_b$ through $f_a s_b > f_b s_a$, which uses only integers and has no rounding error.

For Part 2, a child's own rate is misleading, because the child may bring an expensive parent with it. I rank a transaction by its package, which is the transaction plus its missing ancestors. A depth-first walk puts parents before children. One pass over that order then gives every package total, because $package(child) = child + package(parent)$, and a parent that is already in the block adds nothing. I take the best package that fits, add it with parents first, and compute the totals again. The second pass matters, because the siblings of a chosen child no longer pay for the shared parent.

A package that does not fit now can never fit later. Its missing size shrinks only when some of its ancestors enter the block, and the room shrinks by at least the same amount. The code therefore drops such a package and all its descendants for good.

**Why it is optimal:** The claim has three parts.

- **For the rule itself:** The output of Part 1 is a sorted list when everything fits. A comparison sort needs $\Omega(n \log n)$ comparisons in the worst case, so a comparison-based method cannot do better.
- **For the fee when sizes are equal:** The block holds a fixed number of transactions, and the rule picks the ones with the highest fees. No other choice can collect more.
- **For the fee in general:** The loss has a limit. Ignore transactions that are larger than the capacity $C$, since no block can hold them. If nothing is skipped, the block has every fee. Otherwise let $r$ be the rate of the first skipped transaction, let $P$ be the fee collected before it, and let $g$ be the room left at that moment. If we could split transactions, the best fee would be $P + r g$, so $OPT \le P + r g$. Everything chosen so far has a rate of at least $r$, so $P \ge r (C - g)$. Together these give $P \ge OPT \cdot (C - g)/C$. The gap $g$ is smaller than the skipped transaction. So when the largest transaction takes 1% of the block, the rule collects at least 99% of the best fee.

This bound covers Part 1 only. I do not claim it for the package rule of Part 2. I also do not claim that $O(n^2)$ is the fastest way to carry out that rule. It is a simple method that is fast enough for 2,000 transactions.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `fill_block` | $O(n \log n)$ | $O(n)$ |
| `fill_block_with_parents` | $O(n k)$ for $k$ added packages, so $O(n^2)$ at worst | $O(n)$ |
| `best_possible_fee` | $O(n C)$, with $C$ capped at the total size | $O(n C)$ |
| `parse_transactions` | linear in the text | linear in the text |

**Variants:**

- **Parent and child transactions:** `fill_block_with_parents` is described above. A shorter version sorts by each transaction's own rate and pulls in missing ancestors. It can do badly. With capacity 10, take a child with fee 10 and size 1, its parent with fee 0 and size 9, and a separate transaction with fee 30 and size 9. The short version takes the child first and collects 10, while the package rule collects 30.
- **Largest possible fee:** This is the 0/1 knapsack problem, where each item is taken whole or left out. I place the transactions in depth-first order. At each position I either take the transaction and move to the next one, or leave it and jump past all its descendants. The jump enforces the parent rule. Without parents, each jump is one step and this becomes the usual knapsack table.
- **Parse the input:** I split each line at spaces and tabs, check that it has three or four fields, and accept only ASCII digits. `str.split` without an argument would also cut at a no-break space. `str.isdigit` would also accept characters such as a superscript two.

**Follow-ups:**

1. **The block does not have the largest fee:** I agree and show example 2, where the rule collects 7 and the best is 10. Then I give the loss bound above. I offer the exact table for a small capacity, and I explain that its cost grows with the capacity as well as with the pool. I ask which goal the interviewer wants before I write more code.
2. **No heap and no dynamic programming:** A heap helps when priorities change or when only a few items are taken. In Part 1 the priorities are fixed, and the walk may visit every item to fill small gaps, so a heap also costs $O(n \log n)$ and adds code. A knapsack table costs $O(nC)$. A pool of 100,000 transactions and a capacity of 1,000,000 would need $10^{11}$ steps, and a miner has to refresh the block quickly.
3. **The shared parent in example 5:** The package of `c1` has rate 3 and the package of `c2` has rate 2.5, so `q` wins with 3.5. Neither child gets credit for the other, although `p`, `c1` and `c2` together have rate $22/6 \approx 3.67$. The fix is to merge clusters. Start with one cluster per transaction, and merge a child cluster into its parent cluster while the child's rate is higher. When no merge is left, every cluster has a rate no higher than its parent cluster. Sorting the clusters by rate, with a parent cluster first on a tie, then respects the links. On example 5 all three join into one cluster of size 6, which goes first and collects 22. The result is still not always the largest fee, because a cluster may not fit. I describe this method here, and `solution.py` does not include it.
4. **Several parents:** The links now form a directed acyclic graph. Adding up the parents' package totals would count a shared grandparent twice. I collect the set of missing ancestors for each transaction with an iterative depth-first search, and I sum over that set. This costs up to $O(n + e)$ for each transaction, where $e$ is the number of links. A limit on the number of ancestors keeps it cheap. The cycle check becomes a topological sort.
5. **A changing pool:** I keep the pool in an ordered index by rate, so an insert or a removal costs $O(\log n)$. A new block template can be built on a timer or when enough new fees have arrived. A replacement removes the old transaction and all its descendants, because they depend on an output that no longer exists. With parents, a change updates only the packages of the descendants. A heap or a balanced tree is reasonable here, because the priorities now change.
6. **First tests:** I test an empty pool, an exact fit, a size that is one too large, and a skip followed by a smaller transaction that fits. I add a tie, a shared parent, a three-level chain and a cycle. Then I compare random small pools with a direct version of the rule.

**Reported round notes:**

- The guide lists this problem among four that onsite coding rounds use again and again.
- The reported expectation is the ratio and a sort, without a heap and without dynamic programming.
- Some interviewers dispute the greedy rule, and others push candidates toward dynamic programming. Agree on the goal early, and keep the counterexample and the loss bound ready.

**Pitfalls:**

- Do not claim that the rule gives the largest fee. Example 1 collects 97, and 107 is possible.
- Do not stop at the first transaction that does not fit, because smaller ones may still fit.
- Do not compare rates as floats. Fees of $10^{17}$ and $10^{17} + 1$ become the same float.
- Do not reuse old package totals. In example 4, stale totals would put `q` ahead of `b` and collect 48, while fresh totals collect 52.
- Do not count an ancestor again when it is already in the block.
- Do not recurse over parent links. A chain of 5,000 transactions passes Python's default recursion limit of 1,000.
- Do not let a cycle or an unknown parent pass silently.

**How to say it in the interview:**

1. "I will first check the goal. Do you want the exact best fee, or a fast rule by fee per size?"
2. "Room is scarce, so I rank by fee per unit of size, sort once, and add whatever fits. That is $O(n \log n)$."
3. "This is not always the exact best. Here is a small counterexample, and here is why the loss is small when each transaction is small next to the block."
4. "With parents, I score a transaction together with its missing ancestors. I walk the tree from parents to children to get the totals, take the best package that fits, and compute the totals again."
5. "I compare rates with integer multiplication, and I reject cycles and unknown parents."
6. "I will test an exact fit, a skip, a tie and a shared parent. If you want the exact answer for a small block, I can add a knapsack table."
