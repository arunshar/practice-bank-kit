# p012: Count the nodes in a chain from any node

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, Infra Eng (ASE storage infrastructure) | **Level:** untagged | **Round:** 45-minute hiring manager phone screen, second of two easy coding tasks after behavioral questions | **Difficulty:** easy | **Frequency:** single report | **Reported:** Oct 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Oct 2026). The candidate's own report gives this task in two short sentences. A practice version of the same task adds the exact rules, the array input format, the example and the size limit. The label "practice rule" below marks everything that comes from that version.

## Problem

Someone hands you one node of a chain. A node knows only its left neighbor and its right neighbor. There is no head pointer, no stored length and no list of all nodes.

Return the total number of nodes in the chain, and write test cases for your code.

Practice rules:

- The chain is finite and has no cycle.
- The node you hold can be at either end or anywhere between.
- Links agree in both directions. If B is the right neighbor of A, then A is the left neighbor of B.
- The left link of the leftmost node and the right link of the rightmost node are null.
- The count for an empty chain is 0.
- You may not change the chain, and you may reach other nodes only through neighbor links.
- You may use only O(1) extra space.

The practice version passes the chain as three values:

- `left[i]` is the ID of the left neighbor of node `i`, or -1 when there is none.
- `right[i]` is the ID of the right neighbor of node `i`, or -1 when there is none.
- `start` is the ID of the node you hold, or -1 for an empty chain.

All IDs belong to one valid chain, but they do not have to follow its order. The practice version reads the three values from one JSON object with the keys `left`, `right` and `start`. The arrays exist only to carry the input. The code may not get its answer from the array length or by listing the IDs.

Write these functions:

- `count_nodes(start)` takes a `Node` object or `None`.
- `count_nodes_from_arrays(left, right, start)` takes the array form.

## Examples

This example comes from the source (practice version):

| left | right | start | Output | Reason |
|---|---|---|---|---|
| `[-1, 0, 1]` | `[1, 2, -1]` | `1` | `3` | Node 1 is in the middle and has one node on each side. |

These examples are mine:

| left | right | start | Output | Reason |
|---|---|---|---|---|
| `[]` | `[]` | `-1` | `0` | The chain is empty. |
| `[-1]` | `[-1]` | `0` | `1` | The only node has no neighbors. |
| `[2, -1, 1]` | `[-1, 2, 0]` | `0` | `3` | The chain order is 1, 2, 0, and you hold its right end. |
| `[-1, 0]` | `[1, -1]` | `0` | `2` | You hold the left end. |

## Constraints

- The number of nodes satisfies 0 <= n <= 200000 (practice rule).
- Extra space is O(1), not counting the input (practice rule).
- The chain must be unchanged when the function returns (practice rule).

## Variants

The source gives no variants. This one is mine, and it covers a point that the report leaves open.

1. **The chain may be a ring:** The two ends may be joined, so that no link is null. Write `count_chain_or_ring(start)`, which returns the number of nodes in either shape. It must also raise `ValueError` when it follows a link that the neighbor does not return. The O(1) space rule still holds.

## Follow-ups

1. **From the source:** Write the test cases. The practice version asks for an empty chain, a single node, and starts at each end and in the middle.
2. **Mine:** How would you handle a chain where some links are corrupted?
3. **Mine:** What changes if each node is a separate machine that can only send messages to its two neighbors?
4. **Mine:** What if other threads insert or remove nodes while you count?
5. **Mine:** What if callers ask for the count very often?

## Assumptions

The report does not say where the start node is, whether the chain can form a ring, or what an empty chain returns. In the interview, ask about all three.

- **Start position:** The start node can be anywhere in the chain (practice rule).
- **Shape:** The base problem has no ring (practice rule). `count_nodes` relies on this and does not check it, so a ring would make it run forever. Use the variant when a ring can occur.
- **Empty chain:** `count_nodes(None)` returns 0. A `start` of -1 returns 0 whatever the arrays hold, because you hold no node.
- **Identity:** Two nodes are the same only when they are the same object. Nodes carry no value.
- **Single-node ring:** A node that is its own left and right neighbor is a ring of size 1.
- **Two-node ring:** Two nodes that are each other's neighbor on both sides form a ring of size 2.
- **Array checks:** `count_nodes_from_arrays` raises `ValueError` when the arrays differ in length, when an ID is not an integer from -1 to `len(left) - 1`, when a link is not returned by the neighbor, or when the nodes form a ring.
- **Scope of the checks:** The practice version promises one valid chain, so this rule matters only for bad input. The functions check only the links they follow from the start node. Array entries that the start node cannot reach are neither counted nor checked, except that the two lengths must match.
- **Booleans:** `True` and `False` are not accepted as IDs.
