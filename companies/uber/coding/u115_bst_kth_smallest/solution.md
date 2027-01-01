# u115: solution

Let $n$ be the number of nodes and $h$ the height of the tree, counted in levels.

**Clarifying questions:**

1. Does `k` start at 1, and is it guaranteed to be valid? The source says yes to both.
2. Are all values unique? They are here. If they were not, I would ask whether each copy takes its own rank.
3. Do you want the value or the node? The value is asked for.
4. Can the tree be a long chain? With up to 1000 nodes it can, and then plain recursion can reach Python's default recursion limit of 1000.
5. Is this one query, or many queries on a tree that changes?

**Brute force:** Ignore the order of the tree. Collect all the values, sort them, and return the one at index $k - 1$. This takes $O(n \log n)$ time and $O(n)$ space.

**Optimal approach:** Walk the tree in sorted order and stop at visit number $k$.

1. Go left as far as possible, and push each node on a stack.
2. Pop a node. This is a visit, so reduce the remaining count by one.
3. If the count is now zero, return the value of this node.
4. Otherwise, move to its right child and repeat from step 1.

The key insight is that the tree is already sorted. Every value in the left subtree comes before the node, and every value in the right subtree comes after it. Visiting left, then the node, then right gives the values in increasing order. This is called an inorder traversal. The stack holds the nodes that still wait for their left side to finish.

Here is the trace for example 4, where $k = 4$:

| Step | Popped value | Remaining count | Stack after the pop (bottom to top) |
| --- | --- | --- | --- |
| 1 | 1 | 3 | 8, 3 |
| 2 | 3 | 2 | 8 |
| 3 | 5 | 1 | 8, 6 |
| 4 | 6 | 0 | 8 |

The answer is 6. The code never opens the nodes 12 and 10.

**Why it is optimal:** Here, to open a node means to read its fields. I assume that a node stores only its value and its two children, so an algorithm can reach a node only from its parent.

First, count what the walk opens. When it stops, it has visited the $k$ smallest nodes. The nodes left on the stack are ancestors of the answer with larger values. It opened nothing else.

Now show that a correct algorithm must open the same nodes. It must open the answer to read its value, and it can only get there through all the ancestors. It must also open each smaller node. Suppose it skips a smaller node $u$, and suppose the values have gaps between them. Then nothing below $u$ was opened either. Someone could hang one more small value under a leaf of the subtree of $u$, and the algorithm would not notice. The correct answer would change, but the algorithm would return the old one. So on such trees no correct algorithm opens fewer nodes than this walk does.

This argument covers time only. The stack is not needed for a correct answer, and variant 2 removes it.

**Complexity:** The time is $O(h + k)$. The walk opens the $k$ smallest nodes and at most $h$ ancestors. The extra space is $O(h)$ for the stack. In a balanced tree $h$ is $O(\log n)$. In a chain $h = n$, so the worst case is $O(n)$ time and space.

**Variants:**

1. **Kth largest:** Swap left and right in the walk. The values then come in decreasing order, and the costs stay the same. You could also ask for rank $n + 1 - k$, but that needs $n$ first.
2. **Constant extra space:** Use Morris traversal. Before the walk goes left from a node, it finds the node just before it in sorted order. That is the rightmost node of the left subtree, and its right pointer is empty. The walk points it back at the current node, so it can return without a stack. On the second arrival it removes the link. Each tree edge is followed a constant number of times, so the time is $O(n)$, and the extra space is $O(1)$.

   The function must not return at rank $k$, because links above the answer still exist at that moment. My loop goes on with one change. After the answer is known, it adds no link, and the current node only moves right. It removes each remaining link when it arrives at the node to which the link points. Letting the full walk finish is also correct and is shorter to write, but it visits every node. I counted the pointer steps on a perfect tree of 65,535 nodes with $k = 1$. My version took 951 steps, and the full walk took 229,340. The tree is changed during the walk, so other threads must not read it at that time.
3. **Values that change:** Store in each node the number of nodes in its subtree. Let $s$ be the size of the left subtree. If $k \le s$, go left. If $k = s + 1$, return this node. Otherwise subtract $s + 1$ from $k$ and go right. A query opens one path, so it takes $O(h)$ time. An `add` or `remove` changes the sizes on one path, so it takes $O(h)$ time too. My class does not rebalance, so adding sorted values makes a chain and each operation then costs $O(n)$. A production version would use a red-black tree or an AVL tree and update the sizes in each rotation. That makes every operation $O(\log n)$.

**Follow-ups:**

1. **Constant extra space:** I use the walk of variant 2. I would say aloud that it changes the tree for a moment, and that the restoring step is the part that is easy to get wrong.
2. **Kth largest:** I use the mirrored walk of variant 1. It visits right, then the node, then left, and it stops at visit number `k`.
3. **First and last rank:** For $k = 1$ the walk only follows left children. That is up to $h$ nodes, which is $O(\log n)$ in a balanced tree. It is one node in a chain to the right and all $n$ nodes in a chain to the left. For $k = n$ the walk visits every node in any tree. The stack stays at one node in a chain to the right, and it reaches $n$ nodes in a chain to the left.
4. **Frequent changes and queries:** Use variant 3 with a balanced tree. If changes are rare and queries are many, a sorted array is simpler. It answers a query in $O(1)$ and costs $O(n)$ per change.
5. **Median:** I need $n$ first. With stored sizes, $n$ is the size of the root and the median takes one or two rank queries. Without them, I count the nodes in $O(n)$ and then run the walk. For odd $n$ the rank is $(n + 1) / 2$. For even $n$ I would ask whether to return the lower middle value or the average of the two middle values.
6. **Many machines:** Each machine reports how many values it holds. Add the counts in range order until the running total reaches $k$. The answer is on that machine, at rank $k$ minus the total before it. The coordinator can keep the counts, and then a query goes to one machine. While values are changing, the counts can be out of date. I would ask whether an approximate rank is acceptable or a consistent snapshot is needed.

**Pitfalls:**

- Do not count a node when you push it. Count it when you pop it.
- Do not forget to move to the right child after a visit. Do it even when that child is `None`, or the loop will push the same node again.
- Do not mix ranks that start at 0 with ranks that start at 1. Check $k = 1$ and $k = n$ by hand.
- Do not collect the full sorted list when you can stop at rank $k$.
- Do not claim $O(\log n)$ space without saying that the tree is balanced. Also say that the base walk costs $O(h + k)$, so a large $k$ is expensive in any tree.
- In variant 2, do not return at rank $k$. That leaves temporary links in the tree, and the next walk can loop forever.
- In variant 3, change the sizes only after you know that the value is new or present.

**How to say it in the interview:**

1. "I will confirm that `k` starts at 1 and is valid, and that all values are different."
2. "The simple way is to collect and sort all the values in $O(n \log n)$. That ignores the order the tree already has."
3. "An inorder traversal gives the values in sorted order, so I can stop at visit number `k`. I will use my own stack, because a deep tree can break recursion."
4. "The time is $O(h + k)$ and the space is $O(h)$. On a chain both can be $O(n)$."
5. "Let me trace `k` = 4 on a small tree, and then check the first rank, the last rank and a chain."
6. "For constant extra space I can use Morris traversal. It adds temporary links, and all of them must be gone before I return the answer."
7. "If the tree changes often, I would store subtree sizes in a balanced tree. Each query and each update then takes $O(\log n)$."
