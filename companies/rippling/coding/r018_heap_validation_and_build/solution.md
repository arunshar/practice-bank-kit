# r018: Check whether an array is a heap, and turn an array into one, solution

The source gives only topic descriptions, so the statement, examples, variants and follow-ups are mine. Variants 5 to 7 and follow-up 8 rebuild its multiple choice topics.

**Clarifying questions:**

- Do you want a min-heap or a max-heap? I assume a min-heap by default and support both.
- May a parent equal its child? I assume yes.
- Does the root sit at index 0 or index 1? I assume index 0, and the parent formula depends on this choice.
- May I return any valid heap? One set of values can have many heaps, so a checker must test the rule and not one exact output.
- Must the build happen in place?
- For a visit order: is the graph directed, and must the order cover every reachable node?

**Brute force:** To check, compare each value with every value below it in the tree. A node has at most $\lfloor \log_2 n \rfloor$ ancestors, so this costs $O(n \log n)$ comparisons, and most of them are not needed. To build, sort the list. An ascending list is a min-heap, but sorting costs $O(n \log n)$ time.

**Optimal approach:**

To check, visit each index $c$ from 1 to $n-1$ and compare it with its parent at $\lfloor (c-1)/2 \rfloor$. Checking these direct pairs is enough. If every parent is at most its child, then following the parents upward shows that every ancestor is at most the node too.

To build, work from the last parent back to the root. The leaves are already heaps of size one. When the loop reaches index $i$, both subtrees below $i$ are already heaps, so only the value at $i$ can be out of place. Sift that value down: while its smaller child is less than it, move that child up and continue in the child's place. The smaller child must be the one that moves up, because it becomes the parent of the other child.

The last parent is the parent of the last index, which is $\lfloor (n-2)/2 \rfloor$.

Here is a trace of `[5, 4, 3, 2, 1]`. The last parent is index 1. The value 4 has children 2 and 1, so 1 moves up and the list becomes `[5, 1, 3, 2, 4]`. At index 0, the value 5 has children 1 and 3, so 1 moves up. The value 5 then has children 2 and 4, so 2 moves up. The result is `[1, 2, 3, 5, 4]`.

**Why it is optimal:** Count comparisons between values, and take an input with distinct values.

- **Check:** The answer `True` implies that the root is the smallest value. Suppose that some other value was never the larger side of a comparison. Then I could lower it below the root, and every comparison would still give the same result. The algorithm would still answer `True`, which would be wrong. So each of the $n-1$ other values must be the larger side at least once. One comparison has one larger side, so a valid heap needs at least $n-1$ comparisons. The scan uses exactly $n-1$ in the worst case.
- **Build:** The finished root is the smallest value, so the same argument gives at least $n-1$ comparisons. The build uses fewer than $2n$, as shown below, so its time is optimal up to a constant factor.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `is_heap`, `first_violation` | $O(n)$ | $O(1)$ |
| `heapify` | $O(n)$ for a fixed arity | $O(1)$ |
| `sort_in_place` | $O(n \log n)$ | $O(1)$ |
| `replace_at` | $O(\log n)$ | $O(1)$ |
| `is_tree_heap` | $O(n)$ expected, because it uses a hash set | $O(n)$ |
| `valid_max_heaps` | $O(N)$ for $N$ values in all options | $O(k)$ for $k$ options |
| `max_heap_after_build` | $O(n)$ | $O(n)$ for the returned copy |
| `is_dfs_order` | $O(n+m)$ expected for $m$ edges | $O(n+m)$ |

The build looks like $O(n \log n)$ at first, but most nodes are near the bottom. The height of a node is the number of steps down to its lowest leaf. A sift from height $h$ moves at most $h$ steps. For $n \ge 1$, exactly $\lfloor n/2^h \rfloor$ nodes have height $h$ or more. The sum of all heights is therefore

$$\sum_{h \ge 1} \left\lfloor \frac{n}{2^h} \right\rfloor < n.$$

Each step makes at most two comparisons, so the build makes fewer than $2n$ comparisons.

**Variants:**

1. **Max-heap:** One helper, `_must_be_above(a, b, kind)`, holds the only comparison. Both kinds then share the same loops. Negating the values also works in Python, but it overflows for the smallest 32-bit integer in Java or C++.
2. **More children per parent:** The parent of $c$ is $\lfloor (c-1)/d \rfloor$, and the last parent is $\lfloor (n-2)/d \rfloor$. A larger $d$ makes the tree shorter, so moving a value up is cheaper. Each step down compares up to $d$ children, so removing the root can cost more. For every fixed $d$, the build is still $O(n)$.
3. **Report the problem:** The scan already visits children in index order, so it returns the first bad child. `is_heap` calls this function and compares the result with `None`.
4. **Linked tree:** Visit the nodes in level order with a queue. Once a child slot is empty, every later slot must be empty too, and this rule checks the shape. Compare each child with its parent in the same loop. The scan is iterative, so a very deep tree does not hit Python's recursion limit. My version finishes the scan after a failure, because the assumptions say that bad input always raises an error. Without that rule, it could stop at the first failure.

5. **Choose the max-heaps:** Run the heap check on each option. By hand, compare each value from index 1 with its parent and stop at the first parent that is smaller.
6. **Level order after the build:** Run the backward build on a copy. For `[3, 9, 2, 1, 4, 5]`, the last parent is index 2, and 5 moves above 2. Index 1 holds 9 and stays. At index 0, the value 3 swaps with 9 and then with 4. The result is `[9, 4, 5, 1, 3, 2]`. Adding the values one at a time can give another heap, so ask which method is meant.
7. **Check a visit order:** Simulate the search with a stack. For each next node, first pop every node on top that has no unvisited neighbor. The node on top must then have an edge to the next node, because a depth-first search has to leave from the deepest node that still has work. Push the next node. At the end, no node on the stack may have an unvisited neighbor. Each node keeps a count of unvisited neighbors, and a visit lowers the count of each of its neighbors. This makes the whole check $O(n+m)$. The stack is a list, so a long chain does not hit Python's recursion limit.

**Follow-ups:** The source shows none, so these are my practice questions.

1. **Sort in place:** Build a max-heap. Swap the root with the last item of the heap, shorten the heap by one, and sift the new root down. The sorted part grows from the right end. This takes $O(n \log n)$ time and $O(1)$ extra space. The sort is not stable, but equal integers look the same, so that does not matter here.
2. **One value changes:** Move the new value up while it beats its parent. Then sift it down from where it stopped. At most one of the two loops moves it. Each loop follows one path, so the cost is $O(\log n)$.
3. **Adding values one at a time:** The worst case costs $\Theta(n \log n)$. A strictly descending input is a worst case for a min-heap, because every new value is the smallest so far and climbs to the root. About half of the values sit on the bottom level, so about half of them climb the full height. The backward build avoids this, because the many nodes near the bottom have only a short way to go down.
4. **Ascending lists and min-heaps:** Every ascending list is a min-heap, because a parent's index is smaller than its child's index. The reverse is false. The list `[1, 3, 2]` is a min-heap and is not ascending.
5. **Largest value of a min-heap:** Some leaf holds it. Start at any copy of the maximum and go down. Each child is at least as large, so it is also a copy of the maximum, and the walk ends at a leaf. The leaves have no order among themselves, so finding the maximum means looking at all $\lceil n/2 \rceil$ leaves. That costs $\Theta(n)$.
6. **Indices with no children:** They are the indices from $\lfloor n/2 \rfloor$ to $n-1$. Index $i$ has a child exactly when $2i+1 \le n-1$, which means $i \le \lfloor (n-2)/2 \rfloor = \lfloor n/2 \rfloor - 1$.
7. **A heap that does not fit in memory:** Read the file with two pointers that only move forward. One reads the children, and the other reads the parents at half the speed. Two small buffers are enough, so the check reads the file about one and a half times. To split the work across machines, give each machine a range of child indices and the matching range of parents, then combine the results with a logical AND.
8. **The triple loop:** The bound is $\Theta(n^4)$. For a fixed $i$, the middle loop takes $i^2$ steps. The test passes only for $j = i, 2i, \ldots, i \cdot i$. The inner loop therefore takes $i(1 + 2 + \cdots + i) = i^2(i+1)/2$ steps, which is $\Theta(i^3)$. Adding this over $i$ up to $n$ gives $\Theta(n^4)$. The middle loop's own tests add only $\Theta(n^3)$. Multiplying the loop limits, $n \cdot n^2 \cdot n^2 = n^5$, is an upper bound that is not tight. The source also states $\Theta(n^4)$ for its own loop, which it does not show.

**Pitfalls:**

- Checking only the left child misses errors on the right. Looping over children and computing the parent avoids this mistake.
- A loop over parents can read past the end when the last parent has only a left child.
- Building from the root down with sift-down is wrong. For `[3, 2, 4, 1]`, that order gives `[2, 1, 4, 3]`, and the 1 is still below the 2.
- Swapping with the first child that is smaller can break the rule. The swap must use the smaller of the two children.
- A test that expects one exact output rejects correct answers. Check the heap rule and compare the sorted contents.
- A negative index in `replace_at` would silently change a value near the end of a Python list, so the function raises `ValueError`.
- A visit order is not a walk. Two neighbors in the list may have no edge between them, because the search backed up.
- Checking only that each new node touches some visited node is too weak. That rule also accepts orders that a breadth-first search would give.

**How to say it in the interview:**

1. "I will assume a min-heap with the root at index 0, and I will allow equal values. Please tell me if you want a max-heap."
2. "To check, I compare every item from index 1 with its parent. Direct pairs are enough, because the order carries up to every ancestor."
3. "To build in place, I start at the last parent and go back to the root. Both subtrees are already heaps, so I only sift one value down."
4. "This is linear, because only $\lfloor n/2^h \rfloor$ nodes have height $h$ or more, and those counts add up to less than $n$."
5. "I will test an empty list, one value, a last parent with only a left child, equal values and a descending list. I check the rule and the contents, because many outputs are valid."
6. "The same sift-down step also gives an in-place sort and a repair after one value changes."
