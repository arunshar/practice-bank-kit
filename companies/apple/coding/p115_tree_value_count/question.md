# p115: Count the tree nodes that hold a given value, then make it faster and safe with writers

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, with a hiring manager | **Reported:** Dec 2025 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (Dec 2025). The source gives the signature, one example tree and three follow-up questions. It says that the follow-ups decide the round, so finish the first part quickly.

## Problem

You receive a binary tree through its root node, together with a value `x`. The tree is not a search tree, so equal values can sit anywhere. Return how many nodes hold `x`.

A node is a `TreeNode(val, left=None, right=None)`. A missing child is `None`. Write `count_value(root, x)`.

The interviewer then asks three harder questions. The first is about a faster count on a very large tree. The second is about a correct count while other threads change the tree. The third is about a faster count with one thread.

## Examples

**From the source:**

```text
        3
       / \
      1   3
     / \   \
    3   2   3
```

| Call | Answer |
|---|---|
| `count_value(root, 3)` | 4 |
| `count_value(root, 2)` | 1 |
| `count_value(root, 9)` | 0 |

**More examples (mine):**

| Tree | `x` | Answer |
|---|---|---|
| empty | 1 | 0 |
| one node with value 0 | 0 | 1 |
| a chain of 100,000 nodes that all hold 1 | 1 | 100,000 |

## Constraints

The source states no fixed limits. It mentions a chain of $10^5$ nodes as a case to think about. For practice:

- The tree has between 0 and about 1,000,000 nodes, and it can be a single long chain.
- Values are integers, and they can repeat.

## Variants

The topics of variants 1 to 5 come from the source's follow-ups. The exact rules are mine.

1. **Several workers:** Write `count_value_parallel(root, x, workers=4)`, which shares the work among threads and returns the same count.
2. **Writers, simple version:** Write a class `SharedTree(root=None)` for many threads. `count(x)` returns the count at one moment. `update(changes)` applies a list of changes as one step. A change is a pair `(path, val)`, and the path spells the way from the root with the letters `L` and `R`. It sets the value of the node at that path, or adds a leaf there when only the parent exists. Several counts may run together, but a count and an update may not.
3. **Writers that do not block counts:** Write a class `NonBlockingTree(root=None)` with the same two methods. Here a count must never wait for an update, and an update must never wait for a count.
4. **Many queries:** Write a class `ValueIndex(root)` with `count(x)`. Its methods `added(val)` and `removed(val)` keep it correct when the tree gains or loses one node.
5. **One thread, less work per node:** Write `count_value_constant_memory(root, x)`, which needs only a constant amount of extra memory. Also write `flatten_values(root)` and `count_in_values(values, x)`, which store all values in one flat list and count there.

## Follow-ups

The first three come from the source. The others are mine.

1. The tree becomes very large. How can several workers share the count, and when do they not help?
2. How would you make the count safe while writers change the tree? Compare at least three designs.
3. You may use only one thread. How can you still make the count faster?
4. The value `x` never changes and the tree changes now and then. What would you store?
5. What changes if the tree is a binary search tree?
6. How do you test code that runs in several threads?

## Assumptions

- **Equality:** A node counts when `node.val == x`.
- **Deep trees:** Every function must handle a chain of 100,000 nodes.
- **Input tree:** It has no shared nodes and no cycles. No function changes it for good. `count_value_constant_memory` may change the tree during the call, as long as the old tree is back when it returns. So no other thread may use the tree in that time.
- **Workers:** A `workers` value below 1, a Boolean or a value that is not an integer raises `ValueError`.
- **Shared trees:** `SharedTree` and `NonBlockingTree` copy the given tree, so later changes to the original have no effect.
- **Bad path:** A path with other characters, a path that is not a string, or a path without a parent raises `ValueError`. The whole update is then dropped. The empty path names the root.
- **Order of changes:** The changes of one update apply in list order, so a later change may build on an earlier one.
- **Index:** `ValueIndex` does not watch the tree. The caller reports each change. `removed` raises `ValueError` when no node holds the value.
