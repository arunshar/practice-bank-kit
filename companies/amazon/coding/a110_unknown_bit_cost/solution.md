# a110 solution: Minimum cost to resolve unknowns in a 0/1 string

The source gives only a short summary with the tags string and dp. This solution was worked out for the bank. It starts from the dynamic program that the tag suggests and then improves on it. Below, $x$ is `cost_01`, $y$ is `cost_10`, $n$ is the length and $k$ is the number of unknown bits.

**Clarifying questions:**

- Do pairs have to be neighbors? The word "subsequence" says that they do not.
- Can a cost be 0 or negative? This bank assumes that both are at least 0.
- How long is the string? A length of $10^5$ rules out a quadratic method.
- Do you want only the cost, or also a finished string? If you want the string, which one wins a tie?
- Is the answer reduced by a modulus? If so, the minimum must be taken before the reduction.

**Brute force:** Try all $2^k$ fillings and compute each cost in $O(n)$ with running counts. This takes $O(2^k n)$ time.

A dynamic program is much better. Let $f(i, o)$ be the smallest cost of the first $i$ characters when they hold exactly $o$ ones. The number of zeros is then $i - o$. Adding a `0` costs $o \cdot y$, and adding a `1` costs $(i - o) \cdot x$. This takes $O(n^2)$ time and $O(n)$ memory. The test file uses this method to check strings of up to 90 characters.

**Optimal approach:** The key insight is that the unknown bits have a sorted best filling. If $x \le y$, some best filling puts zeros in the first unknowns and ones in the rest. If $x > y$, it puts ones first and zeros after.

Here is the reason. Take two unknowns at positions $i < j$ that hold `1` and `0`, and swap them so that they hold `0` and `1`.

1. A character to the left of $i$ or to the right of $j$ still sees one `0` and one `1` on the same side. Its cost does not change.
2. A `0` between them used to form a `10` pair with position $i$. Now it forms a `01` pair with position $j$.
3. A `1` between them used to form a `10` pair with position $j$. Now it forms a `01` pair with position $i$.
4. The two unknowns themselves change from a `10` pair to a `01` pair.

There are $j - i - 1$ characters between them, so exactly $j - i$ pairs change price from $y$ to $x$. The cost changes by $(x - y)(j - i)$. This is never positive when $x \le y$, so we can keep swapping until the unknowns read zeros first and ones after. The other case is the mirror image.

Only $k + 1$ candidates remain, one for each split point. The code scores all of them in one scan:

1. Fill every unknown with the right-hand value and compute that cost.
2. Scan from left to right and keep the counts of zeros and ones on each side of the current position.
3. At each unknown, change it to the left-hand value. As a `0` it costs $y \cdot ones_{before} + x \cdot ones_{after}$. As a `1` it costs $x \cdot zeros_{before} + y \cdot zeros_{after}$. Add the difference to the running cost.
4. Keep the smallest cost and its split point.

For `!01!!` with $x = 1$ and $y = 2$, the candidates are:

| Unknowns set to 0 | Finished string | Cost |
|---|---|---|
| 0 | `10111` | 5 |
| 1 | `00111` | 6 |
| 2 | `00101` | 7 |
| 3 | `00100` | 6 |

The answer is 5.

**Why it is optimal:** Take any best filling. Each swap above keeps the number of ones and does not raise the cost. Each swap also removes at least one out-of-order pair of unknowns, so the process stops at a sorted filling. That sorted filling is one of the $k + 1$ candidates, and the code scores every candidate exactly.

Linear time is also needed in the worst case when both costs are positive. Suppose that a correct algorithm skips some position of the string `00...0` with $n \ge 2$. The answer is 0, but it becomes positive if the skipped character is a `1`. The algorithm cannot tell the two strings apart, so it must read all $n$ characters.

**Complexity:** The time is $O(n)$ when each arithmetic step counts as one unit. The Python code builds one filled copy of the string, so it uses $O(n)$ memory. An array version that reads the string in place needs only $O(1)$ extra memory for the counts.

**Variants:**

1. **Return the string:** Remember the best split point and build the string from it.
   - If $x \ne y$, a swap changes the cost strictly, so every best string is a sorted one. Among sorted strings, fewer ones come first in dictionary order.
   - If $x = y$, the cost depends only on the number of ones. For a fixed number of ones, zeros first is the earliest string, so the same rule works.
   - The scan adds zeros when $x \le y$, so it accepts a tie. It adds ones when $x > y$, so it needs a strict improvement.
2. **Return a remainder:** Find the true minimum first and reduce it once at the end. For `!01!` with $x = 1$ and $y = 10$, the costs are 12, 4, 31 and 12. With modulus 6 the correct answer is 4. A minimum over the remainders would give 0.

**Follow-ups:**

1. **Choosing each bit alone:** This does not work, because unknown bits also form pairs with each other. In `!01!!` with $x = 1$ and $y = 2$, the known bits alone push the unknowns to `0`, `1` and `1`. That gives `00111` with cost 6, but `10111` costs 5.
2. **Many cost pairs:** For each split, store the number of `01` pairs $A_m$ and the number of `10` pairs $B_m$. The cost is then $x A_m + y B_m$. Build one list for zeros first and one for ones first, and use the list that fits $x \le y$ or $x > y$. Trying every entry takes $O(k)$ per query. A lower convex hull of the points $(A_m, B_m)$ supports a binary search, so a query takes $O(\log k)$ after sorting.
3. **A price for setting a bit to 1:** If the price is the same everywhere, the swap argument still holds because a swap keeps the number of ones. Add the price once for each unknown set to `1`. If the price differs by position, a swap can change the total price, so the argument fails. The $O(n^2)$ dynamic program still works, because it can add the price of position $i$ when it places a `1` there.
4. **Neighbors only:** The state no longer needs the number of ones. Keep the best cost of a prefix that ends in `0` and the best cost of a prefix that ends in `1`. Each step compares two previous states, so this takes $O(n)$ time and $O(1)$ memory.
5. **Integer width:** A string with $z$ zeros and $o$ ones has $z \cdot o \le n^2 / 4$ unequal pairs. With $n = 10^5$ and costs up to $10^9$, the total is at most $2.5 \cdot 10^{18}$. A signed 64-bit integer holds this, and a 32-bit integer does not.

**Pitfalls:**

- Counting only neighboring pairs gives a different problem.
- Testing only all zeros and all ones misses the best answer. In `!01!` with $x = 1$ and $y = 10$, both of those cost 12, and `0011` costs 4.
- The cost can rise and then fall as the split moves, as the table above shows. Do not stop at the first increase, and do not use ternary search.
- The scan must update the counts with the new value of a changed bit, not with the old one.
- The current character must leave the "after" counts before it is scored. Otherwise it pairs with itself.
- The order of the fill flips when $x > y$. A solution that hard-codes zeros first fails on `!10!` with $x = 5$ and $y = 1$.

**How to say it in the interview:**

1. "I will confirm that a pair means any two positions in order, and I will ask about the length and the tie rule."
2. "A first solution is a dynamic program over the position and the number of ones. It takes quadratic time, and I will keep it as a check."
3. "Now I look at two unknowns and swap their values. Everything outside them is unchanged, and the cost changes by $(x - y)$ times their distance."
4. "So the unknowns can be sorted, with zeros first when `01` is the cheaper pair. That leaves $k + 1$ split points."
5. "I start with one fill and change one unknown at a time. Counts of zeros and ones on each side give the change in constant time."
6. "I will dry-run `!01!` with costs 1 and 10. The split costs are 12, 4 and 12, so the answer is 4. The total time is linear."
