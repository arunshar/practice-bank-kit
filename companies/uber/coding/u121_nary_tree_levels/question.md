# u121: Levels of an N-ary tree from a list with separators

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: SWE | level: untagged | round: phone screen | reported month: Feb 2026 (last asked 12 Feb 2026) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Feb 2026). A full question page was available, and it lists no related reports. The answer began as a copy of the google bank's level-order entry (g025), and it was rewritten for this input format.

## Problem

In an N-ary tree, a node may have any number of children, and their order matters. You get such a tree as one list of integers.

- The first number is the value of the root.
- The number `-1` is a separator. It never stands for a node, because node values are at least 0.
- After the root comes a separator, and after it come groups of numbers with one separator between two groups.
- Number the nodes in the order in which they appear in the list, so the root is the first node. The first group holds the children of the first node, the second group holds the children of the second node, and so on.
- When a node has no children, its group is empty.

Return the values of the tree level by level. The first inner list holds the root, the next one holds its children from left to right, and so on.

Write `level_order(serialized) -> list[list[int]]`. An empty list gives `[]`.

## Examples

The first example comes from the source. The others are mine.

| # | `serialized` | Result |
|---|---|---|
| 1 | `[1,-1,3,2,4,-1,5,6]` | `[[1],[3,2,4],[5,6]]` |
| 2 | `[1,-1,3,2,4,-1,-1,-1,5,6]` | `[[1],[3,2,4],[5,6]]` |
| 3 | `[7]` | `[[7]]` |
| 4 | `[]` | `[]` |
| 5 | `[1,-1,2,3,-1,4,-1,5,-1,6]` | `[[1],[2,3],[4,5],[6]]` |
| 6 | `[0,-1,0,0,-1,-1,0]` | `[[0],[0,0],[0]]` |

In example 1, the nodes 5 and 6 are children of 3. In example 2, they are children of 4, and the groups of 3 and 2 are empty. The levels are the same, but the trees differ.

```text
   example 1              example 2

       1                      1
     / | \                  / | \
    3  2  4                3  2  4
   / \                          / \
  5   6                        5   6
```

## Constraints

These come from the source.

- `0 <= len(serialized) <= 10^4`
- Node values are integers of at least 0, and `-1` is only a separator.

## Variants

1. **Node objects (from the source):** You get the root of a tree of `Node(val, children)` objects. Write `level_order_nodes(root)`, which returns the same levels and returns `[]` when `root` is `None`.
2. **List to tree (mine):** Write `build_tree(serialized)`, which returns the root `Node`, or `None` for an empty list.
3. **Tree to list (mine):** Write `serialize_tree(root)`, which returns the list for a tree and leaves out the empty groups at the end. The tree of example 1 gives the list of example 1.

## Follow-ups

The first one comes from the source. The others are mine.

1. How are empty groups at the end represented, and what does your code do with each form?
2. How much memory does your solution need beyond the output?
3. Can a reader of this format notice that the list was cut short?
4. What would you change when node values may be negative?
5. How would you return the levels from the deepest one up, or in alternating directions?

## Assumptions

- **Empty groups at the end:** The source tells you to ask about them. Here they may be present, partly present or left out. `[1]`, `[1,-1]`, `[1,-1,2]` and `[1,-1,2,-1]` are all valid.
- **Repeated values:** They are allowed. Only the position in the list identifies a node.
- **Bad lists:** `ValueError` is raised when the list starts with a separator, when the root is not followed by a separator, when there are more groups than nodes, or when an entry is not an integer of at least `-1`. Booleans are not accepted.
- **Bad nodes:** `serialize_tree` raises `ValueError` when a value is not an integer of at least 0. The functions that take nodes do not check anything else, so the caller guarantees a real tree with no `None` among the children.
- **Length:** The code does not enforce the limit of $10^4$.
- **Input:** No function changes its input.
