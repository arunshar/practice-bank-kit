# u099: Count palindrome-permutable paths from a node up to its ancestors

Kind: coding | Topic: trees, tries and linked lists | Roles: SWE (Jan 2026 page), not tagged on the Aug 2026 page | Level: not given | Round: online assessment | Reported: Jan 2026 and Aug 2026 | Mentions: 2 | Difficulty: hard

Source: two reported Uber interviews (Jan 2026 and Aug 2026). Both pages show the full statement. The Jan 2026 page names the online assessment, and its frequency label is "single report". The Aug 2026 page had the title "Disk Storage", and the Jan 2026 story also speaks of a disk that stores a tree.

Variant 2 is a question of its own. It comes from a third report (Mar 2026, online assessment and onsite coding, labeled "single report"). It is not counted in the 2 mentions.

## Problem

You get a tree with `n` nodes, numbered `0` to `n - 1`. Its edges are undirected, and node `0` is the root. Every node carries one lowercase English letter.

You also get a list of query nodes. For a query node `u`, look at every node `v` on the path from `u` up to the root. Both `u` and the root are included. The node `v` counts when the letters on the path from `u` to `v` (both ends included) can be reordered to read the same forwards and backwards. That is possible exactly when at most one letter appears an odd number of times.

Report the number of nodes that count, one number for each query.

**Function form (Jan 2026):** The inputs are `treeNodes`, the letters `s`, two arrays `treeFrom` and `treeTo`, and the array `queries`. Edge `i` joins `treeFrom[i]` and `treeTo[i]`. Return one answer per query, in query order. The page gives no function name, so this bank uses `palindrome_path_counts(tree_nodes, s, tree_from, tree_to, queries) -> list[int]`.

**Text format (Aug 2026):** The input holds `n`, then a string of `n` letters (character `i` belongs to node `i`), then `n - 1` lines `a b` with one edge each, then `q`, then `q` lines with one query node each. The output is one integer per line, in query order.

**Other signatures used here:** `count_palindrome_ancestors(labels, edges, queries) -> list[int]` takes the edges as a list of pairs. `solve(text) -> str` handles the text format. All three functions solve the same problem.

## Examples

Example 1 is on both pages. The only query is node 3, whose letters upward are `a`, `a`, `z`. All three paths count, because `a`, `aa` and `aaz` can each be reordered into a palindrome.

```
treeNodes = 4, s = "zaaa", treeFrom = [0, 0, 1], treeTo = [1, 2, 3], queries = [3]
output = [3]
```

The same data in the text format:

```
input           output
4               3
zaaa
0 1
0 2
1 3
1
3
```

Example 2 is from the Jan 2026 page.

```
treeNodes = 5, s = "abaca", treeFrom = [0, 0, 1, 1], treeTo = [1, 2, 3, 4], queries = [3, 4, 2, 0]
output = [1, 2, 2, 1]
```

- Node 3 has the upward paths `c`, `cb` and `cba`, and only the first one counts.
- Node 4 has the upward paths `a`, `ab` and `aba`, and the first and the third one count.
- Node 2 has the upward paths `a` and `aa`, and both count.
- Node 0 is the root, so its only path is `a`.

Example 3 is from the Aug 2026 page.

```
input           output
1               1
a
1
0
```

Example 4 is mine. The tree is one chain, so a path can fail in the middle and succeed again higher up.

```
labels  = "abab"
edges   = [(0, 1), (1, 2), (2, 3)]
queries = [3, 2, 0]
output  = [3, 2, 1]
```

## Constraints

- The Aug 2026 page has `1 <= n, q <= 2 * 10^5`. The Jan 2026 page has `1 <= n, q <= 10^5`. Plan for the larger limit.
- Every letter is between `a` and `z`.
- The edges form a tree, and an edge can name its two ends in either order.
- The tree can be one long chain, so its depth can reach `n`.

## Variants

1. **Root-to-leaf paths (mine):** Count the leaves whose whole path from the root can be reordered into a palindrome. Use `count_palindrome_leaf_paths(labels, edges) -> int`. On the tree of Example 1 the answer is `1`.
2. **All pairs, letters on edges (reported on its own, Mar 2026):** The tree is given as an array `parent`, where `parent[0] = -1` and node 0 is the root. The letter `s[i]` sits on the edge from node `i` to its parent, and `s[0]` is ignored. Count the unordered pairs of two different nodes whose path letters can be reordered into a palindrome. Use `count_palindrome_pairs(parent, s) -> int`.

   The three examples below are from the source.

   | `parent` | `s` | Output | Why |
   |---|---|---|---|
   | `[-1, 0, 0, 1, 1, 2]` | `"acaabc"` | 8 | The pairs are (0,1), (0,2), (1,3), (1,4), (1,5), (2,3), (2,5) and (3,5). |
   | `[-1, 0, 0, 0, 0]` | `"aaaaa"` | 10 | Every path holds only the letter `a`, so all 10 pairs count. |
   | `[-1, 0, 1]` | `"abc"` | 2 | The pairs are (0,1) and (1,2). The path from 0 to 2 holds `b` and `c`. |

   The limits are `1 <= n <= 10^5` with lowercase letters. A parent can have a larger number than its child, for example in `parent = [-1, 2, 0]`. The answer can be close to `5 * 10^9`, so say which integer type you use.

## Follow-ups

The pages show no follow-ups. These are my own practice questions.

1. New leaves are added while queries arrive. How do you answer each query without starting over?
2. The letter of a node can change between queries. What becomes harder?
3. A path now qualifies when at most `k` letters have an odd count. What changes?
4. The letters can be any Unicode characters. What changes?
5. For each query, also return the qualifying node `v` that is closest to the root.

## Assumptions

- **Single node path:** The node `v = u` is included. One letter is a palindrome, so every answer is at least 1.
- **Odd counts:** Zero odd letters and one odd letter both qualify. Two or more do not.
- **Order of queries:** Answers follow the query order. A repeated query gets the same answer again.
- **Empty query list:** Both pages say `q >= 1`. The code here returns an empty list for no queries.
- **Invalid input:** The code raises `ValueError` for an empty tree, a letter outside `a` to `z`, a node number outside `0` to `n - 1`, a wrong number of edges, or edges that do not connect every node. The function form also raises it when `s` does not have `tree_nodes` letters or when the two edge arrays differ in length.
- **Text input:** Numbers use the ASCII digits only. Tokens may be separated by any whitespace. Missing or extra tokens raise `ValueError`. The output string has no final newline.
- **Leaf (variant 1):** A leaf is a node with no children. The root is a leaf only when `n = 1`.
- **Single node (variant 2):** One node has no pair, so the answer is 0. The character `s[0]` is not checked, because no edge uses it.
