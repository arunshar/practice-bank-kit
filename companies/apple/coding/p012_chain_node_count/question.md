# p012: Count the nodes in a chain from any node

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, Infra Eng (ASE storage infrastructure), ASE team close to iCloud | **Level:** ICT4 in one related report, untagged in the others | **Round:** 45-minute phone screen | **Difficulty:** medium for the messaging form, easy for the link-walking form | **Frequency:** low, with more than one report | **Reported:** Apr, Oct and Nov 2026 | **Mentions:** 3

**Source:** reported Apple interviews (Apr, Oct and Nov 2026). The source gives the statement of Form 1 and describes two other ways in which the question was asked. One of them is Form 2, and the candidate's own report (Oct 2026) gives it in two short sentences. A practice version of Form 2 adds exact rules, the array input format, an example and a size limit. The label "practice rule" below marks everything that comes from that version.

**Ways it was asked:**

- **Messaging form:** This is the full statement, and it is Form 1 below.
- **Easy form:** A hiring manager for storage infrastructure asked Form 2. It was the second of two easy coding tasks in a 45-minute screen, after behavioral questions. Both tasks needed test cases. The screen stressed communication and fluent coding.
- **Multithreaded form:** An ASE screen on a team close to iCloud asked an unusual version, and a solution had to use several threads. The candidate spent most of the effort on finding out what was required. The interviewer was patient with questions about the task, but the candidate still found it hard.

## Problem

**Form 1, neighbor messaging:** The nodes of a network stand in one straight line. Each node can talk to the node directly on its left and to the node directly on its right, and to nobody else. You receive a node class with these methods.

| Method | What it is for |
|---|---|
| `isLeftMost()`, `isRightMost()` | They say whether this node is an end of the chain. |
| `sendMessageToLeft(Message m)`, `sendMessageToRight(Message m)` | They send a message to one neighbor. |
| `receiveMessageFromLeft(Message m)`, `receiveMessageFromRight(Message m)` | They handle a message that a neighbor sent. |

Somebody can ask any node how many nodes the whole network has. That node must find the answer and return it, and the nodes may use only messages between neighbors for this. You must also deliver test cases.

**Practice setup for Form 1:** The source suggests that you build the node class inside one process, with one thread or one queue for each node. This bank fixes the details as follows, so that the tests can run.

- `NetworkNode` is the node class. The source calls it `Node`, and this bank uses that name for Form 2.
- `Message` is your own class, and you decide what a message holds. The blank exercise starts with one integer field, and you may change it.
- `ChainNetwork(size)` builds a chain. Its list `nodes` holds the nodes from left to right. Only the tests use this list. The nodes may not read it.
- `start()` gives each node its own thread, and `stop()` ends the threads. A `with` statement calls both.
- `begin()` lets one node do the work that needs no message. The thread of the node calls it once, before it handles any message.
- `handle_next(wait=False)` handles the oldest message that waits for this node and returns `True`. It returns `False` when no message waits. With `wait=True` it blocks until a message arrives, and it returns `False` only when the network stops.
- `requestNodeCount(timeout=None)` is the request for the total. Any thread may call it on any node at any time.

The tests also call `begin()` and `handle_next()` by hand without threads, in a random order. A node may then have to handle a message before its own `begin()`. Nobody asks for the count first in these tests. Once every node has begun and no message waits, `requestNodeCount(timeout=0)` must return the count at every node.

**Form 2, link walking (source variant):** Someone hands you one node of a chain. You can follow its left link and its right link yourself. There is no head pointer, no stored length and no list of all nodes. Return how many nodes the chain has, and add test cases.

Practice rules for Form 2:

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

Write these functions for Form 2:

- `count_nodes(start)` takes a `Node` object or `None`.
- `count_nodes_from_arrays(left, right, start)` takes the array form.

## Examples

**Form 1:** The source gives no worked example. It asks you to check the leftmost node, the rightmost node and a middle node for several chain sizes. These rows are mine.

| Chain size | Node that is asked | When it is asked | Result |
|---|---|---|---|
| 1 | the only node | after `start()` | 1 |
| 2 | either node | after `start()` | 2 |
| 5 | leftmost, middle or rightmost | after `start()` | 5 |
| 5 | any node | before `start()`, with a 5-second limit | It waits, and it returns 5 when the network starts in time. |
| 3 | any node | before any step, with `timeout=0` | `TimeoutError` |

**Form 2:** This example comes from the source (practice version).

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

**Form 1:** The source gives no limits, so these are mine.

- Use 1 to 100 nodes when each node has its own thread. The code accepts more nodes, but each one costs a thread.
- A network of n nodes may send at most 2(n - 1) messages in total. The tests check this.

**Form 2:**

- The number of nodes satisfies 0 <= n <= 200000 (practice rule).
- Extra space is O(1), not counting the input (practice rule).
- The chain must be unchanged when the function returns (practice rule).

## Variants

The multithreaded form is a source variant. In this bank, `start()` covers it, because it runs every node on its own thread. This extra variant of Form 2 is mine, and it covers a point that the reports leave open.

1. **The chain may be a ring:** The two ends may be joined, so that no link is null. Write `count_chain_or_ring(start)`, which returns the number of nodes in either shape. It must also raise `ValueError` when it follows a link that the neighbor does not return. The O(1) space rule still holds.

## Follow-ups

1. **From the source, both forms:** Write the test cases. For Form 1, the source names a chain of one node, a chain of two nodes, and a request that arrives before any start-up message has spread. For Form 2, the practice version asks for an empty chain, a single node, and starts at each end and in the middle.
2. **Mine, Form 1:** Which thread may touch which data, and where do you need a lock?
3. **Mine, Form 1:** Nothing runs at start-up, so the first request must begin the work. What changes?
4. **Mine, Form 1:** A node joins or leaves after the count is known. What do you do?
5. **Mine, Form 1:** A message is lost, or a node stops. What does a request return?
6. **Mine, Form 1:** The chain may be a ring, so no node is an end. How do you count?
7. **Mine, Form 2:** How would you handle a chain where some links are corrupted?
8. **Mine, Form 2:** What if other threads insert or remove nodes while you count?
9. **Mine, Form 2:** What if callers ask for the count very often?

## Assumptions

The source warns that the question may not say which node you start from, or whether the chain can close into a loop. Ask about both before you code. It also warns that the usual LeetCode practice and key-value store practice do not prepare you for Form 1.

**Form 1:**

- **Shape:** The chain is a straight line with at least one node, and it does not change while the nodes count. `ChainNetwork(size)` raises `ValueError` unless `size` is an integer of at least 1. Booleans are not accepted.
- **Knowledge:** A node does not know its position, the chain size or any node past its neighbors.
- **Messages:** Every message arrives exactly once, after some unknown delay. Messages on different links can arrive in any order.
- **Past the end:** Sending to a neighbor that does not exist raises `RuntimeError`.
- **Early request:** A request that arrives before the count is known waits. It raises `TimeoutError` when `timeout` seconds have passed. `None` means no limit, and 0 means no wait.
- **Stopped network:** `stop()` wakes every waiting request. A request raises `RuntimeError` when the network stopped before the count was known. A known count stays available after the stop.
- **One start:** A network can start only once. A second `start()`, or a `start()` after `stop()`, raises `RuntimeError`.

**Form 2:**

- **Start position:** The start node can be anywhere in the chain (practice rule).
- **Shape:** The base problem has no ring (practice rule). `count_nodes` relies on this and does not check it, so a ring would make it run forever. Use the variant when a ring can occur.
- **Empty chain:** `count_nodes(None)` returns 0. A `start` of -1 returns 0 when the two arrays have the same length, whatever they hold, because you hold no node.
- **Identity:** Two nodes are the same only when they are the same object. Nodes carry no value.
- **Single-node ring:** A node that is its own left and right neighbor is a ring of size 1.
- **Two-node ring:** Two nodes that are each other's neighbor on both sides form a ring of size 2.
- **Array checks:** `count_nodes_from_arrays` raises `ValueError` when the arrays differ in length, when an ID is not an integer from -1 to `len(left) - 1`, when a link is not returned by the neighbor, or when the nodes form a ring.
- **Scope of the checks:** The practice version promises one valid chain, so this rule matters only for bad input. The functions check only the links they follow from the start node. Array entries that the start node cannot reach are neither counted nor checked, except that the two lengths must match.
- **Booleans:** `True` and `False` are not accepted as IDs.
