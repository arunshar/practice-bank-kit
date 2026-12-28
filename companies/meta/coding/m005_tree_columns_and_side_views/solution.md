# m005 solution: Binary tree vertical order and side views

**Clarifying questions:**

1. How should I order two nodes that share a row and a column? LeetCode 314 keeps left-to-right order, and LeetCode 987 sorts by value. This answer changes the code, so I ask it first.
2. Does the right side view mean the last node of each level, even when that node sits in a left subtree? I assume yes.
3. Can the tree be empty, and should I return an empty list then? I assume yes to both.
4. Can values repeat or be negative? I assume yes, so I never use a value as a key.
5. How deep can the tree be? A chain of $10^4$ nodes passes Python's default recursion limit of 1000, so I write loops.

**Brute force:** First compute a row and a column for every node. For each of the $w$ columns, scan all $n$ nodes, keep the ones in that column and sort them by row. The scan must go from left to right and the sort must be stable, so that nodes in one cell keep their order. The scans cost $O(nw)$ and the sorts add $O(n \log n)$ in total. A chain that leans one way has $w = n$, so the worst case is $O(n^2)$. For the right side view, the brute force scans all nodes once per level, which costs $O(nh)$ for a tree with $h$ levels.

**Optimal approach:** Breadth-first search (BFS) already visits nodes in the order that each column needs.

- **Vertical order:** Put `(root, 0)` in a queue. Pop a pair, append the value to the list of its column, and push the left child with `col - 1` before the right child with `col + 1`. BFS finishes one row before it starts the next, so each column list grows from top to bottom. Inside a row, BFS goes from left to right, so two nodes in one cell keep the right order. No sort by row is needed.
- **Column range:** Track the lowest and highest column. Each step in a path moves by exactly one column, and all paths start at 0. Every column between the lowest and the highest therefore holds a node, and I can read them out with a plain `range`.
- **Right side view:** Run BFS one level at a time and record the last node of each level.

Trace for `[3,9,20,null,null,15,7]`:

| Popped | Column | Columns after the step |
| --- | --- | --- |
| 3 | 0 | `0:[3]` |
| 9 | -1 | `-1:[9], 0:[3]` |
| 20 | 1 | `-1:[9], 0:[3], 1:[20]` |
| 15 | 0 | `-1:[9], 0:[3,15], 1:[20]` |
| 7 | 2 | `-1:[9], 0:[3,15], 1:[20], 2:[7]` |

The output is `[[9],[3,15],[20],[7]]`, which matches the source.

**Why it is optimal:**

- **Vertical order:** The output holds all $n$ values, so writing it takes $\Omega(n)$ time. BFS takes $O(n)$, so no algorithm has a better growth rate.
- **Side views:** The output can be short, so it needs a different argument. Suppose that an algorithm finishes without reading one child pointer of some node. An adversary can hang a chain below that pointer that is longer than the whole tree is tall. The tree then has more levels, so the correct answer changes, but the algorithm gives the same answer as before. A correct algorithm must therefore read both child pointers of every node, which takes $\Omega(n)$ time.

**Complexity:** Let $w$ be the largest number of nodes on one level and $h$ the number of levels.

| Function | Time | Extra space besides the output |
| --- | --- | --- |
| `build_tree` | $O(m)$ for a list of length $m$ | $O(w)$ |
| `vertical_order` | $O(n)$ expected, because it uses a hash map | $O(w + c)$ for $c$ columns |
| `vertical_order_second_method` | $O(n)$ | $O(n)$ for the stored rows |
| `vertical_order_sorted_cells` | $O(n \log n)$ worst case | $O(w + c)$ for $c$ columns |
| `right_side_view` | $O(n)$ | $O(w)$ |
| `left_and_right_views` | $O(n)$ | $O(w)$ |
| `right_side_view_second_method` | $O(n)$ | $O(h)$ |

**Variants:**

1. **Values sorted inside a cell (LeetCode 987):** `vertical_order_sorted_cells` handles one level at a time. It groups the level's values by column, sorts each group, and then appends the group to its column. Only values that share a cell are compared, so the row order stays intact.
   - The cost is $O(n \log n)$ at worst, because the cells together hold $n$ values.
   - An algorithm that only compares values cannot beat that bound on perfect trees. The last level $d$ has $2^d$ nodes, and its cells have sizes $\binom{d}{k}$. By Chebyshev's inequality, at least three quarters of those nodes lie in cells with $|k - d/2| \le \sqrt{d}$. For $d \ge 16$, each such cell has at least $2^{d/4}$ nodes. Sorting a cell of size $s$ needs $\Omega(s \log s)$ comparisons, and the cells are independent. The total is $\Omega(2^d \cdot d) = \Omega(n \log n)$.
   - A shorter version collects `(col, row, val)` triples and sorts them all. It has the same worst case, and it is easier to write under time pressure.
2. **Left view and right view together:** `left_and_right_views` keeps the current level as a list. It records the first and the last node, and then it builds the next level.

**Follow-ups:**

1. **Both views from one pass:** Each level is a list in left-to-right order, so its first item is the left view and its last item is the right view. One BFS gives both answers, and every node is handled once.
2. **Right side view a second way:** Use depth-first search (DFS) that goes to the right child first. The first node that reaches a new depth is the rightmost node on that level, because the search handles everything to the right of a node before the node itself. The test for a new depth is `depth == len(view)`. This version needs $O(h)$ extra space, so it is better on a wide, shallow tree. BFS needs $O(w)$ space, so it is better on a long chain.
3. **Vertical order a second way:** DFS also works, but it reaches rows out of order. Take the tree where 1 has children 2 and 3, 2 has a right child 5, and 5 has a right child 8. A left-first DFS that appends directly gives `[8, 3]` for column 1, and the right answer is `[3, 8]`. My version stores `(col, value)` in a list for each row and then replays the rows from the top. DFS visits the left child first, so each row list is already in left-to-right order. The time stays $O(n)$ with no sort. One candidate reported that a DFS solution with a stack and a short dry run was enough. The report does not explain its stack optimization, so this code is my own version.
4. **A chain of $10^4$ nodes:** All the functions use loops, so the recursion limit does not matter. The BFS queue holds one node at a time on a chain. The DFS stack also holds one node at a time, because each node has a single child. A recursive DFS would raise `RecursionError` at the default limit.
5. **Top view only:** Run the same BFS and store a value only when its column is new. For the bottom view, overwrite the stored value every time. If two nodes share the lowest cell, the overwrite keeps the one on the right, so I would confirm that rule.

**Pitfalls:**

- **DFS without rows:** Appending to columns during a plain DFS gives the wrong order inside a column. Tracking the lowest and highest column does not fix this.
- **Sorting a whole column by value:** LeetCode 987 sorts only inside a cell. In my test tree, column 0 must be `[9, 5, 7]`, although 9 is the largest value.
- **Walking only the right spine:** The visible node can sit in the left subtree. For `[1,2,3,4]` the right side view is `[1,3,4]`.
- **Negative list indexes:** In Python, `columns[-1]` on a list reads the last item and raises no error. Use a map, or subtract the lowest column first.
- **Level size:** Read the queue length before the inner loop starts, because the loop adds children to the queue.
- **Zero values:** Test `if node`, and never test `if node.val`, because 0 is a valid value.

**Check of the source examples:** All three source examples agree with the code. The summary writes the columns with their numbers, and the full statement returns only the lists. This entry follows the full statement.

**Practice target:** The source advises writing the vertical-order BFS in under 10 minutes. It also says that the left and right views come up together again and again in the same phone screen.

**How to say it in the interview:**

1. "I will give the root column 0, and each child moves one column left or right. If two nodes share a cell, should I keep left-to-right order or sort by value?"
2. "The simple way scans the tree once per column, and that is quadratic on a chain. BFS already visits nodes top to bottom and left to right, so I can append to each column as I go."
3. "I will write a queue of node and column pairs, a map from column to list, and the lowest and highest column. The columns have no gaps, so I do not need to sort them."
4. "Let me trace `[3,9,20,null,null,15,7]`. The columns are 9, then 3 and 15, then 20, then 7."
5. "This takes linear time, and the output alone needs linear time. The queue holds at most about one level plus its children."
6. "For the right side view I take the last node of each level, and the first node gives the left view in the same pass. I can also do it with a right-first DFS, which uses space proportional to the height."
