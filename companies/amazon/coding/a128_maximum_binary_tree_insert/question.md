# a128: Maximum Binary Tree II

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported month:** untagged | **Mentions:** 1 (a default, because no report is attached) | **Difficulty:** untagged

**Source:** a reported Amazon interview (month untagged). Only the title was available. The statement follows the standard form of the problem with that title. The interface, examples, limits, variants and follow-ups are mine.

## Problem

A maximum binary tree is made from a list of distinct integers by this rule:

- The largest value in the list becomes the root.
- The values before it form the left subtree, by the same rule.
- The values after it form the right subtree, by the same rule.
- An empty list gives an empty tree.

You get the root of a tree that was made this way from some list. You do not get the list. You also get one new integer that is not in the list. Return the root of the tree that the rule would give if the new integer were added at the end of the list.

Write `insert_into_max_tree(root, value)`. A node is a `TreeNode` with the fields `value`, `left` and `right`.

## Examples

The source shows no examples, so all of these are mine. Trees are written level by level. `null` marks a missing child, and trailing `null` entries are left out.

| List behind the tree (not given to you) | Given tree | `value` | Returned tree |
|---|---|---|---|
| `[2, 6, 1, 4]` | `[6, 2, 4, null, null, 1]` | 5 | `[6, 2, 5, null, null, 4, null, 1]` |
| `[2, 6, 1, 4]` | `[6, 2, 4, null, null, 1]` | 3 | `[6, 2, 4, null, null, 1, 3]` |
| `[2, 6, 1, 4]` | `[6, 2, 4, null, null, 1]` | 9 | `[9, 6, null, 2, 4, null, null, 1]` |
| `[7]` | `[7]` | 3 | `[7, null, 3]` |

## Constraints

- The source gives no limits. Assume up to $10^5$ nodes.
- The tree may be as deep as its number of nodes.
- Values are distinct integers and may be negative.

## Variants

The source lists none. These four are mine.

1. **Build the first tree:** `build_max_tree(values)` makes the tree from a list. The list `[2, 6, 1, 4]` gives `[6, 2, 4, null, null, 1]`.
2. **Keep the old tree:** `insert_without_mutation(root, value)` returns the new tree, and the old tree must still be readable and unchanged.
3. **Add at the front:** `insert_at_front(root, value)` places the new value before the first item of the list.
4. **Many additions:** `AppendOnlyMaxTree` starts empty and supports `append(value)` and `root()`. The whole sequence of additions should be fast, even when the tree is deep.

## Follow-ups

The source lists none. These five are mine.

1. **Get the list back:** Can you recover the original list from the tree alone? Write `recover_list(root)`.
2. **Undo:** Remove the last item of the list. Write `remove_last(root)`.
3. **Join two trees:** One tree stands for list A and another for list B. Return the tree for A followed by B. Write `join_max_trees(first, second)`. The lists `[2, 6, 1]` and `[4, 9, 3]` give `[9, 6, 3, 2, 4, null, null, null, null, 1]`.
4. **Repeated values:** What would you change if values could repeat?
5. **Range maximum:** How could this tree answer questions such as "what is the largest value between positions `i` and `j` of the list"?

## Assumptions

- **Empty tree:** A root of `None` stands for an empty list, so an insert returns a single node.
- **Changing the input:** The base version may change the given tree. Only `insert_without_mutation` must leave it alone, and its result may share nodes with the old tree.
- **Valid input:** The given tree is a correct maximum binary tree. The functions do not verify this.
- **Ties:** Values are distinct. An insert or a join raises `ValueError` when it compares two equal values, and the trees stay unchanged. A repeat that is never compared is not detected, because finding it would mean reading the whole tree. `build_max_tree` and `AppendOnlyMaxTree` see every value, so they reject every repeat.
- **Value type:** A new value must be an int. Anything else, including a bool, raises `ValueError`.
- **Undo on an empty tree:** `remove_last(None)` raises `ValueError`. Removing the only item returns `None`.
- **Empty side in a join:** Joining with an empty tree returns the other tree. Joining two empty trees returns `None`.
