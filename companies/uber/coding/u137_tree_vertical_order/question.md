# u137: Binary tree nodes listed column by column

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: SWE | level: not given | round: phone screen | reported month: Mar 2026 (last asked 2026-03-21) | mentions: 1 | difficulty: hard | listed frequency: single report

**Source:** a reported Uber interview (Mar 2026). The source gives a full statement, one example and the limits. It also describes a second tie rule and asks you to compare the two. This entry started from a related question in the Meta bank (m005), where the second tie rule is the main problem. The code, tests and text were rewritten for this page.

## Problem

You get the root of a binary tree whose nodes hold integers. Give every node a row and a column:

- The root is in row 0 and column 0.
- A left child is one row below its parent and one column to the left.
- A right child is one row below its parent and one column to the right.

Return one list of values per column, from the leftmost column to the rightmost. Inside a column, nodes in higher rows come first. When two nodes share both the row and the column, the smaller value comes first.

Implement `vertical_order(root)`. The class `TreeNode` has the fields `val`, `left` and `right`.

The examples write a tree as a list, level by level, and `null` marks a missing child. In Python it is `None`. A missing node has no entries for its own children. The helper `build_tree(values)` turns such a list into a tree.

## Examples

The first example comes from the source. The others are mine.

| Tree | Answer | Reason |
|---|---|---|
| `[3, 9, 20, null, null, 15, 7]` | `[[9], [3, 15], [20], [7]]` | 15 is a left child of a right child, so it is in column 0. |
| `[1, 2, 3, null, 5, 4]` | `[[2], [1, 4, 5], [3]]` | 5 and 4 share row 2 and column 0, and 5 is on the left. The value decides, so 4 comes first. |
| `[9, 8, 6, null, 7, 5]` | `[[8], [9, 5, 7], [6]]` | 9 is in a higher row, so it stays first although it is the largest value. |
| `[1]` | `[[1]]` | There is one node. |

## Constraints

These limits come from the source.

- The tree has 1 to 1000 nodes.
- `0 <= node.val <= 1000`

## Variants

1. **Left-to-right ties (source):** Two nodes in the same row and column keep the left-to-right order of their row, and values are never compared. Write `vertical_order_by_position(root)`. The tree `[1, 2, 3, null, 5, 4]` now gives `[[2], [1, 5, 4], [3]]`.

## Follow-ups

The first one comes from the source. The others are mine.

1. What can you drop from your solution when the tie rule of variant 1 applies?
2. Solve the base problem with a different method. The coding form is `vertical_order_second_method(root)`.
3. The tree is one long chain of 10,000 nodes. What happens to your code?
4. All values lie between 0 and 1000. Can you avoid sorting by comparison?
5. Return only the topmost node of each column. What changes?

## Assumptions

- **Equal values in one cell:** Every node is kept, so two nodes with the value 5 give `5, 5`.
- **Column numbers:** The output holds only the values. It does not show the column numbers.
- **Empty tree:** The source always has at least one node. This bank also accepts an empty tree and returns `[]`.
- **Values:** The functions also work for negative and larger integers. They do not check the limits above.
- **Input lists:** `build_tree` returns an empty tree for `[]` and `[null]`, and it accepts extra `null` entries at the end. It raises `ValueError` when a value has no parent, as in `[1, null, null, 2]`, and when an entry is neither an integer nor `null`. A Boolean counts as a bad entry.
- **Shape of the tree:** Every node has at most one parent, and there are no cycles. The functions do not check this.
- **Side effects:** No function changes the tree.
