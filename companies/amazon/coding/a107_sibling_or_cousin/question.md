# a107: Classify two tree nodes as sibling, cousin or other

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** coding, 60 minutes | **Reported:** month not stated | **Mentions:** 1 | **Difficulty:** easy

**Source:** a reported Amazon interview (month not stated). Only a one-sentence summary was available. It gives the arbitrary tree, the two nodes and the three possible answers. The definitions, interface, examples, variants and follow-ups below are this bank's additions.

## Problem

You receive a tree and two nodes that belong to it. A node may have any number of children. Report how the two nodes are related by returning one of three strings:

- `"sibling"` means that they are different nodes with the same parent.
- `"cousin"` means that they have the same depth but different parents.
- `"other"` covers every remaining case.

The depth of a node is the number of links between it and the root.

```python
from __future__ import annotations
from dataclasses import dataclass

@dataclass(eq=False)
class TreeNode:
    value: object
    children: list[TreeNode]

def classify_nodes(root, first, second) -> str: ...
```

## Examples

The source shows no examples. These are mine, and they all use one tree.

```text
            1
         /  |  \
        2   3   4
       / \  |
      5   6 7
      |   | |
      8   9 10
```

| first | second | answer | reason |
|---|---|---|---|
| 5 | 6 | sibling | Both are children of 2. |
| 6 | 7 | cousin | Both have depth 2, and their parents are 2 and 3. |
| 8 | 9 | cousin | Both have depth 3, and their parents are 5 and 6. |
| 8 | 10 | cousin | Both have depth 3, although their closest shared ancestor is the root. |
| 3 | 5 | other | Their depths are 1 and 2. |
| 2 | 5 | other | One is the parent of the other. |
| 5 | 5 | other | They are the same node. |

## Constraints

The source gives no limits. This bank uses these:

- The tree has at least one node and is not empty.
- A node has no link to its parent.
- The tree can be tens of thousands of levels deep.
- Two different nodes may hold the same value.

## Variants

The source shows no variants. These two are mine.

1. **First cousins only:** The answer is `"cousin"` only when the two parents are siblings. In the example, 8 and 10 become `"other"`. Write `classify_first_cousins(root, first, second)`.
2. **Parent list:** Nodes are the labels `0` to `n - 1`, and `parents[i]` is the parent of node `i`. The root has the parent `None`. Write `classify_from_parents(parents, first, second)`.

## Follow-ups

The source shows no follow-ups. These four are mine.

1. How distant are the cousins? Return 0 for siblings, 1 for first cousins, 2 for second cousins, and so on. Return `None` if the depths differ or the nodes are the same. Write `cousin_degree(root, first, second)`.
2. The tree is fixed and many pairs arrive. Write `classify_many(root, pairs)`.
3. Would you use BFS or DFS here, and does the choice matter?
4. The interviewer gives you two values and not two nodes. What changes?

## Assumptions

- **Meaning of cousin:** Cousins have the same depth and different parents, at any distance. This is the usual meaning in coding problems, but the source does not confirm it. Variant 1 covers the family meaning.
- **Same node twice:** The answer is `"other"`, because a node is not its own sibling.
- **Root:** The root has no parent, so its answer with any node is `"other"`.
- **Identity:** Two nodes are the same only when they are the same object. Equal values do not matter.
- **Missing node:** A node outside the tree under `root` raises `ValueError`. So does `None` or any object that is not a `TreeNode`.
- **Valid tree:** Every node under `root` is reached by one path. The `TreeNode` functions trust this and do not check it.
- **Order:** Swapping the two nodes does not change the answer.
- **Parent list labels:** A label is an integer from 0 to `n - 1`. A negative label, a label of `n` or more, a boolean or any other type raises `ValueError`. The value -1 does not mark a root.
- **Parent list shape:** A cycle above either node raises `ValueError`, and so do two nodes that lead up to different roots. Faults elsewhere in the list are not reported.
- **No pairs:** `classify_many` returns an empty list.
