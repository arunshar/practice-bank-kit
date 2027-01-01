# a024 solution: Lowest common ancestor in a binary search tree

The source outlines the descent from the root and its costs. The code, the proofs, the variants and the tests are my own work. Let $n$ be the number of nodes and $h$ the height of the tree.

**Clarifying questions:**

1. Are all values unique? If not, on which side do equal values go?
2. Are both targets guaranteed to be in the tree?
3. Can one target be the answer when it sits above the other?
4. Do I get nodes or values, and what should I return?
5. Can the tree be a long chain? That decides whether recursion is safe.

**Brute force:** Ignore the order of the values. Walk the tree and record the parent of each node until both targets are found. Collect all ancestors of `p`, including `p` itself. Then climb from `q` until you meet a node in that set. This takes $O(n)$ time and $O(n)$ space. The function `lowest_common_ancestor_any_tree` does this.

**Optimal approach:** Start at the root and compare both targets with the current value.

1. If both targets are smaller, go left.
2. If both targets are larger, go right.
3. Otherwise, return the current node.

The key insight is that the order of the values tells you which side each target is on. As long as both are on the same side, a deeper common ancestor exists on that side. At the first node where this stops being true, the targets are on different sides or one of them is the node itself. No deeper node can contain both, so this node is the answer.

For the targets 20 and 35 in the first example tree, both are smaller than 50, so we go left. At 30 the target 20 is smaller and 35 is larger, so we return 30.

**Why it is optimal:** The descent visits only the nodes from the root to the answer. If the answer has depth $d$, it follows exactly $d$ child pointers.

Now take a case where the answer is neither target. The answer must be returned, so the algorithm must reach it. Child pointers only lead downward, and `p` and `q` are below the answer, so the only way to it starts at the root. That path has $d$ pointers, and each one must be followed. Every correct algorithm therefore needs at least $d$ steps on such an input. A tree can have $d = h - 1$, when the two targets are children of the answer at the bottom of the tree. The worst case is then $\Omega(h)$, and the descent matches it. The extra space is already constant.

**Complexity:** The time is $O(h)$ and the extra space is $O(1)$. The height is $O(\log n)$ in a balanced tree and $n - 1$ in a chain, so the worst case is $O(n)$ time.

**Variants:**

1. **Any binary tree:** The parent-map method from the brute force works, because it never looks at the values. It takes $O(n)$ time and $O(n)$ space. A short recursive version also exists. It returns a target as soon as it finds one. If both sides of a node return something, that node is the answer. If there is no such node, one target is above the other, and the target that the root call returns is the answer. That version needs $O(h)$ stack space, and it needs an extra check when a target may be missing.
2. **Values that may be absent:** Run the same descent, then search for both values from the node where it stopped. If both values exist, both are under that node, so there is no need to restart at the root. The total is $O(h)$ time and $O(1)$ space.
3. **Many targets:** Only the smallest and the largest target matter. The values in any subtree of a search tree are a contiguous block of the sorted values. A subtree that holds both extremes therefore holds everything between them. For $k$ targets, the time is $O(k + h)$. The method itself needs only $O(1)$ extra space. The code here uses $O(k)$, because its check for `None` unpacks the whole target list into the arguments of `_require_nodes`. A loop that checks one target at a time would bring this down to $O(1)$.
4. **Repeated values:** The base code is wrong here. In the chain 2, 2, 3 it stops at the first 2, but the second 2 is deeper and still contains the 3. The fix has two parts. First, stop when the current node is one of the targets by identity. Second, go right when both targets are greater than or equal to the current value. This stays $O(h)$ because equal values can only be on the right. If equal values could be on either side, the order would not say where to go, and I would use variant 1.

The round variant changes only how you present the answer. Give the brute force with its costs first, and then the descent with its costs.

**Follow-ups:**

1. **Why the returned node is correct:** Two facts are needed. First, each node we pass has both targets on one side, so it is a common ancestor and the next node is one too. The node we return is therefore a common ancestor. Second, a deeper common ancestor would be inside one child subtree of the returned node, and both targets would be there with it. That contradicts the stop condition, because the targets are on different sides or one of them is the node itself.
2. **Why it fails on an arbitrary tree:** The rule "larger means right" depends on the search order. In Example 5, the root 1 has children 2 and 5, and node 2 has children 4 and 6. Both 4 and 6 are larger than 1, so the descent goes right and reaches 5. It stops there because 4 < 5 < 6, and it returns node 5. I ran this, and the base code does return 5. The correct answer is node 2.
3. **Path method:** Search for each target from the root and store both paths. The answer is the last node that the paths share. The search order still guides each walk, so the time is $O(h)$. The paths need $O(h)$ space. On a balanced tree that is $O(\log n)$, and on a chain it is $O(n)$. The descent has the same time bound with $O(1)$ space, and it stops at the answer without going down to the targets.
4. **Missing target:** The base code can return a wrong node with no error. In a tree with the root 50 and children 20 and 70, the targets 20 and 65 give 50, although 65 is not there. In other cases the walk runs off the tree and the code raises `ValueError`. If targets may be missing, use variant 2 and agree on the return value first.
5. **Parent pointers without the root:** Measure the depth of each target by climbing to the top. Move the deeper one up by the difference, and then move both up together until they meet. This takes $O(h)$ time and $O(1)$ space, and it works on any tree because it uses no values.
6. **Many queries on a fixed tree:** If the tree is balanced, the descent already costs $O(\log n)$ per query. For a tall tree, do an Euler tour, which lists the nodes in the order that a depth-first walk enters and re-enters them. The answer is the node of least depth between the first visits of the two targets. A sparse table takes $O(n \log n)$ time and space to build and then answers each query in $O(1)$.

**Pitfalls:**

- Do not use `<=` or `>=` in the base comparisons. When a target equals the current node, you must stop there.
- Do not assume that `p` is the smaller target. Compare both, or take the minimum and maximum first.
- Do not search both subtrees. That gives a correct answer but wastes the order of the tree.
- Do not claim $O(\log n)$ without saying that the tree is balanced.
- A recursive version can hit Python's default limit of 1000 frames on a chain. The loop avoids this.
- Do not test a returned value for truth. The value 0 is a valid answer in variant 2, so compare with `None`.

**How to say it in the interview:**

1. "I will confirm the rules first. Values are unique, both nodes are in the tree, and a node can be its own ancestor."
2. "The brute force ignores the order. I record parents, collect the ancestors of `p`, and climb from `q`. That is $O(n)$ time and space."
3. "The tree is ordered, so I can do better. If both targets are smaller I go left, and if both are larger I go right."
4. "The first node where neither holds is the answer, because no child subtree can contain both targets."
5. "This takes $O(h)$ time and $O(1)$ space. The height is $\log n$ when the tree is balanced and up to $n$ for a chain."
6. "I will trace three cases by hand: opposite sides, one target above the other, and both deep in one subtree. If the targets might be missing or values might repeat, I would change the code, and I can show how."
