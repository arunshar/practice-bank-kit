# g054: Minimum-cost tree disconnection (cut the root from every leaf)

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE (useful for Research Engineer prep) | level not stated | round phone screen in Google Docs, no framework supplied | reported Sep 2026 | mentions 1 | difficulty untagged (tree, dynamic programming)

## Problem

You receive a binary tree whose edges carry non-negative integer weights. You may delete edges. After the deletions, the root must not be able to reach any leaf of the original tree. Return the smallest possible total weight of the deleted edges.

The set of target leaves is fixed by the original tree. Deleting an edge can turn an internal node into a node with no children, but that node does not become a new target leaf. The node count and the total weight both fit in a signed 32-bit integer. You also need to state the time and space complexity and talk through your test cases.

The source is a reported Google interview (Sep 2026). The candidate defined the tree node class, and the interviewer asked the candidate to think out loud while coding.

## Examples

The edge `P --w--> C` means that node `C` is a child of node `P` and the edge between them has weight `w`.

| Tree | Answer | Why |
|---|---|---|
| `A --3--> B`, `A --5--> C` (B and C are leaves) | 8 | Both leaves hang directly off the root, so both edges must go. |
| `A --10--> B`, `B --2--> D`, `B --4--> E` (D and E are leaves) | 6 | Cutting the two lower edges costs 2 + 4 = 6, which beats cutting the single edge of weight 10. |
| `A --(-1)--> B --(-1)--> C` (follow-up only, C is the leaf) | -2 | With negative weights, cutting both edges costs -2. Cutting only the first edge already separates the root from the leaf, but it costs only -1, which is larger. |

The first two rows are illustrative examples written for this entry. The third row is the example from the report.

## Variants

1. **General (n-ary) tree:** Each node may have any number of children. The same idea applies with a sum over all children.
2. **Return the cut set:** Return the list of edges to delete as well as the total cost.
3. **Negative weights allowed:** This is the main follow-up, described below.

## Follow-ups

1. Allow negative edge weights. Does the original algorithm still give the right answer? If it does not, give a counterexample and fix it.
2. What is the space cost once you count the recursion stack? What happens on a chain of $n$ nodes?
3. Which test cases would you write, given that you cannot run the code in Google Docs?
4. What should the function return for an empty tree and for a tree with a single node?

## Assumptions

**Assumptions:**

- A leaf is a node with no children in the original tree. A root with one child is not a leaf.
- An empty tree returns 0, because there is no leaf to separate.
- A single node is both root and leaf, so it can never be separated from itself. The code returns `math.inf` in this case and the caller must check for it. Raising an error is an equally fair choice if the interviewer prefers it.
- In the non-negative version every weight is at least 0. The code does not reject negative weights there, but its answer is only guaranteed for non-negative input.
- Python integers do not overflow. The stated bound keeps the answer inside a signed 32-bit integer, because the answer never exceeds the total weight. In Java or C++ a 64-bit sum is still the safer choice, and infinity should be a sentinel such as `Long.MAX_VALUE` that is never added to. The large-weight test in the bank goes past the 32-bit bound on purpose to check this.
- Edge weights live on the child, as `left_w` and `right_w` fields of the parent node. This matches a hand-written node class in a phone screen.
