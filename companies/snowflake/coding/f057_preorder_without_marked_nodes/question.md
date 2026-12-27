# f057: Preorder traversal that skips marked nodes

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** untagged | **Roles:** SWE | **Level:** untagged | **Round:** 45 minutes, stage untagged | **Reported:** month untagged, counted once in the May 2026 trend guide | **Mentions:** 1

**Source:** a reported Snowflake interview (month untagged). Only a short summary was available. It gives the edge-list input, the marked nodes, the preorder output and the rule for moving children up. The signatures, examples, limits, variants and follow-ups below are ours.

## Problem

You get a rooted tree as a list of edges. A node can have any number of children. Some of the nodes are marked invalid.

Return the preorder traversal of the tree without the invalid nodes. An invalid node disappears, but the nodes below it survive. Its children move up to the nearest ancestor that is valid. They take the place that the invalid node had among its siblings, and they keep their own order.

Write `preorder_without(edges, invalid, root=None)`.

- `edges` is a list of `(parent, child)` pairs. The children of a node are ordered by their position in this list.
- `invalid` holds the labels of the invalid nodes.
- `root` is the label of the root. When it is `None`, find the root from the edges.
- The result is a list of the valid labels in preorder.

Write and run your own test cases. The trend guide says that Snowflake phone screens expect this.

## Examples

The source shows no examples. All of these are ours. Examples 1 to 4 use this tree:

`edges = [(1, 2), (1, 3), (1, 4), (2, 5), (2, 6), (4, 7), (6, 8)]`

1. With `invalid = []` the answer is `[1, 2, 5, 6, 8, 3, 4, 7]`.
2. With `invalid = [2]` the answer is `[1, 5, 6, 8, 3, 4, 7]`. Nodes 5 and 6 now sit under node 1, before node 3.
3. With `invalid = [2, 6]` the answer is `[1, 5, 8, 3, 4, 7]`. Node 8 moves past two invalid nodes and lands under node 1.
4. With `invalid = [1]` the answer is `[2, 5, 6, 8, 3, 4, 7]`. Nodes 2, 3 and 4 become the tops of three separate trees, which are listed in order.
5. `preorder_without([], [], root=9)` returns `[9]`, and `preorder_without([], [9], root=9)` returns `[]`.

## Constraints

- The source gives no limits.
- Our target is $n \le 10^5$ nodes in a few seconds at most. The tree may be one long chain.
- All labels are different.

## Variants

All variants are ours. They cover the points that the summary leaves open.

1. **Edges without a direction:** Each pair joins two neighbors, and either one may be the parent. The root is given. Write `preorder_without_undirected(edges, root, invalid)`. The children of a node are its neighbors other than its parent, in the order in which their edges appear.
2. **Return the new tree:** Write `promoted_tree(edges, invalid, root=None)`. It returns `(tops, children)`. `tops` lists the valid nodes that have no valid ancestor. `children` maps every valid node to its ordered list of new children.
3. **Smallest label first:** The order of the edges means nothing. After the children have moved up, every node lists its children from the smallest label to the largest, and so do the tops. Write `preorder_smallest_first(edges, invalid, root=None)`.
   - For `edges = [(1, 2), (1, 3), (2, 5)]` and `invalid = [2]`, this variant returns `[1, 3, 5]`. The base task returns `[1, 5, 3]`.
4. **One node at a time:** Write `iter_preorder_without(edges, invalid, root=None)`. It returns an iterator over the same nodes. Bad input raises an error at the call, before the first node is requested.

## Follow-ups

All follow-ups are ours. The trend guide says that streaming input, several threads and constant extra space are common follow-ups at Snowflake for almost any coding problem.

1. **Constant extra space:** The tree is already stored as three arrays over the nodes 0 to n - 1. They hold the first child, the next sibling and the parent, with -1 for none. Write `preorder_from_links(first_child, next_sibling, parent, invalid_flags, root)`. It may use only a constant amount of memory besides the input and the output.
2. **Marks that change:** The tree is fixed, but nodes become valid or invalid over time. You must quickly report the k-th node of the current answer. Describe the approach.
3. **Streaming edges:** The edges arrive one at a time and in any order. What can you print before the stream ends?
4. **Several threads:** How would you produce the answer for a very large tree with several workers?
5. **Postorder:** Does the same method work for postorder and for level order?

## Assumptions

- **Direction:** In the base task each edge points from parent to child.
- **Child order:** Children follow the order of the edge list. Promoted children replace the invalid node in place, and the source does not say this explicitly.
- **Root:** The root is the only node that is never a child. A `root` argument that names another node raises `ValueError`.
- **Invalid root:** The top-level survivors form several trees. They are listed one after another in order.
- **Everything invalid:** The answer is an empty list.
- **Empty input:** With no edges and no root, the tree is empty and the answer is `[]`. With no edges and a root, the tree has one node.
- **Labels:** A label is any hashable value except `None`. Variant 3 also needs labels that can be compared with each other.
- **Invalid labels:** A repeated label counts once. A label that is not in the tree raises `ValueError`.
- **Bad trees:** A pair that does not have two entries, a repeated edge, a self-loop, a node with two parents, a cycle, or a second root raises `ValueError`. In variant 1, any edge list that is not one connected tree containing the root raises `ValueError`.
- **Link arrays:** Arrays of different lengths, an index outside -1 to n - 1, a root outside 0 to n - 1, links that disagree with each other, and nodes that the root does not reach all raise `ValueError`. Three empty link arrays, an empty flag list and root -1 mean an empty tree.
- **Input:** The functions do not change their arguments.
