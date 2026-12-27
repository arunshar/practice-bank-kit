# a131: Binary Tree Right Side View, solution

The source gave only the title, so this page answers the standard form of the problem. The examples, variants and follow-ups are mine.

**Clarifying questions:**

- Does "visible" mean the last node of each level? I assume that it does, and that drawn distances do not matter.
- Can a node from the left subtree be visible? Yes, it can when the right subtree is shorter.
- What should I return for an empty tree? I return an empty list.
- How deep can the tree be? The answer decides whether recursion is safe in Python.

**Brute force:** For each depth $d$, walk the tree from the root, collect the values at depth $d$ from left to right, and keep the last one. Each walk can touch all of the nodes above that depth. The total time is $O(n \cdot h)$ for $n$ nodes and $h$ levels, which is $O(n^2)$ on a chain. The tests use this method as the reference.

**Optimal approach:** Process the tree one level at a time (breadth-first search). Keep a list that holds one whole level from left to right.

The key insight is that the order survives from one level to the next. Suppose that the list holds level $d$ from left to right. If we read it in order and add each node's left child and then its right child, the new list holds level $d + 1$ from left to right. The last item of each list is therefore the visible node of its level.

The steps are short:

1. Start with a list that holds only the root, or an empty list for an empty tree.
2. Add the value of the last node in the list to the answer.
3. Build the list of the next level, and stop when it is empty.

**Why it is optimal:** Any correct algorithm must read each node's child links in the worst case. Suppose that an algorithm skips a child link of some node $x$ on a chain. An adversary can hang a longer chain on that link. The correct answer then gains a level, but the algorithm sees the same input and gives the same output. So $\Omega(n)$ time is needed, and the level-by-level method matches it.

**Complexity:** The time is $O(n)$, because each node enters one list and is read once. The extra space is $O(w)$, where $w$ is the largest number of nodes on one level. A perfect tree has $w = (n + 1) / 2$. The output holds $h$ values.

**Variants:**

1. **Left side view:** The same loop works, and it takes the first item of each level. In an interview I would pass the side as a parameter.
2. **Wide tree with little memory:** Use a depth-first search that visits the right child before the left child. The first node that it meets at each depth is the rightmost one, because everything to its right on that level has already been visited, and there was nothing there. The test `depth == len(view)` detects the first visit. The explicit stack holds at most one waiting left child per level plus the current path's next node, so it uses $O(h)$ space. The time stays $O(n)$.
3. **Any number of children:** The level-by-level loop reads the `children` list in place of the two links. The time is $O(n)$, and the space is $O(w)$.

**Follow-ups:**

1. **Why is following right children wrong?** That path stops at the first node without a right child, but the tree may go deeper elsewhere. In `[1, 2, 3, 4]` the path gives `[1, 3]`, and the correct answer is `[1, 3, 4]`.
2. **Which approach uses less memory?** On a complete tree the depth-first search wins, because $h$ is about $\log_2 n$ while $w$ is about $n / 2$. On a chain the level list holds one node. The iterative depth-first stack also holds one node there, but a recursive version holds $n$ frames.
3. **What happens to recursion on a chain of 100,000 nodes?** Python raises `RecursionError`, because its default limit is 1000 frames. Raising the limit is fragile, so I use an explicit list or stack. The tests run chains of 100,000 nodes.
4. **How do you return both sides in one pass?** The level list already holds both ends. Record `level[0]` and `level[-1]` in the same loop. The complexity does not change.
5. **How do you keep the view current when leaves arrive?** Store for each depth the visible node and its path from the root, written as a string of 0 for left and 1 for right. Two nodes at the same depth have paths of equal length, so the larger path is further right. A new leaf replaces the stored node when its path is larger, or it starts a new level. The comparison costs $O(h)$ per insertion. Deletions are harder, because the next node to the left must be known, so I would keep one ordered set of paths per depth.
6. **What if visibility depends on drawn positions?** The rule would need a new definition. If each left step moves one column left and each right step moves one column right, two nodes on one level can share a column. In that case I would ask for a rule for ties. If the drawing keeps the usual left-to-right order inside each level without overlaps, the answer is the same.

**Pitfalls:**

- Following only right children misses deeper nodes in the left subtree.
- Taking the last item after the next level was added to the same queue gives a node from the wrong level. With one queue, save its length before the inner loop.
- In the depth-first version, pushing right before left on a stack gives the left view, because the last push comes out first.
- Testing `if node.value` skips a node whose value is 0. Test `is not None` on the node itself.
- `list.pop(0)` takes linear time, so a single queue should be a `collections.deque`.

**How to say it in the interview:**

1. "I read this as the last node of each level, from top to bottom. A node on the left side can be visible when the right side is shorter."
2. "A simple solution searches the tree again for each depth. That costs $O(n \cdot h)$, and I can do it in one pass."
3. "I keep one list per level in left-to-right order. The last item is visible, and I build the next list from the children."
4. "I will trace `[1, 2, 3, 4]`. The lists are `[1]`, `[2, 3]` and `[4]`, so the answer is `[1, 3, 4]`."
5. "The time is $O(n)$ and the space is the width of the tree. An empty tree returns an empty list."
6. "If the tree is very wide, I can visit right children first with a stack. I then keep the first node at each depth, and the space becomes the height."
