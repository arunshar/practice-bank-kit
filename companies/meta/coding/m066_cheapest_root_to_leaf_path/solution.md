# m066 solution: Root-to-leaf path with the smallest sum

The source shows no worked solution for this question. It says only that the candidate used depth-first search (DFS). The rest of this page is mine.

**Clarifying questions:**

- Can values be negative? I assume yes, and this decides whether early stopping is safe.
- Do you want the path or only its sum? The question asks for the path.
- What should I return for an empty tree? I return an empty list.
- Does a tie need a rule? The source accepts any tied path.
- How deep can the tree be? A deep chain rules out plain recursion in Python.

**Brute force:** List every root-to-leaf path as its own list, add up each one, and keep the smallest. Let $n$ be the number of nodes and $h$ the height in nodes. There can be about $n/2$ leaves, and each path can hold $h$ values. This takes $O(n \cdot h)$ time and $O(n \cdot h)$ space. A long chain with a leaf hanging off each node reaches $O(n^2)$.

**Optimal approach:** The key insight is that a path is fully described by its leaf, because each node has exactly one parent. We can compare leaves by their sums and build only one path at the end.

1. Walk the tree with a stack. Each stack entry holds a node, the index of its parent's record, and the sum above the node.
2. When a node is popped, append the record (value, parent index) and add its value to the running sum.
3. If the node has no children, note its index and its total as a finished path.
4. After the walk, pick the leaf with the smallest total. Follow the parent indices up to the root and reverse the values.

The code pushes the right child first, so leaves appear from left to right. Python's `min` keeps the first of equal items, so this version returns the leftmost tied path. Any tied path would also be correct.

For `[10,1,5,null,null,-20]`, the walk finishes the leaf 1 with total 11 and the leaf -20 with total -5. The second total is smaller, and the parent indices give `[10,5,-20]`.

**Why it is optimal:** Suppose an algorithm returns a path without reading the value of some node $v$. The returned path cannot contain $v$, because its values are part of the output. Now make the value of $v$ negative enough that every path through $v$ beats every path that avoids it. The algorithm saw nothing different, so it returns the same path, and that path is now wrong. A correct algorithm must therefore read all $n$ values when negative values are allowed. This gives a lower bound of $\Omega(n)$ time, and the walk meets it.

**Complexity:** Time is $O(n)$, because each node is pushed and popped once and the final climb takes at most $h$ steps. Extra space is $O(n)$ for the records. The stack alone holds at most $h + 1$ entries. Follow-up 3 removes the records.

**Variants:**

1. **All tied paths:** The same walk gives every leaf total. Take the smallest total, then rebuild the path of each leaf that has it. The time is $O(n + L)$, where $L$ is the total length of the output.
2. **Exact target:** Check whether any leaf total equals the target. This takes $O(n)$ time. A version written only for this variant can return at the first match. It does not need the records.

**Follow-ups:**

1. **Stopping early:** This is not safe when values can be negative. In `[10,1,5,null,null,-20]`, the running sum 15 at node 5 is larger than the complete sum 11, but the best path goes through node 5. If all values are zero or positive, the running sum never falls, so a branch can stop once its sum reaches the best complete sum. A min-heap ordered by running sum is another choice there. The first leaf that it pops is the answer, but the heap adds a log factor in the worst case.
2. **A very deep tree:** Python's default recursion limit is 1000, so a recursive version fails on this chain. The explicit stack has no such limit, and the tests run chains of $10^5$ nodes in both directions.
3. **Memory proportional to the height:** Walk the tree twice in the same order. The first walk keeps only the running sums on the stack and remembers the position of the best leaf in leaf order. The second walk keeps one current path, cuts it back to the right depth at each pop, and stops at that leaf. The time stays $O(n)$ and the extra space becomes $O(h)$. A single walk that copies the current path at each improvement also uses $O(h)$ extra space, but the copies can cost $O(n \cdot h)$ time.
4. **Any number of children:** Loop over the children and push them in reverse order. A leaf is a node with an empty child list. The time stays $O(n)$. The stack can grow past the height, because one node can push many children.
5. **Any start and any end:** This becomes the minimum version of LeetCode 124. Visit children before parents. At each node, let `down` be the node value plus the smaller of 0, the left `down` and the right `down`. The best path that bends at the node is its value plus $\min(0, \text{left})$ plus $\min(0, \text{right})$. The answer is the smallest of these over all nodes, and the time is $O(n)$.

**Pitfalls:**

- A missing child is not a leaf. The recursion `min(best(left), best(right))` breaks when a missing child returns 0, because `[1,2]` would then give the sum 1. A missing child must return infinity or be skipped.
- Choosing the smaller child at each step is wrong. In `[1,2,3,100,null,1]`, the smaller child 2 leads to the sum 103, but the best path is `[1,3,1]`.
- A shared path list must be copied when it is saved. Saving a reference returns whatever the list holds at the end of the walk.
- Starting the best sum at 0 fails when every path has a positive sum. Start it at infinity, or take the minimum over real leaves.

**How to say it in the interview:**

1. "I will confirm three points first. Values can be negative, any tied path is fine, and an empty tree returns an empty list."
2. "Listing every path works, but copying the paths can take $n$ times $h$ time."
3. "Each leaf fixes its path, so I only need the best leaf and a way to climb back to the root."
4. "I will run a depth-first walk with a stack. I carry the running sum, and I record each node's value and parent index."
5. "I compare sums only at real leaves. I do not stop early, because a later negative value can still lower the sum."
6. "The time is linear, and that is needed because any unread node could change the answer. I will trace a one-child root and a negative leaf as my tests."
