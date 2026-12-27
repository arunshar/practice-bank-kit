# b075: Count target-sum paths in an N-ary tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** SWE phone screen, 60 minutes | **Reported month:** May 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported ByteDance interview (May 2026). It is a single report. The source states the task, the direction of a path, the signature `path_sum(root: Node, target: int) -> int`, a time goal, the binary tree version and a few follow-up points. It shows no example. The examples, the extra function names and most variants below are mine, except where the text says otherwise.

## Problem

You receive the root of an N-ary tree, which is a tree where a node can have any number of children. Each node holds an integer, and the integer can be negative or zero. You also receive an integer `target`.

A path starts at some node and moves down from parent to child. It can start at any node and stop at any node below it. It does not have to start at the root, and it does not have to stop at a leaf. One node alone is also a path.

Count the paths whose node values add up to `target`. Write `path_sum(root, target) -> int`, which is the signature in the source. It returns a number of paths and not a sum. An older name in this bank, `count_paths`, stays as a second name for the same function.

Each `Node` has the fields `val` and `children`, where `children` is a list of nodes.

## Examples

The source shows no example, so all of these are mine, including all input and output data. The first table uses this tree:

```text
          2
       /  |  \
      1   3   -2
     / \      / \
    2  -1    1   3
```

| target | answer | the paths |
|---|---|---|
| `3` | `5` | `[2,1]`, `[1,2]`, `[3]`, `[2,-2,3]`, `[3]` |
| `5` | `2` | `[2,1,2]`, `[2,3]` |
| `0` | `2` | `[1,-1]`, `[2,-2]` |
| `4` | `0` | none |

The path `[3]` appears twice for the target 3, because two different nodes hold the value 3.

These are small edge cases:

| tree | target | answer | what it covers |
|---|---|---|---|
| empty tree | `0` | `0` | there is no path without a node |
| one node `5` | `5` | `1` | a single node is a path |
| one node `5` | `0` | `0` | an empty path does not count |
| a chain `0 -> 0 -> 0` | `0` | `6` | every start and end gives its own path |
| root `10` with children `1` and `2` | `3` | `0` | two siblings are not on one downward path |
| a chain `5 -> 1 -> 2 -> 7` | `3` | `1` | the only match, `[1,2]`, starts and ends in the middle |
| a chain `1 -> 2 -> -2` | `1` | `2` | the matches are `[1]` and `[1,2,-2]`, and the sum passes the target on the way |

The source suggests a test in which a middle part of a branch reaches the target. The chain `5 -> 1 -> 2 -> 7` is my version of that test.

## Constraints

- The source gives no limit on the number of nodes, the depth, the number of children or the size of the values.
- The source expects a running time that grows linearly with the number of nodes.
- Values and the target can be negative, zero or positive.
- The answer is the number of matching paths, and not the paths themselves.

## Variants

The source names the binary tree version, and it advises practice on both tree shapes. It shows no other variant, so variants 2 to 5 are mine.

1. **Binary tree (from the source):** Each `BinaryNode` has the fields `val`, `left` and `right`, and a missing child is `None`. Write `count_paths_binary(root, target) -> int` with the same path rules. In the tree with root 4, left child 1 (children 3 and -1) and right child -2 (right child 6), the target 4 gives `4` and the target 8 gives `2`.
2. **Root to leaf only:** The path must start at the root and stop at a leaf. Write `count_root_to_leaf(root, target) -> int`. In the example tree, the target 5 gives `2`, the target 3 gives `1`, and the target 0 gives `0`.
3. **Return the paths:** Return the values on each matching downward path, and not only the count. Write `list_paths(root, target) -> list[list[int]]`. In the example tree, the target 3 gives `[[2,1],[1,2],[3],[2,-2,3],[3]]`.
4. **The path may turn once:** The path may climb to some node and then go down through a different child. Its two ends can therefore be any two nodes. Write `count_turning_paths(root, target) -> int`. In the example tree, the target 3 gives `8`, the target 5 gives `3`, and the target 7 gives `0`.
5. **Input builder (a warm-up):** Some rounds start from a blank file. Write `build_tree(values, parents)`, where `parents[i]` is the index of the parent of node `i` and the root has the parent `None`. The example tree has the values `[2,1,3,-2,2,-1,1,3]` and the parents `[None,0,0,0,1,1,3,3]`.

## Follow-ups

Follow-ups 1 to 4 come from points in the source. Their wording is mine. Follow-ups 5 to 9 are mine.

1. You start with the direct method, which checks the paths from every start node. What does it cost, and can you reach linear time?
2. Your faster method keeps information while it searches. Why must that information be restored after each child subtree? Show a tree where the answer is wrong without this step.
3. Why is a sliding window wrong for this problem?
4. How would you test that your code finds a match that neither starts at the root nor ends at a leaf?
5. What happens when the tree is 50,000 levels deep?
6. All values are positive now. What gets simpler, and can you replace your lookup structure with something simpler?
7. You receive many targets for the same tree. How do you answer all of them?
8. New leaves are attached to the tree over time. How do you keep the count up to date for one fixed target?
9. What must you watch for in a language with fixed-width integers, such as C++ or Java?

## Assumptions

- **Direction:** The source says that a path follows the direction from parent to child. Variant 4 is my own extension in which a path may turn once.
- **Start and end:** The source says that a path can start and end at any node.
- **Two names:** The source shows `path_sum`. The name `count_paths` is mine, and both names refer to one function.
- **Path length:** A path holds at least one node. A target of 0 therefore needs a real path that adds up to 0.
- **Empty tree:** An empty tree is `None`. The count is 0 for every target, and `list_paths` returns an empty list.
- **Different paths:** Two paths are different when they use different nodes, even when their values are equal. In variant 4, a path and its reverse are the same path.
- **Turning paths:** A path in variant 4 visits each node at most once. Downward paths and single nodes still count.
- **Leaf:** A leaf is a node with no children. A tree with one node is a leaf and a root at the same time.
- **Missing children:** A `None` entry in `children` means that no child is there, and the functions skip it. A node whose children are all `None` is a leaf.
- **Order of the paths:** `list_paths` groups the paths by their last node in preorder, where a parent comes before its children and children go from left to right. Paths with the same last node go from the longest to the shortest.
- **Values:** Values and the target are integers. Floats need a tolerance rule, and an exact lookup does not support that.
- **Valid tree:** The counting functions expect a real tree with no cycles and no shared nodes. They do not check this, and they do not change the tree.
- **Builder input:** `build_tree` raises `ValueError` when the lists have different lengths, when there is no root or more than one root, when a parent index is not an integer from 0 to n - 1, or when the links contain a cycle. The value -1 is not accepted as a root marker, and `True` is not accepted as an index. A parent may have a larger index than its child. Empty lists give `None`.
- **Depth:** The tests include trees that are 50,000 levels deep. The functions must not depend on Python's default recursion limit of 1000.
- **Size:** The tests use trees with up to 50,000 nodes. One test also gives `count_turning_paths` three seconds on a tree with 39,999 nodes, so a quadratic solution is too slow in Python.
