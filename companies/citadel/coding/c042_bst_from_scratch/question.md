# c042: Binary search tree with insert, search and delete

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE intern (Citadel Securities) | **Level:** intern | **Round:** second phone screen in C++, 45 min | **Reported:** month not stated | **Mentions:** 1

**Source:** a reported Citadel interview (month not stated). Only a title and a two-line summary were available. The method details, the examples and the constraints below are mine.

## Problem

Write a class for a binary search tree. In such a tree, every value in the left subtree of a node is smaller than the node, and every value in the right subtree is larger. You may not use a ready-made ordered container. The class supports three operations.

- `insert(value)` adds a value.
- `search(value)` says whether a value is present.
- `delete(value)` removes a value, and the tree must still be a valid search tree afterwards.

When the code works, state the average and worst-case cost of each operation and defend both.

## Examples

The source shows no examples. All of these are mine. They start from an empty tree and insert 50, 30, 70, 20, 40, 60, 80 in that order. The rows then run one after another on the same tree.

| Call | Returns | State after the call |
|---|---|---|
| the seven inserts | `True` each time | `levels()` is `[[50], [30, 70], [20, 40, 60, 80]]` and `height()` is 3 |
| `insert(40)` | `False` | The tree still holds 7 values. |
| `search(60)` | `True` | The tree does not change. |
| `search(65)` | `False` | The tree does not change. |
| `delete(20)` | `True` | `levels()` is `[[50], [30, 70], [40, 60, 80]]` |
| `delete(30)` | `True` | `levels()` is `[[50], [40, 70], [60, 80]]` |
| `delete(50)` | `True` | `to_list()` is `[40, 60, 70, 80]` |
| `delete(50)` | `False` | The tree does not change. |

Order matters. Inserting 1, 2, 3, 4, 5 into a new `BinarySearchTree` gives `levels()` equal to `[[1], [2], [3], [4], [5]]`, so `height()` is 5.

## Constraints

- The source gives no limits. The tests insert 3,000 sorted values into the plain tree and 20,000 sorted values into the variant.
- Values are integers of any size.
- The reported round was in C++, so practice it in C++ too. The practice file is in Python.

The practice file asks for two classes, `BinarySearchTree` and `BalancedSearchTree`. The second one belongs to the variant below. Both have the same methods.

- The constructor takes an optional sequence of values and inserts them in order.
- `insert`, `search` and `delete` return a bool, as in the table above.
- `len(tree)` is the number of values, and `to_list()` returns them in increasing order.
- `levels()` returns one list per depth, root first, each from left to right.
- `height()` counts the nodes on the longest path down from the root. It is 0 for an empty tree.

## Variants

The source reports no variants. This one is mine, and it turns the reported balancing discussion into code.

- **Balanced version:** Write `BalancedSearchTree` with the same methods. After every call, the heights of the two subtrees of any node may differ by at most 1. Inserting 1, 2, 3, 4, 5 must give a height of 3.

## Follow-ups

The first two come from the source, and the rest are mine.

1. Justify the average-case and the worst-case complexity.
2. Explain how you would turn this tree into an AVL tree or a red-black tree.
3. When would you pick AVL, and when red-black?
4. How would you support repeated values?
5. Who owns the nodes in C++, and what happens when a very deep tree is destroyed?
6. When would you not use a binary tree at all?

## Assumptions

- **Repeated values:** The source does not state a rule. The tree is a set, so a second insert of the same value returns `False` and changes nothing.
- **Missing values:** Deleting or searching for a value that is not present returns `False`. It does not raise an error.
- **Shape after inserts:** The plain tree does no rebalancing, so a new value becomes a leaf where the search for it ends.
- **Shape after deletes:** A node with no child disappears. A node with one child is replaced by that child. For a node with two children, you may choose any valid method that does not make the tree taller.
- **Empty tree:** `to_list()` and `levels()` return `[]`, and `height()` returns 0.
- **Value types:** Only `int` is accepted. Anything else raises `TypeError`, including `bool`, `None` and floats, and the tree does not change. NaN is a float that has no place in the order, so this rule also keeps it out.
- **Deep trees:** A plain tree can be thousands of levels deep. No method may fail because of that.
- **Threads:** One thread uses the tree at a time.
