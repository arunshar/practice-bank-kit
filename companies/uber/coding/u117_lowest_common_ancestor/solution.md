# u117 solution: lowest common ancestor

**Clarifying questions:**

- Are both targets guaranteed to be in the tree? The source says yes. Ask this early, because it changes what the function returns.
- Can a node be its own ancestor? The source says yes, so the answer may be `p` or `q`.
- Do I receive node objects or values? I assume node objects.
- How deep can the tree be? A chain of $10^5$ nodes breaks plain recursion in Python.
- Is the tree a search tree, and do the nodes have parent links? The source says neither. Either fact would allow a faster method.

**Brute force:** Start at the root. Search the left and right subtrees for both targets, and move down while one child's subtree holds both. Each step can search almost the whole subtree again. The time is $O(n \cdot h)$ for $n$ nodes and height $h$, which is $O(n^2)$ on a chain.

**Optimal approach:** Visit the children before you decide about their parent. Each call returns one of three results for its subtree:

1. It returns `None` when the subtree holds no target.
2. It returns the target when the subtree holds exactly one.
3. It returns the LCA when the subtree holds both.

```python
def visit(node):
    if node is None or node is p or node is q:
        return node
    left, right = visit(node.left), visit(node.right)
    if left is not None and right is not None:
        return node
    return left if left is not None else right
```

If both sides return a node, one target is on each side, so both paths up meet at the current node. If only one side returns a node, that result passes up unchanged. When the search meets `p`, it stops there. If `q` is below `p`, then `p` is already the correct answer, and no other branch returns a node, so `p` passes up to the root. This last step needs the guarantee that both targets exist.

This version is `lowest_common_ancestor_shallow`. The source allows a chain of $10^5$ nodes, so the main function avoids recursion:

1. Walk the tree with a stack and store the parent of each node that you meet. Stop when both targets have been met.
2. Collect `p` and everything above it in a set.
3. Climb from `q` until you reach a node in that set. This node is the LCA.

The climb works because the nodes above `q` are visited from the lowest to the highest, so the first one that is also above `p` is the lowest common one.

**Why it is optimal:** Take a left-going chain with `p` at the bottom, and attach `q` as the right child of one chain node above `p`. That chain node is the LCA. An algorithm that has not read two of the right links cannot know which one leads to `q`, and the two cases have different answers. It must therefore read all but one of these links in the worst case. Any correct algorithm for a general tree needs $\Omega(n)$ time.

**Complexity:** Let $n$ be the number of nodes and $h$ the number of levels. Let $d_p$ and $d_q$ be the depths of the two targets, where a root has depth 1.

| Function | Time | Extra space |
| --- | --- | --- |
| `lowest_common_ancestor` | expected $O(n)$, because it hashes the nodes | $O(n)$ |
| `lowest_common_ancestor_shallow` | $O(n)$ | $O(h)$ call stack |
| `lca_or_none`, `lca_nary` | $O(n)$ | $O(h)$ |
| `lca_search_tree` | $O(h)$ | $O(1)$ |
| `lca_with_parents` | $O(d_p + d_q)$ | $O(1)$ |

**Variants:**

1. **Recursive version:** This is the short function above. The shorter form `left or right` uses the truth value of a node, and a node class can define its own truth value. The comparison with `is not None` is safe.
2. **A target may be missing:** Return an answer only after you have seen both targets. In the recursive form, visit both children before you test the current node, and count the targets that you find. The early return at a target has to go, because it would hide a second target below the first. In the version with stored parents, check that both targets have an entry. The code for `lca_or_none` uses the walk from follow-up 3.
3. **Search tree:** Walk down from the root. Go left when both values are smaller than the current value, and go right when both are larger. Stop at the first node whose value lies between them, including the ends. The code also checks that both targets are below this node, which keeps the time at $O(h)$.
4. **Any number of children:** Loop over the children and count the results that are not `None`. Two such results mean that the targets meet at the current node. One result passes up. The work is still $O(n)$, because each child link is read once. In the code, `lca_or_none` and `lca_nary` share one walk, and only the function that lists the children differs.
5. **Parent links:** Move one pointer up from `p` and one up from `q`. When a pointer passes the root, restart it at the other target. Both pointers then walk the same total distance, so they meet at the LCA. In different trees, both become `None` at the same move, and the function returns `None`.

**Follow-ups:**

1. **A chain of $10^5$ nodes:** The recursive version raises `RecursionError` when it has to walk down more than about 1000 levels, because Python's default limit is 1000 calls. Raising the limit is risky, because very deep recursion can exhaust the interpreter's memory for calls on some versions. The version with stored parents has no such limit.
2. **Recursive version with a missing target:** It returns the target that is present, and it returns `None` when both are missing. The caller cannot tell the first case from a true answer in which one target is an ancestor of the other.
3. **Less memory without recursion:** Keep an explicit stack that holds only the path from the root to the current node. When the first target is found, a variable `low` marks its position on the path. When the node at `low` closes, `low` moves up to its parent. When the second target appears, the node at `low` is the answer. If the walk ends first, a target is missing. This takes $O(h)$ space, and it is the walk behind `lca_or_none` and `lca_nary`. A chain still needs $O(n)$.
4. **Many queries on a fixed tree:** Store for each node its ancestor at distance $2^k$ for every $k$. This table takes $O(n \log n)$ time and space to build. A query lifts the deeper node to the same depth and then lifts both together, which takes $O(\log n)$ time. An Euler tour with a sparse table for range minimum has the same build cost and answers a query in $O(1)$.
5. **LCA of a set of nodes:** Count how many wanted nodes each subtree holds, with children before parents. The first node whose count reaches the size of the set is the answer. This takes $O(n)$ time. Folding the two-node function over the set also works, but it costs $O(n)$ for each node in the set.

**Pitfalls:**

- Comparing values fails when values repeat. Compare node objects with `is`.
- The early return at a target is correct only when both targets are guaranteed.
- The set of ancestors must include `p` itself. Without it, the case where `p` is the answer gives a node that is too high.
- Strict comparisons matter in the search tree. If the walk continues when one value equals the current value, it walks past a target that is the answer.
- `p` and `q` can arrive in either order, so do not assume that `p` has the smaller value or comes first.
- In the parent-link version, restart the pointer after it becomes `None`. If you skip the `None` step, two nodes in different trees make the loop run forever.

**How to say it in the interview:**

1. "Both nodes are in the tree, and a node can be its own ancestor. Is that right?"
2. "Checking every node's subtree for both targets costs $O(n \cdot h)$. I can do it in one pass by letting each subtree report what it found."
3. "If both sides report a hit, this node is the answer. If one side does, I pass its result up." Write the short recursion now.
4. Trace nodes 7 and 4, which meet at 2. Then trace 5 and 4, where the search stops at 5.
5. "The time is $O(n)$ and the stack is $O(h)$. With $10^5$ nodes in a chain, Python's recursion limit is a problem, so I would store parents and climb."
6. "If a target could be missing, I would count the targets before I trust the answer."
