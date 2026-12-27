# l042 solution: Collect the leaves of a binary tree layer by layer

**Clarifying questions:**

- Are all leaves removed at the same moment? Yes, so a parent waits for the next round.
- Does the order inside a round matter? The public problem accepts any order. I return left to right.
- Do I return values or nodes, and may I change the tree? I return values and leave the tree alone.
- How tall can the tree be? I assume that it can be one long chain, so I avoid recursion.
- For the graph follow-up, are the edges directed, and can there be cycles? I ask this first, because the answer changes the definition of a leaf.

**Brute force:** Do what the statement says. Walk the whole tree, collect and cut the leaves, and repeat until the tree is empty. With $n$ nodes and height $h$ (counted in nodes) this takes $h$ walks. The time is $O(n \cdot h)$, which is $O(n^2)$ for a chain.

**Optimal approach:** The round in which a node leaves depends only on the part of the tree below it. A node leaves one round after the later of its two children:

$$r(v) = 1 + \max(r(\text{left}), r(\text{right})), \qquad r(\text{missing child}) = -1$$

A leaf therefore has $r = 0$. The key insight is that $r(v)$ is the height of the node, measured from the bottom. It is not the depth from the root. We never have to remove anything. We compute each height once and put the value in the group with that number.

1. Walk the tree with a stack in the order node, right, left, and save the order.
2. Read the saved order backwards. It is now left, right, node, so both children come before their parent.
3. Compute the round of each node from its two children.
4. If the round equals the number of groups so far, open a new group. Then append the value.

A new group is needed only one step at a time, because a node in round $r > 0$ has a child in round $r - 1$ that was handled earlier.

The order inside a group is left to right. Two nodes with the same height cannot be ancestor and descendant, so one lies fully to the left of the other, and the backwards order handles it first.

Here is a dry run on `[1, 2, 3, 4, 5]`.

| Node | left round | right round | own round | groups |
| --- | --- | --- | --- | --- |
| 4 | -1 | -1 | 0 | `[[4]]` |
| 5 | -1 | -1 | 0 | `[[4, 5]]` |
| 2 | 0 | 0 | 1 | `[[4, 5], [2]]` |
| 3 | -1 | -1 | 0 | `[[4, 5, 3], [2]]` |
| 1 | 1 | 0 | 2 | `[[4, 5, 3], [2], [1]]` |

The recursive form is shorter, and it is fine on a whiteboard when the height is small:

```python
def find_leaves(root):
    rounds = []
    def height(node):
        if node is None:
            return -1
        r = 1 + max(height(node.left), height(node.right))
        if r == len(rounds):
            rounds.append([])
        rounds[r].append(node.val)
        return r
    height(root)
    return rounds
```

**Why it is optimal:** The output holds one value for each of the $n$ nodes, so writing it takes $\Omega(n)$ time. The walk handles each node a constant number of times, so $O(n)$ matches that bound.

**Complexity:** The time is $O(n)$ on average, because the code uses a hash table keyed by node identity. The space is $O(n)$ for the saved order, the round numbers and the output. The recursive form needs only $O(h)$ space besides the output, but it fails in Python when $h$ is near 1000.

**Variants:**

1. **Directed graph:** The same rule holds with "all nodes it points to" in place of "both children". I count the outgoing edges of each node and store the incoming edges as a reverse list. Nodes with count 0 form the first round. When a node leaves, I lower the count of every node that points to it, and a node whose count reaches 0 joins the next round. This is a topological sort (Kahn's algorithm) from the sinks upward, done one layer at a time. In a graph without cycles, the round of a node is the length of the longest path that starts there. Nodes that never reach 0 are the stuck nodes.
2. **Undirected graph:** There is no parent, so a leaf is a node with at most one neighbor left. The same loop works with the degree as the count and 1 as the limit. The stuck nodes are the largest part of the graph in which every node keeps at least two neighbors, which is called the 2-core. On a tree nothing is stuck, and the last round holds the one or two center nodes.

Both variants take $O(V + E)$ time and space. For the undirected version this time is an average, because it drops repeated edges with a hash set. A repeated edge there would make one neighbor look like two. The directed version needs no such set, because a repeated edge raises the count twice and later lowers it twice. The time bound is tight in the worst case for the directed version. Take a graph without cycles, and suppose an algorithm skips an edge $(u, v)$. Replacing it with $(u, u)$ makes $u$ stuck, and the algorithm would not notice. It must also write all $V$ nodes. Going through the labels in order at the end gives ascending groups without a sort.

**Follow-ups:**

1. **Shared child:** The tree walk would visit the shared node once for each parent and report it twice. With many shared levels the number of visits can double at each level and become exponential. The fix is to store the round of each node by identity, which is a depth-first search with a memo, or to use the counting method of variant 1. My tree function raises `ValueError`, because the statement promises a tree.
2. **Cycle:** After the loop, any node without a round either lies on a cycle or can reach one. I return those nodes as `stuck`, so the caller can choose to raise an error. To see why this is exact, note that every stuck node still points to a stuck node. Following such edges in a finite graph must repeat a node, and that is a cycle. In a depth-first version, I would mark nodes as "in progress" and report a cycle when I meet such a node again.
3. **Long chain:** Yes. The walk uses its own stack, so the recursion limit does not apply. A test runs chains of 100,000 nodes in both directions.
4. **Really detach the nodes:** Set `node.left = node.right = None` right after computing the round of the node. Its children are already done at that moment, so nothing is lost. The caller must also drop its reference to the root. If other code watches the tree between rounds, group the nodes and their parents first, and then cut one group at a time.
5. **Build tasks:** Each round is a set of tasks that can run in parallel once the earlier rounds are done. The number of rounds equals the number of tasks on the longest chain of dependencies. No schedule by rounds can use fewer, because the tasks on that chain must run one after another. This assumes enough workers for the largest round. With tasks of different lengths, I would start a task as soon as its own count reaches 0 and not wait for the whole round.
6. **New leaf:** The new node gets round 0. Walk up through parent pointers and recompute each ancestor as one plus the larger child round. Stop at the first ancestor whose round does not change, because nothing above it can change. The cost is at most $O(h)$. If the groups are stored as sets of nodes, moving one node between groups takes constant time on average.
7. **Undirected against rooted:** They can differ. For the path `0 - 1 - 2` rooted at 0, the rooted version gives `[2], [1], [0]`. The undirected version removes both ends at once and gives `[0, 2], [1]`. The root has no parent, so in the undirected view it counts as a leaf when it has one child.

**Pitfalls:**

- Grouping by depth from the root is wrong. In `[1, 2, 3, null, 4]`, node 3 has depth 1 and node 4 has depth 2, but both leave in round 1.
- Using the smaller child round, or the first child that finishes, puts a node with one long side in a round that is too early.
- Using values as dictionary keys breaks when values repeat. Use the node identity.
- Lowering a count and removing the node in the same round breaks the simultaneous rule. Keep the next round in a separate list.
- In the undirected version, two neighbors can leave in the same round. Mark the whole round before you touch any neighbor, or a node can be added twice.
- In the directed version, starting from nodes with no incoming edges solves the mirrored problem. The groups can then be different, even after you reverse them.
- A negative label would silently index from the end of a Python list, so the code checks labels first.

**How to say it in the interview:**

1. "Let me confirm that all leaves of a round go at once, and that any order inside a round is fine. I will use left to right."
2. "The direct way strips the tree again and again. That is quadratic for a chain."
3. "A node goes one round after its later child, so its round is its height from the bottom. One pass from the children up gives every round."
4. "I will write it with a stack, because a chain of 100,000 nodes would break recursion in Python. Then I will trace `[1, 2, 3, 4, 5]` by hand."
5. "Time and space are linear, and linear time is needed because every node is in the output."
6. "For a graph, a node can have several parents and there may be cycles. I count the outgoing edges, remove nodes with count zero round by round, and report what is left as the nodes that a cycle holds back."
