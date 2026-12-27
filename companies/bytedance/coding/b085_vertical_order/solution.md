# b085 solution: Vertical order traversal of a binary tree

**Clarifying questions:**

1. How do I order two nodes that share both the row and the column? I assume left to right. A well-known sister problem sorts them by value, so this is the first thing to ask.
2. Does a higher node come before a lower one in the same column? I assume yes.
3. What should an empty tree return? I assume an empty list.
4. Should the result include the column numbers? I assume that it holds only the values, from the leftmost column to the rightmost one.
5. How deep can the tree be? The answer decides whether recursion is safe in Python.

**Brute force:** Walk the tree once to find the smallest and the largest column number. For each column in that range, walk the whole tree again in level order and keep only the nodes of that column. With $n$ nodes and $w$ columns this costs $O(n \cdot w)$ time. A chain of left children has $w = n$, so the worst case is $O(n^2)$.

**Optimal approach:** Walk the tree once in level order (breadth-first), and carry the column number of each node in the queue. Append each value to the list of its column.

The key insight is that the queue already produces the required order. It visits the rows from top to bottom, and it visits each row from left to right. The nodes of one column are therefore appended in exactly the order that the problem asks for, and no list needs sorting.

The column lists live in a dictionary, because column numbers can be negative. The code also tracks the smallest and the largest column number. Every column between them holds at least one node. The path from the root to an extreme node starts at column 0 and moves by one column per step, so it passes through each column on the way. The output loop can then count from the smallest number to the largest one.

This is the whiteboard version:

```python
from collections import deque

def vertical_order(root):
    if root is None:
        return []
    columns = {}
    low = high = 0
    queue = deque([(root, 0)])
    while queue:
        node, column = queue.popleft()
        columns.setdefault(column, []).append(node.val)
        low, high = min(low, column), max(high, column)
        if node.left:
            queue.append((node.left, column - 1))
        if node.right:
            queue.append((node.right, column + 1))
    return [columns[c] for c in range(low, high + 1)]
```

This is the trace for `[9,5,3,7,6,2,4]`:

| step | node | column | list of that column after the step |
|---|---|---|---|
| 1 | 9 | 0 | `[9]` |
| 2 | 5 | -1 | `[5]` |
| 3 | 3 | 1 | `[3]` |
| 4 | 7 | -2 | `[7]` |
| 5 | 6 | 0 | `[9,6]` |
| 6 | 2 | 0 | `[9,6,2]` |
| 7 | 4 | 2 | `[4]` |

The answer is `[[7],[5],[9,6,2],[3],[4]]`.

**Why it is optimal:** The output contains all $n$ values, so writing it takes $\Omega(n)$ time. The algorithm handles each node once with a constant number of queue and dictionary steps, and dictionary steps take $O(1)$ expected time. The expected total is $O(n)$, which matches the bound.

**Complexity:** Here $n$ is the number of nodes, $h$ is the number of levels, $w$ is the number of columns, and $b$ is the largest number of nodes in one row. The times count dictionary steps as $O(1)$ expected.

| Function | Time | Extra space besides the output |
|---|---|---|
| `vertical_order` | $O(n)$ | $O(b + w)$ |
| `vertical_order_by_value` | $O(n \log n)$ | $O(n)$ |
| `top_view`, `bottom_view` | $O(n)$ | $O(b + w)$ |
| `column_sums` | $O(n)$ | $O(h + w)$ |
| `vertical_order_dfs` | $O(n \log n)$ | $O(n)$ |
| `build_tree` | linear in the length of the list | $O(n)$ |

**Variants:**

1. **Ties by value:** Store `(row, value)` pairs in each column and sort each column. The tuple sort compares the row first, so the value matters only inside one cell. Sorting the whole column by value alone would be wrong.
2. **2A, top view:** Keep only the first value that arrives in each column. Level order reaches the highest node first, and it reaches the leftmost one first when two nodes share that cell.
3. **2B, bottom view:** Overwrite the stored value each time, so that the last arrival stays. This is the lowest node, and it is the rightmost one when two nodes share that cell.
4. **Column sums:** Addition does not depend on the order, so any walk works. The code uses a depth-first walk with a stack, which needs $O(h)$ space for the walk. A wide tree can make the queue of a breadth-first walk much larger than that.
5. **Depth-first version:** Store the row with each value, and visit the left subtree before the right one. Then sort each column by row with a stable sort. Follow-up 1 explains why this is correct.
6. **Input builder:** Keep a queue of nodes that still wait for children, and read two entries for each one. A missing node never enters the queue, so it has no entries for its own children.

**Follow-ups:**

1. **Why a plain depth-first walk is wrong:** It finishes the left subtree before it sees the right subtree. In `[1,2,3,null,4,null,null,null,5]`, node 5 is in row 3 and node 3 is in row 1, and both are in column 1. The walk reaches 5 first and gives `[5,3]`, but the answer is `[3,5]`. The repair is to store the row and sort each column by row. The sort must be stable and must look only at the row. A preorder walk meets the nodes of one row from left to right, and a stable sort keeps that order for nodes in the same cell.
2. **No sorting of column numbers:** The columns form one unbroken range, so tracking the minimum and the maximum is enough. Sorting the keys would cost $O(w \log w)$, which is $O(n \log n)$ for a chain. Another option is a double-ended queue of lists, which grows at the front or at the back when a new column appears.
3. **The cost of ties by value:** Sorting makes it $O(n \log n)$. No comparison sort can beat this in the worst case, and here is a proof sketch:
   - Take a full tree whose last row has $m = 2^d$ nodes, so $m > n/2$. The cell reached by $k$ right turns holds $\binom{d}{k}$ of them. The input values can be in any order inside each cell, so the algorithm must tell $\prod_k \binom{d}{k}!$ orders apart.
   - A comparison algorithm therefore needs at least $\sum_k \log_2 \binom{d}{k}!$ comparisons in the worst case. By Chebyshev's inequality, at least half of the $m$ nodes have $k$ between $d/4$ and $3d/4$ once $d \ge 8$.
   - Each of those cells holds at least $\binom{d}{\lceil d/4 \rceil} \ge 4^{d/4} = 2^{d/2}$ nodes. Because $\log_2 s! \ge s \log_2 s - 1.45\,s$, the sum is at least $\frac{m}{2} \cdot \frac{d}{2} - 1.45\,m$, which is $\Omega(n \log n)$.

   Integer values in a small range could use counting or radix sort, and that changes the model. In an interview, "I need to sort inside the cells, so it is $O(n \log n)$" is enough.
4. **A tree with 50,000 levels:** A recursive walk raises `RecursionError` in Python, whose default limit is 1000 frames. The code uses a queue or an explicit stack, so the depth only uses heap memory. The tests run a left chain and a zigzag chain of that depth.
5. **Only one column:** Run the same level-order walk and append a value only when its column matches. The extra space besides the output is then $O(b)$ for the queue, because the other columns are never stored. The time stays $O(n)$ in this version. If the requested column does not exist, return an empty list.

**Pitfalls:**

- Do not use a plain depth-first walk without row numbers, because lower nodes from the left subtree would come too early.
- Do not sort the `(row, value)` pairs in the base problem. That silently applies the rule of variant 1. For the depth-first version, sort by the row alone.
- Do not store the columns in a Python list and index it with the raw column number. Column -1 would read or change the last element without an error. Use a dictionary, or add an offset.
- Put the left child in the queue before the right child, because the order inside a cell depends on it. With an explicit stack, push the right child first.
- Handle the empty tree before the queue starts, because `None` has no `val`.
- Do not return the dictionary values in insertion order. The first column inserted is column 0, which is usually not the leftmost one.

**How to say it in the interview:**

1. "The root is in column 0, left is minus one, and right is plus one. For two nodes in the same row and column, do you want left to right, or sorted by value? I will take left to right."
2. "I could scan the tree once per column, but that is quadratic on a chain. One level-order walk is enough."
3. "Level order visits the rows from the top and each row from the left. If I append each value to its column, every list is already in the right order."
4. "The columns form an unbroken range, so I track the smallest and the largest number and do not sort the keys. The expected time is linear, and it cannot be lower because the output has every value."
5. "I will trace a tree where two nodes land in the same cell, and a tree where the left subtree reaches under the right one."
6. "If you want ties by value, I store the row with each value and sort each column. That makes it n log n."

**Check of the tests:** The source has no example to compare with, so the tests rely on a separate oracle. It labels each node with its path of L and R steps and sorts by column, row and path. It agreed with every function that walks a tree on 3,000 random trees of up to 40 nodes. Separate cases with known trees test `build_tree`.
