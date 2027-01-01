# f017 solution: write subtree sums of one tree into a second tree

**Clarifying questions:**

- Must `root1` stay unchanged? I assume that it must.
- Should I change `root2` in place and return the same root? I assume yes.
- Can I trust that the shapes match, or should I check them? I check them before the first write.
- Can the tree be very deep? A complete tree cannot be, but my code also handles a chain.
- Do sums fit in 32 bits? The largest size is $10^5 \cdot 10^4 = 10^9$, which is below $2^{31} - 1$, so they do.

**Brute force:** For each node, walk its whole subtree in `root1` and add the values. A node is visited once for each of its ancestors and once for itself. The total work is therefore the sum of all depths, which is $O(n \log n)$ for a complete tree and $O(n^2)$ for a chain.

**Optimal approach:** The key insight is that a parent can reuse the sums of its children. The rule is `sum(node) = node.val + sum(left) + sum(right)`, so each node needs constant work once its children are done. This order is called post-order.

The usual interview answer is a short recursion that walks both trees together:

```python
def visit(a, b):
    if a is None:
        return 0
    b.val = a.val + visit(a.left, b.left) + visit(a.right, b.right)
    return b.val
```

A complete tree with 100,000 nodes has only 17 levels, so this recursion is safe under the stated limits. The code in `solution.py` uses an explicit stack because the source also names very deep trees.

1. Walk both trees together with a stack and list the matching pairs, each parent before its children. This walk also finds any shape mismatch before a value is written.
2. Go through the list backwards. Both children of a node then already hold their final sums in `root2`.
3. Set the node in `root2` to the `root1` value plus those child sums.

The sums live in `root2` itself, so no separate table is needed. This also makes the call correct when both arguments are the same tree.

**Why it is optimal:** The root's sum depends on every value in `root1`. An algorithm that skips a node gives the same answer when that value changes, so it is wrong for some input. Every correct algorithm must read all $n$ values, which takes $\Omega(n)$ time. Our time is $O(n)$, so it matches this bound.

**Complexity:** The time is $O(n)$. The pair list takes $O(n)$ extra space. The recursion needs only $O(h)$ stack space for height $h$, which is $O(\log n)$ for a complete tree. The list lets one walk do the full shape check and also set the order of the writes. Two separate walks, one that checks the shape and one that writes the sums, would need only $O(h)$ extra space.

**Variants:**

- **Any matching shape:** The main function never uses completeness, so it needs no change. A test runs left and right chains of 100,000 nodes.
- **Level-order arrays:** The parent of index $i$ is $\lfloor (i-1)/2 \rfloor$, and every child has a larger index than its parent. Scan from the last index down to 1 and add each sum into its parent. This takes $O(n)$ time, and it needs only $O(1)$ extra space beyond the output.

**Follow-ups:**

1. **Few threads, many subtrees:** Sibling subtrees share no nodes, so different threads can process them without locks. A task for every node is wasteful, because the scheduling costs more than one addition. I use a fixed pool and larger tasks:
   - Open nodes from the top until there are about four subtrees per worker.
   - Give each subtree to the pool, and let one worker process it with the serial method.
   - Wait for all tasks, then combine the few nodes above the cut in the calling thread.
   - `write_subtree_sums_parallel` runs a read-only phase first and a write phase second. A shape mismatch in any task therefore stops the job before a write.

   A pool worker must not block while it waits for a child task. If every worker waits, no thread is left to run the children, and the pool deadlocks. The code avoids this because only the calling thread waits.

   For uneven trees, use work stealing. Each worker keeps its own queue of subtrees, and an idle worker takes a task from another queue. The join can use an atomic counter on each parent. The worker that finishes the last child lowers the counter to zero and continues with the parent, so nobody blocks.
2. **Thread count:** For this CPU-bound work, start with about one thread per core and measure. With $p$ workers, the time cannot be below $n/p$ steps, and it cannot be below the height $h$ under this node-by-node rule. A greedy scheduler reaches at most $n/p + h$ steps, so a complete tree scales well on paper. Memory bandwidth and cache misses often reduce the real gain. A chain has $h = n$, so subtree tasks give no speedup there.

   Standard CPython has a global interpreter lock, so threads do not run this Python code in parallel. In three runs on 100,000 nodes with CPython 3.14, the serial version took 21 to 31 ms and the version with four workers took 23 to 31 ms. The Python version shows the structure. A real speedup needs C++, Java, Rust or a free-threaded Python build. Processes would have to copy the tree between them, which likely costs more than the additions.
3. **Updates:** A change of $\Delta$ at one node affects only that node and its ancestors. Add $\Delta$ to each of those nodes in `root2`. With parent pointers this takes $O(h)$ time, which is $O(\log n)$ for a complete tree.

**Pitfalls:**

- Reading a node's own value from `root2` is wrong, because the old values there must be ignored.
- Adding only the direct child values of `root1` misses the grandchildren.
- Checking only the node counts is not enough, because two trees of the same size can have different shapes.
- Writing during the shape check can leave `root2` half changed when a mismatch appears late.
- Default recursion in Python fails on a chain of 100,000 nodes.
- Submitting one task per node, or blocking inside a pool worker, breaks the parallel version.

**How to say it in the interview:**

1. "Each node of the second tree gets the total of the matching subtree in the first tree. I will confirm that the first tree stays unchanged."
2. "A fresh walk for every node repeats work. A parent can reuse its children's sums, so I process children first."
3. "I walk both trees together and write each sum on the way up. This takes linear time, and I must read every node anyway."
4. "A complete tree has 17 levels at this size, so recursion is safe. For arbitrary shapes I would switch to an explicit stack."
5. "I will run the seven-node example, then a single node, a node with only a left child, and negative values."
6. "For threads, I cut the tree into a few subtrees per worker, run them on a fixed pool, and combine the top after the join."
