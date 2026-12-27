# a045: Build a binary tree from parent-child descriptions

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: SWE | level: untagged | round: onsite coding | reported month: Aug 2026 | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Amazon interview (Aug 2026). A listing summary and a short question page were available. The page gives the requirements and the follow-ups. It gives no function signature, no worked examples and no size limits. The problem is LeetCode 2196.

## Problem

You get a list of descriptions of a binary tree. Each description names a parent value and a child value, and it says whether the child is the left child or the right child of that parent.

Build the tree. Each value must become exactly one node, and every described link must be present. Return the root.

Implement `build_tree(descriptions)`. Each description is a triple `(parent, child, is_left)`. The flag `is_left` is 1 for a left child and 0 for a right child. Each `TreeNode` has the fields `value`, `left` and `right`.

## Examples

The source shows no worked examples, so all of these are mine. The answers are written level by level, and `None` marks a missing child.

**Example 1:**

```text
descriptions = [(7, 3, 1), (7, 9, 0), (3, 1, 1), (3, 5, 0)]
answer       = [7, 3, 9, 1, 5]

        7
       / \
      3   9
     / \
    1   5
```

**Example 2:**

```text
descriptions = [(3, 1, 1), (9, 8, 1), (3, 5, 0), (9, 12, 0), (7, 9, 0), (7, 3, 1)]
answer       = [7, 3, 9, 1, 5, 8, 12]
```

**Example 3:**

```text
descriptions = [(4, -2, 0)]
answer       = [4, None, -2]
```

## Constraints

- The source gives no limit on the number of descriptions, the values or the height. The tree may be a single long chain.
- The source tells you to ask whether values are unique and whether bad input can give one child two parents. For the base problem, assume that values are unique and that the descriptions form one valid binary tree.
- The descriptions may come in any order.

## Variants

The source gives no variants. These two are mine, and they grow out of its notes on bad input and on input order.

1. **Input that may be wrong:** Implement `build_tree_checked(descriptions)`. It returns the root when the descriptions form exactly one binary tree, and it raises `ValueError` otherwise. **Example 4:** `[(1, 3, 1), (2, 3, 1), (1, 2, 0)]` is an error, because 3 has two parents. **Example 5:** `[(1, 2, 1), (3, 4, 1), (4, 3, 1)]` is an error, because 3 and 4 are each other's parent.
2. **Descriptions that arrive one at a time:** Implement the class `TreeBuilder`. `add(parent, child, is_left)` records one description and rejects one that breaks the tree rules. `tree_count()` returns how many separate trees exist now. `root()` returns the root once there is exactly one tree. **Example 6:** the six descriptions of Example 2 give the tree counts 1, 2, 2, 2, 2, 1.

## Follow-ups

The first three come from the source. The last three are mine.

1. Why is a hashmap useful here?
2. How does the complexity compare with and without direct lookup from a value to its node? What do repeated linear searches cost?
3. The descriptions may arrive out of order, so several disconnected trees may exist before the last one arrives. Does your construction still work? Trace a shuffled input.
4. What happens if values are not unique?
5. How do you detect a child with two parents, a parent with two left children, a cycle, or two separate trees?
6. What would you change if the list were too large for the memory of one machine?

## Assumptions

1. **Interface:** The source does not give one. I take triples and return the root node. The flag equals 1 for left and 0 for right, so `True` and `False` also work. Any other flag raises `ValueError` in every function.
2. **Unique values:** A value identifies a node, so the same value in two descriptions means the same node.
3. **Values:** They are integers. Zero and negative numbers are allowed. The type is not checked.
4. **Empty list:** It raises `ValueError`, because there is no root to return. A tree of one node cannot be described, because each description names two nodes.
5. **Bad input in the base function:** `build_tree` raises `ValueError` when the descriptions do not leave exactly one possible root. It does not look for other errors, so its result for other bad input is not defined.
6. **Repeated description:** The same triple given twice is harmless in every function. It has no further effect.
7. **Conflicts in the variants:** These are errors: a child with two different parents, one child on both sides of a parent, two different children on the same side of a parent, a value that is its own parent, a longer cycle, and more than one tree.
8. **Rejected description:** When `TreeBuilder.add` raises `ValueError`, the builder stays exactly as it was before the call.
9. **Unfinished builder:** `root()` raises `ValueError` when there is no tree yet or more than one. `tree_count()` is 0 before the first description.
10. **Child order:** The values do not follow a search order. A left child may be larger than its parent.
11. **Input changes:** The functions do not modify the list.
