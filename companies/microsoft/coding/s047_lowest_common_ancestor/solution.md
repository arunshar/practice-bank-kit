# s047 solution: Lowest common ancestor in a search tree, then in any binary tree

The source outlines the walk down the search tree, the recursion for the ordinary tree, and their costs. The proofs, the other variants and the tests are my own work. Let $n$ be the number of nodes and $h$ the number of levels in the tree.

**Clarifying questions:**

1. Are all values unique? If not, on which side do equal values go?
2. Are both targets guaranteed to be in the tree?
3. Can one target be the answer when it sits above the other?
4. Do I get nodes or values, and what should I return?
5. Can the tree be a long chain? That decides whether recursion is safe.

**Brute force:** Find the path from the root to each target by searching the whole tree. The answer is the last node that the two paths share. This takes $O(n)$ time and $O(n)$ space in any binary tree. It ignores the ordering in part 1.

**Optimal approach:**

**Part 1, search tree:** Start at the root and compare both targets with the current value.

1. If both targets are smaller, go left.
2. If both targets are larger, go right.
3. Otherwise, return the current node.

The key insight is that the order of the values tells you which side each target is on. While both are on the same side, a deeper common ancestor exists on that side. At the first node where this stops being true, the targets are on different sides or one of them is the node itself. No deeper node can contain both, so this node is the answer.

In Example A, the root is 6 and the targets are 2 and 8. The value 2 is smaller and 8 is larger, so the root is the answer at once.

**Part 2, ordinary tree:** The values no longer say where to go, so search both subtrees and let each one report what it found.

1. An empty subtree reports nothing.
2. If the current node is `p` or `q`, report it and stop going down.
3. Otherwise, ask the left and the right subtree.
4. If both report a node, one target is on each side, so the current node is the answer.
5. If only one reports a node, pass that report up.

This is a postorder search, because a node decides after its children have answered. In Example B, the left subtree of 3 reports 5 and the right subtree reports 1. Both sides report, so the answer is 3.

The recursive form is `lowest_common_ancestor_any_tree_shallow`. It is short, but a chain of $10^5$ nodes breaks Python's default recursion limit of 1000. The main function `lowest_common_ancestor_any_tree` therefore uses a loop. It records the parent of each node until it has seen both targets. Then it collects all ancestors of `p`, and climbs from `q` until it meets one of them.

**Why it is optimal:**

**Part 1:** The walk visits only the nodes from the root to the answer. If the answer is $d$ pointers below the root, the walk follows exactly $d$ pointers. Take a case where the answer is neither target. An algorithm must reach the answer to return it. Child pointers only lead down, and `p` and `q` are below the answer, so the only way to it starts at the root. Every correct algorithm needs at least $d$ steps on such an input. When the targets are two leaves at the bottom level, $d$ can be $h - 2$, so the worst case is $\Omega(h)$. The walk matches it with constant extra space.

**Part 2:** Every deterministic algorithm needs $\Omega(n)$ steps in the worst case. Take a perfect tree with $L$ bottom nodes, and hang `p` and `q` as the two children of one bottom node. That bottom node is the answer. The values of the other nodes are the same wherever `p` and `q` hang, and the targets have no children, so neither gives a clue. An adversary can show empty children at each bottom node until the algorithm has read all the others. The algorithm reads the children of at least $L - 1$ bottom nodes. Since $n = 2L + 1$, that is $\Omega(n)$.

**Complexity:**

| Function | Time | Extra space |
| --- | --- | --- |
| `lowest_common_ancestor` | $O(h)$ | $O(1)$ |
| `lowest_common_ancestor_shallow` | $O(h)$ | $O(h)$ call stack |
| `lowest_common_ancestor_any_tree` | $O(n)$ | $O(n)$ for the parent map |
| `lowest_common_ancestor_any_tree_shallow` | $O(n)$ | $O(h)$ call stack |

The number of levels is $O(\log n)$ in a balanced tree and $n$ in a chain. The parent map costs more memory than the recursion on a balanced tree, and in return it is safe at any depth.

**Variants:**

1. **Loop and recursion:** In the search tree, both forms make the same comparisons. The recursive form adds a call stack of $O(h)$, so the loop is better in Python. In the ordinary tree, the recursive form is the one to write first in an interview, because it is short and easy to trace. State the depth limit when you write it.
2. **Values that may be absent:** Run the walk from part 1, then search for both values from the node where it stopped. If both values exist, both are under that node, so there is no need to restart at the root. The total is $O(h)$ time and $O(1)$ space.
3. **Many targets:** Only the smallest and the largest target matter. The values in any subtree of a search tree are a contiguous block of the sorted values. A subtree that holds both extremes therefore holds every target. For $k$ targets, the time is $O(k + h)$. The method itself needs $O(1)$ extra space. My code unpacks the list to check for `None`, so it also holds a temporary tuple of $k + 1$ references.
4. **Repeated values:** The code from part 1 is wrong here. In the chain 2, 2, 3 it stops at the first 2, but the second 2 is deeper and still contains the 3. The fix has two parts. First, stop when the current node is one of the targets by identity. Second, go right when both targets are greater than or equal to the current value. This stays $O(h)$ because equal values can only be on the right. If equal values could be on either side, I would use the method from part 2.

**Follow-ups:**

1. **No ordering:** The rule "larger means right" depends on the search order, so the walk can go the wrong way. In Example 5, both 4 and 6 are larger than the root 1, so the walk goes right to node 5 and returns it. The correct answer is node 2. Without the order, I must search both subtrees, and the time grows from $O(h)$ to $O(n)$.
2. **Why the returned node is correct in part 1:** Two facts are needed. First, each node that we pass has both targets on one side, so the next node is also a common ancestor. The node that we return is therefore a common ancestor. Second, a deeper common ancestor would be inside one child subtree of the returned node, and both targets would be there with it. That contradicts the stop condition.
3. **One target above the other:** Take the targets 2 and 5 in Example A. At 6 both are smaller, so we go left. At 2 the node equals a target, so neither strict comparison holds, and we return 2. For the ordinary tree, take 5 and 4 in Example B. The search reports 5 as soon as it reaches it and never looks below it. The other side reports nothing, so 5 passes up as the answer. This is right because both targets are guaranteed to exist. If 4 is nowhere else, it must be under 5.
4. **Missing target:** The code from part 1 can return a wrong node with no error. In the tree of Example 1, the targets 20 and 65 give 50, although 65 is not there. The recursive form of part 2 has the same problem, because it returns the one target that it finds. The parent-map version checks that it has seen both targets, and raises `ValueError` if it has not. For a search tree, use variant 2.
5. **A chain of $10^5$ nodes:** All the versions with a loop work. Both recursive versions fail with `RecursionError` at the default limit. Raising the limit is a weak fix, because very deep recursion can still exhaust the memory for the call stack on some Python versions.
6. **Parent pointers without the root:** Measure the depth of each target by climbing to the top. Move the deeper one up by the difference, and then move both up together until they meet. This takes $O(h)$ time and $O(1)$ space, and it works on any tree because it uses no values.
7. **Many queries on a fixed tree:** Do an Euler tour, which lists the nodes in the order that a depth-first walk enters and re-enters them. The answer is the node of least depth between the first visits of the two targets. A sparse table takes $O(n \log n)$ time and space to build and then answers each query in $O(1)$. For a balanced search tree, the plain walk already costs only $O(\log n)$ per query.

**Pitfalls:**

- Do not use `<=` or `>=` in the comparisons of part 1. When a target equals the current node, you must stop there.
- Do not assume that `p` is the smaller target. Compare both, or take the minimum and maximum first.
- Do not search both subtrees in part 1. That gives a correct answer but wastes the order of the tree.
- Do not compare values in part 2. Compare nodes with `is`, so that the code does not depend on unique values.
- Do not leave out the early return for `p` or `q` in part 2. It handles the case where one target is above the other.
- Do not claim $O(\log n)$ without saying that the tree is balanced.
- Do not test a returned value for truth. The value 0 is a valid answer in variant 2, so compare with `None`.

**How to say it in the interview:**

1. "I will confirm the rules first. Values are unique, both nodes are in the tree, and a node can be its own ancestor."
2. "The tree is ordered. If both targets are smaller I go left, and if both are larger I go right. The first node where neither holds is the answer, because no child subtree can contain both."
3. "This takes $O(h)$ time, and the loop uses $O(1)$ space. I will trace one split case and one case where a target is above the other."
4. "Without the order, the values no longer tell me where to go. So I search both sides, and each subtree reports the target or the answer that it found."
5. "If both sides report, the current node is the answer. If one side reports, I pass it up. That takes $O(n)$ time and $O(h)$ stack space."
6. "If a target might be missing, I need to count what I found. If the tree might be very deep, I would switch to a loop with a parent map."
