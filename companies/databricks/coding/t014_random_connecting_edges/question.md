# t014: Uniformly random edges to connect node groups

- **Kind:** coding
- **Topic:** graph traversal, topological order and union-find
- **Roles:** SWE
- **Level:** untagged
- **Round:** not shown, 55 minutes, hard
- **Reported month:** not shown
- **Mentions:** 2 (listing count)
- **Source:** a reported Databricks interview (month not shown). Only a one-sentence listing summary was available. The signatures, examples, limits, variants and follow-ups below are ours.

## Problem

The nodes of an undirected graph are split into several groups. Each group is already connected inside, and no edge runs between two groups.

Return a set of new edges that joins all the groups into one connected graph and uses as few edges as possible. Many sets of that smallest size can exist. Choose one at random so that every valid set has exactly the same probability.

```python
def random_connecting_edges(groups, rng=None) -> list[tuple]: ...
```

`groups` is a list of lists of node labels. `rng` is a `random.Random` object, and every random choice must come from it. The function returns a list of `(u, v)` pairs.

## Examples

The source gives no examples, so all of these are ours.

**Example 1:** `groups = [[1], [2, 3]]` has two valid answers, `{1-2}` and `{1-3}`. Each one must appear with probability 1/2.

**Example 2:** `groups = [["a"], ["b"], ["c", "d"]]` has eight valid answers, so each one must appear with probability 1/8.

```text
a-b, a-c      a-b, a-d
a-b, b-c      a-b, b-d
a-c, b-c      a-c, b-d
a-d, b-c      a-d, b-d
```

**Example 3:** `groups = [[1, 2, 3]]` is already connected, so the answer is `[]`.

**Example 4:** `groups = [[0], [1], [2], [3]]` has 16 valid answers, and each one has three edges.

## Constraints

These limits are ours.

- There can be up to 200,000 nodes and up to 200,000 groups.
- Labels are hashable, and no label appears twice.
- The probabilities must be equal in exact terms, given a perfect `rng`. A result that is only close to uniform is wrong.

## Variants

The source reports no variants. We added these three.

1. **Count the answers:** `count_connecting_edge_sets(groups)` returns the number of valid answers as an exact integer. The four examples give 2, 8, 1 and 16.
2. **Pick an answer by index:** `connecting_edge_set_at(groups, index)` accepts `0 <= index < count` and returns a valid answer. Different indices must give different answers, so the indices together cover every valid answer once. The numbering is your choice.
3. **Start from a graph:** `random_connecting_edges_for_graph(n, edges, rng=None)` gets nodes `0` to `n - 1` and an edge list. The groups are not given. It returns a uniformly random smallest set of extra edges that makes the graph connected.

## Follow-ups

The source reports no follow-ups. These are the ones we would expect.

1. Why is it not enough to keep adding a random edge between two different groups until the graph is connected?
2. Why is it not enough to choose a uniformly random tree over the groups and then a random node for each edge end?
3. How would you test that the output is uniform?
4. The groups hold billions of nodes, and you know only their sizes. What changes?
5. Some pairs of nodes may not be joined. Does the method still work?
6. How many random bits does the task need, and does the choice of generator matter?

## Assumptions

- **Input form:** The base function gets the groups directly, because the summary speaks of given components. Variant 3 covers the edge-list form.
- **Edges:** Edges are undirected. `(u, v)` and `(v, u)` are the same edge, and the order of the returned list has no meaning. Two answers are equal when they hold the same set of edges.
- **Allowed edges:** Any node of one group may be joined to any node of another group.
- **Connected or empty input:** One group, or no groups at all, returns `[]`. The count is 1, because the empty set is the only answer.
- **Bad groups:** An empty group raises `ValueError`. A label that appears twice, in one group or in two, also raises `ValueError`.
- **Bad index:** An index that is not a plain integer, is negative, or is not below the count raises `ValueError`.
- **Bad graph:** `n` must be an integer that is at least 0, and every endpoint must be an integer from 0 to `n - 1`. Booleans do not count as integers. Anything else raises `ValueError`. Self-loops and repeated edges are allowed and change nothing.
- **Randomness:** When `rng` is `None`, the function creates its own `random.Random()`. The same seed and the same input give the same answer. The input is never changed.
