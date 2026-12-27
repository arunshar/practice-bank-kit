# p050: Flatten a binary tree into a right-only chain

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** senior | **Round:** virtual onsite, round 3 of 5, coding only | **Difficulty:** untagged | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026). The report gives only the problem number, LeetCode 114, and no statement. The problem below follows the well-known form of that problem. The same round also held LeetCode 529 (see p051), so plan on about half of the round for this one.

## Problem

You get the root of a binary tree. Each node has a value `val` and two links, `left` and `right`. Change the links so that the same nodes form one chain.

- The chain starts at the root, and each node leads to the next one through `right`.
- The nodes appear in preorder. A node comes first, then its whole left subtree, then its whole right subtree.
- Every `left` link becomes `None`, and the last node also has `right` equal to `None`.
- You may not create nodes. The nodes of the tree become the nodes of the chain.
- An empty tree stays empty.

Write `flatten_tree(root)`. It changes the tree in place and returns `None`.

## Examples

The report shows no examples. Example 1 is the usual example for this problem, and the other five are mine. Trees are written in level order, and `null` marks a missing child.

| # | Tree | Values along `right` from the root |
|---|---|---|
| 1 | `1 2 5 3 4 null 6` | 1, 2, 3, 4, 5, 6 |
| 2 | empty | there is no chain |
| 3 | `0` | 0 |
| 4 | `1 2 null 3` | 1, 2, 3 |
| 5 | `1 2 6 3 5 null null null 4` | 1, 2, 3, 4, 5, 6 |
| 6 | `7 7 7` | root, left child, right child |

## Constraints

The report gives no limits. These are the usual ones for this problem.

- The tree has n nodes, with 0 <= n <= 2000.
- Each value is an integer from -100 to 100, and values may repeat.

This bank also asks the base function to work for a tree of any height, and the tests use up to 50,000 nodes.

## Variants

The report names no variant. Both variants below are mine.

1. **Recursive version:** Solve it with recursion. In this bank it is `flatten_tree_shallow`, which accepts trees of up to 500 levels and refuses taller ones before it changes any link.
2. **Fixed extra memory:** Solve it with a fixed number of local variables, whatever the size or height of the tree is. In this bank it is `flatten_tree_frugal`.

## Follow-ups

The report names no follow-up. All of these are mine.

1. Can you drop the memory that depends on the height?
2. What happens to a plain recursive version on a very tall tree?
3. How would you build the chain in inorder or in postorder?
4. Can the original tree be recovered from the chain?
5. What does a caller see if the change stops halfway, or if another thread reads the tree meanwhile?
6. What if the caller needs the preorder sequence but must keep the tree?

## Assumptions

1. **Order:** The report does not state it. I use preorder, as in the standard problem.
2. **Return value:** The functions return `None`. The caller already holds the root, which stays the first node.
3. **Node identity:** The chain holds the original node objects. Copying values between nodes does not count as a solution.
4. **Equal values:** They are allowed, and no two nodes are merged. The position in the tree decides the order, and the value plays no part.
5. **Existing chain:** A tree that already has only right links stays the same. A second call therefore changes nothing.
6. **Valid tree:** The functions trust that each node has one parent and that there is no cycle. They do not check it.
7. **Height limit:** A height of exactly 500 levels is accepted by the recursive version. A height of 501 raises `ValueError`, and the tree stays unchanged. A single node has height 1.
8. **Level order:** Missing nodes have no entries for children of their own, and missing entries at the end may be left out.
