# i007: Delete a subtree in a parent-index forest and compact the array

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE | level untagged | round phone screen and onsite coding | reported Aug and Oct 2026 (last asked 21 Oct 2026) | mentions 4 | difficulty medium

**Source:** A reported Pinterest interview (Oct 2026). The full question page was available, and it had no candidate comments.

## Problem

A forest (a set of separate trees) is stored in one integer array called `parent`. Node `i` lives at index `i`, and that index is also the node's value. The entry `parent[i]` is the index of the parent of node `i`. A root has no parent, so it points to itself: `parent[i] == i`.

**Part 1 (mark):** You receive a target index. Delete the target together with all of its descendants by setting each of their entries to `-1`. All other entries stay as they are.

**Part 2 (compact):** Move the surviving nodes to the front of the array and keep their original relative order. The deleted slots become a run of `-1` values at the end. The nodes have moved, so each surviving entry must now hold the new position of that node's parent.

Write these functions:

```python
def mark_subtree(parent, target): ...    # part 1, returns a new list
def compact_forest(marked): ...          # part 2, returns a new list of the same length
def delete_subtree(parent, target): ...  # part 1 and then part 2
```

## Examples

**Example 1 (from the source):** `parent = [0, 0, 0, 2, 4, 4]` and `target = 2`.

- The array holds two trees. In the first, nodes 1 and 2 hang from root 0, and node 3 hangs from node 2. In the second, node 5 hangs from root 4.
- Part 1 gives `[0, 0, -1, -1, 4, 4]`.
- The survivors are the old indices 0, 1, 4 and 5.
- The source shows `[0, 0, 2, 2]` for part 2, which lists the survivors only. With the `-1` suffix that its own rules ask for, the result is `[0, 0, 2, 2, -1, -1]`.

**Example 2 (added, deleting a leaf):** `parent = [0, 0, 0, 2, 4, 4]` and `target = 3`. Part 1 gives `[0, 0, 0, -1, 4, 4]`, and part 2 gives `[0, 0, 0, 3, 3, -1]`.

**Example 3 (added, deleting a whole tree):** `parent = [0, 0, 0, 2, 4, 4]` and `target = 0`. Part 1 gives `[-1, -1, -1, -1, 4, 4]`, and part 2 gives `[0, 0, -1, -1, -1, -1]`.

**Example 4 (added, a parent stored after its child):** Part 2 turns `[-1, 4, 1, -1, 4]` into `[2, 0, 2, -1, -1]`.

**Example 5 (added, deleting every node):** `parent = [1, 1, 1]` and `target = 1`. Both parts give `[-1, -1, -1]`.

## Constraints

The source states no size limits and no memory rule. These are the working limits of this bank entry:

- The array holds $n$ nodes with $0 \le n \le 10^5$.
- Each live entry lies in $[0, n - 1]$, and `-1` marks a deleted slot.
- A parent may have a larger index than its child.
- A tree may be a single chain of $n$ nodes.

## Variants

**Variant A (survivors only, the output that the source shows):** `compact_survivors(marked)` returns the compacted entries without the `-1` suffix.

**Variant B (added, many targets):** `mark_subtrees(parent, targets)` deletes several subtrees in one call. Targets may repeat, and one may lie below another.

**Variant C (added, parents come first):** Every live node satisfies `parent[i] <= i`. Write `mark_subtree_ordered(parent, target)` and use this promise to simplify part 1.

**Variant D (added, node data):** Each node also has a payload in a second array. `compact_with_payload(marked, payload)` moves both arrays in the same way and fills the payload suffix with `None`.

**Variant E (added, limited memory):** `compact_in_place(marked)` changes the given list and returns the number of survivors. Use only a constant number of extra variables.

## Follow-ups

**Follow-up 1 (from the source):** This is part 2 itself. Why is it wrong to shift the surviving entries left without changing them?

**Follow-up 2 (from the source's preparation notes):** Write the marking step both recursively and iteratively. What happens on a very deep chain?

**Follow-up 3 (from the source's notes):** Which test cases and which assertions would you write?

**Follow-up 4 (added):** Deletions arrive one after another. When should you compact?

**Follow-up 5 (added):** Other systems hold node indices. What breaks after compaction, and how do you fix it?

## Assumptions

1. **Output form:** The source's rules ask for a `-1` suffix, but its printed result omits it. `compact_forest` keeps the full length, and `compact_survivors` gives the printed form.
2. **Bad target:** A target that is negative, out of range or not an integer raises `ValueError`. An empty array has no valid target.
3. **Deleted target:** The input may already contain `-1` slots from earlier deletions. A target that names such a slot raises `ValueError`, because no node lives there.
4. **Bad forest:** An entry that is out of range or not an integer raises `ValueError`. A live node with a deleted parent also raises it. `True` and `False` do not count as integers.
5. **Cycles:** A loop other than a root's own link raises `ValueError`. `compact_in_place` is the exception, because its caller promises that no loop exists.
6. **Mutation:** Every function returns new lists and leaves its input alone, except `compact_in_place`. That function changes nothing when it raises.
7. **Subtree:** The target counts as part of its own subtree, so deleting a leaf removes one node.
8. **Empty cases:** Compacting an empty list returns an empty list. Marking with no targets returns an equal copy.
