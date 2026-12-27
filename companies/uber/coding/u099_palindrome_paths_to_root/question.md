# u099: Count palindrome-permutable paths from a node up to its ancestors

Kind: coding | Topic: trees, tries and linked lists | Roles: not tagged | Level: not given | Round: online assessment (inferred from a linked report title) | Reported: Aug 2026 | Mentions: 1

Source: a reported Uber interview (Aug 2026). The source page title was "Disk Storage", which does not match this problem. The source gave the full statement.

## Problem

You get a tree with `n` nodes, numbered `0` to `n - 1`. Its edges are undirected, and node `0` is the root. Every node carries one lowercase English letter.

You also get a list of query nodes. For a query node `u`, look at every node `v` on the path from `u` up to the root. Both `u` and the root are included. The node `v` counts when the letters on the path from `u` to `v` (both ends included) can be reordered to read the same forwards and backwards. That is possible exactly when at most one letter appears an odd number of times.

Report the number of nodes that count, one number for each query.

**Text format of the source:** The input holds `n`, then a string of `n` letters (character `i` belongs to node `i`), then `n - 1` lines `a b` with one edge each, then `q`, then `q` lines with one query node each. The output is one integer per line, in query order.

**Python signatures used here:** `count_palindrome_ancestors(labels, edges, queries) -> list[int]` is the main function. `solve(text) -> str` handles the text format.

## Examples

Example 1 is from the source. The only query is node 3, whose letters upward are `a`, `a`, `z`.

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

Example 2 is from the source.

```
input           output
1               1
a
1
0
```

Example 3 is mine. The tree is one chain, so a path can fail in the middle and succeed again higher up.

```
labels  = "abab"
edges   = [(0, 1), (1, 2), (2, 3)]
queries = [3, 2, 0]
output  = [3, 2, 1]
```

## Constraints

- `1 <= n, q <= 2 * 10^5`
- Every letter is between `a` and `z`.

## Variants

The source showed no variants. These two are my own practice additions. Each is close to a problem that the source page listed as similar.

1. **Root-to-leaf paths:** Count the leaves whose whole path from the root can be reordered into a palindrome. Use `count_palindrome_leaf_paths(labels, edges) -> int`. On the tree of Example 1 the answer is `1`.
2. **All pairs, letters on edges:** The tree is given as `parent`, where `parent[0] = -1`. The letter `s[i]` sits on the edge from node `i` to its parent, and `s[0]` is ignored. Count the pairs `u < v` whose path letters can be reordered into a palindrome. Use `count_palindrome_pairs(parent, s) -> int`. For `parent = [-1, 0, 0, 1, 1, 2]` and `s = "acaabc"` the answer is `8`.

## Follow-ups

The source showed no follow-ups. These are my own practice questions.

1. New leaves are added while queries arrive. How do you answer each query without starting over?
2. The letter of a node can change between queries. What becomes harder?
3. A path now qualifies when at most `k` letters have an odd count. What changes?
4. The letters can be any Unicode characters. What changes?
5. For each query, also return the qualifying node `v` that is closest to the root.

## Assumptions

- **Single node path:** The node `v = u` is included. One letter is a palindrome, so every answer is at least 1.
- **Odd counts:** Zero odd letters and one odd letter both qualify. Two or more do not.
- **Order of queries:** Answers follow the query order. A repeated query gets the same answer again.
- **Empty query list:** The source says `q >= 1`. The code here returns an empty list for no queries.
- **Invalid input:** The code raises `ValueError` for an empty tree, a letter outside `a` to `z`, a node number outside `0` to `n - 1`, a wrong number of edges, or edges that do not connect every node.
- **Text input:** Numbers use the ASCII digits only. Tokens may be separated by any whitespace. Missing or extra tokens raise `ValueError`. The output string has no final newline.
- **Leaf (variant 1):** A leaf is a node with no children. The root is a leaf only when `n = 1`.
