# u137: Solution

**Clarifying questions:**

1. What decides the order of two nodes in the same row and column? The source says the smaller value. A common simpler version keeps the left-to-right order, so I ask this first.
2. Is the tie rule only for the same row and column? Yes. A higher node stays first, even with a larger value.
3. Can values repeat? I assume yes, and I keep every node.
4. How deep can the tree be? A chain of 1,000 nodes is close to Python's default recursion limit, so I use loops.

**Brute force:** Compute the row and column of every node. Then, for every pair of a column and a row, scan all nodes, keep those in that cell and sort them by value. With $w$ columns, $h$ rows and $n$ nodes, the scans cost $O(nwh)$. In a tree that is one chain to the left, $w$ and $h$ both equal $n$, so this reaches $O(n^3)$.

**Optimal approach:** The required order is exactly the order of the triple (column, row, value).

1. Walk the tree in any order and carry the column and the row. A left child gets `column - 1` and `row + 1`. A right child gets `column + 1` and `row + 1`.
2. Store one triple per node.
3. Sort the triples. The column is compared first, then the row, and the value only when both are equal.
4. Read the sorted triples and start a new list whenever the column changes.

For the tree `[1, 2, 3, null, 5, 4]` the sorted triples are as follows:

| Column | Row | Value |
|---|---|---|
| -1 | 1 | 2 |
| 0 | 0 | 1 |
| 0 | 2 | 4 |
| 0 | 2 | 5 |
| 1 | 1 | 3 |

Grouping by column gives `[[2], [1, 4, 5], [3]]`.

**Why it is optimal:** The output holds all $n$ values, so every method needs $\Omega(n)$ time. A method that only compares values needs more than that on some trees.

- Take a tree in which every level is full. The last level $d$ has $2^d$ nodes, and its cells have sizes $\binom{d}{k}$.
- By Chebyshev's inequality, at least three quarters of these nodes lie in cells with $|k - d/2| \le \sqrt{d}$. For $d \ge 16$, each of these cells holds at least $2^{d/4}$ nodes.
- Putting a cell of size $s$ in order needs $\Omega(s \log s)$ comparisons, and one cell says nothing about another. The total is $\Omega(2^d \cdot d) = \Omega(n \log n)$.

Follow-up 4 uses the small value range, so this bound does not apply there.

**Complexity:** Let $w$ be the largest number of nodes in one row, $c$ the number of columns, and $m$ the largest number of nodes in one cell.

| Function | Time | Extra space besides the output |
|---|---|---|
| `vertical_order` | $O(n \log n)$ | $O(n)$ |
| `vertical_order_second_method` | $O(n + n \log m)$ expected | $O(w + c)$ |
| `vertical_order_by_position` | $O(n)$ expected | $O(w + c)$ |
| `build_tree` | $O(q)$ for a list of length $q$ | $O(w)$ besides the tree |

The word "expected" comes from the dictionary that is keyed by column.

**Variants:**

1. **Left-to-right ties:** Breadth-first search already visits the nodes row by row, and from left to right inside each row. So I append each value to the list of its column when I visit it, and no sort is needed. The left child must enter the queue before the right child. Each edge moves by one column, so there are no gaps, and I can list the columns from the smallest number to the largest.

**Follow-ups:**

1. **What can be dropped:** Under the left-to-right rule I drop the row numbers, the triples and the sort. The queue order replaces all three. The time falls from $O(n \log n)$ to $O(n)$ expected. A depth-first walk with plain appends would be wrong, because it can reach a low node in the left part before a high node in the right part.
2. **A different method:** Process the tree one row at a time. Inside a row, collect the values per column, sort each small group, and append it to its column. Rows come in order, so only values in the same cell are ever compared. This costs $O(n + n \log m)$, which is better than the full sort when the cells are small. The version with triples is shorter, so I would write it first in a phone screen.
3. **A long chain:** All functions use loops and keep their own stack or queue, so depth is not a problem. A recursive walk would pass Python's default limit of 1,000 calls and raise `RecursionError`. The tests run three chains of 10,000 nodes.
4. **Values from 0 to 1000:** Use a counting sort on the values. First place all nodes in order of value with 1,001 buckets. Then place them in order of row with one bucket per row, and last in order of column with one bucket per column. Each pass is stable, so earlier orders survive inside ties. The total time is $O(n + 1001)$ in the worst case. With only 1,000 nodes, this is not worth the extra code.
5. **Topmost node of each column:** Take the first value of each column. With variant 1, store a value only when its column is new. Two nodes can share the top cell of a column, so ask which tie rule applies there.

**Pitfalls:**

- Sorting a whole column by value is wrong. In `[9, 8, 6, null, 7, 5]`, column 0 must be `[9, 5, 7]`.
- Breadth-first order alone does not solve the base problem, because it puts 5 before 4 in the second example.
- Sorting by column alone is stable in Python, so it keeps the order of the walk. That order follows the rows only in a breadth-first walk.
- Comparing tuples that contain the node itself fails on ties, because `TreeNode` has no order. Store the value.
- Negative column numbers must not be used as list indexes. In Python, index -1 silently reads the last item.
- Test `if node.left`, and never test a value for truth, because 0 is a valid value.

**How to say it in the interview:**

1. "The root is at row 0 and column 0. Each step down adds one row and moves one column left or right."
2. "First I want to confirm the tie rule. For the same row and column, the smaller value comes first."
3. "So the answer is all nodes sorted by column, then row, then value. I collect one triple per node, sort them and group by column."
4. "This takes n log n time and linear space."
5. "My key test is a shared cell whose left node holds the larger value. I also test that a high node with a large value stays first."
6. "With left-to-right ties I can drop the sort. Breadth-first search visits the nodes in the right order, so I append each value to its column in linear time."
