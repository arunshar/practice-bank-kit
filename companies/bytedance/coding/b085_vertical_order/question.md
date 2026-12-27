# b085: Vertical order traversal of a binary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** Oct 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (Oct 2026). Only one row of a trend table for the fourth quarter of 2026 was available, and it counts 1 mention. It gives the title and matches the task to LeetCode 314, but it shows no rules, limits or examples. The rest of this page follows the standard form of that problem, and the Assumptions section settles each open point.

## Problem

You receive the root of a binary tree. Give every node a column number. The root is in column 0. A left child is one column to the left of its parent, and a right child is one column to the right.

Return the node values grouped by column, from the leftmost column to the rightmost one. Inside a column, use this order:

1. A node in a higher row comes before a node in a lower row.
2. When two nodes share both the row and the column, the one that is farther left in the tree comes first.

Write `vertical_order(root) -> list[list[int]]`. Each node has the fields `val`, `left` and `right`, and a missing child is `None`.

## Examples

The source shows no example, so all of these are mine. A tree is written in level order, and `null` marks a missing child. A missing node has no entries for its own children.

| tree | result | what it covers |
|---|---|---|
| `[6,2,9,null,null,4,8]` | `[[2],[6,4],[9],[8]]` | a small tree with four columns |
| `[9,5,3,7,6,2,4]` | `[[7],[5],[9,6,2],[3],[4]]` | 6 and 2 share a row and a column, and 6 is farther left |
| `[1,2,3,null,4,null,null,null,5]` | `[[2],[1,4],[3,5]]` | 5 is in the left subtree, but it is lower than 3 |
| `[1,2,null,3]` | `[[3],[2],[1]]` | every node is a left child |
| `[7,7,7,null,7]` | `[[7],[7,7],[7]]` | equal values stay separate |
| `[5]` | `[[5]]` | one node |
| `[]` | `[]` | an empty tree |

## Constraints

- The source gives no limits.
- Values are integers. They can be negative, and they can repeat.
- The tree can be deep. The tests include trees with 50,000 levels.

## Variants

The source shows no variant. All of these are mine.

1. **Ties by value:** When nodes share both the row and the column, list them by increasing value. The rest of the order stays the same. Write `vertical_order_by_value(root) -> list[list[int]]`.
2. **Views from above and below:** Return one value per column, from left to right.
   - **2A:** `top_view(root) -> list[int]` returns the first value of each column in the base order.
   - **2B:** `bottom_view(root) -> list[int]` returns the last value of each column in the base order.
3. **Column sums:** Return the sum of each column. Write `column_sums(root) -> list[int]`.
4. **Depth-first version:** The interviewer asks for the base answer from a depth-first walk. Write `vertical_order_dfs(root) -> list[list[int]]`.
5. **Input builder:** Some rounds start from a blank file. Write `build_tree(values)`, which turns a level-order list with `None` for missing children into a tree. The blank `exercise.py` already contains it, because the tests use it to build inputs. Delete its body first when you want to practice it.

These results are for the tree `[9,5,3,7,6,2,4]`:

| function | result |
|---|---|
| `vertical_order_by_value` | `[[7],[5],[9,2,6],[3],[4]]` |
| `top_view` | `[7,5,9,3,4]` |
| `bottom_view` | `[7,5,2,3,4]` |
| `column_sums` | `[7,5,17,3,4]` |

## Follow-ups

The source shows no follow-up. All of these are mine.

1. Why does a plain depth-first walk give a wrong order, and how can you repair it?
2. Can you avoid sorting the column numbers?
3. What does the rule in variant 1 do to the running time?
4. What happens when the tree is 50,000 levels deep?
5. The caller wants only one column. How much memory can you save?

## Assumptions

- **Problem form:** The report names only the standard problem, and the source lists the keywords tree and BFS. I use the standard rules and invent no twist. Ask the interviewer whether there is one.
- **Same row and column:** The node that is farther left in the tree comes first, whatever its value is. This means that its root-to-node path turns left where the two paths first differ. Variant 1 replaces this rule with increasing value.
- **Same column, different rows:** The higher row always comes first, even when the lower node is farther left in the tree.
- **Ties in the views:** Two nodes can share the top cell or the bottom cell of a column. The top view takes the leftmost node, and the bottom view takes the rightmost node.
- **Column sums:** A column whose values add up to 0 still appears in the result.
- **Empty tree:** Every function that takes a root returns `[]` for an empty tree.
- **Output:** The result holds values and no column numbers. The first list is the leftmost column, which can have a negative number.
- **Input:** The input is a real tree with no cycles and no shared nodes. The functions do not check this, and they do not change the tree.
- **Depth:** The functions must not depend on Python's default recursion limit of 1000.
- **Builder input:** Trailing `None` entries are fine. A value that has no parent raises `ValueError`.
