# f001: Tree height after deleting nodes, then minimum deletions

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding, 60 minutes | **Reported:** Oct 2026 (last asked 28 Oct 2026) | **Mentions:** 9

**Source:** a reported Snowflake interview (Oct 2026). The full page was available. It gives the task, both follow-ups, the variants and small examples. It gives no function signatures, so the signatures here are ours.

## Problem

You get a rooted tree in which a node can have any number of children, and a set of nodes to delete. A deleted node disappears, but its subtree survives. Each child of a deleted node moves up to the nearest ancestor that was not deleted. When several deleted nodes sit in a row, the nodes below them move past all of them.

Return the height of what is left, which is the longest path from a top node down to a leaf.

Write `remaining_height(parent, deleted, unit="nodes", keep_root=False)`.

- `parent` is a dict that maps each node label to its parent label. The root maps to `None`.
- `deleted` holds the labels to delete.
- `unit="nodes"` counts the nodes on the path, so a single node has height 1. `unit="edges"` counts the edges, so a single node has height 0. Reports used both, so ask which one the interviewer wants.
- `keep_root=True` means that the root may not be deleted, and a request to delete it is an error.

The interviewer usually gives no test cases. You are expected to write and run your own.

## Examples

These two examples come from the source.

1. Node 1 has children 2 and 3. Node 2 has children 4 and 5. Node 3 has child 6, and node 6 has child 7. The deleted set is {2}.
   - Nodes 4 and 5 now hang from node 1. The paths 1-4 and 1-5 have one edge each, and the path 1-3-6-7 has three edges.
   - The answer is 3 in edges, which is 4 in nodes.
2. Node 1 has children 2 and 3. Node 3 has children 4 and 5. Node 5 has child 6. The deleted set is {3}, and the root must stay.
   - Node 1 now has children 2, 4 and 5, and node 5 still has child 6.
   - The answer is 3 in nodes, from the path 1-5-6.

These three examples are ours, and they use the tree of example 1.

3. Deleting {1} leaves two separate trees. The answer is 3 in nodes, from 3-6-7.
4. Deleting {1, 3, 6} leaves 2 above 4 and 5, and 7 alone. The answer is 2 in nodes.
5. Deleting all seven nodes gives 0 in nodes and -1 in edges.

## Constraints

- The source gives one size limit. The binary version may limit the minimum-deletion follow-up to $n \le 15$.
- Our target is $n \le 10^5$ nodes for the base task, and the tree may be one long chain.
- All labels are different.

## Variants

1. **Edge list or parent list as input:** The source says that the tree can come as edges or as parent pointers. Write `parents_from_edges(edges, root)` for (parent, child) pairs, and `parents_from_list(parent_list)` for a list in which entry `i` is the parent of node `i` and the root holds -1. Both return the parent dict.
2. **Retained root:** Node values are unique, any number of nodes may be deleted, and the root must stay. Height counts nodes, so a tree with only its root has height 1. The base task returns the height alone and does not ask for a rebuilt tree. The follow-up returns a smallest deletion set that brings the height to at most `N`. Any smallest set is accepted, and depth does not matter.
   - **Round details:** This was an online round of about 60 minutes with an editor that runs code. AI help was not allowed. The candidate had to run the base solution, add tests, and give the time and space complexity. Pseudocode was accepted for the follow-up.
   - **Source example A:** Node 1 has children 2 and 3, and `N = 1`. The answer is [2, 3].
   - **Source example B:** Node 1 has child 2, and node 2 has children 3 and 4, with `N = 2`. The answer is [2]. Deleting [3, 4] also meets the limit, but it uses two nodes.
3. **Binary tree:** Node ids are unique and height is the number of levels. The answer is 0 when every node is deleted. Write `parents_from_level_order(values)` for the usual level-by-level list with `None` for a missing child.
   - **Source example C:** For `[1, 2, 3]` and target height 1, the fewest deletions is 1. Deleting node 1 leaves 2 and 3 as separate trees of one level.
4. **No dynamic programming:** One phone screen banned dynamic programming for the minimum-deletion follow-up. The ban may come only after you describe your first idea, so ask early and leave time to run tests.

## Follow-ups

1. **Fewest deletions:** You get an integer `k`. Find the smallest number of deletions that leaves a height of at most `k`. Write `min_deletions(parent, limit, unit="nodes", keep_root=False)`.
2. **Return the set:** A minority version asks for an actual smallest set, keeps the root, and accepts any smallest set. Write `min_deletion_set` with the same arguments.
3. **Prefer deeper deletions:** Among all smallest sets, choose one with the largest sum of the depths of the deleted nodes. Write `deepest_min_deletion_set` with the same arguments.
4. **Discussion in the retained-root round:** Explain what one deletion does to the tree, how you obtain the returned set, and the total complexity.
5. **Totals only (ours):** Return just the size and the depth sum from follow-up 3, and stay fast when the tree is a long chain and the limit is large. Write `deepest_min_deletion_totals` with the same arguments.
6. **Many limits (ours):** The tree is fixed, and you must answer follow-up 1 for many values of `k`. Describe the approach, because there is no function to write.

The source says that follow-ups 1 and 3 are often asked back to back.

## Assumptions

- **Unit:** The default is nodes. The first source example uses edges, so both units are supported. A limit of `k` edges is the same as a limit of `k + 1` nodes.
- **Nothing left:** The height is 0 in nodes and -1 in edges. The value -1 keeps an empty result apart from a single node.
- **Deleted root:** The root may be deleted unless `keep_root` is true. The result can then be several trees, and the answer is the largest height among them.
- **Limit reached exactly:** A height equal to the limit is allowed. When the original height is already at or below the limit, the answer is zero deletions.
- **Limit of zero:** In nodes, limit 0 deletes everything. In edges, limit 0 lets single nodes survive as long as no survivor is above another one. A nonempty tree with a kept root cannot meet limit 0 in nodes, so that call raises `ValueError`. An empty tree meets every valid limit with no deletions.
- **Bad limits and units:** A negative limit or a limit that is not an integer raises `ValueError` in both units. `True` does not count as 1. A `unit` other than `"nodes"` or `"edges"` raises `ValueError` too.
- **Depth:** Depth is counted in edges from the root of the original tree. Later deletions do not change it.
- **Ties:** Any smallest set is correct for follow-up 2. Any set that ties on both size and depth sum is correct for follow-up 3. The functions return a Python `set`.
- **Labels:** A label is any hashable value except `None`, and a node named `None` raises `ValueError`. A deleted label that is not in the tree raises `ValueError`, and a repeated one counts once.
- **Bad trees:** An unknown parent, no root, several roots or a cycle raises `ValueError`. In an edge list, a repeated edge, a node with two parents or an edge into the root raises it too. A label that appears twice in a level-by-level list also raises `ValueError`. In a parent list, every index below -1 or past the end raises `ValueError`.
- **Binary list:** Extra `None` entries at the end are ignored. A value that has no parent slot raises `ValueError`.
- **Input:** The functions do not change their arguments.
