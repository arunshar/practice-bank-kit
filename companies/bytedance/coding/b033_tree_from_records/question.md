# b033: Build a binary tree from parent and child records

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** untagged | **Level:** untagged | **Round:** a coding part of about 20 minutes, after about 30 minutes of resume questions | **Reported month:** Sep 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (Sep 2026). The report names the task, but it did not give the input format or the interface. The source identifies the task as LeetCode 2196 and offers a practice version, but it does not confirm that the interview used that exact contract. The names, signatures and examples below are mine.

## Problem

You receive a list of records that describe the edges of a binary tree. Each record has three fields:

- `parent` is the value of the parent node.
- `child` is the value of the child node.
- `is_left` tells you the side. The child is the left child when it is `1`, and the right child when it is `0`.

Every value belongs to exactly one node, and the records together describe one valid tree. The root is not marked, and the records can come in any order.

Build the tree and return its root. Write `create_binary_tree(records) -> TreeNode | None`.

Each `TreeNode` has the fields `val`, `left` and `right`, and a missing child is `None`.

## Examples

The source gives no examples, so all of these are mine. The result is written in level order, and `null` marks a missing child.

| records | result | what it covers |
|---|---|---|
| `[[7,3,1],[7,9,0],[9,8,1],[3,5,0]]` | `[7,3,9,null,5,8]` | the records come from the top down |
| `[[3,5,0],[9,8,1],[7,9,0],[7,3,1]]` | `[7,3,9,null,5,8]` | the same tree, with the root in the last records |
| `[[3,4,1],[1,2,1],[2,3,0]]` | `[1,2,null,null,3,4]` | a chain, where 2 and 3 are both a child and a parent |
| `[[0,-5,0]]` | `[0,null,-5]` | one record, with a zero and a negative value |
| `[]` | `null` | no records |

## Constraints

- Values are unique, and the records form one valid tree (from the source's practice version).
- The source gives no limit on the number of records, on the depth, or on the size of the values.

## Variants

The source lists no variants. These three are mine.

1. **Records you cannot trust:** The source does not confirm that the records always form one valid tree. Write `create_binary_tree_checked(records)`, which returns the same root for valid input and raises `ValueError` for anything else.

   | records | why they are invalid |
   |---|---|
   | `[[1,3,1],[2,3,1]]` | node 3 has two parents |
   | `[[1,2,1],[1,3,1]]` | node 1 has two left children |
   | `[[1,2,1],[3,4,1]]` | there are two roots |
   | `[[1,2,1],[2,1,1]]` | the records form a cycle, so there is no root |
   | `[[1,2,1],[3,4,1],[4,3,1]]` | 1 is the only root, but 3 and 4 form a separate cycle |

2. **Several trees:** The records may describe more than one tree. Write `build_forest(records) -> list[TreeNode]`, which returns every root. For `[[4,6,0],[1,2,1],[2,3,1]]` it returns the roots `4` and `1`, in that order.

3. **The reverse direction:** Write `tree_to_records(root)`, which turns a tree back into records. For the first example tree it returns `[(7,3,1),(7,9,0),(3,5,0),(9,8,1)]`.

## Follow-ups

The source lists no follow-ups. The first two come from its hints and its preparation advice, and the rest are mine.

1. Why does your code work when a node first appears as a child and only later as a parent?
2. What are the time and space costs for $n$ records?
3. How do you find the root without a second set of child values?
4. The records now arrive one at a time. How do you keep the current root or roots, and how do you catch a cycle early?
5. What happens with a chain of 100,000 nodes?
6. How does the solution change when a node can have any number of ordered children?
7. Which tests would you write in the last few minutes?

## Assumptions

- **Record format:** A record is a sequence with exactly three fields, `(parent, child, is_left)`. A record of another length raises `ValueError`.
- **Side flag:** The source says only that a flag marks left or right, so the values `1` and `0` are my choice. The flag must equal `0` or `1`, so `False` and `True` also work. Any other flag raises `ValueError`, because a string such as `"right"` would otherwise count as true and go left.
- **Values:** Values are integers, and the code does not check their type. Zero and negative values are legal, because they are used only as hash map keys and never as list indices.
- **No records:** The result is `None`, and `build_forest` returns an empty list.
- **Single node:** Records describe edges, so they cannot describe a tree with one node. `tree_to_records` raises `ValueError` for such a tree and returns `[]` for `None`.
- **Trusted input:** `create_binary_tree` trusts the promise of one valid tree. It still raises `ValueError` when it does not find exactly one root. It does not look for the other defects, and its result is not defined for them.
- **Repeated records:** The checked functions reject a repeated record, even an exact copy, because the child already has a parent.
- **Forest order:** Roots come in the order in which their values first appear in the records.
- **Record order in the reverse direction:** `tree_to_records` goes level by level, with left before right. It raises `ValueError` when a value repeats.
- **Mutation:** The functions do not change the input, and each call builds new nodes.
- **Depth:** The source gives no depth limit, so no function uses recursion. Python's default limit is 1000 frames.
