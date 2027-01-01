# u013: Serialize and rebuild a binary tree, then an N-ary tree

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE | level senior for the phone screen, untagged for the onsite report | round phone screen and onsite coding, 60 min | reported month Jun and Oct 2026 (last asked 9 Oct 2026) | mentions 2 (trend guide, May to Oct 2026) | difficulty medium

**Source:** reported Uber interviews (Jun 2026 and Oct 2026). The question page gives a short statement with no examples, and it gives no approach and no answer to the follow-up. One onsite report, posted in Oct 2026 about an interview tagged Jul to Sep 2026, says only that the first coding round was the N-ary version. The source then added the N-ary interface, limits and examples for practice, so they are not confirmed as Uber's wording.

## Problem

**Part 1, a binary tree:** You are given the root of a binary tree. Each node holds an integer and has an optional left child and an optional right child. Write two functions:

- `serialize(root)` turns the tree into one string.
- `deserialize(data)` takes such a string and rebuilds the tree.

A node is a `TreeNode(value, left, right)`, and the empty tree is `None`. You choose the format. The string must keep enough information about the shape, because the values alone are not enough. The rebuilt tree must have the same values, with every child on the same side as before.

**Part 2, an N-ary tree:** Now a node may have any number of children, and their order matters. Some onsite rounds start here and skip part 1. Write two functions:

- `serialize_nary(root)` turns the tree into one string.
- `deserialize_nary(data)` rebuilds the tree, with every value, the shape and the order of the children.

An N-ary node is a dictionary `{"val": int, "children": [nodes]}`. A leaf has an empty list, and a list of children never holds `None`. The empty tree is `None`.

The interview left the N-ary format open. The tests here use the practice format from the source. Write one record `value:number_of_direct_children` per node, in preorder (a node first, then each child's whole subtree in order). Put one space between records. The empty tree is the empty string.

In both parts the string is the only thing that passes from the writer to the reader. The interviewer expects code that runs and tests that you design yourself.

## Examples

Examples 1 and 2 come from the source. The other examples are mine.

**Example 1:** `serialize_nary` on this tree returns `"1:2 2:0 3:1 4:0"`.

```text
{"val":1,"children":[{"val":2,"children":[]},{"val":3,"children":[{"val":4,"children":[]}]}]}
```

**Example 2:** `deserialize_nary("1:2 2:0 3:1 4:0")` returns the tree of example 1.

**Example 3:** In this binary tree, node 3 has two children and node 2 has none. `deserialize(serialize(root))` gives the same five nodes in the same places.

```text
    1
   / \
  2   3
     / \
    4   5
```

**Example 4:** These two binary trees hold the same values, but they are different trees. Their strings must differ.

```text
  1        1
 /          \
2            2
```

**Example 5:** All the values are equal in this N-ary tree, so only the shape tells the nodes apart. Its string is `"5:3 5:0 5:1 5:0 5:0"`.

```text
     5
   / | \
  5  5  5
     |
     5
```

**Example 6:** The empty binary tree comes back as `None`. The empty N-ary tree becomes `""`, and `""` comes back as `None`.

## Constraints

- **From the source, for the N-ary practice version:** There are 0 to 10,000 nodes. The depth is at most 200. Values are signed 32-bit integers. All inputs are valid.
- **For the binary version:** The source gives no limits and tells the candidate to ask about them.
- **My stronger target for both parts:** The code handles 100,000 nodes, even when the tree is one long chain.
- Values may be negative, and they may repeat.

## Variants

1. **Nested brackets (named by the source, format details mine):** Write the N-ary tree with brackets and no counts. A leaf is its value. Any other node is its value followed by its children in order, separated by commas, inside square brackets. There are no spaces. Example 1 becomes `1[2,3[4]]`, and the empty tree becomes `""`. Implement `serialize_brackets(root)` and `deserialize_brackets(data)`.
2. **JSON requests (from the source's practice version):** One JSON object arrives on standard input. It is `{"op":"serialize","tree":...}` or `{"op":"deserialize","data":"..."}`. Print the string or the tree as JSON without spaces, where the empty tree is `null`. Implement `handle_request(text)`, which takes the request text and returns the answer text.
3. **Row by row (named by the source, format details mine):** List the nodes of a binary tree row by row from the top, and left to right inside a row. Write `null` for a missing child of a node that is in the tree. List nothing below a missing child. Drop the nulls at the end, use no spaces, and put the list in square brackets. Example 3 becomes `[1,2,3,null,null,4,5]`, and the empty tree becomes `[]`. Implement `serialize_rows(root)` and `deserialize_rows(data)`.
4. **Text values (mine):** Each value of a binary tree is now a string that may hold any characters, including commas, digits, line breaks and the symbols of your format. It may also be empty. Implement `serialize_text(root)` and `deserialize_text(data)`. The format is free.

## Follow-ups

The first three come from the source. The others are mine.

1. **From binary to N-ary:** How do you extend your binary format to nodes with any number of children?
2. **Values alone:** Why can a list of the values not give back the shape?
3. **Your own tests:** Which test cases would you write, and why?
4. **Deep trees:** What happens to your code when the tree is a chain of 100,000 nodes?
5. **Damaged data:** How does the reader notice that the string was cut short or has extra data?
6. **Smaller output:** How few bits can the shape of the tree take?
7. **Very large trees:** What changes when the string does not fit in memory?
8. **Shared nodes:** What changes when two parents may point to the same node, or when links may form a cycle?
9. **Search trees:** Can the string be shorter when the binary tree is a search tree?

## Assumptions

- **Equality:** Two trees are equal when they have the same shape, the same value at each position and the same order of children. The rebuilt tree uses new nodes, so object identity is not kept.
- **Values:** Integer trees accept only `int`. A string, a float, `None` or a `bool` raises `ValueError`. The code does not enforce the 32-bit range, so larger integers also work. Python refuses to convert an integer of more than 4300 digits to text by default, and that also raises `ValueError`.
- **Repeated values:** They are allowed everywhere, so the format never uses a value to identify a node.
- **N-ary nodes:** A node is a dictionary with exactly the keys `val` and `children`, and `children` is a list. Anything else raises `ValueError`.
- **Not a tree:** A node that is reachable twice raises `ValueError`. This covers shared nodes and cycles.
- **Input is kept:** Serializing does not change the tree.
- **Bad data:** The source promises valid input. The reference still raises `ValueError` for data that is not a string and for a string that the matching serializer cannot produce. In the two free formats, the tests check damaged text only when your format matches the reference one, and they skip that check otherwise.
- **Number spelling:** A number uses ASCII digits with an optional minus sign. Forms such as `+1`, `01`, `-0`, `1_0` and `1` with a space are rejected. A child count is zero or more.
- **Spaces between records:** There is exactly one space between two records, and there is none at either end.
- **Brackets:** A leaf has no brackets, so `1[]` raises `ValueError`.
- **Row format:** On reading, nulls at the end may be present or dropped. Each entry after the root still needs a parent that is in the tree, so `[1,null,null,2]` and `[1,null,null,null]` raise `ValueError`. The text `[null]` reads as the empty tree.
- **Bad requests:** `handle_request` raises `ValueError` when the text is not a JSON object, when `op` is unknown, or when the matching `tree` or `data` is missing.
- **JSON depth:** Python's `json` module limits how deeply text may be nested. The tests cover a longest path of 200 edges, which matches the source's limit. A far deeper tree may raise `RecursionError` in `handle_request` only.
- **Depth:** The source does not say whether depth counts nodes or edges. The code works for both readings.
