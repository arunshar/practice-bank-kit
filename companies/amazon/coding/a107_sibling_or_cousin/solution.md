# a107 solution: Classify two tree nodes as sibling, cousin or other

The source had only a one-sentence summary, so this whole solution is original.

**Clarifying questions:**

- Does "cousin" mean any two nodes at the same depth with different parents, or only nodes whose parents are siblings?
- Do I receive node objects or values? Can values repeat?
- Does a node store a link to its parent?
- What should I return when both arguments are the same node, or when one is not in the tree?
- Can the tree be very deep, and will there be one query or many?

The first question changes the answer for some pairs, so ask it before you write code.

**Brute force:** Find the depth of each node with its own search. Then visit every node and check whether its child list contains both nodes. This needs three passes over the tree. It takes $O(n)$ time for $n$ nodes, so it is already linear, but it repeats work and needs more code.

**Optimal approach:** The key insight is that the answer depends on only two facts about each node, which are its depth and its parent. One traversal can collect both facts.

1. Start a breadth-first search (BFS) with `(root, None, 0)` in the queue. Each entry holds a node, its parent and its depth.
2. When an entry is one of the two nodes, save its depth and parent.
3. Stop when both nodes are found. Raise an error if the queue empties first.
4. Return `"other"` if the nodes are the same or their depths differ.
5. Otherwise return `"sibling"` if the parents are the same object, and `"cousin"` if they are not.

**Why it is optimal:** Any deterministic algorithm that can only read child lists needs linear time in the worst case. Take a root with children $x_1, \dots, x_k$, where the first node $a$ is a child of $x_1$. Suppose the algorithm opens the child lists of $x_2, x_3, \dots$ in any order, and each one is empty while at least one list $x_j$ stays closed. Two trees still fit what it has seen:

- In the first tree, $x_j$ has the children $b$ and $y$. Then $a$ and $b$ are cousins.
- In the second tree, $x_j$ has the child $y$, and $y$ has the child $b$. Then the answer is `"other"`.

Both trees have $n = k + 4$ nodes. An algorithm that answers early is wrong on one of them. It must therefore open all $k - 1 = n - 5$ lists, which is $\Omega(n)$ work. This argument does not apply when nodes store parent links, and variant 2 is faster in that case.

**Complexity:** The time is $O(n)$, because each node enters the queue at most once. The extra space is $O(w)$, where $w$ is the largest number of queued nodes. The queue holds nodes from at most two neighboring levels, so $w$ is at most twice the width of the tree. The worst case is $O(n)$.

**Variants:**

1. **First cousins only:** First cousins have the same depth, different parents and the same grandparent. The code reuses `cousin_degree` from follow-up 1 and accepts only degree 1. This takes $O(n)$ time and space. In an interview, you could also carry the grandparent in each queue entry.
2. **Parent list:** Climb from each label to the root and count the steps to get its depth. Then compare the depths and the two parent entries. This takes $O(h)$ time and $O(1)$ extra space, where $h$ is the depth of the deeper node. A valid climb has at most $n - 1$ steps, so $n$ steps prove that there is a cycle.

**Follow-ups:**

1. **Cousin degree:** Traverse the tree once and store the depth and parent of every node. If the depths match, move both nodes up one step at a time until they meet. Equal depths ensure that they reach the closest shared ancestor on the same step. If they meet after $s$ steps, the degree is $s - 1$. Siblings meet after one step and get 0. The cost is $O(n)$ time and space.
2. **Many pairs:** Store the depth and parent of every node once, which takes $O(n)$ time and space. Each pair then takes $O(1)$ expected time with a hash map. The total for $q$ pairs is $O(n + q)$. If the tree changes, adding a leaf adds one entry. Moving a subtree changes the depth of every node in it, so those entries need an update.
3. **BFS or DFS:** Both give the right answer in $O(n)$ time. BFS holds up to about two levels at once, so it suits narrow, deep trees. DFS that keeps one position per level uses $O(h)$ space, where $h$ is the height, so it suits wide, shallow trees. BFS can also stop once both nodes are found, without entering levels below them. Recursive DFS fails in Python near the default recursion limit of 1000, so a deep tree needs an explicit stack.
4. **Values as input:** Compare `node.value` with the two values during the same traversal. This works when values are unique. When they repeat, a value can name several nodes and the question has no single answer. I would then ask for nodes or unique ids.

**Pitfalls:**

- Comparing parents by value gives a wrong answer when values repeat. Compare the objects with `is`.
- Using `elif` for the second node breaks the case where both arguments are the same node, because the second one is never found.
- Checking only for a shared parent, and calling everything else a cousin, mislabels an uncle and a nephew.
- The classic binary tree version checks only `left` and `right`. This tree has any number of children.
- Returning `"other"` for a missing node hides a caller's mistake. Agree on the behavior first.
- In the parent list, a negative label would silently read from the end of a Python list, so the code checks every label.

**How to say it in the interview:**

1. "I want to confirm the definitions. Siblings share a parent, and cousins have the same depth with different parents. Should second cousins count too?"
2. "The answer needs only the depth and parent of each node, so one traversal is enough."
3. "I will use BFS with the node, its parent and its depth in the queue, and I will stop when I have found both nodes."
4. "Then I compare. The same node or different depths give other, the same parent gives sibling, and anything else gives cousin."
5. "Let me trace 6 and 7 in my example. Both have depth 2, and their parents are 2 and 3, so they are cousins."
6. "This takes linear time, and the space is the width of the tree. With parent links I could climb from both nodes and avoid visiting the whole tree."
