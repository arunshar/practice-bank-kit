# p028: BST to sorted circular doubly linked list in place

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, round 2 of 6 | **Difficulty:** medium | **Reported:** Aug 2026 (the report places the interviews between Apr and Jun 2026) | **Mentions:** 1

**Source:** a reported Apple interview (Aug 2026). A question page and one onsite report both give a full statement. Neither gives an example or a test case.

## Problem

You get the root of a binary search tree. Each node has a value `val` and two links, `left` and `right`. Rearrange the links so that the same nodes form a sorted ring, which is a circular doubly linked list.

- After the change, `left` leads to the previous node and `right` leads to the next node in sorted order.
- Call the node with the minimum value the head, and call the node with the maximum value the tail.
- The ring is closed in both directions. `head.left` is the tail, and `tail.right` is the head.
- You may not create nodes. The nodes of the tree become the nodes of the ring.
- An empty tree gives `None`.

Write `tree_to_circular_list(root)`, which returns the head.

## Examples

The source shows no examples. All five examples below are mine. Trees are written in level order, and `null` marks a missing child.

| # | Tree | Following `right` from the head | `head.left` |
|---|---|---|---|
| 1 | `4 2 5 1 3` | 1, 2, 3, 4, 5, then 1 again | 5 |
| 2 | empty | the result is `None` | none |
| 3 | `7` | 7, then 7 again | 7 |
| 4 | `10 -5 null null 0 -2 3` | -5, -2, 0, 3, 10, then -5 again | 10 |
| 5 | `5 5 5` | left child, root, right child, then the left child again | right child |

## Constraints

- The level-order array has n entries, with 0 <= n <= 2000. The entries for missing nodes count toward n.
- The input is a valid binary search tree.
- The source gives no range for the values.

## Variants

1. **Recursive version (source):** Solve it with recursion. In this bank it is `tree_to_circular_list_shallow`, which accepts trees of up to 500 levels.
2. **Iterative version (source):** Solve it without recursion, using a stack that you manage yourself. In this bank it is the base function `tree_to_circular_list`, which must work at any height.
3. **Program version (source):** The first input line holds n, and the second holds the level-order entries with `null` for missing nodes. Start at the smallest node, follow `right` for m steps, and print each value, where m is the number of real nodes. In this bank it is `run_program`, with the helpers `build_tree` and `ring_values`.
4. **Fixed extra memory (mine):** Do the conversion with a fixed number of local variables, whatever the height is. In this bank it is `tree_to_circular_list_frugal`.

## Follow-ups

1. What happens when the tree is empty? (source)
2. Can you do it iteratively? A sketch was enough in the reported round. (source)
3. Can you drop the memory that depends on the height? (mine)
4. What does a caller see if the conversion fails halfway, or if another part of the program still holds the old root? (mine)
5. What changes if the tree may hold equal values? (mine)

**Round context:** The candidate felt that this round was close to round 1. Both rounds tested pointer work and edge cases.

## Assumptions

1. **Level-order format:** The source does not say whether missing nodes have entries for their own children. I assume that they do not. Each real node has one entry for its left child and one for its right child.
2. **End of the array:** Missing children at the end may be left out. An entry with no parent raises `ValueError`, even when that entry is `null`.
3. **Empty tree in the program:** Both n = 0 and a single `null` mean an empty tree, and the output is an empty line.
4. **Equal values:** The source does not mention them. I allow an equal value on either side, and the ring keeps the left-to-right order of the tree. No two nodes are merged.
5. **One node:** Its `left` and `right` both lead to the node itself.
6. **Validity:** The conversion functions trust that the input is a search tree. The program raises `ValueError` when the resulting values are not in order.
7. **Program input:** Whitespace separates the entries, and blank lines are ignored. An entry is `null` or an optional minus sign followed by ASCII digits. A wrong count, an n outside 0 to 2000 or a malformed entry raises `ValueError`.
8. **Height limit of variant 1:** Height counts nodes from the root to the deepest leaf. A height of 500 is accepted. A height of 501 raises `ValueError`, and the tree stays unchanged.
