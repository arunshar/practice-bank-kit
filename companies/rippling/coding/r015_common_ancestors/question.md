# r015: Common ancestors of two nodes in a directed acyclic graph

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** intern | **Round:** intern coding interview, 45 to 60 minutes | **Reported:** Sep 2026 (the interview is tagged Oct to Dec 2025) | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported Rippling interview (Sep 2026). The candidate wrote only one line, which said that it was a simple graph question on common ancestors. The candidate passed. The rules, the input format, the limits and Example 1 come from a full problem that the source attached to that line, and the interview did not confirm them. The hints and test cases were not available. Parts of the answer are adapted from the amazon bank (a080), which asks a related question.

## Problem

You are given a directed graph with `n` nodes, labeled `0` to `n - 1`, and `m` edges. The graph has no directed cycle. An edge `u v` says that `u` is a direct parent of `v`.

Node `x` is an ancestor of node `y` when you can go from `x` to `y` by following one or more edges in their direction. A node is not its own ancestor.

Two nodes `a` and `b` are given. Find every node that is an ancestor of both, and report the labels in ascending order.

Implement `common_ancestors(n, edges, a, b)`. It returns a list of labels.

The source version reads plain text in this layout and prints the labels on one line. It prints an empty line when there is no common ancestor.

```text
n m
u1 v1
...
um vm
a b
```

Implement `common_ancestors_text(text)` for that format. It takes the input text and returns the output line without its line break.

## Examples

**Example 1 (source):**

```text
Input:
6 6
0 2
1 2
0 3
1 3
2 4
3 5
4 5

Output:
0 1
```

Nodes 0 and 1 both lead to 4 through 2, and both lead to 5 through 3. The first line promises six edges, so the last pair `4 5` is the query and not an edge.

**Example 2 (mine):** Use `n = 7` and `edges = [[0,1],[1,2],[1,3],[2,4],[3,4],[2,5]]`.

```text
      0        6
      |
      1
     / \
    2   3
   / \ /
  5   4
```

| a, b | answer | reason |
|---|---|---|
| 4, 5 | [0, 1, 2] | Node 2 is a parent of both. |
| 2, 4 | [0, 1] | Node 2 is above 4, but it is not its own ancestor. |
| 3, 5 | [0, 1] | They meet at 1, and 0 is above it. |
| 4, 4 | [0, 1, 2, 3] | These are all the ancestors of 4. |
| 0, 4 | [] | Node 0 has no ancestors. |
| 4, 6 | [] | Node 6 has no edges. |

## Constraints

These limits come from the source, and the interview did not confirm them.

- `2 <= n <= 2 * 10^5`
- `0 <= m <= 2 * 10^5`
- The graph is guaranteed to have no directed cycle.

## Variants

The source shows no variants. These three are mine.

1. **Lowest ones only (mine):** Return only the common ancestors that have no path to another common ancestor. A general graph can have several. Implement `lowest_common_ancestors(n, edges, a, b)`. Example 1 gives `[0, 1]`. In Example 2, the pair 4 and 5 gives `[2]`, and the pair 4 and 4 gives `[2, 3]`.
2. **Tree version (mine):** The trend guide lists "tree" as a keyword for this question, so the interview may have used a tree. Each node now has at most one parent, and `parents[v]` holds it, or `None` for a root. There may be several roots. Return the deepest common ancestor, or `None`. Use only a constant amount of extra memory. Implement `nearest_common_ancestor_in_forest(parents, a, b)`. For `parents = [None, 0, 0, 1, 1, 3, None, 6]`, the pair 5 and 4 gives 1, the pair 3 and 5 also gives 1, and the pair 7 and 5 gives `None`.
3. **More than two nodes (mine):** Return the nodes that are ancestors of every node in a group. Implement `common_ancestors_of_group(n, edges, nodes)`. In Example 2, the group `[3, 4, 5]` gives `[0, 1]`.

## Follow-ups

The source lists no follow-ups. These five are mine.

1. The graph is fixed and many queries arrive. What do you prepare in advance, and when does that stop being practical? Implement `common_ancestors_for_queries(n, edges, queries)`, which returns one list per query.
2. The caller only needs to know whether any common ancestor exists. What changes?
3. The input might contain a cycle. What happens to your code, and how do you detect the cycle?
4. New edges arrive between queries. What changes?
5. The edges are stored in a database table and do not fit in memory. How do you answer one query?

## Assumptions

- **Graph or tree:** The base problem uses a general graph, so a node may have any number of parents. Variant 2 covers the tree.
- **Own ancestor:** A node is never its own ancestor. When `a` is above `b`, the answer leaves out `a` and keeps the ancestors of `a`.
- **Same node twice:** The source does not cover `a = b`. The answer is then every ancestor of that node, without the node itself.
- **Labels:** A label is an integer from 0 to `n - 1`. A negative label, a label of `n` or more, a boolean or any other type raises `ValueError`. The check covers edges, queries, groups and parent lists.
- **Number of nodes:** `n` is an integer of at least 1, and anything else raises `ValueError`. The code accepts `n = 1` and does not enforce the upper limits.
- **Pairs:** Each edge and each query in a list is a list or tuple with exactly two labels. Anything else raises `ValueError`.
- **Repeated edges:** The same edge may appear twice, and the copy has no effect.
- **Cycles:** The source guarantees that there are none. The functions that take edges raise `ValueError` for any directed cycle, and this includes an edge such as `[1, 1]`. The tree version raises it only for a cycle that `a` or `b` leads into.
- **Text input:** Any white space may separate the numbers. Each number uses the ASCII digits 0 to 9 without a sign. The text must hold exactly `2 + 2m + 2` numbers. Anything else raises `ValueError`.
- **Text output:** One space separates the labels, and there is no space at the end. With no common ancestor, the function returns an empty string, and the caller prints it as an empty line.
- **Lowest ones:** Several nodes can qualify, and all of them are returned in ascending order. No tie rule is needed.
- **Group:** An empty group raises `ValueError`. A repeated label has no effect. A group of one node returns the ancestors of that node.
- **Query list:** An empty query list returns an empty list.
