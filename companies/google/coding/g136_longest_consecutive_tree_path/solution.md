# g136: Longest path of consecutive values in a binary tree

**Clarifying questions:**

- Does the length count nodes or edges? I count nodes, so a single node gives 1.
- Must the values rise on the way down in the base task? I assume yes.
- In the any-direction version, may the path rise and then fall? I assume no. The word "consecutive" suggests values such as 2, 3, 4, 5.
- Can values repeat or be negative? I assume both.
- What does an empty tree return? I return 0.
- How deep can the tree be? This decides whether recursion is safe in Python.

Below, $n$ is the number of nodes and $h$ is the height of the tree.

**Brute force:** Start a walk at every node, and step only to a neighbor whose value is one higher. Keep the longest walk. One walk can visit $O(n)$ nodes, so the total is $O(n^2)$ time in the worst case. The any-direction version also needs parent links.

**Optimal approach, base task:** Go down from the root and carry one number, the length of the rising run that ends at the current node. A child continues the run when its value is the parent's value plus 1. Otherwise its run starts again at 1. The answer is the largest run seen.

**Optimal approach, any direction:** Each path in a rooted tree has exactly one highest node, which I call the top. From the top, one part of the path goes down with rising values, and the other part goes down with falling values. So I compute two numbers for every node, from the bottom up:

- `up` is the longest chain that starts at the node and goes down with values rising by 1.
- `down` is the longest chain that starts at the node and goes down with values falling by 1.

Both start at 1. A child with the value `val + 1` can extend `up`, and a child with the value `val - 1` can extend `down`. The best path with this node as its top has `up + down - 1` nodes, because the node is in both chains.

The two chains never use the same child, because a child cannot hold both `val + 1` and `val - 1`. No extra check is needed.

This recursive form is the one to write in the interview:

```python
def longest_path_any_direction(root):
    best = 0

    def arms(node):
        nonlocal best
        if node is None:
            return 0, 0
        up = down = 1
        for child in (node.left, node.right):
            child_up, child_down = arms(child)
            if child and child.val == node.val + 1:
                up = max(up, child_up + 1)
            if child and child.val == node.val - 1:
                down = max(down, child_down + 1)
        best = max(best, up + down - 1)
        return up, down

    arms(root)
    return best
```

`solution.py` does the same work without recursion. It lists parents before children and then reads that list backward.

Here is the trace for example 1, `[1, null, 3, 2, 4, null, null, null, 5]`.

| Node | `up` | `down` | Nodes on the path with this top |
|---|---|---|---|
| 5 | 1 | 1 | 1 |
| 4 | 2 | 1 | 2 |
| 2 | 1 | 1 | 1 |
| 3 | 3 | 2 | 4 |
| 1 | 1 | 1 | 1 |

**Why it is optimal:** The pass finds the best path for each possible top, and every path has one top, so the result is right. For the lower bound, take $n \ge 2$ nodes in one chain with the values 1 to $n$ from the root down. Both answers are $n$. Replace any single value by a number that is far away, and both answers get smaller. A program that skips one value cannot notice this change, so it must read all $n$ values. Both passes take $O(n)$ time.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `longest_rising_path` | $O(n)$ | $O(h)$ |
| Recursive form above | $O(n)$ | $O(h)$ on the call stack |
| `longest_path_any_direction`, `longest_path_nodes` | $O(n)$ | $O(n)$ |
| `longest_path_in_graph` with $m$ edges | $O(n + m)$ | $O(n + m)$ |

**Variants:**

1. **Return the path:** Find the top with the largest `up + down`. From there, follow the children that account for the stored lengths, once for the falling side and once for the rising side. Reverse the falling side, then add the top and the rising side.
2. **Any graph:** Keep only edges between a value $v$ and a value $v + 1$, and point each one toward the higher value. Values rise along every arrow, so the arrows have no cycle, even when the graph has one. The longest path then follows from a topological order. The code counts the unfinished lower neighbors of each node and processes a node when that count reaches 0. This version also solves the tree task, and it does not need a root.

**Follow-ups:**

1. **Counting edges:** A path with $k$ nodes has $k - 1$ edges, so subtract 1 when the tree is not empty. The empty tree stays at 0.
2. **A chain of $10^5$ nodes:** The recursive form passes Python's default limit of 1000 calls and raises `RecursionError`. The code in `solution.py` uses lists, and the tests run chains of 100,000 nodes.
3. **Steps of 1 in either direction:** Each node needs only one number, the longest chain below it in which neighbors differ by 1. At each node, take the two longest chains that come from two different children. Their sum plus 1 is the candidate. Now both children can have the same value, so the two chains must come from different children on purpose.
4. **One value changes:** Store `up`, `down` and the best answer of the subtree at every node. Only the changed node and its ancestors can change, so I recompute them from the bottom up with parent links. This takes $O(h)$ time. On a long chain that is still $O(n)$.
5. **Testing:** I would trace a single node, equal values, a path through both branches, a path that only climbs, and values that fall and then rise. Then I would compare random small trees with the brute force. Child values close to the parent's value make long paths common.

**Pitfalls:**

- The walk must go on below a child that does not continue the run. The longest path can be inside that subtree.
- The sum `up + down` counts the node twice, so the candidate needs the minus 1.
- A node must return the two lengths separately, because its parent can extend only one of them.
- Two rising chains do not join, as in 5, 4, 5. The values of one path must keep rising from one end to the other.
- One shared counter for both directions mixes rising and falling chains.
- An answer that starts at 1 is wrong for an empty tree.

**How to say it in the interview:**

1. "I count nodes, so one node gives 1. In the base task the values rise by 1 on the way down."
2. "I walk down and carry the length of the current run. A child either extends it or starts again at 1."
3. "For any direction, every path has one top node. Below it, one side rises and the other side falls."
4. "So each node returns two lengths, and the candidate is their sum minus 1, because the node is counted twice."
5. "Let me trace `[2, 1, 3]`. The root has a falling side of 2 and a rising side of 2, so the answer is 3."
6. "Both versions take linear time. Recursion uses stack space equal to the height, so I would use an explicit stack for very deep trees."

**Time plan:** The page advises writing the base task in less than ten minutes, with one variable for the best length so far. Then practice the version in which each node returns two lengths. Trace a single node, equal values and a path through both branches before you talk about the cost.
