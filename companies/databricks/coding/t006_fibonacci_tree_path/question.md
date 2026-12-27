# t006: Path between two labeled nodes in a Fibonacci tree

- **Kind:** coding
- **Topic:** trees, tries and linked lists
- **Roles:** SWE
- **Level:** untagged
- **Round:** phone screen and onsite coding, 55 minutes, medium
- **Reported month:** Oct 2026
- **Mentions:** 8 (listing count)
- **Source:** a reported Databricks interview (Oct 2026). The full question page was available.

## Problem

A Fibonacci tree is a binary tree whose shape depends only on its order.

- The tree of order 0 is empty.
- The tree of order 1 is a single node.
- For k >= 2, the tree of order k is a root whose left child is the root of a tree of order k-1 and whose right child is the root of a tree of order k-2. An empty tree means that the child is missing.

The nodes carry the labels 1, 2, 3 and so on, in the order in which a preorder walk (root, left, right) visits them.

You get the order `k` and two labels, `start` and `end`. Return the labels on the path from `start` to `end`, in travel order, with both ends included. The tree can hold billions of nodes, so you may not build it.

The number of nodes T(k) follows T(k) = 1 + T(k-1) + T(k-2), with T(0) = 0 and T(1) = 1. The next values are T(2) = 2, T(3) = 4, T(4) = 7 and T(5) = 12. In closed form, T(k) = F(k+2) - 1, where F is 0, 1, 1, 2, 3, 5, 8 and so on, starting at F(0).

```python
def tree_size(k: int) -> int: ...  # the number of nodes T(k), for k >= 0
def fibonacci_tree_path(k: int, start: int, end: int) -> list[int]: ...
```

## Examples

The tree of order 4 has seven nodes.

```text
        1
      /   \
     2     6
    / \   /
   3   5 7
  /
 4
```

Examples 1 to 4 come from the source. Examples 5 and 6 are ours, and they show edge cases that the source describes in words.

| # | k | start | end | Output |
|---|---|---|---|---|
| 1 | 4 | 4 | 7 | [4, 3, 2, 1, 6, 7] |
| 2 | 4 | 3 | 5 | [3, 2, 5] |
| 3 | 4 | 2 | 5 | [2, 5] |
| 4 | 5 | 3 | 10 | [3, 2, 1, 9, 10] |
| 5 | 1 | 1 | 1 | [1] |
| 6 | 4 | 5 | 5 | [5] |

## Constraints

- 1 <= k <= 45. The tree of order 45 has 2,971,215,072 nodes.
- Labels are unique, and both query labels exist in the tree.

## Variants

The example outputs in this section are ours. The first four use the same two nodes as example 1, so only the labels or the output format change.

1. **Directions:** Return the moves of the shortest path, not its labels. Each move to a parent is `"Up"`, and each move to a child is `"Left"` or `"Right"`. The source reports this version from a 2026 tech screen. For k=4, start=4, end=7, the output is ["Up", "Up", "Up", "Right", "Left"].
2. **Inorder labels:** The labels follow an inorder walk (left, root, right). For k=4, start=1, end=6, the output is [1, 2, 3, 5, 7, 6].
3. **Postorder labels:** The labels follow a postorder walk (left, right, root). For k=4, start=1, end=5, the output is [1, 2, 4, 7, 6, 5].
4. **Level-order labels:** The labels go level by level from the root, and from left to right inside a level. For k=4, start=7, end=6, the output is [7, 4, 2, 1, 3, 6].
5. **More children per node:** Each node has up to m children instead of two, and labels are in preorder. For k=4, m=3, start=4, end=8, the output is [4, 3, 2, 1, 8].

```python
def fibonacci_tree_directions(k: int, start: int, end: int) -> list[str]: ...
def fibonacci_tree_path_inorder(k: int, start: int, end: int) -> list[int]: ...
def fibonacci_tree_path_postorder(k: int, start: int, end: int) -> list[int]: ...
def fibonacci_tree_path_level_order(k: int, start: int, end: int) -> list[int]: ...
def multiway_fibonacci_tree_path(k: int, max_children: int, start: int, end: int) -> list[int]: ...
```

The source also lists two bare titles, "Directions Between Nodes in a Fibonacci Tree" and "Path in a Fibonacci Tree". Only the titles were available. The first appears to be variant 1 and the second appears to be the base problem.

## Follow-ups

The source gives follow-ups 1 to 4 as follow-up questions. It describes follow-up 5 as clarification that recent screens spend much time on. Follow-up 6 is our question about a pitfall that the source names.

1. What changes if the labels come from an inorder walk?
2. What changes if the labels come from a postorder walk?
3. What changes if the labels come from a level-order walk? The source answers that you would probably have to build the tree. Decide whether you agree.
4. What changes if a node can have k children instead of two?
5. Why is the path that you return the shortest one? Show on a diagram which labels sit under each child of the root.
6. Which integer type do you need in C++ or Java?

## Assumptions

1. **Invalid input:** The source promises valid labels and says nothing about bad ones. We raise `ValueError` for k < 1, for a label below 1 or above T(k), and for any argument that is not a plain integer. `True` and `False` count as not plain integers.
2. **Limit on k:** The code does not reject k above 45, because the method still works there.
3. **Size function:** `tree_size` is our addition. It accepts k = 0 and returns 0, and it raises `ValueError` for a negative k.
4. **Equal labels:** The path from a node to itself holds that one label, and its list of moves is empty.
5. **Direction words:** The moves are spelled exactly `"Up"`, `"Left"` and `"Right"`, as in the source. Confirm the spelling with the interviewer.
6. **Direction output type:** The result is a list of strings. The source does not say whether it wants a list or one joined string.
7. **More children per node:** The source does not define the shape. We say that a root of order k has children of orders k-1, k-2, up to k-m, from left to right, and that every order of 0 or less is empty. With m = 2 this is the original tree. The name m avoids a clash with the order k.
8. **Bad m:** We raise `ValueError` when m < 1. With m = 1 the tree is a chain of k nodes.
