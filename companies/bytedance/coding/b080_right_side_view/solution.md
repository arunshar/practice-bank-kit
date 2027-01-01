# Solution: b080 Right side view of a binary tree

**Clarifying questions:**

- Do you want a list of the values, with the root level first? The source signature returns values, so I only confirm it. The version that returns nodes differs by one word.
- What does an empty tree return? I return an empty list.
- Do I write the node class and the input myself? In the report the candidate did both, so I propose a small builder that reads a level-order list with `None` for a missing child.
- How deep can the tree be? A tree with more than about 1000 levels breaks plain recursion in Python.
- Can a node in the left subtree be visible? The answer is yes, whenever the left subtree is deeper at that level. This question shows that I saw the main trap.

**Brute force:** First find the height of the tree. Then, for each level, walk the tree from the root and remember the last node found at that level. With $n$ nodes and $h$ levels, this takes $O(n \cdot h)$ time, which is $O(n^2)$ on a chain. It repeats the walk over the upper levels each time.

**Optimal approach:** Use BFS with a queue, and handle one full level per round.

- At the start of each round, the queue holds exactly one level in left-to-right order. The last entry in the queue is therefore the visible node.
- Record that entry. Then remove exactly the number of nodes that the queue held at the start, and add their children, left before right.
- The removed nodes are in left-to-right order, so their children are added in left-to-right order too. The queue then holds exactly the next level, and the claim stays true for the next round.

The key insight is that "visible from the right" means "last on its level". It does not mean "reached by going right from the root".

Trace of `[6,2,9,4]`:

| round | queue at the start | recorded | children added |
|---|---|---|---|
| 1 | `6` | 6 | `2, 9` |
| 2 | `2, 9` | 9 | `4` |
| 3 | `4` | 4 | none |

The result is `[6,9,4]`. A walk that only follows right links would stop at 9 and lose the 4.

**Why it is optimal:** The algorithm reads the tree only through its child links, and it is not told $n$ or the height. A tree with $n$ nodes has $2n$ child slots, and $n - 1$ of them hold a node, so $n + 1$ slots are empty. Suppose that a correct algorithm stops without reading one of the empty slots. We could hang a chain in that slot that reaches below the deepest level. The algorithm would see the same data and give the same answer, but the right answer now has more entries. So a correct algorithm must read all $n + 1$ empty slots, and the time is $\Omega(n)$. BFS takes $O(n)$ time, which matches this bound.

**Complexity:** Let $w$ be the largest number of nodes on one level, and let $h$ be the number of levels.

| version | time | extra space, without the output |
|---|---|---|
| BFS | $O(n)$ | $O(w)$, which is up to about $n/2$ nodes per level in a perfect tree |
| DFS with an explicit stack, right child first | $O(n)$ | $O(h)$, and never more than $(n + 1)/2$ waiting nodes |
| Recursive DFS | $O(n)$ | $O(h)$ call frames, which is $n$ on a chain |
| Mirrored Morris traversal | $O(n)$ | $O(1)$, with temporary changes to the tree |

`build_tree` takes $O(m)$ time for a list of $m$ entries.

**Variants:**

1. **Return the nodes:** Record `queue[-1]` in place of `queue[-1].val`. In the code, `right_side_nodes` holds the BFS and `right_side_view` reads the values from it.
2. **Left side view:** Record `queue[0]`, which is the first node on the level. In the DFS form, visit the left child first.
3. **Any number of children:** The same level argument holds, because the child lists are ordered. The code keeps one list per level and records its last entry. The DFS form would visit the children from last to first.

**Follow-ups:**

1. **The other traversal, and memory:** Some interviewers ask for both solutions, so prepare to write each one in a few minutes. For the DFS, visit the node, then the right subtree, then the left subtree, and carry the depth. At each depth, the first node that this order reaches is the rightmost one. So a node is visible exactly when its depth equals the current length of the answer. The explicit stack never holds more than $h$ nodes, because each level leaves at most one left child waiting. DFS is better on wide trees, where a perfect tree has $h = \log_2(n + 1)$. On a chain, the BFS queue and the explicit stack both hold one node, but the recursive form needs $n$ frames. BFS is better on a comb, which is a chain of right children where each parent also has a left leaf. There the stack grows to $(n + 1)/2$ nodes, and the queue never holds more than two.
2. **A tree with 50,000 levels:** Plain recursion fails, because Python stops at about 1000 frames by default. I would use the BFS or the explicit stack, and both keep their data on the heap. Raising the recursion limit is a weaker fix, because on some Python versions a deep recursion can overflow the C stack and crash the process. The tests run every loop version on 50,000 levels.
3. **Constant extra space:** Use a Morris traversal, mirrored so that it visits the node, the right subtree and then the left subtree.
   - The last node visited in a right subtree is its leftmost node, and the left link of that node is empty. Before going right, I store a temporary link there that leads back to the current node.
   - When I arrive through that link, I find the same leftmost node again, remove the link, and go left.
   - Depth is the hard part. I count the `steps` from the current node down to the leftmost node. On the way back, I subtract `steps + 1` to restore the depth of the current node.
   - Each edge is walked at most twice while the code looks for leftmost nodes, so the time stays $O(n)$.
   - The tree changes during the call, so this version is unsafe when another thread reads the tree.
4. **Stopping early:** The code cannot stop early in general, because any unread child slot could hide a deeper level. The proof above shows this. Extra information changes the answer. If the height is known, the right-first DFS can stop as soon as it has one value for each level. If each node stores the height of its subtree, the DFS can skip any left subtree that does not reach below the levels already seen.
5. **First tests:** I would start with the three shapes that the source names, which are a single node, a tree with only left children and a full tree. The chain of left children must return every node. I add the empty tree and a tree whose left subtree is deeper than its right one. The deeper left subtree is the most useful single case, because it catches a walk that only follows right links. After that, I would compare the BFS and the DFS on random trees, since they share little logic.
6. **Why plain preorder is not enough:** A preorder walk gives the order of the visits, but it does not say which level a node is on. The answer needs one node for each level, so the walk must also carry the depth. Level order is one way to get the levels, and it is not the only way. With the depth, a walk that goes right first keeps the first node it meets at each depth. A walk that goes left first also works if it keeps the last node at each depth. Both handle a missing right subtree, because the left subtree still supplies the deeper levels.

**Pitfalls:**

- Following `root.right` until it ends is wrong. It fails on `[6,2,9,4]`.
- The view is not the path to the rightmost leaf. In `[6,2,9,4]` that path is 6 and 9, but the view also holds 4. A visible node does not have to be a leaf either. Here the 6 is visible, and it has two children.
- The setup takes time from the slot. The source advises practicing the node class and the builder until they take less than three minutes.
- Reading `len(queue)` again inside the loop mixes two levels. `range(len(queue))` reads it once, before any child is added.
- A test such as `if node.val` or `if value` drops nodes whose value is 0. Compare with `None`.
- In the DFS with an explicit stack, the right child must be pushed last, because the last push is popped first.
- `queue[-1]` must be read before the level is removed.
- In the builder, a missing node takes no entries for its own children. A builder that uses the heap rule (children at $2i + 1$ and $2i + 2$) reads a different format. In `[1,null,2,3]`, this builder puts 3 under 2, but the heap rule puts it under the missing node.

**How to say it in the interview:**

1. "The visible node on each level is the last one from left to right. It can come from the left subtree when the right side is short."
2. "I will first write the node class and a small builder from a level-order list, so that I can run cases."
3. "I use BFS one level at a time. When a round starts, the queue holds exactly one level, so its last entry is the answer for that level."
4. "I trace the tree `[6,2,9,4]` by hand. The rounds record 6, 9 and 4."
5. "The time is $O(n)$, and I cannot do better, because any unread child link could hide a deeper level. The space is the widest level."
6. "A DFS that goes right first uses space for the height. If you want constant extra space, I can use a Morris traversal that restores the tree."
