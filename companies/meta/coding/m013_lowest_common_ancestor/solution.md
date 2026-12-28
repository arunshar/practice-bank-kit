# m013 solution: lowest common ancestor

**Clarifying questions:**

- Are both targets guaranteed to be in the tree? Ask this first, because it changes what the function returns.
- Can a node be its own ancestor? I assume that it can, so the answer may be `p` or `q`.
- Do I receive node objects or values? I assume node objects, so repeated values cause no trouble.
- Is the tree a search tree, and do the nodes have parent links? Either fact allows a faster method.
- How deep can the tree be? A long chain breaks plain recursion in Python.

**Brute force:** Start at the root. Search the left and right subtrees for both targets, and move down while one child's subtree holds both. Each step can search almost the whole subtree again. The time is $O(n \cdot h)$, which is $O(n^2)$ on a chain. The tests use a different reference, which lists the ancestors of `p` and climbs from `q` to the first shared one.

**Optimal approach:** Visit the children before you decide about their parent. This is a post-order search. Each call returns one of three results for its subtree:

1. It returns `None` when the subtree holds no target.
2. It returns the target when the subtree holds exactly one.
3. It returns the LCA when the subtree holds both.

```python
def visit(node):
    if node is None or node is p or node is q:
        return node
    left, right = visit(node.left), visit(node.right)
    if left and right:
        return node
    return left or right
```

The key insight is that the LCA is the only node where the two targets first come together. If both sides return a node, one target is on each side, so the current node is the answer. If only one side returns a node, that result passes up unchanged. When the search meets `p`, it stops there. If `q` is below `p`, then `p` is already the correct answer.

`lowest_common_ancestor` uses the same idea with an explicit stack. The stack holds the path from the root to the current node. When the first target is found, the variable `low` marks its position on the path. When the node at `low` closes, `low` moves up to its parent. When the second target appears, the node at `low` is the answer. This version handles deep trees, and it notices a missing target because the search ends without a second hit.

**Why it is optimal:** Take a left-going chain of $n$ nodes with `p` at the bottom. Attach `q` as the right child of one chain node above `p`. That chain node is the LCA. An algorithm that has not read two of the right links cannot know which one leads to `q`, and the two cases have different answers. It must therefore read all but one of these links in the worst case, so any correct algorithm needs $\Omega(n)$ time on a general tree.

**Complexity:** Let $n$ be the number of nodes and $h$ the number of levels.

| Function | Time | Extra space |
| --- | --- | --- |
| `lowest_common_ancestor`, `lca_or_none`, `lca_nary` | $O(n)$ | $O(h)$ |
| `lowest_common_ancestor_shallow` | $O(n)$ | $O(h)$ call stack |
| `lca_search_tree` | $O(h)$ | $O(1)$ |
| `lca_with_parents` | $O(d_p + d_q)$ | $O(1)$ |

Here $d_p$ and $d_q$ are the depths of the two targets.

**Variants:**

- **Search tree:** Walk down from the root. Go left when both values are smaller than the current value, and go right when both are larger. Stop at the first node whose value lies between them, including the ends. The targets part at this node, or one of them is this node. When the answer is neither target, only links from above lead to it, so a method must follow every link from the root to the answer. My code also checks that both targets are below the split, which keeps the time at $O(h)$.
- **Missing target:** The short recursion returns `p` when `q` is missing, and that looks like a real answer. `lca_or_none` returns a node only after it has seen both targets. A recursive fix is to visit both children before you test the current node, and to count the targets found. The early return at a target has to go, because it would hide a second target below the first.
- **N-ary tree:** Loop over the children and count the results that are not `None`. Two such results mean that the current node is the answer. One result passes up. The total work is still $O(n)$, because each child link is read once. The code shares one search between the binary and N-ary trees, and only the function that lists the children differs.
- **Parent links:** Move one pointer up from `p` and one up from `q`. When a pointer passes the root, restart it at the other target. Let $a$ and $b$ be the number of steps from `p` and `q` to the LCA, and let $c$ be the number of steps from the LCA until a pointer becomes `None`. Each pointer reaches the LCA after at most $a + c + 1 + b$ moves, so they meet there. In different trees, both become `None` at the same move, and the function returns `None`.

**Follow-ups:**

1. **N-ary version:** State the rule as "two or more children report a hit". With two targets, at most two children can report one, so you can stop the loop after the second hit.
2. **Parent-link version:** Offer the set method first. It stores the ancestors of `p` and climbs from `q`, with $O(d_p)$ space. Then remove the set with the two pointers.
3. **Recursive and iterative:** The recursive version is the short function above. The iterative version with parent links is `lca_with_parents`. When the tree has no parent links, one search can build a map from each node to its parent, and the same climb then works with $O(n)$ space.
4. **Recursive result with a missing target:** It returns the target that is present, and it returns `None` when both are missing. The caller cannot tell the first case from a true answer in which one target is an ancestor of the other.
5. **A chain of $10^5$ nodes:** The recursive version raises `RecursionError` when it has to walk down more than about 1000 levels, because Python's default limit is 1000 calls. In a chain, this happens when both targets sit that deep. It can still finish when one target sits near the top, because the search stops there. Use the explicit stack. Raising the limit is risky, because very deep recursion can still exhaust the interpreter's memory for calls on some versions.
6. **Many queries on a fixed tree:** Store for each node its ancestor at distance $2^k$ for every $k$. This table takes $O(n \log n)$ time and space to build. A query lifts the deeper node to the same depth and then lifts both together, which takes $O(\log n)$ time. An Euler tour with a sparse table for range minimum has the same build cost and answers a query in $O(1)$.

**Pitfalls:**

- Comparing values in a general tree fails when values repeat. Compare node objects with `is`.
- Strict comparisons matter in the search tree. If the walk continues when one value equals the current value, it walks past a target that is the answer.
- The early return at a target is correct only when both targets are guaranteed.
- `p` and `q` can arrive in either order, so do not assume that `p` has the smaller value.
- In the parent-link version, restart the pointer after it becomes `None`. If you skip the `None` step, two nodes in different trees make the loop run forever.

**How to say it in the interview:** The source suggests that you practice the general-tree, search-tree and parent-link versions until you can write them from memory.

1. "First, are both nodes guaranteed to be in the tree, and can a node be its own ancestor?"
2. "Checking every node's subtree for both targets costs $O(n \cdot h)$. I can do it in one pass by letting each subtree report what it found."
3. "If both sides report a hit, this node is the answer. If one side does, I pass its result up." Write the short recursion now.
4. Trace nodes 6 and 9, which meet at 7. Then trace 7 and 9, where the search stops at 7.
5. "The time is $O(n)$ and the space is $O(h)$. A target could hang from any unread link, so I cannot skip nodes in general."
6. "For an N-ary tree I loop over the children and look for two hits. For a search tree I walk down by value, and with parent links I use two pointers."
