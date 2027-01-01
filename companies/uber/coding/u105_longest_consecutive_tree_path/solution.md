# u105 solution: Longest path of consecutive values in a binary tree

**Clarifying questions:**

- Does the length count nodes or links? The source's examples count nodes.
- May the path pass through a parent and go down the other side? The source says yes.
- Must the direction stay the same along the whole path? Yes, so 1, 2, 4, 3 and 3, 2, 3 are not allowed.
- How deep can the tree be? A deep chain decides whether recursion is safe in Python.
- Do you want only the length, or also the path?

**Brute force:** Start at every node and walk outward in all directions. Walk once for values that rise by 1 and once for values that fall by 1, and keep the longest path. Each walk visits up to $n$ nodes, so the total is $O(n^2)$ time and $O(n)$ space. With $n = 3 \cdot 10^4$ that is about $2 \cdot 9 \cdot 10^8 = 1.8 \cdot 10^9$ node visits in the worst case.

**Optimal approach:** Every path in a tree has exactly one highest node. From there it goes down on at most two sides. Read the path from its smallest value to its largest value. It climbs to the highest node from one side and then goes down the other side. Seen from the highest node, the first side falls by 1 at every step down, and the second side rises by 1 at every step down.

So each node needs two numbers, both counted in nodes and both including the node itself:

- `up` is the longest downward run whose values rise by 1 at each step.
- `down` is the longest downward run whose values fall by 1 at each step.

One bottom-up pass computes them:

1. Start with `up = down = 1` at the node.
2. If a child holds the node's value plus 1, `up` can become `1 + up(child)`.
3. If a child holds the node's value minus 1, `down` can become `1 + down(child)`.
4. The best path whose highest node is this one has `up + down - 1` nodes, because both runs count the node itself.

One child cannot serve both runs, because its value is either above or below the node's value. So the two runs never share a child.

The recursive form is the one to write on a whiteboard:

```python
def longest_consecutive(root):
    best = 0

    def runs(node):
        nonlocal best
        if node is None:
            return 0, 0
        up = down = 1
        for child in (node.left, node.right):
            child_up, child_down = runs(child)
            if child and child.val == node.val + 1:
                up = max(up, 1 + child_up)
            elif child and child.val == node.val - 1:
                down = max(down, 1 + child_down)
        best = max(best, up + down - 1)
        return up, down

    runs(root)
    return best
```

`solution.py` does the same work without recursion. It lists parents before children, and then it reads the list backward, so both children are finished before their parent.

For `[2, 1, 3]`, both children have `up = down = 1`. At the root, the child 1 makes `down = 2` and the child 3 makes `up = 2`. The answer is $2 + 2 - 1 = 3$. For `[1, 2, 3]`, the child 2 makes `up = 2`, and the child 3 is two steps away from 1. The answer is $2 + 1 - 1 = 2$.

**Why it is optimal:** The pass is correct because it finds the best path for each possible highest node, and every path has one. For the lower bound, take a chain with the values 1, 2, 3 and so on up to $n$, so the answer is $n$. Suppose $n \ge 2$ and an algorithm does not read the value of some node. That node could hold the same value as its neighbor, and then the answer would be smaller than $n$. The algorithm could not tell the two inputs apart, so every correct algorithm reads all $n$ values here. The time is therefore $\Omega(n)$, and one pass reaches that bound.

**Complexity:** Here $n$ is the number of nodes, $h$ is the height of the tree, and $E$ is the number of edges of the graph in variant 3. Dictionary operations count as expected constant time.

| Function | Time | Extra space |
|---|---|---|
| Recursive form | $O(n)$ | $O(h)$ call stack |
| `longest_consecutive`, `longest_downward_increasing`, `longest_consecutive_nodes` | $O(n)$ | $O(n)$ |
| `longest_consecutive_in_graph` | $O(n \log n + E)$ | $O(n + E)$ |

The loop form uses $O(n)$ space even for a balanced tree. It pays that cost to handle a long chain safely.

**Variants:**

1. **Downward only:** The answer is the largest `up` over all nodes. The second number is not needed.
2. **Return the path itself:** Find the node where `up + down` is largest. From there, follow children on the falling side and on the rising side. At each step take a child with the right value whose run is exactly one shorter. Checking only the value is a mistake, because both children may hold that value and only one of them may lie on the longest run. If only the values are needed, no walk is necessary. They run from `val - down + 1` to `val + up - 1`.
3. **Any undirected graph:** Point each edge from the smaller value to the larger one, and keep it only when the values differ by 1. Values rise along every kept edge, so these directed edges cannot form a cycle. Handle the nodes in order of value, and let `best[i]` be one more than the largest `best` among the neighbors that are 1 smaller. A consecutive path cannot visit a node twice, because its values never repeat. That is why cycles in the input cause no trouble. This method also solves the tree problem.

**Follow-ups:**

1. **One chain of $3 \cdot 10^4$ nodes:** The recursive form passes Python's default recursion limit of 1000 and raises `RecursionError`. I process the nodes in a list, as the code does. The tests run chains of 30,000 nodes on both sides and in both directions.
2. **Many children:** Loop over all children and keep the same two numbers. The join `up + down - 1` is still correct, because the two runs start at children with different values. The time stays $O(n)$.
3. **Direction may change:** Neighbors then only need to differ by 1. Each node keeps one number, the longest downward run of such steps, and the answer joins the two best children. The join must use two different children, so keep the two largest child runs. With exactly two children this is the sum of both runs plus 1, where a child that does not fit counts as 0.
4. **One value changes:** Store `up` and `down` at every node, and also the best path length inside each subtree. A change can affect only the node and its ancestors, so one update costs $O(h)$ time. For a tall tree, heavy paths with a segment tree on each one bring this down to $O(\log^2 n)$ time.
5. **A tree on many machines:** Cut the tree into connected parts. Each part must report the value and the two runs of its top node, and the best length inside the part. The parent part needs only these four numbers from each part below it, so the work goes from the bottom parts to the top part.

**Pitfalls:**

- Joining two children that both hold the node's value plus 1 gives 3 for `[2, 3, 3]`. The path 3, 2, 3 changes direction, and the right answer is 2.
- Adding `up + down` without subtracting 1 counts the node twice.
- Returning one number to the parent is not enough, because the parent does not know the direction of that run.
- Returning `up + down - 1` to the parent is wrong, because a parent can extend only one side.
- Testing `abs(child.val - node.val) == 1` and then using one shared length mixes the two directions.
- Using node values as dictionary keys fails when values repeat. The code uses the identity of each node.

**How to say it in the interview:**

1. "I count nodes, and the path may climb to a parent and go down the other side. It must rise all the way or fall all the way. Is that right?"
2. "Starting a walk at every node is quadratic."
3. "Every path has one highest node. Below it, one side falls by 1 at each step and the other side rises by 1. So I return two lengths from each node."
4. "A child extends the rising run only if its value is mine plus 1, and the falling run only if it is mine minus 1. At each node I test the sum of both minus 1."
5. "I trace 1, 2, 3 and then 2, 1, 3, and I get 2 and 3. I also test a single node and two children with equal values."
6. "The time is linear. Recursion uses stack space equal to the height, so for 30,000 nodes in one chain I would use an explicit order in Python."

**Practice:** Write the recursive form that returns a pair, and trace both source examples. Then test a tree with one node, where the answer is 1. Also test a parent whose two children hold the same number, because that pair may never form one path.
