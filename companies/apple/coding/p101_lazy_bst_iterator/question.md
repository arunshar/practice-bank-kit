# p101: Lazy inorder iterator over a binary search tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 min | **Reported:** Jan 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jan 2026). The source gives the task, one example, the limits and two follow-up topics. It gives no solution.

## Problem

Write a class `BSTIterator` that hands out the values of a binary search tree one at a time, in inorder (increasing order). The class must not compute the whole sequence up front.

- `BSTIterator(root)` receives the root node. The position starts just before the smallest value.
- `hasNext()` returns `True` if at least one value is left after the current position, and `False` otherwise.
- `next()` moves forward by one and returns the value there. The first call returns the smallest value.

A node has the attributes `val`, `left` and `right`. A missing child is `None`. You may assume that every `next()` call in the source's tests has a value to return. A solution that uses $O(h)$ extra memory is preferred, where $h$ is the height of the tree.

## Examples

Example 1 comes from the source. The tree is written level by level, and `null` marks a missing child.

```text
operations: ["BSTIterator","next","next","hasNext","next","hasNext","next","hasNext","next","hasNext"]
arguments:  [[[7,3,15,null,null,9,20]],[],[],[],[],[],[],[],[],[]]
output:     [null,3,7,true,9,true,15,true,20,false]
```

Examples 2 and 3 are mine.

| Tree, level by level | Calls | Returns |
|---|---|---|
| `[5]` | `hasNext`, `next`, `hasNext` | `True`, `5`, `False` |
| `[3,2,null,1]` | `next`, `next`, `next`, `hasNext` | `1`, `2`, `3`, `False` |

## Constraints

- The tree has between 1 and $10^5$ nodes.
- $0 \le$ `Node.val` $\le 10^6$.
- At most $10^5$ calls are made to `hasNext` and `next` together.
- $O(h)$ extra memory is preferred.

## Variants

The source shows no variants. These two are mine, for practice.

- **Look ahead:** Write `PeekingBSTIterator`, which also has `peek()`. It returns the value that `next()` would return, and it does not move the position.
- **Largest first:** Write `DescendingBSTIterator` with the same `hasNext()` and `next()`, which hands out the values from the largest to the smallest.

## Follow-ups

The source names both of these topics.

1. What changes when several iterators run over the same tree?
2. How do you make the iterator thread safe? In the practice file, this is the class `ThreadSafeBSTIterator`. It adds `try_next()`, which returns the next value, or `None` when no value is left. The name of the class and of `try_next` are mine.

## Assumptions

- **Title wording:** The source's title says binary tree, and its body says binary search tree. I follow the body. The order to produce is left, node, right.
- **Repeated values:** The source does not state a rule. Each node is handed out once, so two nodes with the same value give that value twice.
- **Empty tree:** The source allows 1 node or more. I also accept `None` as an empty tree, so `hasNext()` returns `False` at once.
- **Call past the end:** The source says that this does not happen. My choice is that `next()` and `peek()` raise `StopIteration`, and that later calls behave the same way.
- **Tree changes:** The tree does not change while any iterator over it is in use. The iterator does not change the tree either.
- **Input checks:** The caller passes a valid tree. The iterator does not check the search tree order, because that would read every node up front.
- **Deep trees:** The tree may be a single chain of $10^5$ nodes. No method may fail because of that.
- **Threads:** Only `ThreadSafeBSTIterator` may be shared between threads. The other classes are used by one thread at a time.
