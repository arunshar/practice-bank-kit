# a113 solution: Cheapest range additions to reach a non-decreasing array

The source gave the operation, the goal, a short proof outline and one follow-up. The text and code here are our own, and the code was checked against an exhaustive search.

**Clarifying questions:**

- Is the cost the sum of the `x` values, the number of operations, or `x` times the block length? This entry uses the sum of the `x` values.
- Must the result be non-decreasing or strictly increasing? The base problem allows equal neighbors.
- Must `x` be positive? Yes, in the base problem.
- Do you want only the cost, or also the operations?
- Is `x` free in each operation, or is it one fixed value?
- Can values be negative, and how large can the total become?

**Brute force:** An operation of size `x` equals `x` operations of size 1 on the same block, at the same total cost. So a breadth-first search over arrays, with one unit addition per step, finds the cheapest answer. There are $B = n(n+1)/2$ blocks, so a search to depth $C$ can examine up to $O(B^C)$ sequences, where $C$ is the answer. This works only for tiny arrays, and the tests use it as the reference.

**Optimal approach:** Look at the gaps between neighbors, $d_i = a_i - a_{i-1}$ for $i = 1, \dots, n-1$. The array is non-decreasing exactly when no gap is negative.

Adding $x$ to the block $[l, r]$ changes at most two gaps. The gap $d_l$ grows by $x$, because $a_l$ rises and $a_{l-1}$ does not. The gap $d_{r+1}$ shrinks by $x$. Every gap strictly inside the block stays the same, because both of its elements rise together.

So one operation can repair only one gap. To avoid harming another gap, let the block run to the end of the array, because then $d_{r+1}$ does not exist. Each drop is repaired on its own by lifting the whole suffix that starts there. The answer is

$$C = \sum_{i=1}^{n-1} \max(0,\ a_{i-1} - a_i).$$

For `[5, 3, 4, 1]` the gaps are $-2, 1, -3$, so the answer is $2 + 3 = 5$.

**Why it is optimal:** Let $D = \sum_i \max(0, -d_i)$ be the total deficit.

- **Lower bound:** An operation of cost $x$ raises at most one gap, and it raises that gap by $x$. So it lowers $D$ by at most $x$. The final deficit must be 0, so the sum of all `x` values is at least the starting $D$.
- **Matching plan:** For each negative gap $d_i$, add $-d_i$ to positions $i$ to $n-1$. This makes that gap 0 and leaves the other gaps alone. The total cost is exactly $D$.

The two bounds meet, so $D$ is the minimum.

**Complexity:** The base solution takes $O(n)$ time and $O(1)$ extra space. Any correct algorithm must read every element in the worst case when $n \ge 2$. If some element of a non-decreasing array is never read, lowering or raising it far enough would change the answer from 0 without the algorithm noticing. So $O(n)$ time is the best possible.

**Variants:**

1. **Return the operations:** `addition_plan` returns one suffix operation per drop. Each operation repairs at most one gap, so no plan can use fewer operations than there are drops. This plan is therefore the smallest in both cost and count. It takes $O(n)$ time.
2. **Count the operations:** By the same argument, the answer is the number of positions where $a_i < a_{i-1}$.
3. **Lowest final array:** Any non-decreasing result $b \ge a$ satisfies $b_i \ge b_j \ge a_j$ for all $j \le i$. So $b_i$ is at least the prefix maximum $m_i$, and the array $m$ itself is a valid result. The code keeps a stack of open lifts. A drop opens a lift of the same size, and a rise closes open lifts up to the size of the rise. When the stack is empty, the rest of the rise creates a new maximum. The opened amounts are exactly the drops, so the cost is still $D$. Each recorded operation either finishes an open lift or uses up a rise, so there are at most $n-1$ operations. The time and space are $O(n)$. This plan can use more operations than variant 1. For example, `[5, 3, 4]` needs one operation in variant 1 and two here.
4. **Strictly increasing:** Every gap must be at least 1, so each term becomes $\max(0,\ a_{i-1} - a_i + 1)$. The same proof works with the deficit measured from 1.
5. **Pay per element:** The cost is now the total amount added over all elements, which is $\sum_i (b_i - a_i)$. The prefix maximum is the lowest valid $b$ at every position, so the answer is $\sum_i (m_i - a_i)$. The plan from variant 3 reaches it.
6. **Live updates:** `AdditionCostTracker` stores the gaps and the current deficit. An update changes at most two gaps, so `add` and `cost` take $O(1)$ time. Building the tracker takes $O(n)$ time.
7. **Mirror problem:** Negate every value. Subtracting from a block becomes adding to it, and non-increasing becomes non-decreasing. So the answer is $\sum_{i \ge 1} \max(0,\ a_i - a_{i-1})$, the sum of the rises. It takes $O(n)$ time.
8. **Build a target:** Let $t_{-1} = 0$. The answer is $\sum_{i \ge 0} \max(0,\ t_i - t_{i-1})$. An operation raises the gap $t_i - t_{i-1}$ at one position only, which is its left end. So each rise is a lower bound on the additions that start there. To reach the bound, keep open additions that total $t_{i-1}$. At a rise, open new ones for the difference. At a fall, end enough of them. It takes $O(n)$ time. The first term is $t_0$. The base problem has no such term, because it does not fix the starting height. LeetCode 1526 is this problem for positive targets.

**Follow-ups:**

1. **Negative `x` with cost $|x|$:** The answer does not change. Subtracting $x$ from $[l, r]$ lowers $d_l$ and raises $d_{r+1}$ by $x$. An operation still raises at most one gap by its own cost, so the lower bound holds. The suffix plan still reaches it.
2. **Stream:** Yes. Keep the previous value and the running sum. This uses two variables for any length. Printing the suffix plan also works online if you write the right end as "end of the array".
3. **Many machines:** Each machine returns `(first, last, cost)` for its own contiguous chunk. Two adjacent results combine to `(first1, last2, cost1 + cost2 + max(0, last1 - first2))`. This combination is associative, so a tree of merges works as long as the chunk order is kept. Empty chunks should be skipped.
4. **Overflow:** One gap between two 32-bit values can already exceed 32 bits. The total can reach about $n/2$ times the value range, which is $10^{14}$ for $10^5$ elements in $[-10^9, 10^9]$. So convert to a 64-bit type before subtracting. Python integers do not overflow.
5. **Exact target array $t$:** The required lift is now fixed at $c_i = t_i - a_i$, and every $c_i$ must be at least 0. The cost is $c_0 + \sum_{i \ge 1} \max(0,\ c_i - c_{i-1})$, because each rise in $c$ needs new additions that start there. In the base problem we choose the target ourselves, and that freedom lets us avoid all other costs.
6. **Fixed `x` equal to $k$:** Let $m_i$ be the number of operations that cover position $i$, so the final value is $a_i + k m_i$. The pair at $i$ is in order exactly when $m_i - m_{i-1} \ge \lceil (a_{i-1} - a_i) / k \rceil$. The number of operations is at least the sum of the rises in $m$, so it is at least $\sum_{i \ge 1} \max(0, \lceil (a_{i-1} - a_i)/k \rceil)$. Adding the suffix at each drop that many times reaches the bound. The total of `x` is $k$ times this count. It takes $O(n)$ time. Round up each drop on its own, because rounding the sum of the drops can give too small a count. If you could choose $k$ yourself, $k = 1$ would be a best choice, because $k \lceil d/k \rceil \ge d$.

**Pitfalls:**

- Do not assume that any block which repairs a drop is free of harm. A block that ends before the last position lowers the gap after it.
- Do not mix up the base problem with building a target from zeros. On `[1, 2, 3, 2, 1]` the first gives 2 and the second gives 3.
- Do not add up `prefix maximum - value`. That solves variant 5. For `[3, 1, 2]` it gives 3, but the base answer is 2.
- Do not use only the largest drop from the prefix maximum. For `[10, 0, 5, 0]` that gives 10, but the two drops cost 15 together.
- Do not simulate the suffix additions element by element. That takes $O(n^2)$ time, and the gaps already show that later drops do not change.
- Skip the first position in the sum, because nothing stands before it. In Python, `values[-1]` silently reads the last element.
- In the tracker, check that a gap exists before you change it. A block that starts at 0 or ends at the last position touches only one gap or none.

**How to say it in the interview:**

1. "I will confirm that the cost is the sum of the `x` values, that block length is free, and that equal neighbors are fine."
2. "The condition is about neighbors, so I will look at the gaps. The array is valid when no gap is negative."
3. "Adding `x` to a block raises the gap at its left end and lowers the gap just after its right end. Nothing else changes."
4. "So each unit of cost repairs at most one unit of deficit. The sum of the drops is a lower bound."
5. "I can reach that bound by lifting the whole suffix at each drop, so the answer is the sum of the drops. That is one pass with constant extra space."
6. "I will trace `[5, 3, 4, 1]`. The drops are 2 and 3, so the answer is 5. I will also check the empty array and an array with equal neighbors."

**Timing:** The report gives 40 minutes. Keep the proof to about 3 minutes, so that there is time for the fixed `x` follow-up.

**Related practice:** LeetCode 665 and 1827 drill arguments about ordered arrays. Problem 1827 increments one element at a time toward a strictly increasing array.
