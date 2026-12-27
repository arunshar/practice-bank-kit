# w025: Do parent-child edges form a forest

**Kind:** coding | **Topic:** graph traversal, topological order and union-find, graphs | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported month:** Jun 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (Jun 2026). The source gives a short description and a list of test ideas. It gives no function signature and no input limits.

## Problem

You receive a directed graph as a list of edges. Each edge is a pair `(parent, child)`. Decide whether the graph is a valid forest, and return `True` or `False`.

A forest is a set of separate trees, and a single tree counts as a forest. A tree has one root with no parent. Exactly one directed path leads from that root to each node of the tree, and separate trees share no nodes.

You must also design your own test cases during the round. The source says that offering them without being asked is part of the grade. The whole round runs under screen sharing, so all of your work stays on the screen.

Implement these functions:

- `is_forest(edges)` returns the yes or no answer.
- `is_forest_second_method(edges)` returns the same answer by a different method. The source suggests this as practice, so that you can check one method against the other.
- `count_trees(edges, nodes=())` returns the number of trees, or `None` when the graph is not a forest. The source mentions the count only in passing. The `nodes` argument is an addition of this bank, and it lists nodes that may have no edges.
- `first_bad_edge(edges)` returns the index of the first edge that stops the edges read so far from being a forest, or `None`. This function is also an addition of this bank.

## Examples

The source names the seven cases below and writes out only the self-loop `(a, a)` and the cycle a to b to c to a. The other labels are ours. The source implies the results for rows 1 to 6 through its definition and its reject rule. The result for row 7 is our choice.

| # | Case | Edges | `is_forest` | `count_trees` | `first_bad_edge` |
|---|---|---|---|---|---|
| 1 | One tree | `[("a","b"), ("a","c"), ("b","d")]` | `True` | 1 | `None` |
| 2 | Two separate trees | `[("a","b"), ("x","y")]` | `True` | 2 | `None` |
| 3 | A node with two parents | `[("a","c"), ("b","c")]` | `False` | `None` | 1 |
| 4 | A self-loop | `[("a","a")]` | `False` | `None` | 0 |
| 5 | A longer cycle | `[("a","b"), ("b","c"), ("c","a")]` | `False` | `None` | 2 |
| 6 | A duplicate edge | `[("a","b"), ("a","b")]` | `False` | `None` | 1 |
| 7 | Empty input | `[]` | `True` | 0 | `None` |

This bank adds two more examples:

| # | Case | Edges | `is_forest` | `count_trees` | `first_bad_edge` |
|---|---|---|---|---|---|
| 8 | A good tree beside a cycle | `[("r","s"), ("a","b"), ("b","a")]` | `False` | `None` | 2 |
| 9 | Child edges listed before their parent edges | `[("c","d"), ("b","c"), ("a","b")]` | `True` | 1 | `None` |

## Constraints

The source gives no limits. This bank uses the following limits for practice:

- The list has up to 200,000 edges, and one path can be that long.
- Each label is a non-empty string. The edges can arrive in any order.

## Variants

The source reports no variants. This bank adds two small ones, which are the tree count with extra nodes and the first bad edge.

## Follow-ups

The source reports no follow-ups. These are likely ones, written for this bank:

1. What changes if the edges have no direction?
2. What if the graph must be one single tree?
3. What if nodes without edges matter?
4. How would you show the user the actual cycle?
5. What if duplicate edges are harmless and should be ignored?
6. What if edges arrive one at a time, and some are later removed?
7. What if the graph does not fit in the memory of one machine?

## Assumptions

- **Empty input:** It returns `True` with zero trees. The source calls this a point to clarify, and its wording "one or more trees" could also support `False`. Say your choice aloud.
- **Duplicate edge:** It returns `False`. The source rejects any node that is listed as a child more than once, and a repeated edge does that.
- **Self-loop:** It returns `False`, because the node would be its own parent.
- **Nodes:** The nodes are the labels that appear in the edges. Labels in the `nodes` argument of `count_trees` are added to them, and a repeated label there counts once.
- **Labels:** Labels are compared exactly, so `"a"` and `"A"` are different nodes. Spaces are not removed.
- **Bad input:** An edge must be a tuple or a list of exactly two non-empty strings. Any other edge or label raises `ValueError`, even when an earlier edge already breaks the forest.
- **First bad edge:** The index counts from zero in the given order. A different order can give a different index, but it does not change the yes or no answer.
- **Input safety:** The functions do not change the input list.
