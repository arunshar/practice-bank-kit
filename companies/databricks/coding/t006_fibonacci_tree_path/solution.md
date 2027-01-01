# t006: Solution

**Clarifying questions:**

- Is order 1 a single node, and is the larger subtree on the left? The answer fixes every label, so confirm it with a small drawing.
- Do the labels start at 1, and are they in preorder?
- Should the output hold labels or moves, and does it include both ends?
- Can I trust that both labels exist? The source says yes. The code still raises `ValueError` for a bad label.
- How large can k be? The limit of 45 means about 3 billion nodes, so building the tree is ruled out.

**Brute force:** Build the tree, give it preorder labels, and find the root path of each label by depth-first search. Then join the two paths at their last shared node. This costs $O(n)$ time and $O(n)$ space, where $n = T(k)$ is the number of nodes. The tree of order 30 already has 2,178,308 nodes, and the source names this order as the practical limit. The tree of order 45 has 2,971,215,072.

**Optimal approach:** The order of a subtree tells you its size, and a preorder walk gives each subtree one unbroken block of labels. We can therefore tell which child holds a label by comparing two numbers.

Take a subtree of order $o$ whose root has label $r$. Its labels are laid out like this:

```text
r | r+1 ... r+T(o-1) | r+T(o-1)+1 ... r+T(o)-1
root   left, order o-1      right, order o-2
```

1. Fill a size table with $T(0)=0$, $T(1)=1$ and $T(i)=1+T(i-1)+T(i-2)$.
2. Start at $r=1$, $o=k$ and walk down to the target. When the target is at most $r+T(o-1)$, go left to $(r+1,\ o-1)$. Otherwise go right to $(r+T(o-1)+1,\ o-2)$. Record each root label.
3. Do this for `start` and for `end`. Both lists begin at the root.
4. Find the length of the shared prefix. Its last label is the lowest common ancestor (LCA), which is the deepest node that has both labels in its subtree.
5. Return the `start` list from the LCA down, reversed, and then the part of the `end` list after the LCA.

Here is example 1 with k = 4. The route to 4 is [1, 2, 3, 4] and the route to 7 is [1, 6, 7]. They share only [1]. The upward leg is [4, 3, 2, 1] and the downward leg is [6, 7].

The size table is safer than the closed form $T(k)=F(k+2)-1$ under time pressure, because each index in the table is the order itself. The closed form follows by induction. It holds for $T(0)=0$ and $T(1)=1$, and $1+(F(k+1)-1)+(F(k)-1)=F(k+2)-1$.

**Why it is optimal:** The output can be as long as $2k-2$ labels for $k \ge 2$. The deepest node on the left side lies $k-1$ levels below the root, and the deepest node on the right side lies $k-2$ levels below it. The path between them holds $(k-1)+(k-2)+1=2k-2$ labels. Any algorithm must write its output, so the worst case needs $\Omega(k)$ time, and this method takes $O(k)$. The argument covers the worst case only. For two nearby labels this method still walks down from the root.

**Complexity:**

- Time is $O(k)$. The table has $k+1$ entries, and each step down lowers the order by at least 1.
- Space is $O(k)$ for the table and the two routes.
- $T(k)$ grows like $1.618^k$, so $k$ is proportional to $\log n$ and the cost is $O(\log n)$.
- These counts treat one addition as one step. That is fair for $k \le 45$, where the numbers fit in 64 bits.

**Variants:**

- **Directions:** The descent also records its turns. Drop the shared prefix of the two turn lists. Each remaining turn on the `start` side becomes one "Up", and the rest of the `end` side is kept as it is. The cost is $O(k)$.
- **Inorder labels:** Keep `before`, the number of labels that come ahead of the current subtree. The root is `before + T(o-1) + 1`. Smaller targets go left with the same `before`. Larger targets go right, and `before` becomes the root label. The cost is $O(k)$.
- **Postorder labels:** The root is `before + T(o)`, because it is the last label of its block. The left block ends at `before + T(o-1)`. A move to the right sets `before` to that value. The cost is $O(k)$.
- **Level-order labels:** See follow-up 3. The cost is $O(k^2)$, and no tree is built.
- **More children per node:** Sizes follow $S(i)=1+S(i-1)+\dots+S(i-m)$, and a sliding sum fills the table in $O(k)$. The descent skips whole child blocks until it reaches the one that holds the target. Choosing child $j$ takes $j$ checks and lowers the order by $j$, so all the checks together number at most $k$. The cost stays $O(k)$ for every $m$.

**Follow-ups:**

1. **Inorder labels:** Each subtree still owns one unbroken block, so only the position of the root changes. In the full tree the left block is $1$ to $F(k+1)-1$, the root is $F(k+1)$, and the right block is $F(k+1)+1$ to $F(k+2)-1$. The code that joins the two routes stays the same.
2. **Postorder labels:** The left block is $1$ to $F(k+1)-1$, the right block is $F(k+1)$ to $F(k+2)-2$, and the root is $F(k+2)-1$.
3. **Level-order labels:** The source says that this probably needs the built tree. We disagree, and `fibonacci_tree_path_level_order` is the counterexample. A subtree no longer owns one block of labels, but it does own one unbroken block on each level.
   - Let $W(o,d)$ be the number of nodes at depth $d$ in a tree of order $o$. Then $W(o,0)=1$ for $o \ge 1$, and $W(o,d)=W(o-1,d-1)+W(o-2,d-1)$. The table has about $k^2$ entries, which is about 2,000 for k = 45.
   - Subtract whole levels from the label to find the depth of the target and its place on that level.
   - Walk down. At each node, compare the place with the number of target-level nodes in the left subtree. A move to the right subtracts that number.
   - An ancestor's label is the number of nodes on the levels above it, plus the nodes to its left on its own level, plus 1. Each right turn adds the skipped left subtree to these left counts.
   - The total is $O(k^2)$ time and space.
4. **More children:** Ask how the child sizes are defined, because the question does not say. Any rule works when each subtree size can be computed from its order. Scan the child blocks for the one that holds the target. When a rule gives a node very many children, prefix sums with binary search can replace the scan.
5. **Why the path is shortest:** A tree has exactly one simple path between two nodes. Removing any edge on that path separates the two nodes, so every walk between them uses all of those edges. The path is therefore the shortest walk. It turns at the LCA, because that is the deepest node with both labels in its subtree. The same fact shows that each route from the root is shortest. For the diagram, draw k = 5. The left child holds 2 to 8 (order 4, seven nodes), and the right child holds 9 to 12 (order 3, four nodes).
6. **Integer type:** Use a 64-bit integer. $T(44)=1{,}836{,}311{,}902$ fits in a signed 32-bit integer, whose limit is 2,147,483,647, but $T(45)=2{,}971{,}215{,}072$ does not. Python integers do not overflow.

**Related problem:** The source compares this question with LeetCode 2096, which asks for directions between two nodes of a binary tree. That problem hands you the tree itself, and here you have only the size rule.

**Pitfalls:**

- The right subtree has order $o-2$. Writing $o-1$ passes some small tests and fails later.
- The last label of the left block is $r+T(o-1)$, and it belongs to the left. A strict comparison sends it to the wrong side.
- The LCA must appear once. Keep it in one leg only.
- The upward leg must be reversed.
- The closed form is easy to shift by one index. The size table avoids that.
- Validate the labels first, because an unchecked preorder walk can fail in two ways. A label of 0 never matches a root, so the loop runs past the bottom of the tree. In Python, a negative index then reads the size table from its end, so the `IndexError` comes only several steps later. A label above $T(k)$ leads into an empty child, and the walk can return a route with a node that does not exist. With $k=4$, the label 8 gives the route [1, 6, 8].
- The code uses loops, so a large k does not hit Python's default recursion limit of 1000. The tests cover k = 3000. The level-order version needs a table of about $k^2$ entries, so it suits moderate k.

**How to say it in the interview:**

1. "Let me draw order 4 and label it in preorder, so that we agree on the shape." If you know the question, say so and move on quickly.
2. "At k = 45 the tree has about 3 billion nodes, so I will not build it. I only need subtree sizes, and the order gives me those."
3. "In preorder the left subtree owns the labels from r+1 to r+T(o-1). One comparison tells me which way to go."
4. "I walk down once for each label, find the last label the two routes share, reverse the first leg and append the second. The path in a tree is unique, so this is the shortest one."
5. "The cost is O(k), which is O(log n). The output can hold 2k-2 labels, so no method has a better worst case."
6. Write the code early. The source says that recent screens count code that fails a test as a miss, even after a correct explanation. Then run k=1, equal labels, an ancestor pair, and the last left label and first right label (8 and 9 for k=5). After that, offer the inorder and directions versions.
