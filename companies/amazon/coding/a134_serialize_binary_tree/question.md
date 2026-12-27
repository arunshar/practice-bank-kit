# a134: Serialize and Deserialize a Binary Tree

**Metadata:** kind coding | topic trees, tries and linked lists | roles not stated | level not stated | round not stated | reported month not stated | mentions 1 (a default count) | difficulty not stated

**Source:** a reported Amazon interview (undated). Only the title was available. It appeared in a long list of coding problems, with no statement, example or report attached. The problem below is the standard form that the title names, which is LeetCode 297. All examples, limits, variants and follow-ups are mine.

## Problem

You are given the root of a binary tree. Each node holds an integer and has an optional left child and an optional right child.

Write two functions:

- `serialize(root)` turns the tree into one string.
- `deserialize(data)` takes such a string and rebuilds the tree.

The rebuilt tree must equal the original one. Every value must match, and every child must be on the same side as before. You choose the format of the string. The string is the only thing that passes from the first function to the second, so global state and stored references are not allowed.

A node is a `TreeNode(value, left, right)`. An empty tree is `None`.

## Examples

The source shows no examples. All of these are mine. The format is free, so each example gives a tree and the fact that must survive the round trip.

**Example 1:** Node 3 has two children, and node 2 has none.

```text
    1
   / \
  2   3
     / \
    4   5
```

`deserialize(serialize(root))` gives the same five nodes in the same places.

**Example 2:** These two trees hold the same values, but they are different trees. Their strings must differ.

```text
  1        1
 /          \
2            2
```

**Example 3:** All the values are equal, so only the shape tells the nodes apart.

```text
      5
     / \
    5   5
   /     \
  5       5
```

**Example 4:** The empty tree `None` comes back as `None`.

**Example 5:** A root 12 with left child 3 and a root 1 with left child 23 must give different strings.

## Constraints

- The source gives no numeric limits.
- My working target is up to 100,000 nodes. The tree may be one long chain, so it can be as deep as the number of nodes.
- Values are integers. They may be negative, and they may repeat.

## Variants

All three variants are mine.

1. **A fixed row-by-row format:** The string must now follow a format that other tools read. List the nodes row by row from the top, and left to right inside a row. Write `null` for a missing child of a node that is in the tree. Do not list anything below a missing child. Drop the nulls at the end, use no spaces, and put the list in square brackets. Example 1 becomes `[1,2,3,null,null,4,5]`, and the empty tree becomes `[]`. Implement `serialize_rows(root)` and `deserialize_rows(data)`.
2. **A binary search tree:** The tree is now a binary search tree with distinct integers. The string may hold only the $n$ values, joined by commas. Nothing in it may stand for a missing child. The empty tree becomes the empty string. Implement `serialize_bst(root)` and `deserialize_bst(data)`.
3. **Text values:** Each value is now a string that may hold any characters, including commas, digits, line breaks and whatever symbols your format uses. It may also be empty. Implement `serialize_text(root)` and `deserialize_text(data)`. The format is free again.

## Follow-ups

All of these are mine.

1. **Deep trees:** What happens to your code when the tree is a chain of 100,000 nodes?
2. **Smaller output:** How few bits can the shape of the tree take, and how would you get close to that?
3. **Any number of children:** How does the format change when a node may have any number of ordered children?
4. **Two traversals:** Can you store only two plain lists of the values, and when does that fail?
5. **Very large trees:** What changes when the string does not fit in memory?
6. **Shared nodes:** What changes when two parents may point to the same node, or when links may form a cycle?

## Assumptions

- **Equality:** Two trees are equal when they have the same shape and the same value at each position. The rebuilt tree uses new nodes, so object identity is not kept.
- **Empty tree:** The root may be `None`, and it has its own valid string.
- **Values:** The base problem and the first two variants accept only `int`. A string, a float, `None` or a `bool` raises `ValueError`. Python refuses to convert an integer of more than 4300 digits to text by default, and that also raises `ValueError`.
- **Repeated values:** They are allowed, except in the search tree variant.
- **Not a tree:** A node that is reachable twice raises `ValueError`. This covers shared nodes and cycles.
- **Input is kept:** Serializing does not change the tree.
- **Bad data:** Data that is not a string raises `ValueError`. So does a string that the matching serializer cannot produce. In a free format, the tests check damaged text only when your format matches the reference one, and they skip that check otherwise.
- **Number spelling:** A number uses ASCII digits with an optional minus sign. Forms such as `+1`, `01`, `-0`, `1_0` and `1` with a space are rejected.
- **Row format:** On reading, nulls at the end may be present or dropped. Each entry after the root still needs a parent that is in the tree, so `[1,null,null,2]` and `[1,null,null,null]` raise `ValueError`. The text `[null]` reads as the empty tree.
- **Search tree rule:** Every value on the left of a node is strictly smaller, and every value on the right is strictly larger. An equal value on either side breaks the rule, and `serialize_bst` raises `ValueError`.
- **Versioning and security:** The format needs no version number here, and the data is not encrypted or signed.
