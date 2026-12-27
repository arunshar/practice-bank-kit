# b051: Largest total weight of non-adjacent nodes

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE (TikTok infrastructure) | **Level:** untagged | **Round:** first coding question of a four-round loop | **Reported month:** Oct 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (Oct 2026). Only part of the question was available. The source rebuilt the problem for a general graph and guessed the limits, and its hints and test cases were not available. The candidate later said that the real input was a tree and pointed to a known problem, which reads as LeetCode 337 (House Robber III). This entry therefore uses the tree as the base problem and keeps the general graph as a variant.

## Problem

You are given a tree with $n$ nodes, labeled 0 to $n - 1$. Each node has an integer weight, and the edges come as a list of label pairs with no direction.

Pick any set of nodes such that no two picked nodes are joined by an edge. In a rooted tree this means that no picked node is the parent or the child of another picked node. The empty set is allowed, and its total is 0.

Return the largest total weight of a legal set. Write `max_weight_tree(weights: list[int], edges: list[tuple[int, int]]) -> int`.

## Examples

This example comes from the source:

| weights | edges | result | picked nodes |
|---|---|---|---|
| `[3, 2, 5, 4]` | `(0,1) (1,2) (2,3)` | `8` | 0 and 2 |

These examples are mine:

| weights | edges | result | what it covers |
|---|---|---|---|
| `[5, 1, 1, 5]` | `(0,1) (1,2) (2,3)` | `10` | two skipped nodes in a row |
| `[10, 4, 4, 4]` | `(0,1) (0,2) (0,3)` | `12` | the heaviest node is not picked |
| `[4, -7, 6]` | `(0,1) (1,2)` | `10` | a negative weight in the middle |
| `[-3, -1]` | `(0,1)` | `0` | the empty set wins |

## Constraints

- **Weights:** Each weight is an integer from $-10^9$ to $10^9$. The source guessed this range, and it was not confirmed.
- **Tree size:** The source gives no limit on the number of nodes or on the depth.
- **Edges:** No edge joins a node to itself, and no edge is repeated.

## Variants

1. **Binary tree given by its root (the closest match to the reported question):** Each node has the fields `val`, `left` and `right`, and a missing child is `None`. Write `max_weight_binary_tree(root) -> int`. The source gives no example for this form. These examples are mine, in level order with `null` for a missing child:

   | tree | result |
   |---|---|
   | `[4,1,2,6,5,null,3]` | `18` |
   | `[9,2,3]` | `9` |
   | `[-2,-1]` | `0` |

2. **General graph with few vertices (the version in the source):** The edges can now form cycles. The source assumes $1 \le n \le 25$ and $0 \le m \le n(n-1)/2$ for $m$ edges, and it says that these limits are its own guess. Write `max_weight_graph(weights, edges) -> int`. The source example above also applies here. These examples are mine:

   | weights | edges | result |
   |---|---|---|
   | `[2, 3, 4]` | `(0,1) (1,2) (0,2)` | `4` |
   | `[4, 5, 1, 6, 2]` | `(0,1) (1,2) (2,3) (3,4) (4,0)` | `11` |

3. **Text input (from the source):** The first line holds `n m`, the second line holds the $n$ weights, and each of the next $m$ lines holds one edge `u v`. Write `solve_text(text: str) -> int` for any graph in this format. A large input without cycles must still finish quickly. That last rule is mine.

## Follow-ups

The source reports no follow-up. All of these are mine.

1. Return the picked nodes as well as the total. Write `max_weight_tree_vertices(weights, edges) -> tuple[int, list[int]]`.
2. What happens when the tree is 50,000 levels deep?
3. What changes when the input is a tree plus one extra edge?
4. Can the general graph version handle 40 vertices or more?
5. How would you support many weight updates, with the new best total after each one?

## Assumptions

- **Structure:** The base problem uses a tree, because the candidate later said so. The input format was not reported, so I use an edge list for the base problem and a root node for variant 1.
- **Several trees:** The edge-list tree functions also accept separate trees and add up their best totals. They raise `ValueError` when the edges contain a cycle.
- **Negative weights:** The source does not say whether the tree version allows them. All functions accept them, and the empty set keeps every result at 0 or more.
- **Empty input:** Zero nodes, or a root of `None`, gives 0.
- **Touching rule:** Only a direct edge blocks a pair. Two nodes that share a neighbor may both be picked.
- **Ties:** The total is the same for every best set, so ties matter only for follow-up 1. Any best set should be fine in an interview, but the tests here expect one fixed choice. The reference roots each tree at its smallest label and picks a node only when that is strictly better than leaving it out. For `[5, 5]` with the edge `(0,1)`, it returns `(5, [1])`.
- **Zero weight:** The rule above means that a node with weight 0 or less is never in the returned set.
- **Order of picked nodes:** The labels are sorted in increasing order.
- **Bad edges:** A label outside 0 to $n - 1$, an edge from a node to itself, or a repeated edge in either direction raises `ValueError`.
- **Bad text:** The text version accepts only ASCII digits with an optional minus sign. It raises `ValueError` for any other token, for a negative `n` or `m`, or when the count of numbers does not match `n` and `m`. Line breaks count as ordinary spaces, and `n = 0` is allowed.
- **Binary tree input:** The root leads to a real tree with no shared nodes. The functions do not check this.
- **Input is kept:** No function changes its input.
