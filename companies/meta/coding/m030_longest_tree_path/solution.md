# m030 solution: longest path between two nodes of a tree

The source page names the single depth-first pass and the two-variable method for a general tree. The proofs, the iterative code and the other variants are mine.

**Clarifying questions:**

- Does the length count edges or nodes? The source says edges.
- Is the tree binary, does a node have a list of children, or is it a list of undirected edges?
- What should an empty tree and a single node return? I return 0 for both.
- How deep can the tree be? A deep chain decides whether recursion is safe in Python.
- Do you want only the length, or also the path? Can the edges have weights?

**Brute force:** Start a traversal from every node and record the largest distance seen. Each traversal costs $O(n)$, so the total is $O(n^2)$ time and $O(n)$ space. For the binary form, a common slow version calls a separate height function at every node. That version costs $O(nh)$ for height $h$, which is $O(n^2)$ on a chain.

**Optimal approach:** Every path in a rooted tree has exactly one highest node. From that node the path goes down on at most two sides. So the best path with a given highest node joins the two longest chains that go down through different children.

One bottom-up pass gives both facts we need at each node:

- The function returns the longest downward chain to the parent, because a parent can extend only one side.
- It updates a shared `best` with the sum of the two longest chains, because the path may bend here.

In the code, `depth` counts nodes, and a missing child has depth 0. The depth of a child therefore equals the number of edges from the parent to the bottom of that chain. The candidate at a node is `left + right`, with no correction term.

In the source example `[1, 2, 3, 4, 5]`, nodes 4, 5 and 3 have depth 1. Node 2 gives the candidate 2 and has depth 2. The root gives the candidate 2 + 1 = 3, which is the answer.

The recursive form is the one to write on a whiteboard:

```python
def longest_path(root):
    best = 0

    def depth(node):
        nonlocal best
        if node is None:
            return 0
        left, right = depth(node.left), depth(node.right)
        best = max(best, left + right)
        return 1 + max(left, right)

    depth(root)
    return best
```

`solution.py` does the same work without recursion. It lists parents before children, then reads the list backward, so both children are finished before their parent.

**Why it is optimal:** The pass is correct because it takes the best path for each possible highest node, and every path has one. For the lower bound, suppose an algorithm never reads the child links of some leaf. A chain longer than the current answer could hang there, and the algorithm would return the wrong value. It must therefore read every leaf. It can reach a leaf only through all of the leaf's ancestors, and every node is a leaf or an ancestor of one. So it reads all $n$ nodes, and the time is $\Omega(n)$. For the edge form, the checks need every edge, so reading the input already costs $\Omega(n)$.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| Recursive form | $O(n)$ | $O(h)$ call stack |
| `longest_path_binary`, `longest_path_nary`, `longest_sorted_path_bst` | $O(n)$ | $O(n)$ |
| `longest_path_edges`, `longest_path_nodes`, `longest_weighted_path` | $O(n)$ | $O(n)$ |

The iterative form uses $O(n)$ space even for a balanced tree. It pays that cost to handle a chain safely.

**Variants:**

1. **General tree with child lists:** The pass is the same, but a node now has many child chains. Keep the longest and the second longest chain in two variables while you go through the children. A new longest chain pushes the old one into second place. Sorting the $k$ chains of a node would cost $O(k \log k)$, and the two variables cost $O(k)$. All nodes together have $n - 1$ children, so the total is $O(n)$. The loop body is short enough for a whiteboard:

   ```python
   longest = second = 0
   for child in node.children:
       chain = depth(child)
       if chain > longest:
           longest, second = chain, longest
       elif chain > second:
           second = chain
   best = max(best, longest + second)
   return 1 + longest
   ```
2. **Tree given as edges:** Build adjacency lists and root the tree at node 0. A node can have many children, so keep only the longest finished chain `down[p]` for each parent `p`. When a child brings a new chain, first test `down[p] + chain` as an answer, then update `down[p]`. The two longest chains meet in this test when the later one arrives. This avoids sorting the chains.
3. **Sorted values in a search tree:** The pass has the same shape, but each arm must now keep its direction. Take the highest node of a sorted path. One arm must go down through ever smaller values, and the other through ever larger values.
   - In a search tree, a left child is smaller than its parent and a right child is larger. So the falling arm uses only left links, and the rising arm uses only right links.
   - Each node therefore returns two numbers, the length of its left run and the length of its right run. The candidate at the node is their sum, because the values rise from the bottom of the left run through the node to the bottom of the right run.
   - A path without a bend is the case where one arm has length 0.
   - For a binary tree that is not a search tree, compare the values at each link, and keep a falling and a rising run for each node. A falling arm may then use either side, so take the better of the two pairings (falling left with rising right, or rising left with falling right).
4. **Return the path itself:** Run a breadth-first search from any node, and call the last node reached `a`. Run a second search from `a`, and call its last node `b`. The path from `a` to `b` is a longest path, and the parent links of the second search give it.
   - The proof uses distances $d$. Let the first search start at $s$, let $x$ and $y$ be the ends of some longest path, and let $m$ be the node on that path closest to $s$. The routes from $s$ to $x$ and to $y$ both pass through $m$.
   - Node $a$ is farthest from $s$, so $d(s,m) + d(m,a) \ge d(s,a) \ge d(s,m) + d(m,x)$. This gives $d(m,a) \ge d(m,x)$, and the same holds for $y$.
   - The routes from $m$ to $x$ and to $y$ start on different edges, so the route from $m$ to $a$ overlaps at most one of them. Say it does not overlap the route to $y$. Then $d(a,y) = d(a,m) + d(m,y) \ge d(x,y)$, so some longest path ends at $a$. The second search therefore finds one.
5. **Weighted edges:** The bottom-up pass still works. A chain with a negative sum is dropped, because `down` starts at 0 and only grows. The two-search method needs weights that are not negative. On `[(0, 1, -5), (1, 2, 3)]` a start at node 0 finds node 0 itself as the farthest node, and the method returns 0. The correct answer is 3.

**Follow-ups:**

1. **Count nodes instead of edges:** A path with $k$ edges has $k + 1$ nodes, so add 1 at the end for a tree that is not empty. The empty tree stays at 0.
2. **A chain of $10^5$ nodes:** The recursive form exceeds Python's default recursion limit of 1000 and raises `RecursionError`. Raising the limit can still exhaust the thread's stack in some versions, so I use an explicit order. The tests run a chain of 100,000 nodes.
3. **Farthest distance for every node:** Find the ends `a` and `b` of one longest path. For each node, the answer is the larger of its distances to `a` and `b`. To see why, let $z$ be a farthest node from $s$, and let $m$ be the node on the path from $a$ to $b$ closest to $s$. The route from $m$ to $z$ overlaps at most one side, so say it does not overlap the side of $b$. Then $d(z,m) + d(m,b) \le d(a,b)$, which gives $d(m,z) \le d(m,a)$. So $a$ is at least as far from $s$ as $z$ is. Three searches give all $n$ answers in $O(n)$ time.
4. **A tree that grows by one leaf at a time:** Keep the ends `a` and `b` and the current length. A new leaf `x` can only create paths that end at `x`, and the farthest old node from `x` is `a` or `b`. So compute the two distances and replace an end if one distance is larger than the current length. A distance needs a lowest common ancestor. Binary lifting adds a leaf in $O(\log n)$ time and answers a query in $O(\log n)$ time, with $O(n \log n)$ space.
5. **Input with cycles:** The word "longest" then needs a definition. The longest simple path in a general graph is NP-hard, because it contains the Hamiltonian path problem. If the interviewer means the largest shortest-path distance, run a breadth-first search from every node in $O(n(n + e))$ time for $e$ edges. The two edge forms and the weighted form reject a cycle with `ValueError`. The functions that take a root trust that the input is a tree, so they do not return on a cycle.

**Pitfalls:**

- Some answers take only `depth(root.left) + depth(root.right)`. This misses a path that does not pass through the root, as in the third example of `question.md`.
- The common bug in the source is to return the best path length from the helper. The recurrence needs the depth, so the helper returns `1 + max(left, right)`, and the answer lives in a separate variable. Returning `left + right` is the same mistake, because a parent can extend only one side.
- In the general tree, a new longest chain must move the old longest into second place. Overwriting it loses one arm.
- Mixing node counts and edge counts gives an answer that is off by one. State the meaning of `depth` before you code.
- In the edge form, updating `down[p]` before testing the sum joins a chain to itself.
- In the edge form, a negative label would silently index from the end of a Python list, so the code checks labels first.
- A list of `n - 1` edges is a tree only if it connects all `n` nodes. The code checks that every node was reached.

**Practice target:** The source suggests writing the binary form from memory in under 8 minutes, and then practicing the general tree as the likely follow-up.

**How to say it in the interview:**

1. "I will count edges, and a single node gives 0. Is that what you want?"
2. "The simple method searches from every node and takes $O(n^2)$ time."
3. "Every path has one highest node, where it joins two downward chains. So I need the two longest chains at each node."
4. "My helper returns the longest chain below a node, and it updates the best sum on the side. That is one pass in $O(n)$ time."
5. "Let me trace a small tree where the best path misses the root, because that case breaks the common wrong answer."
6. "Recursion uses stack space equal to the height. For a very deep tree I would process the nodes in reverse breadth-first order. For a general tree, I keep the two longest child chains in two variables, so no sort is needed."
