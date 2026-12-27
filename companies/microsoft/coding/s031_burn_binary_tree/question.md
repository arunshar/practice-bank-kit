# s031: Time for fire to spread through a binary tree with parent pointers

**Metadata:** kind coding, topic trees, tries and linked lists, roles Software Engineer (SDE), level untagged, round onsite coding (round 3, the second of three problems in one data structures and algorithms round), reported month Oct 2026, mentions 1, difficulty medium. Source: a reported Microsoft interview (Oct 2026). The problem corresponds to LeetCode 2385.

## Problem

You hold a reference to one node of a binary tree, called the target. Every node has the fields `val`, `left`, `right` and `parent`. The `parent` field of the root is `None`.

A fire starts at the target at time 0, and no other node burns at that moment. During each second, every burning node sets fire to all nodes that touch it, which are its parent, its left child and its right child. All of these steps happen at the same time.

Write `burn_time(target)`, which returns the number of seconds until every node of the tree is burning. The function receives the node object itself. It does not receive the root or a value to look up.

**Runnable form:** A test wrapper takes a level-order array `tree` and the value `target`. The array uses null for a missing child, and nulls at the end may be left out. Only real nodes own two child entries in the array. The wrapper builds the tree, sets the parent links, finds the target node and calls the function. In the code, the wrapper is `burn_time_from_values(values, target_value)`.

## Examples

The first example comes from the source. The others are mine.

| Array | Target | Output | Reason |
|---|---|---|---|
| `[1,5,3,null,4,10,6,9,2]` | 3 | 4 | The fire reaches 1, 10 and 6 at second 1, then 5, then 4, then 9 and 2. |
| `[7]` | 7 | 0 | The only node burns at time 0. |
| `[1,2,3,4,5]` | 1 | 2 | The fire starts at the root and reaches the leaves 4 and 5 last. |
| `[1,2,3,4,5]` | 4 | 3 | The fire starts at a leaf, and node 3 burns last. |
| `[1,2,null,3,null,4]` | 3 | 2 | The tree is a chain. Node 1 is two steps above the target. |

## Constraints

- The source gives 1 to 100000 nodes.
- The source gives unique node values from 1 to 100000.
- The tree is not empty, and the target is a node of the tree.

## Variants

1. **Standard form:** The nodes have no usable parent link. You receive the root and the value of the start node, and that value is in the tree. This is `burn_time_by_value(root, start_value)`. The source points to it as the public version of the problem.
2. **Small memory (my addition):** Solve the base problem with a fixed number of extra variables, and do not change the tree. This is `burn_time_small_memory(target)`.

## Follow-ups

The source has "follow-up variant" in its title, and it means the parent link setup of the base problem. No other follow-up was reported. The questions below are mine.

1. How does your solution change when the parent links are taken away?
2. Can you solve the base problem with constant extra memory?
3. What changes when the fire starts at several nodes at once?
4. How would you return the order in which the nodes burn, or the last nodes to burn?
5. What changes when each edge takes a different time to cross?
6. How would you answer the question for every possible target?

## Assumptions

- **Time zero:** The target burns at time 0, so a tree with one node gives 0.
- **Unit:** The answer counts seconds, which equals the number of edges on the longest path that starts at the target.
- **Node identity:** `burn_time` and `burn_time_small_memory` treat nodes as objects. They stay correct even if two nodes hold equal values.
- **Consistent links:** `child.parent` is the node that holds the child. I do not check for broken links or cycles.
- **Target is any node:** If the target is not the root, the fire still spreads upward. The answer covers the whole tree, not only the part below the target.
- **Missing target:** `burn_time(None)` and `burn_time_small_memory(None)` raise `ValueError`.
- **Standard form errors:** `burn_time_by_value` raises `ValueError` when the root is `None`, when no node holds the start value, or when more than one node holds it.
- **Array errors:** An empty array, a null first entry, a repeated value and a real value without a parent all raise `ValueError`. Extra nulls at the end are ignored. The value range is not checked.
- **Depth:** A tree of 100000 nodes can be one long chain, so the code must handle that depth.
- **Read only:** No function changes the tree.
