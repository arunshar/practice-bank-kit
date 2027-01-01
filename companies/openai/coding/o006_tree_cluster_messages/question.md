# o006: Count machines and map the topology of a tree cluster by message passing

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding and phone screen | **Last reported:** Sep 2026 | **Mentions:** 13 linked discussions, and 4 reports in the Aug to Oct 2026 trend count | **Difficulty:** medium

**Source:** a reported OpenAI interview (Sep 2026). The full question page was available.

## Problem

A cluster of machines is wired as a tree. Each machine knows three facts: its own unique `node_id`, its parent (`None` for the root) and the list of its child ids (empty for a leaf). A machine can exchange messages only with its parent and its children. Two siblings have no direct link.

The interviewer provides one call, and you may trust it:

- `sendAsyncMessage(nodeId, message)` sends a string to a neighbor. The delivery later runs `receiveMessage` on that neighbor.

You write the other side, and you design the message text:

- `receiveMessage(fromNodeId, message)` handles one delivered message. `fromNodeId` is `None` when the message comes from outside the cluster.

**Task 1:** Count the machines. Someone outside sends `"count"` to the root. Every machine cooperates with its children, a leaf answers at once, and only the root prints the total.

**Task 2:** Print the shape of the whole tree. Someone outside sends `"topology"` to the root. Only the root prints the result, as a string or as JSON.

In this bank the class for both tasks is `Machine(node_id, children, parent, send_async_message, print_result=print)`. The message `"topology"` asks for the string form, and `"topologyJson"` asks for the JSON form.

## Examples

These examples come from the source.

The sample tree has root 1 with children 2 and 3. Machine 2 has children 4 and 5, and machine 3 has child 6.

- The count is `6`. The requests travel from 1 to 2 and 3, and then to 4, 5 and 6. Each leaf replies `"1"`, machine 2 replies `"3"`, machine 3 replies `"2"`, and the root prints `6`.
- The topology string is `1(2(4[],5[]),3(6[]))`.
- The topology as JSON is below.

```json
{"node":"1","children":[
  {"node":"2","children":[{"node":"4","children":[]},{"node":"5","children":[]}]},
  {"node":"3","children":[{"node":"6","children":[]}]}]}
```

| Tree | Count | Topology string |
|---|---|---|
| Root 1 with children 2 and 3 | 3 | `1(2[],3[])` |
| Chain 1, 2, 3 | 3 | `1(2(3[]))` |
| Full tree of 7 machines | 7 | `1(2(4[],5[]),3(6[],7[]))` |
| One machine | 1 | `1` |

This example is mine. The root `r` has children `a` and `b`, and the reply of `b` arrives before the reply of `a`. The topology string is still `r(a[],b[])`.

## Constraints

- The source gives no size limits. The tests here use up to 3,000 machines in a chain and 5,000 children under one root.
- Messages can arrive in any order.
- The task is about logic, so you need no threads.
- The same cluster must be able to answer several requests, one after another.

## Variants

**Task 3 (Unreliable messages):** A message can now be lost, or it can arrive more than once. The result must still count each machine exactly once. The source asks for an explanation and says that the idea matters more than perfect code. This bank also asks for the code, as `ReliableMachine` with the same constructor and these methods:

- `start(kind, request_id)` delivers a request from outside to the root. `kind` is `"count"`, `"topology"` or `"topologyJson"`.
- `receiveMessage(fromNodeId, message)` handles one delivered message.
- `on_timer()` is called by the harness from time to time on every machine.

## Follow-ups

These two come from the source.

1. Messages might fail or be sent twice. How do you avoid counting the same machine twice?
2. What should happen when the cluster is empty?

These four are mine, and they are likely next questions.

3. A child never answers, even after many retries. What should the root report?
4. How many messages does your protocol send, and how long does it take?
5. The map of a very large cluster is a very large message. What would you change?
6. What if machines join or leave during a count, or if the network has cycles?

## Assumptions

- **Single machine map:** The source prints a leaf as `4[]` inside a tree and prints a lone root as `1`. The code follows both examples exactly. The JSON form of a lone root is `{"node":"1","children":[]}`.
- **Child order:** The map lists children in the order of the machine's own child list, whatever the arrival order was.
- **Ids:** An id is a nonempty string without any of the characters `|`, `(`, `)`, `[`, `]` and `,`. Those characters would make the string form ambiguous. The constructor raises `ValueError` for a bad id, a repeated neighbor or a self link.
- **Count reply:** A reply to `"count"` is a bare positive decimal in ASCII digits, as in the source example. Anything else raises `ValueError` and changes no state.
- **Wrong sender:** A request must come from the parent, and the root's parent is `None`. A reply must come from a child. Any other sender raises `ValueError`. In `Machine`, a map reply must also name the machine that wrote it. A map reply raises `ValueError` when a different child delivers it.
- **Repeats in Tasks 1 and 2:** The network delivers each message once. A second start of the same kind during a running round joins that round, so the root prints once. A second reply from a child in one round is ignored.
- **Overlap:** A count round and a topology round can run at the same time.
- **Empty cluster:** No machine exists to receive a message, so nothing runs. The outside caller reports 0.
- **Task 3 identity:** The outside caller picks a new `request_id` for each new request. The root prints once per pair of kind and request id, even when the start is repeated. A request id is a nonempty string without the character `|`. In `start`, an empty id, an id with `|` and an unknown kind each raise `ValueError`.
- **Task 3 faults:** Messages can be lost, repeated, delayed and reordered, but they are never altered. The tree does not change during a request. When no fault occurs and no timer fires, one count on the sample tree must send exactly 10 messages, the same number as in the first example. A test checks this number, so an extra message of any kind fails it.
