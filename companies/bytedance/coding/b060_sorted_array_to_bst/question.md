# b060: Height-balanced search tree from a sorted array

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE (TikTok USDS), level experienced hire, round 1 of a USDS loop, reported Sep 2026, difficulty untagged, mentions 1.

**Source:** a reported ByteDance interview (Sep 2026). Only part of the source was available. The report names the question only by its number, LeetCode 108, and it shows no statement, example or limit. The problem below is the standard form of that question in our own words.

## Problem

You are given an array `nums` of integers in strictly increasing order. Build a binary search tree that holds exactly these values, and keep it height-balanced.

- **Binary search tree:** For every node, all values in its left subtree are smaller than the node, and all values in its right subtree are larger.
- **Height-balanced:** For every node, the heights of its two subtrees differ by at most one. An empty subtree has height 0.

More than one tree can satisfy both rules. You may return any of them.

Write `sorted_array_to_bst(nums)`, which returns the root node. A node has the fields `val`, `left` and `right`. Return `None` for an empty array.

## Examples

The source shows no example. All of these are our own. Trees are written level by level, and `null` marks a missing child.

| nums | One valid tree | Reason |
|---|---|---|
| `[-8, -3, 0, 4, 9]` | `[0, -3, 9, -8, null, 4]` | Each side of 0 has two values and height 2. |
| `[-8, -3, 0, 4, 9]` | `[0, -8, 4, null, -3, null, 9]` | This is a second valid tree for the same input. |
| `[2, 5]` | `[5, 2]` or `[2, null, 5]` | Either value can be the root. |
| `[1, 2, 3, 4, 5, 6, 7]` | `[4, 2, 6, 1, 3, 5, 7]` | Every level is full. |
| `[7]` | `[7]` | The tree is one leaf. |
| `[]` | `None` | There is nothing to store. |

The chain `[1, null, 2, null, 3]` is not a valid answer for `[1, 2, 3]`. Its root has subtrees of height 0 and 2.

## Constraints

The source gives no limits, so these are our own.

- $0 \le n \le 10^5$, where $n$ is the length of `nums`.
- The values are integers in strictly increasing order.
- Aim for $O(n)$ time.

## Variants

The source shows no variant. These four are our own practice versions.

1. **Sorted linked list:** The values arrive as a singly linked list with the fields `val` and `next`. Build the tree in $O(n)$ time without copying the values into an array. The function is `sorted_list_to_bst(head)`.
   - Example: the list -8, -3, 0, 4, 9 can give `[0, -3, 9, -8, null, 4]`.
2. **Repeated values:** The array is in non-decreasing order and can hold repeats. Give each distinct value one node with an extra field `count`. The balance rule applies to the tree of distinct values. The function is `sorted_array_to_count_bst(nums)`.
   - Example: `[1, 1, 2, 3, 3, 3]` gives the root 2 with count 1, the left child 1 with count 2, and the right child 3 with count 3.
3. **Rebalance a tree:** You get any binary search tree with distinct values, and it can be a long chain. Return a height-balanced tree with the same values. The function is `rebalance_bst(root)`.
   - Example: the right chain 1, 2, 3, 4, 5 can give `[3, 2, 5, 1, null, 4]`.
4. **Check an answer:** Decide whether a tree is a binary search tree with distinct values that is also height-balanced. The function is `is_height_balanced_bst(root)`, and it returns a boolean.
   - Example: `[5, 3, 8, null, 6]` gives `False`, because 6 sits in the left subtree of 5.

## Follow-ups

The source shows no follow-up. These questions are our own.

1. Does it matter which middle you pick when the range has an even size?
2. Why not insert the values one by one into a search tree?
3. How deep does your recursion go, and is that safe?
4. For the linked list, how does finding the middle with slow and fast pointers compare with your method?
5. What changes if the array is not sorted?
6. How do you keep the tree balanced when values are inserted and deleted later?
7. If the data never changes, do you need a tree at all?
8. How do you test a function that has many correct outputs?

## Assumptions

- **Unknown details:** The report gives only the problem number, so the standard rules are used. In a real interview, confirm them first.
- **Which tree:** Any tree that meets both rules is accepted. The tests check the rules and never compare against one fixed shape. The tree does not need the smallest possible height.
- **Equal heights and a gap of one:** A height difference of 0 or 1 is balanced. A difference of 2 is not balanced.
- **Repeats:** The base problem has none. Two equal neighbors raise `ValueError` there, in variant 1 and in variant 3. Variant 2 accepts them.
- **Bad order:** A value that is smaller than the one before it raises `ValueError`. The base function and variants 1 and 2 all check this.
- **Value type:** The builders accept only plain integers of any size. A boolean, a float, a string or `None` raises `ValueError`. Variant 4 expects integers and does not check the type.
- **Empty input:** An empty array, an empty list or an empty tree gives `None`. An empty tree is a valid answer for variant 4, so the result there is `True`.
- **Cycles:** A linked list with a cycle cannot be strictly increasing, so variant 1 raises `ValueError`. Variants 3 and 4 assume a real tree and do not look for cycles.
- **Not a search tree:** Variant 3 raises `ValueError` when its input breaks the search order. Variant 4 returns `False`.
- **Deep input trees:** Variants 3 and 4 must work on a chain of 20,000 nodes, which is far beyond Python's default recursion limit of 1000.
- **Input is unchanged:** No function changes the caller's array, list or tree. Variant 3 returns new nodes.
- **Size limit:** The code does not enforce the upper limit on n.
