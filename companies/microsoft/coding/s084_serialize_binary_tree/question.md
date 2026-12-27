# s084: Serialize and Deserialize a Binary Tree

**Metadata:** kind coding | topic trees, tries and linked lists | roles Software Engineer | level SDE2 | round Hiring Event, part 2 of 4, with behavioral questions | reported month Jul 2026 | mentions 1 | difficulty not stated

**Source:** a reported Microsoft interview (Jul 2026). The problem, the text format, the limits and the first example come from the source. The other examples, the variants and the follow-ups are mine. The same event also asked for the number of islands in a grid (part 1), for a split of people into two groups with no dislikes inside a group (part 3), and for the design of a product price update API (part 4). The behavioral half of this part also had quick questions on algorithm and Java concepts, and the report does not list them.

## Problem

You are given the root of a binary tree. Each node holds an integer and has an optional left child and an optional right child.

Write two functions:

- `serialize(root)` turns the tree into one string.
- `deserialize(data)` takes that string and rebuilds the tree.

For every tree, `deserialize(serialize(root))` must give the same shape and the same values.

A node is a `TreeNode(val=0, left=None, right=None)`. An empty tree is `None`.

The judge checks your code through one text format:

- The tokens appear in preorder. A node's value comes first, then its whole left subtree, then its whole right subtree.
- A missing child is written as `#`.
- Commas separate the tokens, and there are no spaces.

The program receives one line in this format. It must rebuild the tree and write it out again. Implement this step as `round_trip(line)`, which returns the text.

## Examples

**Example 1 (from the source):**

```text
Input:  1,2,#,#,3,4,#,#,5,#,#
Output: 1,2,#,#,3,4,#,#,5,#,#
```

The line describes this tree:

```text
    1
   / \
  2   3
     / \
    4   5
```

The remaining examples are mine.

**Example 2:** These two trees hold the same values, but they are different trees. The left one is `1,2,#,#,#` and the right one is `1,#,2,#,#`.

```text
  1        1
 /          \
2            2
```

**Example 3:** The empty tree `None` is `#`, and `#` comes back as `None`.

**Example 4:** A root 12 with left child 3 is `12,3,#,#,#`. A root 1 with left child 23 is `1,23,#,#,#`.

**Example 5:** The line `1,2,#,#` stops too early, and the line `1,#,#,#` has a token too many. Both raise `ValueError`.

## Constraints

- The tree has $0$ to $10^4$ nodes (from the source).
- Values are 32-bit signed integers (from the source). They may be negative, and they may repeat.
- The tree may be one long chain, so it can be as deep as the number of nodes. The source does not limit the depth.

## Variants

The source shows no variants. All three are mine.

1. **A row-by-row format:** The string must now follow a different format. List the nodes row by row from the top, and left to right inside a row. Write `null` for a missing child of a node that is in the tree. Do not list anything below a missing child. Drop the nulls at the end, use no spaces, and put the list in square brackets. Example 1 becomes `[1,2,3,null,null,4,5]`, and the empty tree becomes `[]`. Implement `serialize_rows(root)` and `deserialize_rows(data)`.
2. **A binary search tree:** The tree is now a binary search tree with distinct integers. The string may hold only the $n$ values, joined by commas. Nothing in it may stand for a missing child. The empty tree becomes the empty string. Implement `serialize_bst(root)` and `deserialize_bst(data)`.
3. **Text values:** Each value is now a string that may hold any characters, including commas, digits, line breaks and `#`. It may also be empty. Implement `serialize_text(root)` and `deserialize_text(data)`. You may choose the format.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. **Deep trees:** What happens to your code when the tree is a chain of 10,000 nodes?
2. **Smaller output:** How few bits can the shape of the tree take, and how would you get close to that?
3. **Any number of children:** How does the format change when a node may have any number of ordered children?
4. **Two traversals:** Can you store only two plain lists of the values, and when does that fail?
5. **Very large trees:** What changes when the string does not fit in memory?
6. **Shared nodes:** What changes when two parents may point to the same node, or when links may form a cycle?

## Assumptions

- **Format:** The source describes the text format as the one that its tests use. I treat it as the required output of `serialize`, so the tests compare exact strings.
- **Limits:** The node count is a promise about the input, so the code does not check it. The 32-bit range is checked, and a value outside it raises `ValueError`. The two end values, $-2^{31}$ and $2^{31}-1$, are allowed.
- **Equality:** Two trees are equal when they have the same shape and the same value at each position. The rebuilt tree uses new nodes, so object identity is not kept.
- **Values:** The base problem and the first two variants accept only `int`. A string, a float, `None` or a `bool` raises `ValueError`.
- **Repeated values:** They are allowed, except in the search tree variant.
- **Not a tree:** A node that is reachable twice raises `ValueError`. This covers shared nodes and cycles.
- **Input is kept:** Serializing does not change the tree.
- **Bad data:** The source promises valid input. My version raises `ValueError` for data that is not a string and for text that breaks the format. The empty string is bad data in the base problem, because the empty tree is `#`.
- **Number spelling:** A number uses ASCII digits with an optional minus sign. Forms such as `+1`, `01`, `-0`, `1_0` and `1` with a space are rejected.
- **Line ending:** `round_trip` accepts one newline at the end of the line, either `\n` or `\r\n`, and returns text without a newline. The function `deserialize` accepts no newline.
- **Row format:** On reading, nulls at the end may be present or dropped. Each entry after the root still needs a parent that is in the tree, so `[1,null,null,2]` and `[1,null,null,null]` raise `ValueError`. The text `[null]` reads as the empty tree.
- **Search tree rule:** Every value on the left of a node is strictly smaller, and every value on the right is strictly larger. An equal value on either side breaks the rule, and `serialize_bst` raises `ValueError`.
- **Text variant:** The tests check damaged text only when your format matches the reference one, and they skip that check otherwise.
