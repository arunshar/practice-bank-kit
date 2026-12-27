# f054: Longest univalue path

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty medium | roles SWE | level not stated | round not stated | reported month not stated | mentions 1 (single report)

**Source:** a reported Snowflake interview (month not stated). Only a one-sentence summary was available. It gives the task and nothing else, so the examples, limits, variants and follow-ups below do not come from the source.

## Problem

You receive the root of a binary tree in which every node holds an integer. A path walks along parent and child links and visits no node twice. A path is allowed only when every node on it holds the same value.

Return the length of the longest allowed path. The length is the number of links that the path uses. The path may start and end at any nodes, and it may or may not pass through the root.

Write `longest_same_value_path(root)`. A node has the fields `val`, `left` and `right`, and a missing child is `None`.

## Examples

The source shows no examples. The first row is the usual example for the standard form of this problem, and the other rows are mine. Trees are written level by level, and `null` marks a missing child.

| Tree | Result | Reason |
|---|---|---|
| `[5, 4, 5, 1, 1, null, 5]` | 2 | The three nodes with value 5 on the right side form the path. |
| `[2, 9, null, 9, 9, 9, null, null, 9]` | 4 | Five nodes with value 9 form a path that misses the root. |
| `[3, 1, 3, 3]` | 1 | The lower left 3 is cut off from the other two by the 1. |
| `[7, 7, 7, 7, 7]` | 3 | The path goes from a lowest node up to the root and down to its right child. |
| `[1, 2, 3]` | 0 | No two linked nodes match, so the best path is a single node. |
| `[]` | 0 | The empty tree is defined to give 0. |

## Constraints

The source states no limits. I chose these:

- The tree has 0 to $10^5$ nodes.
- The tree may be one long chain, so its height can reach $10^5$.
- Values are integers of any sign, and they may repeat.

## Variants

These are all mine:

1. **Return the path itself:** Return the list of nodes along one longest allowed path, in order from end to end. Write `longest_same_value_nodes(root)`. For the first example it returns the three nodes with value 5. The empty tree gives `[]`.
2. **Downward paths only:** The path must start at a node and move only from parent to child. Return its largest length. Write `longest_same_value_descent(root)`. The tree `[7, 7, 7, 7, 7]` gives 2, and the second example gives 2.
3. **Tree given as edges:** The nodes are labeled `0` to `n - 1`, `values[i]` is the value of node `i`, and a node may have any number of neighbors. You also receive `n - 1` undirected pairs of labels. Return the length of the longest allowed path. Write `longest_same_value_edges(values, edges)`.
   - `values = [1, 1, 1, 1, 2]` and `edges = [(0, 1), (0, 2), (0, 3), (3, 4)]` give 2.
   - `values = [4, 4, 4, 4, 4, 6, 4]` and `edges = [(0, 1), (1, 2), (2, 3), (1, 4), (4, 5), (5, 6)]` give 3. The 6 blocks the longer path.

## Follow-ups

These are all mine:

1. What changes if the length must count nodes instead of links?
2. What happens to your code on a chain of $10^5$ nodes?
3. The value of one node changes, and you need the new answer. How do you avoid reading the whole tree again?
4. The tree is stored as a table with the columns `id`, `parent_id` and `value`, and it does not fit in memory on one machine. How would you compute the answer?
5. How would you report the longest path for each distinct value?

## Assumptions

- **Length unit:** The length counts links between nodes. The source does not say, so confirm this first.
- **Zero-length path:** A single node is an allowed path of length 0. The empty tree also gives 0.
- **Touching rule:** Two equal values belong to one path only when every node between them also holds that value.
- **Ties:** Several paths can share the largest length. The length functions are not affected. `longest_same_value_nodes` may return any one of them, in either direction.
- **Values:** Values are compared with `==`.
- **Binary tree input:** The functions trust that the nodes form a real tree, so no node is shared and there is no cycle.
- **Edge input:** With no values, the edge list must be empty and the answer is 0. A label that is not an integer from `0` to `n - 1` raises `ValueError`, and `True` and `False` are not accepted as labels. A list that does not form one tree also raises `ValueError`, for example because of a wrong number of edges, a self-loop, a repeated edge or a cycle.
- **Input safety:** No function changes its input.
