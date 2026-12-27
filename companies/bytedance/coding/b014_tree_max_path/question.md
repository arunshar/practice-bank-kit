# b014: Best path sum in a binary tree, then return the path

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding, 60 minutes | **Reported month:** Oct 2026 | **Difficulty:** hard | **Mentions:** 5

**Source:** a reported ByteDance interview (Oct 2026). A full question page and a short listing card were available. The source leaves several rules open, and the Assumptions section settles each one.

## Problem

You receive the root of a binary tree. Each node holds an integer, and the integer can be negative.

A path is a run of nodes in which each neighboring pair is a parent and its child. A path may start at any node and end at any node. It may turn at most once, which means that it can climb to some node and then go down the other side. It does not have to include the root.

Find the largest sum of node values over all paths, and write `max_path_sum(root) -> int`. The source calls this function `maxPathSum`.

When the score works, the interviewer asks for the path too. Write `max_path(root) -> tuple[int, list[int]]`, which returns the sum and the values on the best path in order.

Each node has the fields `val`, `left` and `right`, and a missing child is `None`.

## Examples

A tree is written in level order, and `null` marks a missing child.

The source suggests this tree for a trace but does not print a result. The result here is worked out by hand:

| tree | sum | path |
|---|---|---|
| `[-10,9,20,null,null,15,7]` | `42` | `[15,20,7]` |

These examples are mine:

| tree | sum | path | what it covers |
|---|---|---|---|
| `[1,2,3]` | `6` | `[2,1,3]` | the path turns at the root |
| `[-3]` | `-3` | `[-3]` | one negative node |
| `[-3,-2,-5]` | `-2` | `[-2]` | every value is negative |
| `[2,-1]` | `2` | `[2]` | a child that makes the sum worse |
| `[-1,4,5]` | `8` | `[4,-1,5]` | a negative node in the middle of the best path |
| `[5,4,null,11,13]` | `28` | `[11,4,13]` | the best path stops below the root |

## Constraints

- Values can be negative.
- The source gives no limit on the number of nodes, on the depth, or on the size of the values.

## Variants

1. **Downward paths (from the source):** The path goes in one direction only, from parent to child, and every value is positive. This variant has two parts.

   - **1A:** Return the best sum and its path. Write `max_root_to_leaf(root) -> tuple[int, list[int]]`.
   - **1B:** Decide whether one downward path adds up to a target. The source describes the path as parent to leaf, but it checks the target at every node. Ask which reading applies. Write `has_downward_sum(root, target, *, from_root=False, to_leaf=False) -> bool`, where the two flags select the reading.

   These examples are mine, and they use the tree `[5,4,8,11,2]`. The answer to 1A is `20` with the path `[5,4,11]`. This table is for 1B:

   | target | any start, any end | from the root | to a leaf | from the root to a leaf |
   |---|---|---|---|---|
   | `20` | true | true | true | true |
   | `9` | true | true | false | false |
   | `15` | true | false | true | false |
   | `17` | false | false | false | false |

2. **An extra rule on the path (from the source, with no exact rule given):** The interviewer adds a limit to see whether you understand what your helper returns. The source mentions a path that must not go through the root, or some condition about non-leaf nodes. I split this into three exact versions:

   - **2A:** The path must not visit the root. Write `max_path_avoiding_root(root)`.
   - **2B:** The path may visit only non-leaf nodes. Write `max_path_without_leaves(root)`.
   - **2C:** Both ends of the path must be leaves, and they must be different. This version is my own addition. Write `max_leaf_to_leaf(root)`.

   Each function returns the sum and the path. These examples are mine:

   | function | tree | sum | path |
   |---|---|---|---|
   | `max_path_avoiding_root` | `[100,1,4,2,3]` | `6` | `[2,1,3]` |
   | `max_path_without_leaves` | `[1,2,3,50,null,null,60]` | `6` | `[2,1,3]` |
   | `max_leaf_to_leaf` | `[10,-4,3,null,null,null,-1]` | `8` | `[-4,10,3,-1]` |

3. **Input builder (mine, as a warm-up):** Some rounds start from a blank file, so practice this too. Write `build_tree(values)`, which turns a level-order list with `None` for missing children into a tree. The blank `exercise.py` already contains it, because the tests use it to build inputs. Delete its body first when you want to practice it.

## Follow-ups

1. Return the ordered list of node values on the best path as well as the score. The source calls this the harder part. (from the source)
2. Why must the best score be checked at every node, and not only at the root? (from the source's preparation advice)
3. What are the time and space costs, and how do they change when you return the path? (partly from the source, which states the cost of the score version)
4. What happens when the tree is 50,000 levels deep? (mine)
5. How does the solution change when a node can have any number of children? (mine)

## Assumptions

- **Empty tree:** A path holds at least one node, so an empty tree has no path. Every function that returns a sum raises `ValueError`. `has_downward_sum` returns `False` for an empty tree, even when the target is 0.
- **Single node:** One node is a legal path in the base problem. Its sum is its value, even when the value is negative.
- **No repeats:** A path visits a node at most once.
- **Path order:** The list runs from the left end of the path to its right end. A path that goes only down to the left therefore lists its lowest node first. The function `max_root_to_leaf` lists the root first.
- **Ties:** The source gives no tie rule, so ask. In an interview any best path should be fine. The reference uses one exact rule for `max_path`, 2A and 2B:
  - An arm is kept only when it adds more than 0, so an arm that adds exactly 0 is dropped.
  - Equal arms go to the left child.
  - When two top nodes give equal sums, the first one in postorder (left subtree, right subtree, node) wins.
- **Ties in 1A and 2C:** These paths must reach leaves, so a zero arm is not dropped. Equal arms go left, and the first top node in postorder wins in 2C.
- **Downward target:** The default reading of 1B lets the path start and end at any nodes. The path needs at least one node, so a target of 0 needs a real path that sums to 0. The code also accepts zero and negative values.
- **Best downward path:** I read 1A as root to leaf. With positive values, this is also the best downward path of any kind.
- **No legal path:** 2A needs at least two nodes, 2B needs a non-leaf node, and 2C needs two leaves. Each function raises `ValueError` otherwise.
- **Leaf:** A leaf is a node with no children. A root that has one child is not a leaf.
- **Input:** The input is a real tree with no cycles and no shared nodes, and its values are integers. The functions do not check this and do not change the tree.
- **Depth:** The tests include trees that are 50,000 levels deep, so the functions named above must not depend on Python's default recursion limit of 1000. The tests also call `max_path_sum_recursive(root)` and `max_path_recursive(root)`, which give the same answers as `max_path_sum` and `max_path` and may depend on that limit.
- **Builder input:** Trailing `None` entries are fine. A value that has no parent raises `ValueError`.
