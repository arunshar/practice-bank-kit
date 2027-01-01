# g071: Tree pruning round: delete nodes from a binary tree and return the forest

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE (useful for Research Engineer) | level L4 | round tech phone screen (coding plus behavioral) | reported Sep 2026, covering Jul to Sep 2026 | mentions 1

**Source:** A reported Google interview (Sep 2026).

## Problem

You receive the root of a binary tree in which every node holds a distinct integer. You also receive a collection of values called to_delete. Remove every node whose value appears in to_delete.

When a node is removed, its children are not removed with it. Each surviving child of a removed node becomes the root of a separate tree. The original root also heads a tree in the result when it survives. Together these trees form a forest.

Return the roots of every tree in the forest. The original prompt allowed any order. The practice version prints the root values sorted in ascending order.

## Input format on the practice version

**Line 1:** The tree in level order, with values separated by spaces and the word null marking a missing child.

**Line 2:** The values to delete, separated by spaces. This line may be empty.

**Output:** The root values of the forest, in ascending order, separated by spaces.

## Examples

**Example 1:** Tree `1 2 3 4 5 6 7`, deletions `3 5`, output `1 6 7`. Node 1 survives and stays a root. Node 3 is removed, so its children 6 and 7 become roots. Node 5 is a leaf, so its removal creates no new tree.

**Example 2 (added for coverage):** Tree `1 2 4 null 3`, deletions `3`, output `1`. Removing the leaf 3 leaves a single tree rooted at 1.

**Example 3 (added for coverage):** Tree `1 2 3`, deletions `1`, output `2 3`. Removing the root splits the tree into two.

**Example 4 (added for coverage):** Tree `1 2 3`, deletions `1 2 3`, output is empty.

## Constraints

The tree has between 1 and 1000 nodes. Values lie in the range $[-10^5, 10^5]$ and are unique. The list to_delete holds at most $n$ values.

## Variants

**Variant A (delete leaves with a target value):** Remove every leaf whose value equals a target. If a parent becomes a leaf with the target value after this removal, remove it too. Repeat until no such leaf remains. Return the new root, which may be empty.

**Variant B (binary tree pruning):** The tree holds only 0 and 1 values. Remove every subtree that contains no 1. Return the new root.

**Variant C (trim a BST):** The tree is a binary search tree. Given bounds low and high, remove every node whose value falls outside the closed range. The remaining nodes must keep their relative ancestor order. Return the new root.

**Variant D (the original any-order output):** Return the forest roots as node objects in any order, without sorting.

## Follow-ups

**Follow-up 1:** Can a node become a new root, and under what condition does that happen?

**Follow-up 2:** The interviewer pointed at one condition line in the code and asked whether it could be removed.

**Follow-up 3:** Give test cases, and state the time and space complexity while you code.

## Assumptions

**Order:** The base function returns root values sorted ascending, which matches the practice output and also satisfies the any-order prompt.

**Deletion values not in the tree:** Values in to_delete that match no node are ignored.

**Duplicates in to_delete:** Repeated deletion values behave like a single value, because the list is turned into a set.

**Empty tree:** An empty input tree returns an empty forest, even though the constraints promise at least one node.

**Mutation:** The solution may modify the input tree in place, cutting links to removed children. A caller who needs the original tree must copy it before the call.

**Recursion depth:** A degenerate tree of 1000 nodes is deep enough to worry about Python's recursion limit, so the reference code uses an iterative traversal.

**Follow-up 2 target:** The report does not say which line was meant. This entry assumes it was either the "is this a root" check or the null check before adding a child, and solution.md answers both.

**Report context:** The same screen had a behavioral part that skipped the self-introduction. It covered the hardest project, work with other teams, mentoring, receiving criticism, handling ambiguity and disagreement. The rejection came two days later. The candidate felt every coding question was answered and guessed that the way the solution was explained caused the result.

**Source note:** The reporter compared the problem to three LeetCode numbers that usually name unrelated problems. This entry treats that comparison as unreliable and does not depend on it.
