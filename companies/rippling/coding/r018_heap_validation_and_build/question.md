# r018: Check whether an array is a heap, and turn an array into one

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** Intern | **Round:** online assessment | **Reported:** Nov 2025 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Rippling interview (Nov 2025). It is a single report about an intern online assessment that mixed multiple choice questions with two coding problems. It names four multiple choice topics: the time complexity of a triple loop, choosing a valid max-heap, choosing a valid depth-first search path from node 0, and giving the level order result of building a max-heap. It quotes no code, array, graph, answer option, signature or limit. The problem, variants and examples below are my own practice versions of those topics.

## Problem

An array can stand for a binary tree that is filled level by level, from left to right. Index 0 is the root. The children of index $i$ are at $2i+1$ and $2i+2$, when those indices exist.

The array is a **min-heap** when every parent is less than or equal to each of its children. It is a **max-heap** when every parent is greater than or equal to each of its children.

Write two functions.

1. `is_heap(values, kind="min")` returns `True` when the list is a heap of the given kind, and `False` when it is not. It must not change the list.
2. `heapify(values, kind="min")` rearranges the list in place so that it becomes a heap of the given kind. It returns `None`. The list must hold the same numbers as before, with the same repeats.

You may not use a heap, a priority queue or a sort that comes with the language.

## Examples

The source shows no examples. All of these are mine.

**Checking a list:**

| `values` | `kind` | Result | Reason |
|---|---|---|---|
| `[1, 3, 2, 7, 4, 5]` | `"min"` | `True` | Every parent is at most its children. |
| `[1, 3, 2, 7, 4, 0]` | `"min"` | `False` | The 0 at index 5 is below its parent, the 2 at index 2. |
| `[9, 7, 8, 1, 7]` | `"max"` | `True` | Equal parent and child values are allowed. |
| `[5, 5, 5]` | both | `True` | Equal values satisfy both kinds. |
| `[]` and `[4]` | both | `True` | There is no parent and child pair to check. |

**Building a heap:**

| `values` before | `kind` | One valid result |
|---|---|---|
| `[5, 4, 3, 2, 1]` | `"min"` | `[1, 2, 3, 5, 4]` |
| `[1, 2, 3, 4, 5]` | `"max"` | `[5, 4, 3, 1, 2]` |

Other results are also correct. For example, `[1, 2, 3, 4, 5]` is a valid min-heap for the first row.

**Choosing max-heaps (variant 5):**

| `options` | Result | Reason |
|---|---|---|
| `[[9, 7, 8, 3, 6, 5], [9, 5, 8, 7, 1, 2], [9, 8, 7, 8, 8, 7]]` | `[0, 2]` | In the second list, the 7 is a child of the 5. |

**Level order after building a max-heap (variant 6):**

| `values` | Result |
|---|---|
| `[3, 9, 2, 1, 4, 5]` | `[9, 4, 5, 1, 3, 2]` |

**Visit orders (variant 7):** Here `n` is 4 and `edges` is `[(0, 1), (1, 3), (3, 2), (2, 0)]`.

| `order` | Result | Reason |
|---|---|---|
| `[0, 1, 3, 2]` | `True` | The search can walk around the ring one way. |
| `[0, 2, 3, 1]` | `True` | The search can walk around the ring the other way. |
| `[0, 1, 2, 3]` | `False` | Node 1 still has the unvisited neighbor 3, so the search cannot jump to node 2. |

## Constraints

The source gives no limits. I chose these.

- $0 \le n \le 200{,}000$, where $n$ is the length of the list.
- Every value is an integer of any size. Repeats and negative values are allowed.
- Both functions should run in $O(n)$ time.
- `heapify` should use $O(1)$ extra space.
- For variant 7, $n$ is at least 1, and the work should be linear in $n$ plus the number of edges. The graph may have up to 200,000 nodes and 200,000 edges.

## Variants

Finish both main functions before you read this section, because variant 6 describes a way to build a heap.

Variants 1 to 4 are my own practice extensions. Variants 5 to 7 are coded versions of multiple choice topics that the source names.

1. **Max-heap:** Support `kind="max"` in both functions without copying the code.
2. **More children per parent:** Each parent now has up to `arity` children. The children of index $i$ are at $d \cdot i + 1$ to $d \cdot i + d$, where $d$ is `arity`. Both functions take `arity` as a third argument, and its default is 2.
3. **Report the problem:** `first_violation(values, kind="min", arity=2)` returns the smallest index whose value breaks the rule with its parent. It returns `None` when the list is a heap.
4. **Linked tree:** The input is now a tree of `TreeNode(value, left, right)` objects. `is_tree_heap(root, kind="min")` checks two rules. Every level is full except possibly the last one, whose nodes sit as far left as possible. Every parent and child pair is in the right order.
5. **Choose the max-heaps:** `valid_max_heaps(options)` takes a list of integer lists. It returns the positions, counted from 0, of every list that is a max-heap.
6. **Build a max-heap by the textbook procedure:** `max_heap_after_build(values)` returns a new list and leaves `values` unchanged. Visit each index that has a child, from the last one back to index 0. At each one, swap the value with its larger child while that child is strictly larger, and follow the value down. When both children are equal, use the left one. Return the list in level order.
7. **Check a visit order:** `is_dfs_order(n, edges, order)` takes an undirected graph with nodes 0 to $n-1$ and a list of node numbers. It returns `True` when some depth-first search from node 0 visits the nodes for the first time in exactly that order.

## Follow-ups

The source shows no follow-ups. I wrote all of these for practice. Questions 3 to 6 and 8 match the multiple choice style of the assessment. The loop in question 8 is mine, because the source quotes no code.

1. Sort a list in ascending order in place with the pieces that you already have. The function is `sort_in_place(values)`.
2. One value in a valid heap changes. Restore the heap in $O(\log n)$ time. The function is `replace_at(values, index, new_value, kind="min")`.
3. What does it cost to build the heap by adding the values one at a time, and which input is the worst one?
4. Is every ascending list a min-heap? Is every min-heap an ascending list?
5. Where can the largest value of a min-heap be, and what does it cost to find it?
6. In a list of $n$ values, which indices have no children?
7. How would you check a heap that is too large for memory?
8. What is the time complexity of this loop in terms of $n$?

```python
for i in range(1, n + 1):
    for j in range(1, i * i + 1):
        if j % i == 0:
            for k in range(j):
                pass
```

## Assumptions

The source leaves every detail open, so I made each choice below.

- **Form of the question:** The source lists the heap items as multiple choice topics. I treat them as coding tasks, so that they can be practiced and tested.
- **Default kind:** The source names a max-heap in both heap items, so practice `kind="max"`. The default in the code is still a min-heap. Any `kind` other than `"min"` or `"max"` raises `ValueError`.
- **Equal values:** A parent may equal its child in both kinds.
- **Small lists:** An empty list and a list with one value are heaps of both kinds. An empty tree (`None`) is a heap too.
- **Result of heapify:** Any valid arrangement is accepted, because one set of values can have many heaps.
- **Values:** A value must be an `int`. A boolean, a float, a string or `None` raises `ValueError`. This rule also keeps out the float NaN, which has no order.
- **Containers:** `values` must be a `list`, and anything else raises `ValueError`.
- **Arity:** It is an integer of 2 or more, and any other value raises `ValueError`.
- **Index in replace_at:** It runs from 0 to $n-1$. A negative or larger index raises `ValueError`. The caller promises that the list is a valid heap before the call, and the function does not check this promise.
- **Errors:** A call that raises `ValueError` leaves the list unchanged. Functions that read the whole list check every value first, so a bad value raises even when an earlier pair already breaks the heap rule. `replace_at` checks only the index and the new value, so that it can run in $O(\log n)$ time.
- **Trees:** A node that can be reached twice, for example through a cycle, raises `ValueError`.
- **Build procedure:** Different methods can give different heaps. Variant 6 fixes the backward method with the left child on a tie, because the source does not give the steps.
- **Meaning of a path:** The source says "path" for the depth-first search item. I read it as the order of first visits, so two neighbors in the list need not share an edge.
- **Graph:** It is undirected. Self-loops and repeated edges are allowed and change nothing. An edge is a tuple or a list of two nodes.
- **Unreached nodes:** A node that node 0 cannot reach must not appear in `order`. A short list, a repeated node, an empty list or a first node other than 0 gives `False`.
- **Bad graph input:** An $n$ below 1, a node outside 0 to $n-1$ (in `edges` or in `order`) or a value that is not an `int` raises `ValueError`.
- **Other parts of the assessment:** The two coding problems are r029 and r030.
