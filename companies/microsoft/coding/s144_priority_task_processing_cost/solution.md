# s144: solution

**Clarifying questions:**

- Is `n` always a power of two? If not, which half gets the extra task?
- How large are `n` and `k`? A large `n` rules out an array over all tasks.
- Are the positions sorted and distinct?
- Can either time be negative?
- Does a group with no priority task cost `normalTime` once, whatever its length?

**Brute force:** Recurse over every group of the halving tree and take the cheaper of "keep" and "cut". Count the priority tasks in each group by scanning the list. The tree has $2n - 1$ groups, so this costs $O(nk)$ time. That is too slow for $n$ near $10^9$.

**Optimal approach:** Do the same recursion, but stop at any group with no priority task. Such a group costs `normalTime` $= a$, and cutting it gives at least $2a \ge a$. Write $p$ for `priorityTime`, $c$ for the count and $L$ for the length. For a group with $c > 0$:

$$f = \min\big(p \cdot c \cdot L,\; f_{\text{left}} + f_{\text{right}}\big)$$

A group of length 1 cannot be cut, so its cost is $p$. Sort the positions once. Each group then owns a contiguous slice of the sorted list, and a binary search finds where the slice divides between the halves.

**Why it is correct:** Every plan either keeps a group whole or cuts it. The two halves share no tasks and no costs, so each one can be minimised alone.

**Complexity:** A level of the tree has at most $k$ groups that hold a priority task. There are $\log_2 n + 1$ levels, so there are $O(k \log n)$ such groups. Each one adds at most two empty children. A binary search over a slice of $c$ positions takes at most $c$ steps. The slices on one level do not overlap, so all searches on a level take $O(k)$ steps together. Sorting costs $O(k \log k)$, and $k \le n$. The total is therefore $O(k \log n)$ time for $k \ge 1$ and $n \ge 2$. The extra space is $O(k + \log n)$. With $k = 0$ the work is constant.

**How close this is to optimal:** A program must read all $k$ positions in the worst case, so $\Omega(k)$ is a lower bound. The coded method is not the fastest possible in theory. The last bullet under the further points removes the $\log n$ factor after sorting. I would mention that idea and code the simpler recursion.

**Variants:**

- The source shows no variant.

**Follow-ups:**

- **Any length:** Cut a group of length $L$ into $\lceil L/2 \rceil$ and $\lfloor L/2 \rfloor$. The same recursion works, and the depth is still about $\log_2 n$. No memo is needed for this complexity, because the visited groups do not overlap.
- **Show the plan:** Each call returns its cost and appends its groups to one shared list. When the whole group wins, delete the entries that its halves added. Compare `whole <= halves` so that a tie keeps the group whole. The list holds $O(k \log n)$ pairs, and each pair is added and deleted at most once.

These are further points an interviewer might raise. They are my own and are not coded.

- **A cost for each cut:** Add that cost to the `halves` term. An empty group still should not be cut when all costs are zero or larger.
- **Overflow in C++ or Java:** The product $p \cdot c \cdot L$ can pass 32 bits. Use 64-bit integers, and check the range of $p$ because a large $p$ can pass 64 bits too.
- **Faster in practice:** Build the groups level by level from the priority tasks upward. Each step merges sibling indices `i >> 1`, and a missing sibling costs $a$. This removes the binary searches, and the bound stays $O(k \log n)$.
- **Many queries with different times:** The tree of counts depends only on the positions. Build it once, and then evaluate each pair of times over its $O(k \log n)$ groups.
- **Skip the long chains (power of two):** Suppose a group has $c$ priority tasks and length $L_0$, and only one side holds tasks for the next $j$ levels. Let $f_0$ be its cost, $a$ be `normalTime` and $P = p \cdot c \cdot L_0$. The cost $j$ levels up is $\min\big(f_0 + ja,\; \min_{1 \le i \le j} (P \cdot 2^i + (j - i)a)\big)$. The best $i$ is the first one with $P \cdot 2^i \ge a$, limited to the range from 1 to $j$. At most $k - 1$ groups have tasks on both sides, so the work after sorting can drop to $O(k)$.

**Pitfalls:**

- An array of size `n` does not fit when `n` is near $10^9$.
- A group with no priority task costs `normalTime`, not zero and not `normalTime * length`.
- A single priority task cannot use `normalTime`.
- The positions start at 1, so the boundary between halves is easy to shift by one.
- The second input line can be empty.
- Choosing to cut greedily is wrong. A cut that looks bad at one level can pay off two levels down, so both sides must be evaluated fully.

**How to say it in the interview:**

1. "The rules form a binary tree of groups, and each group is either kept or cut."
2. "A group without priority tasks costs a flat amount, so I never cut it."
3. "For other groups I take the minimum of the direct cost and the sum of the two halves."
4. "`n` can be huge, so I only visit groups that hold a priority task. I sort the positions and binary search the split point."
5. "That visits at most about `k log n` groups. The depth is about `log n`, so recursion is safe."
6. "I will test `k = 0`, `n = 1`, a task on each side of the middle, and large values."
