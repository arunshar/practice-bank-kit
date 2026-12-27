# f014: Boundary of a binary tree, as a list and as a sum

**Metadata:** kind coding. Topic trees, tries and linked lists. Roles: SWE. Level: mid-level for the sum variant, untagged for the list version. Round: phone screen and onsite coding, 60 minutes. Reported month: October 2026. Mentions: 2 in the May 2026 guide and 1 in the November 2026 guide. Difficulty: medium. Frequency: low.

**Source:** a reported Snowflake interview (Oct 2026). The full problem page was available, except for one collapsed panel about the approach.

## Problem

You receive the root node of a binary tree. Walk around the outside of the tree counter-clockwise, starting at the root, and return the values that you meet as a list.

The outside has four parts, and the answer lists them in this order:

1. The root comes first.
2. The left edge comes next, from top to bottom. Leaves on this edge are left out of this part.
3. All leaves of the tree follow, from left to right. A leaf is a node with no children.
4. The right edge comes last, from bottom to top. Leaves on this edge are left out of this part.

When the root has no children, the answer holds only the root.

Implement `boundary_values(root)`. Each node has the fields `val`, `left` and `right`.

## Examples

Trees are written level by level. A `null` marks a missing child, and a missing child gets no entries for its own children.

These two examples come from the source:

| Tree | Result |
|---|---|
| `[1,null,2,3,4]` | `[1,3,4,2]` |
| `[1,2,3,4,5,6,null,null,null,7,8,9,10]` | `[1,2,4,7,8,9,10,6,3]` |

These examples are mine:

| Tree | Result |
|---|---|
| `[5]` | `[5]` |
| `[1,2,null,3]` | `[1,2,3]` |
| `[1,null,2,null,3]` | `[1,3,2]` |
| `[7,7,7]` | `[7,7,7]` |

## Constraints

- The tree has between 1 and $10^4$ nodes.
- Each value is an integer between -1000 and 1000.
- The source does not say how an edge continues when its outer child is missing. Ask about it, or work it out from the second example.
- Values may repeat, because the source does not promise that they are distinct.

## Variants

1. **Boundary sum (from the source, mid-level phone screen):** Return one number, which is the total of the values on the left edge, the right edge and the leaves. The ordered list is not needed. The source tells you to ask whether the root counts, and how to count a node that belongs to two parts. Implement `boundary_sum(root, include_root=True)`. By my own arithmetic, the two source trees give 10 and 50 with the root, and 9 and 49 without it.
2. **Perfect tree in an array (my reading of a short keyword):** The May 2026 guide describes this question only with the keywords "full balanced tree" and "sides and leaves". I read that as a tree where every level is full. Here the tree arrives as a level-order array without `null`, and you return the boundary sum. Implement `boundary_sum_perfect(values, include_root=True)`. For `[1,2,3,4,5,6,7]` every node is on the boundary, so the sum is 28. This example is mine.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added for practice:

1. What happens on a tree that is one chain of $10^4$ nodes?
2. Can you build the list in a single walk over the tree?
3. How would you return the boundary clockwise?
4. How would you extend the answer to nodes with any number of children?
5. Is the left edge the same as the first node on each level?

## Assumptions

- **Left edge:** It starts at the left child of the root. From each node it goes to the left child when there is one, and otherwise to the right child. It ends at a leaf. When the root has no left child, the left edge is empty.
- **Right edge:** It mirrors the left edge. It starts at the right child of the root and prefers the right child. When the root has no right child, the right edge is empty. Both source examples agree with these two rules.
- **Root:** The root is its own part. It is never listed again as a leaf or as an edge node.
- **Two parts at once:** A leaf at the end of an edge counts only as a leaf. Every node counts at most once, and two different nodes with equal values count separately.
- **Root in the sum:** The root counts by default. With `include_root=False` it never counts, so a lone root gives 0 even though it is also a leaf.
- **Empty tree:** The constraints rule it out. The functions still accept it and return `[]` or `0`.
- **Input shape:** The nodes form a real tree, with no cycles and no shared children. The code does not check this.
- **Perfect-tree array:** Its length must be $2^k - 1$ for some $k \ge 0$. Any other length raises `ValueError`. An empty array gives 0.
