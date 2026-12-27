# l004: Merge two N-ary trees by node key

- **Kind:** coding
- **Topic:** trees, tries and linked lists
- **Roles:** SWE, Infra Eng
- **Level:** Senior application track in one report, otherwise untagged
- **Round:** Phone screen and onsite coding
- **Reported month:** Jul to Sep 2026
- **Mentions:** 5 related discussions, with 3 reports in the Q4 2026 trends window
- **Source:** a reported LinkedIn interview (Jul to Sep 2026)

## Problem

You receive two rooted trees. A node can have any number of children, and every node carries a string key. Build one tree that contains both.

These rules define the result:

1. Two nodes may become one node only when their keys are equal. The two roots have the same key, so they become the root of the result.
2. When two nodes become one, look at their children by key.
3. If a child key appears on both sides, those two children become one node, and the same rules apply below them.
4. If a child key appears on one side only, that child joins the result with everything below it unchanged.
5. A node may also hold a value. When both nodes hold a value, a conflict rule picks the merged value. Interviews have used two rules. One rule overwrites the first value with the second, and the other adds the two values.

Write `merge_trees(first, second, resolve=overwrite_value)`, where `resolve(first_value, second_value)` is the conflict rule. Return the root of a new tree. The rules `overwrite_value` and `sum_values` are part of the task.

```python
class Node:
    key: str
    value: Any            # None means that the node holds no value
    children: list[Node]
```

**Text version:** Write `merge_records(text)` for a practice format that holds keys and no values.

- The text gives a node count $n_1$, then $n_1$ records for the first tree. The count $n_2$ and the records of the second tree follow.
- One record is one line: `key childCount childKey1 childKey2 ...`. The first record of each tree is its root.
- The output gives the node count of the merged tree, then its records. A parent comes before its children, each child is followed by everything below it, and siblings appear in lexicographic key order.

## Examples

**Example 1 (from the source, text version):**

```text
Input
4
root 2 a b
a 1 x
b 0
x 0
4
root 2 a c
a 1 y
c 0
y 0

Output
6
root 3 a b c
a 2 x y
x 0
y 0
b 0
c 0
```

**Example 2 (mine, with values, written as key:value):**

```text
first    r:1  -> a:2, b:4      a -> x:3
second   r:10 -> c:5, a:20     a -> y:6

overwrite   r:10 -> a:20, b:4, c:5     a -> x:3, y:6
sum         r:11 -> a:22, b:4, c:5     a -> x:3, y:6
```

**Example 3 (mine, one key under two different parents):**

```text
first    r -> a      a -> x:1
second   r -> b      b -> x:2
result   r -> a, b   a -> x:1   b -> x:2
```

## Constraints

- $1 \le n_1, n_2 \le 100000$.
- A key has at most 50 characters.
- Keys are unique inside one tree, both inputs are valid trees, and the root keys match.
- A tree can be very deep, and your code must not overflow the call stack.

The text format and these limits come from the source's practice version of the problem. The candidate reports do not confirm them. The reports themselves give only a short summary: merge N-ary trees, each node has a key, and only nodes with equal keys can merge.

In one Infra phone screen, this problem came after questions about systems and Java fundamentals.

## Variants

1. **Overwrite:** The second value replaces the first value.
2. **Sum:** The two values are added.
3. **Binary trees:** The source links this question to the classic binary form (LeetCode 617). Nodes at the same position are combined and their values are added. Write `merge_binary_trees(first, second)` for `BinaryNode(value, left, right)`.

## Follow-ups

1. **Serialization:** How would you turn the merged tree into a string and read it back? Write `serialize_tree(root)` and `deserialize_tree(text)`.
2. **Concurrent updates:** Several threads read the tree and merge updates into it at the same time. How do you keep it correct? Write a class `SharedTree(root, resolve)` with `snapshot()`, which returns `(version, root)`, and `merge_in(update)`, which returns the new version number. One reported candidate answered with MVCC or locking and did not learn whether that was the expected answer.
3. **Conflict policy:** Which rule applies when both nodes hold a value, and what does the choice mean when updates arrive concurrently?

## Assumptions

The source leaves several points open. This entry makes these choices, and the tests check them.

1. **Key uniqueness:** One source page makes keys unique in the whole tree, and another asks only about siblings. `merge_trees` needs unique keys among siblings only. `merge_records` needs unique keys in each whole input tree, because its records refer to nodes by key.
2. **Repeated sibling key:** The code raises `ValueError`, including inside a subtree that exists on one side only.
3. **Position matters:** Nodes meet only when their parents were combined. The same key under two different parents, or at two different depths, stays as two nodes.
4. **Different root keys:** The code raises `ValueError`. Key comparison is exact and case-sensitive.
5. **Empty input:** A missing tree is `None`. Merging with `None` returns a copy of the other tree, and two missing trees give `None`. The text version needs at least one node in each tree.
6. **Missing value:** `None` means no value. It never replaces a real value, and the conflict rule runs only when both values exist. The value 0 is a real value.
7. **Ownership:** The inputs stay unchanged, and the result shares no `Node` objects with them. A value that is itself a mutable object is shared.
8. **Child order:** `merge_trees` keeps the children of the first tree in their order, then adds the new children of the second tree in their order. Only the text output sorts siblings, by Python string order. Therefore `k10` comes before `k9`, and `B` comes before `a`.
9. **Valid keys:** A key is a non-empty string. Any other key raises `ValueError`. The code does not enforce the limit of 50 characters or the limit on $n$.
10. **Text input:** Records after the root can come in any order, and blank lines are skipped. Counts use the ASCII digits 0 to 9. A wrong count, an unknown child, a second parent, a cycle or an unreachable record raises `ValueError`.
11. **`Node` input:** The code does not look for cycles among `Node` objects, because the inputs are stated to be trees.
12. **Serialized values:** Values are the types that JSON returns: numbers, strings, booleans, `None`, lists, and dictionaries with string keys. A tuple would come back as a list. NaN, infinity and a value that is nested too deeply raise `ValueError`. You choose the text format. `deserialize_tree` raises `ValueError` for any text that `serialize_tree` could not have written, including a text that was cut short or has extra spaces.
13. **Shared tree:** An update is always the second input of the merge. Every successful `merge_in` raises the version by one, starting from 0, and a failed one changes nothing. Callers must not edit a snapshot.
