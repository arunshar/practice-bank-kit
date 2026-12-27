# f017: Write subtree sums of one tree into a second tree

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding | **Reported:** Jun and Jul 2026 (last asked 10 Jul 2026) | **Mentions:** 2

**Source:** a reported Snowflake interview (Jul 2026). The full page was available. It gives the task, two examples, the limits and one follow-up. It gives no function signature, so the signatures here are ours.

## Problem

You get the roots of two binary trees, `root1` and `root2`. Both trees are complete, which means that every level is full except perhaps the last one, and the last level is filled from the left. The two trees have exactly the same shape, so each node of one tree has a matching node at the same position in the other.

Replace the value of every node in `root2`. The new value is the total of the matching node in `root1` and all of that node's descendants in `root1`. The old values in `root2` do not matter. Return `root2`.

Write `write_subtree_sums(root1, root2)`. A node is a `TreeNode` with the fields `val`, `left` and `right`.

## Examples

Each tree is written level by level, from left to right.

These two examples come from the source.

1. `root1 = [5,2,3,1,4,6,7]`, `root2 = [9,9,9,9,9,9,9]`. The answer is `[28,7,16,1,4,6,7]`.
   - The leaves 1, 4, 6 and 7 keep their own values.
   - Node 2 gives 2 + 1 + 4 = 7, and node 3 gives 3 + 6 + 7 = 16.
   - The root gives 5 + 7 + 16 = 28.
2. `root1 = [1,2,3,4,5,6]`, `root2 = [0,0,0,0,0,0]`. The answer is `[21,11,9,4,5,6]`.

These two examples are ours.

3. `root1 = [-4]`, `root2 = [8]`. The answer is `[-4]`.
4. `root1 = [3,-5,2]`, `root2 = [1,1,1]`. The answer is `[0,-5,2]`.

## Constraints

- Each tree has between 1 and 100,000 nodes.
- Each value is between -10,000 and 10,000.
- Both trees are complete binary trees, and they have the same shape.

## Variants

The source lists no separate variant. It does name a skewed or very deep tree as an edge case, although a complete tree cannot have that shape.

1. **Any matching shape:** Drop the rule that the trees are complete. The same function must handle a chain of 100,000 nodes.
2. **Level-order arrays (ours):** The complete tree arrives as a list of values, level by level. Write `subtree_sums_level_order(values)`, which returns a new list with the subtree sum of each position.

## Follow-ups

1. **Few threads, many subtrees (from the source):** The tree has a very large number of subtrees, but you have only a small number of worker threads. How do you make the aggregation faster? Write `write_subtree_sums_parallel(root1, root2, workers)`.
2. **Thread count (ours):** How many threads would you choose, and what limits the speedup?
3. **Updates (ours):** One value in `root1` changes after the sums are written. How do you repair `root2`?

## Assumptions

- **First tree:** `root1` stays unchanged. The source only asks for changes to `root2`, so confirm this with the interviewer.
- **Second tree:** `root2` is changed in place, and the returned root is the same object.
- **Same tree twice:** A caller may pass one tree as both arguments. Its values are then replaced by its own subtree sums.
- **Different shapes:** The function raises `ValueError` and leaves `root2` unchanged.
- **Empty trees:** The source starts at one node. Two empty trees return `None`, and an empty list returns an empty list. One empty tree beside a non-empty tree is a shape mismatch.
- **Completeness:** `write_subtree_sums` and the parallel version accept any matching shape, and they do not check completeness.
- **Valid trees:** Each node has one parent, and there is no cycle. The code does not check this.
- **Missing array entries:** A `None` inside `values` raises `ValueError`, because a complete tree has no gaps.
- **Workers:** `workers` is an integer of at least 1, and any other value raises `ValueError`. The source gives no thread count and no interface. The parallel function may use up to `workers` threads besides the calling thread.
- **Other threads:** Nobody else reads or changes either tree during the call.
