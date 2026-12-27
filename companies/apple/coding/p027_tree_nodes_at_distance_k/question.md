# p027: All nodes at distance K in a binary tree

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level untagged, round onsite coding (round 3 of a six-round onsite), reported month Aug 2026, mentions 1, difficulty medium. Source: a reported Apple interview (Aug 2026).

## Problem

You receive the root of a binary tree, a reference to one node of that tree (the target), and an integer `K` that is zero or more. Every edge has length 1. The distance between two nodes is the number of edges on the path that joins them.

Return the values of all nodes whose distance from the target is exactly `K`. A path can go down to a child and it can also go up to a parent. The tree itself only stores the links `left` and `right`.

Two different nodes can hold the same value. They are still two different nodes, and each one counts on its own. The result can come in any order. Return an empty list when no node lies at that distance.

**Runnable form:** The input has four lines, which hold the length `n` of a level-order array, the array itself, the index of the target in that array, and `K`. The array uses null for a missing node. The target index points at a real node. The output lists the values in ascending order, so that it is the same on every run.

## Examples

The source gave no examples and no test cases. All examples below are mine.

They share one tree, given by the array `[5, 3, 8, 3, 6, null, 8]`:

```text
            5 (index 0)
          /             \
     3 (index 1)       8 (index 2)
      /      \                 \
3 (index 3)  6 (index 4)     8 (index 6)
```

| Target index | K | Output | Reason |
|---|---|---|---|
| 1 | 1 | `[3, 5, 6]` | These are its two children and its parent. |
| 1 | 2 | `[8]` | Only the node at index 2 is two edges away. |
| 1 | 0 | `[3]` | Only the target is at distance 0. The other 3 is a different node. |
| 1 | 4 | `[]` | The farthest node is three edges away. |
| 3 | 4 | `[8]` | The path runs through indices 3, 1, 0, 2 and 6. |

## Constraints

- The source gives $1 \le n \le 2000$, where `n` is the length of the array and includes the nulls.
- The source gives $0 \le K \le 2000$.
- Node values lie in $[-10^4, 10^4]$ and can repeat.
- The target is a real node of the tree.

## Variants

1. **Within K:** Return the values of all nodes at distance `K` or less. The target itself is included. This is `within_distance_k` in the code.
2. **No parent map:** Solve the base problem without storing a separate map from each node to its parent. This is `distance_k_low_memory` in the code. The reporting candidate explained this version aloud and did not code it.

## Follow-ups

1. What happens when `K` is larger than the height of the tree?
2. What should you store to remember the nodes that you have already seen?
3. What changes when the interviewer asks for all nodes at distance `K` or less?
4. Can you solve it without parent pointers or a parent map?

## Assumptions

- **Return type:** The tree functions return values in any order. One source page says to return nodes and the other says values, and I chose values. `distance_k_from_array` returns them in ascending order.
- **Duplicates in the output:** A value appears once for each node that holds it.
- **Distance zero:** `K = 0` returns only the value of the target.
- **Exact boundary:** The base problem includes only distance equal to `K`. The within-K variant includes both ends, 0 and `K`.
- **Array format:** The source does not say whether a missing node still reserves places for its children. I chose the compact form, where only real nodes take two child entries. For example, `[1, null, 2, 3]` makes 3 the left child of 2.
- **Array edges:** Missing entries at the end count as null. Extra nulls at the end are ignored. A real value that has no parent raises `ValueError`.
- **Invalid input:** An empty tree, an empty array, a null first entry, a negative `K`, a target outside the tree, and an index that is negative, too large or points at null all raise `ValueError`.
- **Target match:** The target is matched by reference. A separate node with an equal value does not count as the target.
- **Tree is read-only:** The functions do not change the tree, even for a short time.
- **Depth:** An array of 2000 entries can describe a chain of up to 1001 nodes, so the code must handle such a tree.
- **Text parsing:** The source does not show the separator inside the array line, so `distance_k_from_array` takes the four parts as Python values and does not parse text.
