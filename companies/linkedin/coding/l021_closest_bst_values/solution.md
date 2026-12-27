# l021 solution: K values in a binary search tree closest to a target

**Clarifying questions:**

- Is the tree balanced? This decides whether a method faster than $O(n)$ exists in the worst case.
- Does the output order matter, and who wins a tie? I return ascending order and prefer the smaller value.
- Are the values distinct, and is $1 \le k \le n$ guaranteed? The source says yes to both.
- Is this one query or many queries on the same tree? Many queries justify some preparation.

**Brute force:** Collect all $n$ values, sort them by distance and then by value, and keep the first $k$. This takes $O(n \log n)$ time and $O(n)$ space. A heap of size $k$ lowers the time to $O(n \log k)$. Both versions ignore the order that the tree already gives, so they do not help with the follow-up.

**Optimal approach:** Walk the tree in order and slide a window of $k$ values.

1. An in-order walk visits the values in ascending order. Use an explicit stack, because a path-shaped tree of $10^4$ nodes breaks Python's default recursion limit of 1000.
2. Put the first $k$ values in a deque.
3. For each later value, compare it with the leftmost value in the deque. If the new value is strictly closer, remove the leftmost value and append the new one.
4. Otherwise stop, because every later value is even larger and loses to the same leftmost value.

The key insight is that distance falls and then rises along the sorted values. The worst value in any sorted window is therefore at one of its two ends. The new value is always the right end, so only the leftmost value has to be compared with it.

The comparison itself has a simple form. For $a < b$, the value $a$ wins exactly when the target is at or below their midpoint, which means $a + b \ge 2t$. This test includes the tie rule. It also shows that step 4 is safe: if $a + b \ge 2t$ and $c > b$, then $a + c > 2t$.

**Why it is optimal:** The base problem does not promise a balanced tree. Take a tree that is one path, set the target to the value of the deepest node, and set $k = 1$. The answer is that node, and code that starts at the root must follow $n - 1$ links to reach it. The worst case is therefore $\Omega(n)$, and the walk matches it. A balanced tree escapes this argument, and follow-up 1 uses that.

**Complexity:** Let $h$ be the height of the tree.

| Function | Time | Extra space |
| --- | --- | --- |
| `closest_k_values` | $O(n)$ | $O(h + k)$ |
| `closest_k_values_balanced` | $O(h + k)$ | $O(h)$ for the stacks, plus $O(k)$ for the answer |
| `iter_closest`, first $m$ values | $O(h + m)$ | $O(h)$ |
| `RepeatedClosest` | $O(n)$ once, then $O(\log n + k)$ per query | $O(n)$ |
| `build_tree` | $O(n)$ | $O(n)$ |

**Variants:**

1. **Any order, unique answer:** The same code works. The faster version can then return the values in the order it finds them and skip the final join.
2. **Unknown `k`:** `iter_closest` is the two-stack method from follow-up 1, written as a generator. It moves a stack forward only when the caller asks for another value. The target check runs in a normal function around the generator, so a bad target fails at the call.
3. **Many queries on one tree:** `RepeatedClosest` stores the sorted values once. The answer is a block of $k$ neighbors that starts at some index $i$. The sum $v_i + v_{i+k}$ grows with $i$, so binary search finds the first $i$ where $v_i + v_{i+k} \ge 2t$. At that point the left end beats the value just past the right end.
4. **Tree from a list:** `build_tree` keeps a queue of nodes that still need children. Each node takes the next two entries, and a missing node never enters the queue.

**Follow-ups:**

1. **Can you beat $O(n)$ on a balanced tree?** "Yes. I start at the target and move outward in both directions."
   - Go down from the root once. Push each node with a value at or below the target on a `below` stack and go right. Push every other node on an `above` stack and go left.
   - The top of `below` is now the largest value at or below the target. The top of `above` is the smallest value past it.
   - Take the closer top $k$ times. After taking a node from `below`, push its left child and then keep pushing right children. The `above` stack uses the mirror image.
   - Values from `below` arrive in descending order. Reverse them and join the values from `above` to get ascending output without a sort.
   - Each stack holds nodes from one path down the tree, so it has at most $h + 1$ nodes. Every pushed node is either popped later or still on a stack at the end. There are at most $k$ pops and at most $2(h + 1)$ leftovers, so the total work is $O(h + k)$. A balanced tree gives $O(\log n + k)$.
   - This bound is tight for code that starts at the root. If the target is the deepest value and $k = 1$, the code must follow $h$ links. Writing the answer takes $k$ steps.
2. **What if the tree is not balanced?** The cost is still $O(h + k)$, but $h$ can reach $n - 1$. The worst case is then $O(n)$, which equals the simple walk. The answer stays correct.
3. **What if `k` is close to $n$?** The output alone has $k$ values, so no method takes less than $k$ steps. The faster version helps when both $h$ and $k$ are much smaller than $n$. For large $k$ I would write the simple walk.
4. **What about repeated values?** Both methods still work when the in-order walk is non-decreasing. Each copy counts as one of the $k$ values. If the interviewer wants distinct values, skip a value that equals the last one taken from the same side.
5. **What do parent links change?** They remove the stacks. Keep one pointer to the next smaller node and one to the next larger node, and move each with the usual predecessor or successor step. The time stays $O(h + k)$, because $k$ steps in a row in one direction cross each link at most twice. The extra memory falls to $O(1)$ beyond the answer.
6. **What about changes from other threads?** The stacks hold nodes from an old shape of the tree. A rotation or a delete can make the walk skip a value or return a removed one. The simplest fix is a read-write lock held for the whole query, which is short at $O(h + k)$. With many readers, I would use a tree that copies the changed path on each write, so each query reads one fixed version.

**Pitfalls:**

- **Rounding:** `abs(value - target)` can create a false tie in floating point. With the values $-10^9$ and $10^9$ and the target $10^{-9}$, both computed distances round to $10^9$. The tie rule then picks $-10^9$, but $10^9$ is truly closer. The source's reference code compares distances this way. My code tests $a + b \ge 2t$ instead. The integer sum is exact in Python, doubling a double in this range is exact, and Python compares an integer with a float exactly.
- **Wrong end:** Comparing the new value with the rightmost value in the window is wrong. The value to replace is the leftmost one.
- **Tie rule:** Replacing on an equal distance keeps the larger value and fails the second source example.
- **Next node:** After popping a node from `below`, the next smaller value may be in its left subtree. Popping again without pushing that subtree skips values.
- **Empty side:** When the target is outside the range of the tree, one stack is empty from the start. Check for that before reading its top.
- **Recursion:** A recursive walk fails on a path-shaped tree of $10^4$ nodes.
- **Large `k`:** Slicing hides a `k` above $n$ and returns a short answer. The code raises `ValueError`.

**How to say it in the interview:**

1. "I will confirm the tie rule, the output order and whether the tree is balanced."
2. "An in-order walk gives sorted values, and the $k$ closest values are neighbors in that order. I can slide a window of size $k$ over the walk."
3. "The worst value in the window is at one end, so I compare each new value with the leftmost one. I stop as soon as a new value loses. This takes $O(n)$ time and $O(h + k)$ space."
4. "I will write it with an explicit stack and trace the first example by hand: the window goes from [1, 2] to [2, 3] to [3, 4], and then 5 loses to 3."
5. "For a balanced tree, I go down once to find the two neighbors of the target. Two stacks then move outward, and I take the closer top $k$ times. This takes $O(\log n + k)$ time."
6. "I would test a target below the minimum, one above the maximum, one between two nodes, an exact tie and $k = n$. Then I will move on, because this round has a second problem."
