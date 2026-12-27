# b071: Equalize root-to-leaf sums in an N-ary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported ByteDance interview (month not shown). Only a short summary card was available, and its last sentence is cut off. The card gives the task and a warm-up, but it gives no example, no limits and no follow-up. Its tags are tree, depth-first search and greedy. The function names, the examples and the edge-case rules on this page are mine.

## Problem

You receive the root of an N-ary tree, which means that a node can have any number of children. Each node holds an integer.

One operation picks any node and adds 1 to its value. You can use the operation as many times as you like, and you can pick the same node again.

The sum of a root-to-leaf path is the total of the node values on the way from the root down to one leaf. Find the smallest number of operations after which every root-to-leaf path has the same sum. Write `min_increments(root) -> int`.

Each node has the fields `val` and `children`, where `children` is a list of nodes. A leaf has an empty list.

The report also describes a warm-up that comes first. You receive an array of integers and return the element that appears most often. When several elements share the highest count, return the smallest of them. Write `most_frequent(nums) -> int`.

## Examples

The source shows no example, so all of these are mine. A tree is written as `value(child, child, ...)`, and a leaf is written as its value alone.

| tree | answer | what it shows |
|---|---|---|
| `1(2, 3, 5)` | `5` | the leaves 2 and 3 rise by 3 and 2 |
| `1(2(4, 5), 3)` | `5` | the path sums start at 7, 8 and 4, and all end at 8 |
| `0(1(1, 1, 1), 5)` | `3` | three paths are short by 3, and the answer is 3 and not 9 |
| `4(7(1))` | `0` | a chain has only one path |
| `-1(-5, -2(-4))` | `1` | the values are negative, and the sums start at -6 and -7 |
| `9` | `0` | a single node |
| empty tree | `0` | there is no path to fix |

These examples are for the warm-up:

| array | answer | what it shows |
|---|---|---|
| `[2, 9, 2]` | `2` | one clear winner |
| `[3, 1, 3, 1, 2]` | `1` | 1 and 3 tie, so the smaller one wins |
| `[-1, 4, -1, 4]` | `-1` | the tie rule also covers negative numbers |

## Constraints

- The source gives no limit on the number of nodes, on the depth, or on the size of the values.
- Practice for a tree with up to 100,000 nodes that may be one long chain. This limit is mine.

## Variants

1. **Warm-up (from the source):** `most_frequent(nums)`, as described in the Problem section. It belongs to the same round, so solve it too.
2. **Return the plan (mine):** Write `increment_plan(root) -> list[int]`. Entry `i` is the number of increments for the node at position `i` of the preorder walk (a node first, and then its children from left to right). The total must equal `min_increments(root)`. For `1(2(4, 5), 3)` the plan is `[0, 0, 1, 0, 4]`.
3. **Parent array input (mine):** The tree arrives as two lists. `parents[i]` is the index of the parent of node `i`, and the root has parent `-1`. Write `min_increments_from_parents(parents, values) -> int`. For the parents `[1, -1, 1, 2]` and the values `[-5, -1, -2, -4]` the answer is `1`.
4. **Steps up or down (mine):** One operation may add 1 or subtract 1. Write `min_steps_up_or_down(root) -> int`. The answer is `3` for `1(2, 3, 5)`, and it is `9` for `0(0, 0, 9)`. With increments only, the second tree needs `18`.

## Follow-ups

The source shows no follow-up. These are mine:

1. Prove that the smallest answer never needs a target above the largest original path sum.
2. What happens when the tree is 50,000 levels deep?
3. What changes when only the leaves can be raised?
4. What changes when one increment on node `v` costs `w(v)` instead of 1?
5. The value of a node changes often, and you must report the answer after each change. How do you avoid a full recomputation?

## Assumptions

- **Cut-off sentence:** I read the task in its standard form. Each operation raises one node by exactly 1, no operation lowers a value, and the answer is the number of operations.
- **Which nodes:** Any node can be raised, including the root and the leaves.
- **Empty tree:** The answer is 0 and the plan is `[]`. Empty `parents` and `values` lists also give 0.
- **Single path:** A tree with one leaf is already equal, so the answer is 0.
- **Leaf:** A leaf is a node with no children. A root without children is a leaf, and its path has one node.
- **Values:** Values are integers, and they can be negative or zero. Only the differences between path sums matter.
- **Input is not changed:** The functions report a number or a plan. They do not modify the tree.
- **Ties between plans:** Several plans can have the smallest total. The reference raises a child by the exact amount that its subtree lacks against the best sibling, so the increment sits as high as possible. The root is never raised. When siblings already tie, neither one is raised.
- **Bad tree:** A node that is reachable twice (a shared node or a cycle) raises `ValueError` in the iterative functions. The recursive whiteboard version does not check this.
- **Bad parent array:** `ValueError` is raised when the lists differ in length, when a parent index is not an integer, when it is below -1 or at least `n`, when there is not exactly one root, or when a cycle leaves nodes unreachable.
- **Empty warm-up array:** It has no most frequent element, so `most_frequent([])` raises `ValueError`.
- **Depth:** The named functions must not depend on Python's default recursion limit of 1000. `min_increments_recursive` in the reference is a short whiteboard form that does depend on it.
