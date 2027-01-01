# u121 solution: Levels of an N-ary tree from a list with separators

**Clarifying questions:**

- Which node does each group belong to? The source says that group $k$ holds the children of node $k$, in the order of the list.
- Is there a separator between the root and its children? The source shows one.
- Are empty groups at the end written out or left out? The source tells you to ask. I accept both.
- What should an empty list return? The source says `[]`.
- Can a node have the value $-1$? The source says no.

I write $n$ for the length of the list and $v$ for the number of nodes.

**Brute force:** Split the list into groups. For each node, find the group that it is in and the owner of that group, and repeat this until you reach the root. The number of steps is the depth of the node. In a chain this takes $O(v^2)$ steps in total.

**Optimal approach:** The list already holds the nodes level by level, so the only task is to find where each level ends.

The version from the source's notes uses a queue of pairs `(node, depth)`. Start with the root at depth 0. For each group, take the next parent from the queue, add the values of the group to the level `depth + 1`, and put these children in the queue.

The code is simpler, because the parents of one level are neighbors in the list. If a level has $w$ nodes, the next $w$ groups hold the next level. So two things are enough: the number of parents on the last finished level whose group has not started (`parents_left`), and the level that is being filled (`below`).

1. Start with the level `[root]` and `parents_left = 1`.
2. A value goes to `below`.
3. A separator starts the group of the next parent. If `parents_left` is 0, every parent of the finished level has had its group. Then `below` is complete, so append it to the result, set `parents_left` to its length, and start a new empty `below`. In both cases, reduce `parents_left` by 1.
4. At the end of the list, append `below` if it is not empty.

Here is the trace of example 1.

| Entry | Meaning | `parents_left` | `below` |
|---|---|---|---|
| `1` | This is the root. | 1 | `[]` |
| `-1` | The group of 1 starts. | 0 | `[]` |
| `3, 2, 4` | These are the children of 1. | 0 | `[3,2,4]` |
| `-1` | The level `[3,2,4]` is complete, and the group of 3 starts. | 2 | `[]` |
| `5, 6` | These are the children of 3. | 2 | `[5,6]` |
| end | The groups of 2 and 4 are missing, so they are empty. | 2 | `[5,6]` is appended |

**Why it is optimal:** Each group belongs to a different node, so a valid list has at most $v$ separators and $n \le 2v$. The output holds all $v$ values, and $v \ge n / 2$. Writing it already takes time proportional to $n$, and the algorithm takes $O(n)$ time.

**Complexity:** Here $w$ is the size of the largest level.

| Function | Time | Extra space beyond the output |
|---|---|---|
| `level_order` | $O(n)$ | $O(1)$ |
| `level_order_nodes` | $O(v)$ | $O(w)$ |
| `build_tree` | $O(n)$ | $O(w)$ for the queue |
| `serialize_tree` | $O(v)$ | $O(v)$ for the list of nodes |

**Variants:**

1. **Node objects:** Keep a list with the nodes of the current level. Store their values, then replace the list by all their children from left to right. Stop when the list is empty. This needs no depth and no separator.
2. **List to tree:** Keep a queue of the nodes whose group has not started. A separator takes the next parent from the front. A value becomes a child of that parent and joins the back of the queue.
3. **Tree to list:** Visit the nodes level by level. For each node, write a separator and then the values of its children. At the end, remove the separators at the end of the list. A tree with $v$ nodes gives at most $2v - 1$ entries.

**Follow-ups:**

1. **Empty groups at the end:** A node without children has an empty group. In the middle of the list the group must be written, because otherwise every later group would move to the wrong parent. At the end it can be left out without changing the tree. My code never looks for a missing group, so all forms give the same levels. It raises an error only when a group has no node to belong to.
2. **Memory:** The level version needs two counters and the level that is being filled, and that level is part of the output. The queue version stores the waiting nodes, which takes $O(w)$.
3. **A list that was cut short:** The format cannot show this. `[1,-1,3,2]` is the start of example 1, and it is also a valid list. I would write the number of nodes first, or write the number of children next to each value. Entry u013 of this bank uses such counts.
4. **Negative values:** Then $-1$ could be a value, so the separator must change. In Python, `None` works as the separator. In a typed format, pairs of a value and a child count need no separator at all.
5. **Other orders:** For the deepest level first, reverse the list of levels at the end. For alternating directions, reverse every second inner list. Both keep the $O(n)$ time.

**Pitfalls:**

- Starting a new level at every separator is wrong. A separator ends one group, and a level can have many groups. In example 5, the nodes 4 and 5 are in two groups on one level.
- Skipping empty groups in the middle moves the later groups to the wrong parents. In `[1,-1,2,3,-1,-1,4,-1,5]`, the group of 2 is empty, 4 is a child of 3, and 5 is a child of 4. Code that skips the empty group makes 5 a child of 3 and loses a level.
- Forgetting the last level is easy, because no separator follows it.
- Using values to find a parent fails when values repeat, as in example 6.
- A recursive version can fail on a chain, because Python's default limit is about 1000 calls.

**How to say it in the interview:**

1. "The first group belongs to the root, the next one to the second node in the list, and so on. Is that right, and may empty groups at the end be missing?"
2. "I will trace the example. The group 3, 2, 4 belongs to 1, and the group 5, 6 belongs to 3."
3. "I can keep a queue of nodes with their depth. Each separator takes the next parent, and its children go to the level below."
4. "Nodes of one level are neighbors in the list, so a counter of parents can replace the queue."
5. "Every entry is handled once, so the time is $O(n)$."
6. "If you give me `Node` objects, I keep a list of the current level and replace it by all its children."
