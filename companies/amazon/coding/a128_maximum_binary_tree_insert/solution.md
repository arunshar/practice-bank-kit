# a128: solution

**Clarifying questions:**

- Is the new value placed at the end of the original list? I assume yes.
- Are all values distinct, including the new one?
- May I change the given tree, or must I return a new one?
- Can the root be empty?
- How deep can the tree be? This decides whether recursion is safe.

**Brute force:** Read the list back from the tree with an in-order walk, add the new value, and rebuild the tree from the definition. The rebuild scans for the maximum at every level, so it takes $O(n^2)$ time when the tree is a chain. With the linear build from variant 1, the total falls to $O(n)$. Both versions touch every node, although most of the tree does not change.

**Optimal approach:** Walk down the right edge of the tree and place the new node where the values first become smaller.

An in-order walk of the tree gives the list. The new value is last in the list, so it must be the last node of the new in-order walk. That node is at the end of the right edge, which is the path from the root through right children.

1. Start at the root. While the current node is larger than the new value, move to its right child and remember the parent.
2. Stop at the first node that is smaller, or at an empty slot. Call the subtree there $S$.
3. Create the new node with $S$ as its left child. $S$ goes left because all of its values come earlier in the list.
4. Put the new node in the slot that held $S$. If there was no parent, the new node is the root.

This is correct because of the rule itself. If the root is larger than the new value, the root is still the maximum, and the new value joins the part after it. The left subtree stays the same, and the right subtree is a smaller copy of the same problem. If the root is smaller, the new value is the maximum of the whole list. Everything else lies before it, so the old tree becomes its left subtree.

This is the trace for the tree of `[2, 6, 1, 4]` and the value 5:

| Step | Node | Test | Action |
|---|---|---|---|
| 1 | 6 | 6 is larger than 5 | Move right |
| 2 | 4 | 4 is smaller than 5 | Stop here |
| 3 | new 5 | none | 4 (with its child 1) becomes the left child of 5, and 5 becomes the right child of 6 |

**Why it is optimal:** Let $d$ be the number of right-edge nodes that are larger than the new value. The correct tree is unique, and in it the new node hangs from the $d$-th node of the right edge. An in-place method must write to that node. It holds only the root pointer, so it must follow $d-1$ links to get there. The walk visits at most $d+1$ nodes, which matches this bound up to a constant.

**Complexity:** The time is $O(d+1)$, which is at most $O(h)$ for a tree of height $h$, and the extra space is $O(1)$. The worst case is $O(n)$, for a falling list and a new value that is smaller than all of it. For a list in random order, the right edge holds the values that are larger than everything after them. Its expected length is $1 + 1/2 + \dots + 1/n$, which is $O(\log n)$.

**Variants:**

1. **Build the first tree:** Append the values one at a time, and keep the right edge on a stack. Pop every node that is smaller than the new value. The last popped node becomes the left child of the new node, and the node left on top of the stack gets the new node as its right child. Each node is pushed once and popped at most once, so the build takes $O(n)$ time and $O(n)$ space. The set that detects repeats makes this an expected bound.
2. **Keep the old tree:** Copy only the $d$ nodes above the new node, and share every subtree that hangs from them. This takes $O(d+1)$ time and space. Those copies are needed when nodes hold only child links. The parent of the new node must differ from the old one, so its own parent must differ too, and so on up to the root.
3. **Add at the front:** This is the mirror image. Walk down the left edge, and make the smaller subtree the right child of the new node.
4. **Many additions:** Starting at the root each time costs $O(n^2)$ in total for a falling list, because every new value goes to the bottom. The stack starts at the bottom of the right edge, so $n$ additions take $O(n)$ time in total. One addition can still cost $O(n)$, but the average over the sequence is constant.

**Follow-ups:**

1. **Get the list back:** Yes, the tree determines the list. The left subtree holds the values before the root and the right subtree holds the values after it, so an in-order walk returns the list. It takes $O(n)$ time and $O(h)$ space. I use an explicit stack because the tree can be deep.
2. **Undo:** The last item is the node at the end of the right edge. It has no right child, so its left child takes its place. The time is linear in the length of the right edge. This exactly reverses an insert at the end.
3. **Join two trees:** Compare the two roots. The larger one is the root of the result. If it comes from A, its left subtree stays, and I join its right subtree with B. If it comes from B, its right subtree stays, and I join A with its left subtree. The loop only moves down the right edge of A and the left edge of B, so it takes time linear in the sum of those two lengths. The base problem is the case where B has one node. The code walks the path once before it writes, so a tie leaves both trees unchanged.
4. **Repeated values:** The rule needs a choice for the root when the maximum repeats. If the leftmost maximum is the root, an equal new value goes below the old one, so the walk continues while `node.value >= value`. If the rightmost maximum is the root, the new value goes above, so the walk continues only while `node.value > value`. I would confirm the choice, because the two rules give different trees.
5. **Range maximum:** The largest value between positions $i$ and $j$ is at the lowest common ancestor of those two nodes. That ancestor lies between them in the list, and it is larger than everything in its subtree, which contains the whole range. I would store each node's position and preprocess the tree for ancestor queries. Binary lifting gives $O(n\log n)$ preparation and $O(\log n)$ per query. An Euler tour with a sparse table gives $O(n\log n)$ preparation and $O(1)$ per query. If only this query is needed, a sparse table on the list itself is simpler.

**Pitfalls:**

- The old subtree must become the left child of the new node. A right child would place the old values after the new one.
- The new value can become the root, so the caller must use the returned root.
- This is not a binary search tree. A smaller value does not go left.
- A recursive version is short, but a chain of more than about 1000 nodes passes Python's default recursion limit. The loop avoids this.
- A new value that repeats one off the right edge is not noticed. A full check would cost $O(n)$ per insert.

**How to say it in the interview:**

1. "I will restate the rule. The maximum is the root, and the two sides of the list build the two subtrees. The new value goes at the end of the list."
2. "The simple way is to recover the list with an in-order walk, append, and rebuild. That touches every node."
3. "The new value is last in the list, so it can only land on the right edge of the tree."
4. "I go right while the node is larger. At the first smaller node, I put the new node in its place and hang the old subtree on its left."
5. "I will trace three cases: the new value is the largest, it is the smallest, and it lands in the middle."
6. "The time is linear in the length of the right edge, and the space is constant. If many values arrive, I keep the right edge on a stack, and each append is constant on average over the sequence."
