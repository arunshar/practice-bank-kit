# b033 solution: Build a binary tree from parent and child records

**Clarifying questions:**

1. What does one record look like, and which flag value means left? I assume `(parent, child, is_left)`, where 1 means left.
2. Are the values unique, and do the records form exactly one valid tree? I assume yes for the base problem. I ask what to do with bad data, because a checked version costs only a few more lines.
3. Can the records come in any order? I assume yes, so a node can appear as a child before it appears as a parent.
4. What should I return for no records? I assume `None`.
5. How deep can the tree be? My builder uses a loop, so depth does not matter to it. It matters to any recursive printer or test helper.

**Brute force:** Find the root by checking each value against every record. Then build from the root down, and scan all the records again at each node to find its children. There are $n + 1$ nodes and $n$ records, so this takes $O(n^2)$ time. The test file uses this method as its oracle.

**Optimal approach:** One pass with a hash map from value to node is enough. For each record, get the parent node and the child node from the map, and create either one if it is missing. Then attach the child on the side that the flag names, and add the child value to a set.

The key insight is that a node object is the same object no matter which role it is first seen in. When 9 first appears as a parent and later as a child, both records look up the same object. The links made earlier are still there, so the order of the records does not matter.

The root is found at the end. Every node except the root has a parent, so every other value appears as a child in some record. The root is the one value in the map that is not in the set.

This is the short form for the interview:

```python
def create_binary_tree(records):
    nodes, children = {}, set()
    for parent, child, is_left in records:
        for value in (parent, child):
            if value not in nodes:
                nodes[value] = TreeNode(value)
        if is_left:
            nodes[parent].left = nodes[child]
        else:
            nodes[parent].right = nodes[child]
        children.add(child)
    for value, node in nodes.items():
        if value not in children:
            return node
    return None
```

The version in `solution.py` also rejects a bad flag and raises an error when there is not exactly one root.

This is the trace for `[[3,5,0],[9,8,1],[7,9,0],[7,3,1]]`, where the root appears late:

| record | new nodes | link | child set |
|---|---|---|---|
| `[3,5,0]` | 3, 5 | 3.right = 5 | 5 |
| `[9,8,1]` | 9, 8 | 9.left = 8 | 5, 8 |
| `[7,9,0]` | 7 | 7.right = 9 | 5, 8, 9 |
| `[7,3,1]` | none | 7.left = 3 | 3, 5, 8, 9 |

The map holds 3, 5, 9, 8 and 7. Only 7 is missing from the child set, so 7 is the root.

**Why it is optimal:** A valid tree with $n \ge 1$ records has $n + 1$ nodes, and the function must create all of them. Creating $n + 1$ objects takes $\Omega(n)$ time, so no algorithm can grow more slowly than $n$. The hash map version matches this bound in expected time. The result itself also takes $\Theta(n)$ space, so the map and the set do not change the growth of the total.

**Complexity:** Here $n$ is the number of records.

| Function | Time | Space |
|---|---|---|
| `create_binary_tree` | expected $O(n)$ | $O(n)$ |
| `create_binary_tree_checked`, `build_forest` | expected $O(n)$ | $O(n)$ |
| `tree_to_records` | expected $O(n)$ | $O(n)$ |

The word "expected" is there because hash operations take $O(1)$ time on average and can be slower when many keys collide.

**Variants:**

1. **Records you cannot trust:** The root count alone is not enough, so the code makes three checks.
   - **One parent per node:** Reject a record when its child is already in the child set.
   - **One child per slot:** Reject a record when the parent already has a child on that side. The final count below would also catch this, because the first child is no longer reachable. The early check gives a clearer error message.
   - **No cycle and one root:** Count the roots, and then walk down from the root and count the nodes. Reject the input when the walk does not reach every node.

   The walk is needed for input such as `[[1,2,1],[3,4,1],[4,3,1]]`. It has exactly one root, 1, but 3 and 4 form a separate cycle. The base function returns the small tree `1 -> 2` and silently loses two nodes.

   The walk finds every cycle for this reason. After the first two checks, each node has at most one parent, and no link was overwritten. Take a node that no root reaches, and climb from parent to parent. The climb cannot end at a root, so it goes on without end. There are finitely many nodes, so some node repeats, and that is a cycle. In the other direction, each node on a cycle has its one parent on the same cycle, so no root can reach it.

2. **Several trees:** Remove the rule of one root and return every value that is not in the child set. The cycle check stays the same, but the walk starts from all roots. In the code, the checked builder calls `build_forest` and then requires at most one root.

3. **The reverse direction:** Walk the tree with a queue and write one record for each link. A single node has no link, so records cannot describe it, and the function raises an error. The two directions make a good test, because a round trip must give the same tree.

**Follow-ups:**

1. **A node that is first a child:** The map creates the node on first sight, in either role. A later record finds the same object and adds links to it. The code never replaces a node, so no earlier link is lost.
2. **Costs:** Each record does a fixed number of hash operations, so the time is expected $O(n)$. The map holds $n + 1$ nodes and the set holds $n$ values, so the space is $O(n)$.
3. **The root without a set:** Keep one running total. Add each value when its node is created, and subtract each child value once per record. Each non-root value is added once and subtracted once, so the total that remains is the root value. This uses $O(1)$ space beyond the map. It works only for numeric values and a valid tree, so the set is the safer choice. The set also supports the checks for bad input.
4. **Records that arrive one at a time:** Keep the node map and a set of current roots.
   - **New record:** Add the parent to the root set if its node is new, and remove the child from the root set. Each step takes expected $O(1)$ time.
   - **Current root:** The root is known for now when the set holds one value. A later record can still put a parent above it, so the answer is final only when the stream ends.
   - **Early cycle check:** Use union-find over the values. A link closes a cycle exactly when the parent and the child are already in the same group, given that the child had no parent before. The cost is nearly constant per record when union by size and path compression are both used.
5. **A chain of 100,000 nodes:** The builder uses a loop, so it works, and a test covers it. A recursive printer or comparison fails near Python's default limit of 1000 frames. I would walk the tree with a stack or a queue.
6. **Any number of ordered children:** Replace the flag with a position, and collect `(position, child)` pairs in a list for each node. Sort each list at the end, which takes $O(n \log n)$ time in the worst case. The map and the root rule do not change.
7. **Tests to write:** I would test shuffled records, a chain, a node that is first a child, one record, and no records. If time allows, I would add two roots and a separate cycle for the checked version.

**Practice plan:** The source suggests 20 minutes for the map, the node reuse and the root search. It then suggests 10 minutes of tests with shuffled records, a chain, and parents that are first seen as children. This fits the reported coding part, which took about 20 minutes.

**Pitfalls:**

- A new node for every record breaks the tree, because links are attached to objects that are later replaced.
- The parent of the first record is not always the root. In the third example, the first record starts at 3 and the root is 1.
- A flag such as `"right"` counts as true in Python, so it would attach the child on the left. The code checks the flag.
- The call `nodes.setdefault(value, TreeNode(value))` is correct, but it builds an unused node on every repeat.
- One root does not prove that the records form a tree. A separate cycle has no root, so a root count cannot see it.
- A checker that skips the two-parent test can walk around a cycle without end. The tests stop such a run after five seconds.
- Zero is a legal value, so a test such as `if not value` is wrong. Compare with `None`.

**How to say it in the interview:**

1. "I will confirm the format first. Each record has a parent, a child and a left flag, values are unique, and the records form one tree."
2. "The slow way is to scan all the records for each node, and that takes quadratic time."
3. "I will keep a map from value to node, so each node is created once and reused in both roles. The order of the records then does not matter."
4. "I also keep the set of child values. The root is the only value that is never a child."
5. "This takes expected linear time and linear space. The output has $n + 1$ nodes, so linear time is the best possible growth."
6. "Now I will trace a shuffled example and a chain. If the input can be bad, I will add checks for two parents, a used slot, and a cycle."
