# g014: Sum of Distances in a Tree, with Re-Root DP and Weighted Edges

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE | level new grad PhD (weighted version) | round onsite coding, Round 1, 45 minutes | reported Oct 2026 to Dec 2026, last asked Oct 2026 | mentions 2 | difficulty Hard (tree, DP, DFS)

## Problem

You are given an undirected tree with `n` nodes labeled `0` to `n - 1`. The tree has exactly `n - 1` edges, so every pair of nodes is joined by one unique path. For each node `u`, compute the sum of the path lengths from `u` to every other node. Return these sums as an array `ans`, where `ans[u]` belongs to node `u`.

The interviewer wants the slow baseline first. That baseline runs a BFS or DFS from every node and costs $O(n^2)$. After that, the candidate should derive the $O(n)$ two-pass re-rooting dynamic program.

## Examples

**Example 1:** `n = 6`, edges `[[0,1],[0,2],[2,3],[2,4],[2,5]]`. The answer is `[8, 12, 6, 10, 10, 10]`. Node 0 reaches node 1 in 1 step, node 2 in 1 step, and nodes 3, 4 and 5 in 2 steps each, so its total is 8.

**Example 2 (weighted):** `n = 3`, edges `0 1 2` and `1 2 3`. The answer is `7 5 8`. Node 0 adds 2 and 5, node 1 adds 2 and 3, and node 2 adds 5 and 3.

## Variants

**Variant 1, weighted edges:** A reported Google interview (Oct 2026) used this version in a new grad PhD onsite. Each edge `(u, v, w)` carries a positive weight, and the distance between two nodes is the sum of the weights on their path. The unit-weight transition does not apply directly, so the candidate must re-derive it. The reported input is `n` on the first line, followed by `n - 1` lines of the form `u v w`. The output is `n` integers on one line, where the value at position `u + 1` is the answer for node `u`. The constraints are $1 \le n \le 200000$, $0 \le u, v < n$, and $1 \le w \le 10^9$. Sums can exceed 32 bits. The practice version for this version said its format and examples were a reconstruction.

## Follow-ups

1. State the brute force and its cost in under 10 minutes, then optimize. The interviewer rewarded this order.
2. Re-derive the transition for weighted edges. Candidates who had memorized only the unit formula struggled here.
3. Write the solution without recursion. A recursive DFS overflows the call stack on a chain of 200000 nodes.
4. Prove that the re-rooting step is correct, by induction over the edge that separates the child's subtree from the rest of the tree.
5. Explain how large the answers can get and which integer type you need.

## Assumptions

- **Empty input:** `n = 0` returns an empty list. The weighted constraints say `n >= 1`, but the code accepts `n = 0` anyway.
- **Single node:** `n = 1` returns `[0]`, because there are no other nodes.
- **Valid tree:** The input is a connected tree with exactly `n - 1` edges and no duplicates or self-loops. The code does not validate this.
- **Weights:** Every weight is a positive integer. The method also works for zero weights, and Python integers cannot overflow.
- **Text format:** Tokens may be split by any whitespace. The output is the `n` answers on one line, separated by single spaces.
- **Root choice:** The code roots the tree at node 0. Any root gives the same answers.
- **Same interview or not:** The record does not say whether the Round 1 report and the weighted report came from one interview. This entry treats the weighted form as the version to prepare.
