# m038: Sum of root-to-leaf numbers

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty medium | roles SWE | level not stated | round onsite coding | reported Aug 2026 | mentions 1

**Source:** a reported Meta interview (Aug 2026). Only a short summary with a few notes was available. It gives the task, one two-part follow-up and three cases to trace by hand. It shows no examples, no limits and no function signature. It identifies the task as LeetCode 129.

## Problem

You receive the root of a binary tree. Every node stores one decimal digit, from 0 to 9. Start at the root and walk down to a leaf, and write the digits side by side as you pass them. The result is one decimal number for that leaf. Each leaf of the tree gives one such number. Return the sum of the numbers over all leaves.

A leaf is a node with no children. A node with exactly one child is not a leaf, so no number ends there.

Write `sum_root_to_leaf(root)`. A node has the fields `val`, `left` and `right`, and a missing child is `None`. This function must also work on a very deep tree.

## Examples

The source shows no examples, so all of these are mine. The last three rows cover the cases that the source advises tracing: a single node, a skewed tree and zero digits. Trees are written level by level.

| Tree | Numbers | Result |
|---|---|---|
| `[3, 1, 6]` | 31, 36 | 67 |
| `[2, 7, 4, null, 5, 8, 1]` | 275, 248, 241 | 764 |
| `[7]` | 7 | 7 |
| `[5, null, 2, null, 9]` | 529 | 529 |
| `[0, 4, 0, null, null, 0, 6]` | 04, 000, 006 | 10 |

## Constraints

The source gives no limits, so I chose these:

- The tree has 0 to $10^5$ nodes, and each value is an integer from 0 to 9.
- The height is not limited, so the tree may be one long chain.
- The result is exact. It can have as many digits as the tree has levels, or a few more.

## Variants

1. **Recursive version (from the source):** Write `sum_root_to_leaf_recursive(root)` with the same result. It only has to handle trees of moderate height, up to about 500 levels in the tests. The source asks you to compare it with an iterative version, which can be your `sum_root_to_leaf`.
2. **Sum modulo m (mine):** Write `sum_root_to_leaf_mod(root, modulus)`. It returns the sum modulo a positive integer, and no intermediate number may grow with the height of the tree.
3. **Constant extra space (mine):** Write `sum_root_to_leaf_constant_space(root)`. It may hold only a fixed number of extra node references. It may change links while it runs, but the tree must be back in its original form when the function returns or raises.

## Follow-ups

This one comes from the source:

1. How do the recursive and iterative versions compare, and what goes wrong with recursion when the tree is very deep?

These are mine:

2. How much memory can the iterative version need, and which tree shape causes it?
3. When does the answer stop fitting in a 32-bit or 64-bit integer?
4. Is the running time still linear when the tree is a chain of $10^5$ nodes?
5. What changes if each node can have any number of children?
6. What changes if a node can hold a number with several digits, such as 12?

## Assumptions

- **Empty tree:** The source does not cover it. I return 0, because there are no leaves and so no numbers to add.
- **Leading zeros:** They are allowed and do not change the value. The path 0, 0, 6 gives 6.
- **Zero-valued nodes:** A node with the value 0 is a real node. Only `None` means that a child is missing.
- **One child:** A node with one child does not end a number.
- **Repeated numbers:** Two leaves that spell the same number both count.
- **Invalid values:** Any value that is not an `int` from 0 to 9 raises `ValueError`. This includes negative numbers, 10, strings such as `"3"`, and `True`.
- **Modulus:** It must be an `int` of at least 1. Anything else raises `ValueError`, even for an empty tree. A modulus of 1 gives 0.
- **Number size:** The result is a Python integer of any size.
- **Shape:** The input is a proper tree. No node has two parents and there is no cycle, and the code does not check this.
- **Side effects:** Only the constant-space variant may change links, and it restores them.
