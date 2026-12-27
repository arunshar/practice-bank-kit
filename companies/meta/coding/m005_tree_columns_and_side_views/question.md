# m005: Binary tree vertical order and side views

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** medium | **Roles:** SWE, MLE, Infra Eng | **Level:** E5 in one report, not stated in the others | **Round:** phone screen, onsite coding (about 40 minutes) | **Reported month:** May 2026, Jul 2026 | **Mentions:** 7

**Source:** a reported Meta interview (May 2026 and Jul 2026). One report gives a full statement of part 1. A second source gives a short summary of both parts. The E5 report gives only the LeetCode number 199 for part 2, so its exact wording is not known.

## Problem

You are given the root of a binary tree whose nodes hold integers. The question has two parts, and interviewers often ask them together.

**Part 1, vertical order (LeetCode 314):** Give every node a column number. The root is in column 0. A left child is one column to the left of its parent, and a right child is one column to the right. Return one list of values per column, from the leftmost column to the rightmost.

- Inside a column, higher nodes come before lower nodes.
- Two nodes can share both a row and a column. They keep the left-to-right order that they have in their row.

**Part 2, right side view (LeetCode 199):** Imagine that you look at the tree from its right side. You see one node on each level, which is the last node of that level. Return the visible values from the top level to the bottom level.

**Input format:** The tree arrives as a level-order list, and `null` (`None` in Python) marks a missing child. A missing node has no entries for its own children.

**API to implement:**

```python
class TreeNode:            # given: val, left, right
def build_tree(values) -> TreeNode | None
def vertical_order(root) -> list[list[int]]
def right_side_view(root) -> list[int]
```

## Examples

These examples come from the source.

| Level-order input | Question | Output |
| --- | --- | --- |
| `[3,9,20,null,null,15,7]` | vertical order | `[[9],[3,15],[20],[7]]` |
| `[1,2,3,4,5,6,7]` | vertical order | `[[4],[2],[1,5,6],[3],[7]]` (columns -2 to 2) |
| `[1,2,3,4,5,6,7]` | right side view | `[1,3,7]` |

The examples below are mine.

| Level-order input | Question | Output |
| --- | --- | --- |
| `[]` | either part | `[]` |
| `[1,2,3,4]` | right side view | `[1,3,4]` |
| `[1,2,3,null,5,4]` | vertical order | `[[2],[1,5,4],[3]]` |

## Constraints

- The number of nodes $n$ satisfies $0 \le n \le 10^4$. This limit comes from the source.
- Values are integers. They can repeat and they can be negative. This rule is mine.
- The tree can be one long chain, so its height can equal $n$.

## Variants

1. **Values sorted inside a cell (LeetCode 987, from the source):** Nodes that share a row and a column come out in increasing order of value. Everything else stays the same. Implement `vertical_order_sorted_cells(root)`. For my example `[1,2,3,null,5,4]`, the answer is `[[2],[1,4,5],[3]]`.
2. **Left view and right view together (from the source):** Return both side views. Implement `left_and_right_views(root)`, which returns the pair `(left_view, right_view)`. For `[1,2,3,4,5,6,7]`, the answer is `([1,2,4], [1,3,7])`. The left half of that output is mine.

## Follow-ups

1. Produce the left view and the right view while you visit each node only once (from the source).
2. Solve the right side view a second way (from the source). Implement `right_side_view_second_method(root)`.
3. Solve the vertical order a second way, with a different way of visiting the nodes. This question is mine, and it is based on a report from a candidate who did not use the most common method. Implement `vertical_order_second_method(root)`.
4. What happens to each of your methods when the tree is a chain of $10^4$ nodes? This question is mine.
5. How would you return only the top view, which is the first node of each column? This question is mine.

## Assumptions

1. **Order inside a cell:** The base problem keeps left-to-right order and never compares values. Only variant 1 compares values. The interviewer must confirm which rule applies.
2. **Equal values inside a cell:** Variant 1 keeps every copy, so two nodes with value 5 give `5, 5`.
3. **Empty tree:** Both parts return `[]`, and the pair of views is `([], [])`.
4. **Column labels:** The output holds only the values. It does not include the column numbers.
5. **What "visible" means:** A level's visible node is its last existing node, even when that node belongs to a left subtree. The view ignores the drawn horizontal position.
6. **List format:** `[]` and `[null]` both mean an empty tree. Extra nulls at the end are accepted.
7. **Bad lists:** `build_tree` raises `ValueError` when a value has no parent, as in `[null,1]` or `[1,null,null,2]`. It also raises `ValueError` for an entry that is neither an integer nor null. A boolean counts as a bad entry.
8. **Well-formed nodes:** Every node has at most one parent and there are no cycles. The functions do not check this.
9. **No changes to the input:** The functions do not modify the tree.
10. **"Slight variations":** The E5 report says that its LeetCode questions were changed slightly, but it does not say how. This entry uses the standard form of part 2.
