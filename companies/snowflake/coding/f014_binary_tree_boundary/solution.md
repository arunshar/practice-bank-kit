# f014 solution: Boundary of a binary tree

**Clarifying questions:**

1. When a node on the left edge has no left child, does the edge continue to its right child? I assume yes. In the second source example, node 3 has only a left child 6, and 6 is listed on the right edge.
2. If the root has no left child, is the left edge empty? I assume yes. In the first source example, node 2 is listed after the leaves, so it belongs only to the right edge.
3. Does the root count in the sum version? I assume yes, and I keep a flag for the other choice.
4. Is a node that belongs to two parts counted once? I assume yes.
5. Can values repeat, and can the tree be very deep? I assume yes to both.

**Brute force:** Record the path of L and R steps from the root to every node. Then test each node on its own path. A node is on the left edge when its first step is L and every later R step happens at a parent without a left child. Sort the leaves by path to get them from left to right. With $n$ nodes and height $h$, the paths alone take $O(nh)$ time and space. That is $O(n^2)$ on a chain. The test file uses this method as an independent check.

**Optimal approach:** The key insight is that the three parts cannot overlap once the root is handled first and leaves are banned from both edges. The left edge lies inside the left subtree, and the right edge lies inside the right subtree. The edges hold no leaves, and the leaf part holds nothing else. So three simple passes give every boundary node once, and no visited set is needed.

1. Output the root. If it has no children, stop here.
2. Start at the left child. While the node is not a leaf, output it, then move to its left child, or to its right child when the left one is missing.
3. Walk the whole tree with a stack and output each leaf. Push the right child before the left child, so leaves come out from left to right.
4. Walk the right edge in the mirrored way, collect it top down, and output it reversed.

On the second source tree, the passes give `1`, then `2`, then `4,7,8,9,10`, then `3,6` reversed to `6,3`.

**Why it is optimal:** Every leaf value must be read, because changing one leaf changes the list and the sum. With child pointers, a leaf can be reached only through its ancestors. Every node is a leaf or an ancestor of some leaf, so any correct algorithm visits all $n$ nodes. That gives a lower bound of $\Omega(n)$ time, and the three passes match it.

**Complexity:** The edge walks take $O(h)$ time and the leaf walk takes $O(n)$ time, so the total is $O(n)$. The stack holds at most $h + 1$ nodes, because each level that we go down adds at most one waiting sibling. The right edge holds at most $h$ values. The extra space is $O(h)$ besides the output, and $h$ can reach $n - 1$ on a chain.

**Variants:**

- **Boundary sum:** Run the same three passes and add the values. The right edge needs no reversal, because order does not affect a sum. The extra space is $O(h)$ for the stack. The banned leaves prevent double counting, and `include_root` settles the root question. The source trees give 10 and 50, or 9 and 49 without the root.
- **Perfect tree in an array:** A level that starts at index $i$ has $i + 1$ nodes and ends at index $2i$. Add the first and last value of each middle level, and add the whole last level. This skips the interior nodes, but the last level holds $(n+1)/2$ values, so the time is still $\Theta(n)$. The extra space is $O(1)$. The length check `size & (size + 1)` is zero exactly when the length is $2^k - 1$.

**Follow-ups:** The source shows none, so these answer the practice questions that I added.

1. **Chain of $10^4$ nodes:** A plain recursive walk would pass Python's default recursion limit of 1000. This code uses a loop and an explicit stack, and the tests run chains of $10^4$ nodes in both directions.
2. **Single walk:** Do one preorder walk that carries two flags, "on the left edge" and "on the right edge". Append a left-edge node or a leaf to the output, and append a right-edge node that is not a leaf to a second list. Preorder meets the left edge top down before it meets any leaf, so the order is correct. Reverse the second list at the end. A child inherits the left flag when it is the left child, or when it is the right child and the left one is missing. The right flag mirrors this rule. The root is an exception: its left child gets only the left flag, and its right child gets only the right flag. Without that exception, the right child of a root with no left child would land on the left edge. The running time stays $O(n)$. I prefer three passes in an interview, because the flags are easier to get wrong.
3. **Clockwise order:** Keep the root first and reverse everything after it. The reversed tail is the right edge top down, the leaves from right to left, and the left edge bottom up. One test checks this fact on mirrored trees.
4. **Any number of children:** The left edge follows the first child and the right edge follows the last child. The leaf walk pushes children in reverse order. If the root has one child, that child would be on both edges, so we must choose a rule. I would ask, and I would count it on one side only.
5. **First node on each level:** This is a different set. In `[1,2,3,4,5,null,null,null,null,6,null,7]`, node 6 is the first node on its level. The left edge ends at the leaf 4, so 6 is not on the boundary. A solution that takes the first and last node of each level fails here.

**Pitfalls:**

- A lone root is also a leaf, so it appears twice without the early return.
- An edge that stops as soon as the outer child is missing loses nodes. The second source example catches this on the right side.
- Starting the left edge at the root gives a wrong order when the root has only a right child.
- Removing duplicates by value drops real nodes, because values can repeat.
- The source warns that a one hour round may hold two problems, so finish this one quickly.

**How to say it in the interview:**

1. "I will restate the four parts on a small tree, and confirm what an edge does when its outer child is missing."
2. "For the sum version, I want to confirm that the root counts and that each node counts once."
3. "I give leaves only to the leaf pass. Then the root, the two edges and the leaves are disjoint, so I need no visited set."
4. "I will write one helper for an edge and one for the leaves. I use a stack, so a long chain does not hit the recursion limit."
5. "Every leaf must be read and it is reached through its ancestors, so linear time is the best we can do. Extra space is the height of the tree."
6. "I will test a lone root, a tree with only a right side, a tree whose leftmost node is a leaf, and a tree with an interior node."
