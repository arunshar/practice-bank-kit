# d054: In-process order workflow service with timeout refunds

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE | level untagged | round untagged | reported Sep 2026 | mentions 1

**Source line:** a reported DoorDash interview (Sep 2026)

**What was available:** The full statement, the input and output format and one example were visible. The hint and solution panels were collapsed.

## Problem

Write a small service, running inside one process, that moves an order through a workflow. The workflow is a directed acyclic graph of named nodes. An edge `a b` means that `a` must succeed before `b` may run.

The service creates an order from a workflow definition, advances it when asked, and reports the status of the order and of every node.

Each node has a unique id, a type and a `timeout_seconds` value. There are three types:

- `task`: it becomes `SUCCEEDED` when it is executed. A task never fails.
- `timeout_refund`: it waits on a task that has already succeeded. It succeeds only when the current time minus that task's completion time is strictly greater than `timeout_seconds`. The order then becomes `REFUNDED`. Until then the node stays `PENDING`.
- `complete`: when it is executed it succeeds, and the order becomes `COMPLETED`.

Every node starts as `PENDING` and the order starts as `PROCESSING`. Each workflow has exactly one `timeout_refund` node and exactly one `complete` node. They sit on branches that exclude each other, so after one of them succeeds the other must never run.

There are two operations:

- `RUN t`: at time `t`, keep executing every node that is allowed to run until nothing more can run.
- `GET`: print `<order_id> <ORDER_STATUS>` on one line. Print `<node_id>:<NODE_STATUS>` for every node on the next line, separated by spaces, in the order in which the nodes were defined.

The program reads standard input and writes standard output, in Python 3. The input has this shape:

```text
N M
node_id node_type timeout_seconds      (N lines)
from_node_id to_node_id                (M lines)
order_id start_time
K
RUN timestamp | GET                    (K lines)
```

## Examples

**Example 1 (from the source):**

Input:

```text
4 3
validate task 0
charge task 0
refund timeout_refund 10
complete complete 0
validate charge
charge refund
charge complete
order-1 100
4
RUN 100
GET
RUN 111
GET
```

Output:

```text
order-1 PROCESSING
validate:SUCCEEDED charge:SUCCEEDED refund:PENDING complete:PENDING
order-1 REFUNDED
validate:SUCCEEDED charge:SUCCEEDED refund:SUCCEEDED complete:PENDING
```

**Example 2 (mine):** This uses the same workflow with a second run inside the timeout.

Input: the workflow of Example 1, then `order-2 100`, `3`, `RUN 100`, `RUN 110`, `GET`.

Output:

```text
order-2 COMPLETED
validate:SUCCEEDED charge:SUCCEEDED refund:PENDING complete:SUCCEEDED
```

## Constraints

- The source states no size limits.
- **A gap in the source:** In Example 1, `complete` waits only on `charge`, and `charge` succeeds at time 100. The output still shows `complete` as `PENDING`. The stated rules do not explain this.
- **Rule chosen by this bank (mine):** `complete` may run only in a `RUN` that started with all of its predecessors already `SUCCEEDED`. If the refund is also due in that `RUN`, the refund goes first.
- The `timeout_refund` node has exactly one predecessor, and that predecessor is a `task`.
- Timeouts and times are whole numbers that are zero or larger. A `RUN` time is never earlier than the start time or the previous `RUN` time.
- Bad input raises `ValueError`. Examples are a repeated node id, an unknown node in an edge, a cycle, an unknown type, a time that goes backwards and malformed text.

## Variants

- No variant appears in the source.
- **The written rules only (mine):** Drop the bank rule above, so `complete` runs as soon as its predecessors have succeeded. Say what happens to the refund then.

## Follow-ups

The source shows no follow-up. These are mine, for practice.

1. A task can now fail or time out. How do retries work, and what keeps a charge from happening twice?
2. The process can crash between two operations. What do you store, and how do you resume?
3. There are a million open orders. Nobody calls `RUN` for each of them. How do refunds still happen on time?
4. Two workers advance the same order at once. How do you stop an order from being both refunded and completed?
5. The workflow definition changes while orders are in flight. What happens to them?

## Assumptions

- **Why `complete` waits:** The bank rule in Constraints reproduces the example and lets an order end either way. Ask the interviewer, because the real rule may differ. For instance, completion may need an outside event.
- **Order inside one `RUN`:** All tasks that can run go first. The refund is checked next, and `complete` is checked last. The result does not depend on the order in which nodes were defined.
- **Boundary:** An elapsed time equal to the timeout does not refund. An elapsed time one second longer does.
- **A `complete` node with no predecessor:** It runs in the first `RUN`.
- **Equal times:** Two `RUN` operations may carry the same time, and each one counts as a separate run.
- **Nodes after a final status:** Tasks that depend on the node that succeeded still run. Nodes that depend on the other one never become ready.
- **Exclusive branches:** Neither `complete` nor `timeout_refund` may depend on the other, directly or through other nodes. Such a workflow is rejected.
- **The timeout column:** It is read for every node and only matters for `timeout_refund`.
- **Start time:** It bounds the first `RUN`. The refund clock starts at the task's completion time.
- **Repeated edges:** They count once.
- **Node ids and order ids:** They contain no whitespace.
