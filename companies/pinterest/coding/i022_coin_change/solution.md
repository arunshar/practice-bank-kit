# i022 solution: Minimum coins to make an amount (Coin Change, LC 322)

**Clarifying questions:**

- May I use each value any number of times? I assume yes.
- What do I return when the amount cannot be made? I assume `-1`.
- Are all values positive whole numbers, and can the amount be 0? I assume yes to both.
- How large can the amount get? This decides whether a table over all amounts is acceptable.
- Do you want only the count, or the coins too? Variant A returns the coins.

**Brute force:** Try every coin as the last one and recurse on what is left. Let $m$ be the number of different values and $A$ the amount. The recursion can be $A$ levels deep and has up to $m$ branches per level, so it makes $O(m^A)$ calls. It solves the same smaller amounts again and again. In Python it also passes the default recursion limit of 1000 when the coin 1 is present and $A$ is a few thousand.

**Optimal approach:** Solve every amount from 0 up to $A$ once, and store the answers in a table.

The key insight is that the last coin splits the problem. If a smallest set for total $t$ contains the coin $c$, the other coins must be a smallest set for $t - c$. If they were not, a smaller set for $t - c$ plus the coin $c$ would beat it. So the table follows this rule:

$$best[0] = 0, \qquad best[t] = 1 + \min_{c \le t} best[t - c]$$

Every value is positive, so $t - c$ is smaller than $t$. The table is therefore filled in increasing order of $t$, and each entry that we need is ready.

An unreachable total holds the marker $A + 1$. A real answer never exceeds $A$, because each coin is worth at least 1. The marker plus 1 is still larger than $A$, so an unreachable total never looks reachable.

The table for coins 1, 3 and 4 and amount 6 is:

| Total | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| Fewest coins | 0 | 1 | 2 | 1 | 1 | 2 | 2 |

The entry for 6 comes from 3 + 3.

**Why it is optimal:** The proof is by induction on $t$. The entry for 0 is correct. Suppose that all entries below $t$ are correct. Each candidate $best[t - c] + 1$ with a reachable $t - c$ describes a real set, so the entry is never too small. A smallest set for $t$ has some coin $c$, and its other coins total $t - c$. The candidate for that $c$ is therefore no larger than the true minimum, so the entry is never too large. If $t$ is unreachable, every $t - c$ is unreachable too, and the marker stays.

I do not claim that $O(mA)$ is the fastest possible time. The problem is known to be NP-hard when the numbers are written in binary, so nobody knows a method that is polynomial in the number of digits.

**Complexity:** The time is $O(mA)$ and the space is $O(A)$. Removing repeats and sorting the values adds $O(n \log n)$ for a list of $n$ values.

**Variants:**

- **Variant A, return the coins:** Fill the same table, then walk back from $A$. At each step, take the largest coin $c$ with $best[r - c] + 1 = best[r]$, where $r$ is what remains. The list comes out from large to small. If a later coin were larger than an earlier one, that larger coin would have been part of a smallest set at the earlier step, and the walk would have taken it then. The same argument gives the tie rule. The walk costs $O(m)$ per coin returned, so it is at most $O(mA)$.
- **Variant B, limited stock:** Split a stock of $s$ coins into bundles of 1, 2, 4 and so on, plus a remainder. These bundles can form every count from 0 to $s$. Use each bundle at most once by running the totals from high to low. The time is $O(A \sum_c \log(1 + s_c))$, where $s_c$ is the usable stock of value $c$, and the space is $O(A)$.
- **Variant C, count the ways:** Start with one way to make 0, and add $ways[t - c]$ to $ways[t]$. The coin loop must be outside. Each set is then built in one fixed order of values and counted once. With the amount loop outside, 1 + 2 and 2 + 1 would count as two ways. The cost is $O(mA)$ additions and $O(A)$ table entries.
- **Variant D, a huge target:** Let $M$ be the largest value. Among any $M$ smaller coins, some non-empty group has a sum that is a multiple of $M$. This follows from the running sums, because $M + 1$ running sums (with 0) have only $M$ possible remainders, so two of them match. The coins between them total $kM$. Each is worth less than $M$, so there are more than $k$ of them, and $k$ coins of value $M$ replace them with fewer coins. A smallest set therefore has at most $M - 1$ smaller coins, which total at most $(M - 1)^2$. The rest of the amount must be paid with coins of value $M$. The code removes that forced number of $M$ coins and runs the base table on the remainder, which is less than $(M - 1)^2 + M$ or is the original amount. The time is $O(mM^2)$ and the space is $O(M^2)$ for any target.

**Follow-ups:**

1. **Largest coin first:** It commits to a coin without checking what remains. With 1, 3 and 4 and amount 6, it takes 4 + 1 + 1, which is three coins, but 3 + 3 needs two. With 3 and 4 and amount 6, it takes the 4 and gets stuck, although 3 + 3 works.
2. **An independent check:** Use a breadth-first search over totals. Start at 0, and let each step add one coin. The first step that reaches a total uses the fewest coins for it. Skip totals that were seen before or that exceed the target. The random tests do this for all targets up to 60. The search also costs $O(mA)$ at worst, and it can stop as soon as it reaches the target.
3. **Cost:** The time is $O(mA)$ and the space is $O(A)$. This is pseudo-polynomial. It is polynomial in the value of $A$, but $A$ takes only about $\log_2 A$ bits to write. One more bit in the target can double the work.
4. **Many targets:** Build the table once up to the largest target, and answer each query with one lookup. The build costs $O(mA_{max})$ and each query costs $O(1)$. If a larger target arrives, extend the table from its current end. This works because an entry depends only on smaller totals. The marker must then be independent of the table size, so I would use infinity.
5. **When largest first is correct:** One easy sufficient condition is that the set contains 1 and each value divides the next larger one. It is not necessary, because 1, 5, 10 and 25 also work although 10 does not divide 25. To test a set that contains 1, compare the largest-first count with the table for every total below $M^2 + M$. That is enough. The proof in Variant D shows that any total of at least $(M - 1)^2 + M$ has a smallest set with a coin $M$, and largest first also takes $M$ there. So a disagreement at such a total would also appear at that total minus $M$, and finally at a small total.
6. **Zero or negative values:** A coin of value 0 never helps, so it could be ignored. The code rejects it, because the rules say positive. A negative value breaks the order of the table, since $t - c$ is then larger than $t$. Totals can also go above the target and come back, so the search range is no longer bounded by $A$. I would ask for new limits before solving that version.

**Pitfalls:**

- Returning the marker value when the amount is unreachable is a common bug. Convert it to `-1`.
- Starting $best[0]$ at anything other than 0 shifts or breaks every answer.
- Using `-1` as the marker inside the table is wrong, because `min` would then prefer it.
- A coin larger than the current total would index the Python list from its end. The code stops before that happens.
- A coin of value 0 or below would read an entry that is not ready, so the input check matters.
- In Variant B, running the totals from low to high reuses the same bundle and breaks the stock limit.
- In Variant C, swapping the two loops counts ordered sequences.

**How to say it in the interview:**

1. "I will confirm the rules first. Values are positive, I can reuse them, and I return -1 when the amount cannot be made."
2. "Taking the largest coin first is tempting, but 1, 3, 4 with amount 6 breaks it. It gives three coins, and 3 + 3 gives two."
3. "I think about the last coin. If it is $c$, the rest must be a smallest set for the amount minus $c$. So I fill a table of answers from 0 up to the target."
4. "Zero needs zero coins, and all other totals start as unreachable. I will trace the table for amount 6 by hand."
5. "The time is the number of values times the amount, and the space is the amount. That depends on the value of the target, so I would ask how large it gets."
6. "I would test amount zero, an unreachable amount, one coin used many times, and small random cases against a breadth-first search. I can also return the coins by walking the table back."
