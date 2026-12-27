# p040: Solution

**Clarifying questions:**

- What is the order when two nodes share a row and a column? The source says left to right. This is the most important question, because a well-known version of the problem orders ties by value.
- Does "left to right" depend on the values? I read it as a rule about position in the tree only.
- Can the tree be empty? The source allows zero nodes, so I return an empty list.
- Can values repeat? The source does not forbid it, so I treat nodes as separate even when their values match.
- How deep can the tree be? With 100 nodes, recursion is safe. For a much deeper tree I want an iterative method.

**Brute force:** Give every node a record `(column, row, path from the root, value)`, where the path is a string of `L` and `R`. Sort the records by the first three fields and cut the sorted list into columns. Two nodes in one row have paths of equal length, and `L` sorts before `R`, so the path gives the left-to-right order. The paths need up to $O(n^2)$ characters on a chain. The sort makes $O(n \log n)$ comparisons, and each one can read $O(n)$ characters, so the time is $O(n^2 \log n)$. The tests use this method as the reference.

**Optimal approach:** The key insight is that a breadth-first search (BFS) already visits the nodes in the order that each column needs.

1. Put the pair (root, column 0) in a queue.
2. Take the front pair, and append its value to the list of its column in a hash map.
3. Add the left child with column `col - 1`, then the right child with column `col + 1`.
4. Track the smallest and the largest column on the way.
5. Read the hash map from the smallest column to the largest.

BFS handles rows from top to bottom. Inside a row it goes from left to right, because left children enter the queue before right children, and the children of an earlier node enter before the children of a later node. A plain append therefore puts each column in the right order, and no row number is needed.

Step 5 needs no sort. Every edge changes the column by exactly 1, so the path from the root to a node in column $c$ passes through every column between 0 and $c$. The used columns form one unbroken range of integers.

**Why it is optimal:** The output holds all $n$ values, so any algorithm needs at least $n$ steps to write it. BFS takes $O(n)$ expected time, so its time cannot be improved beyond a constant factor. The word "expected" comes from the hash map. This argument covers time and says nothing about working memory.

**Complexity:** Here $n$ is the number of nodes, and $w$ is the largest number of nodes in one row.

| Function | Time | Extra space without the output |
|---|---|---|
| `vertical_order` | $O(n)$ expected | $O(w)$ for the queue |
| `vertical_order_by_value` | $O(n \log w)$ expected | $O(w)$ for one row and the next |
| `top_view` | $O(n)$ expected | $O(w)$ for the queue, plus one entry per column |

The hash map holds the output lists themselves, so I count it as output in the first two rows. The value $w$ can reach about $n/2$ in a full tree.

Both source examples agree with this method.

**Variants:**

1. **Ties by value:** `vertical_order_by_value` handles one row at a time and sorts that row by value before it appends. Nodes that share a row and a column then arrive in value order. The sort can change the order in which children are found, but the next row is sorted again, so this does no harm. The sort never mixes rows, so a small value in a low row stays below a large value in a high row.
2. **Top view:** `top_view` runs the same BFS and keeps only the first value that reaches each column. Overwriting the entry on each visit would give the bottom view, where a tie goes to the rightmost node.

**Follow-ups:**

1. **How many columns can the tree have, and do you need to sort them?** There are at most $n$ columns, and a chain that only goes left or only goes right reaches that number. No sort is needed, because the used columns have no gaps. I track the smallest and largest column and walk the range. Sorting the keys is also correct, and it costs $O(k \log k)$ for $k$ columns.
2. **What goes wrong with preorder?** Preorder finishes the left subtree first, so it can reach a low node before a higher node of the same column. Example 4 shows this, because preorder appends 5 before 3. The repair is to store the row with each value and then sort each column by row with a stable sort. Preorder already visits nodes of one row from left to right, so a stable sort keeps the ties correct. This costs $O(n \log n)$ time in the worst case. The recursion needs memory for the height of the tree, and it does not need a queue.
3. **Does it work on a chain of a million nodes?** Yes. The code uses a queue and no recursion, so Python's default recursion limit of 1000 does not matter. On a chain the queue holds one node at a time. A test runs a chain of 20,000 nodes.
4. **How does the code change if ties go by value?** I handle one row at a time and sort each row by value, as in Variant 1. Another way is to collect `(row, value)` pairs for each column and sort them at the end, which is shorter to write.
5. **What if the tree does not fit in memory?** I assume that the nodes are stored as records with child ids. I process one row at a time from disk, and I give each node its column and its position inside the row. Each job writes records of the form `(column, row, position, value)`. A distributed sort on the first three fields then gives the output order, and each column can be read as one block. A tree with many rows needs many passes, so a very deep tree would need a different plan.

**Pitfalls:**

- Ordering ties by value is wrong for the base problem. Example 3 catches this error, because 6 must come before 5.
- Appending in preorder without rows is wrong, and Example 4 catches it.
- Columns can be negative. In Python, a negative index into a plain list silently reads from the end, so a list needs an offset. A hash map avoids the problem.
- `if node.val` skips a node whose value is 0. The check must be on the node, with `is not None`.
- An empty tree must return early. Without that check, the code would try to read a missing root.
- `list.pop(0)` moves every remaining element, so the queue should be a `deque`.

**How to say it in the interview:**

1. "I will first confirm the tie rule. If two nodes share a row and a column, the one further to the left comes first, whatever its value is."
2. "The simple method records the column, row and path of every node and sorts them. It works, but the sort is not needed."
3. "BFS already visits rows from top to bottom and each row from left to right. If I carry the column number with each node, I can append each value to its column."
4. "Each edge moves the column by one, so the columns have no gaps. I track the smallest and largest column and avoid a sort."
5. "The time is linear, and the queue holds at most about one row and part of the next."
6. "I will trace the second example, where 0 and 1 share a position, and then run an empty tree and a chain that only goes left."
