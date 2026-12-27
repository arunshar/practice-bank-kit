# f022: Count the nodes of a tree of servers by message passing

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** onsite, 60 minutes, tagged as system design | **Last reported:** Jun 2026 | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported Snowflake interview (Jun 2026). The full question page was available. It is tagged as a system design round, but the answer is handler code, so this bank files it under coding.

## Problem

The nodes of a tree are separate servers. A server can send messages only to its parent and to its children. Sending is asynchronous, so a message can take a long time and messages can overtake each other.

Write the code that runs on every server, so that the root learns how many servers the whole tree has. Only the root prints the number.

The interviewer gives you this interface:

- `Message(kind, request_id, payload)` holds two strings and a dictionary.
- `Node(node_id, parent_id, children)` is one server. `parent_id` is `None` for the root, and `children` is a list of ids.
- `Node.send_async(to_node_id, message)` is the network. You may use it, and you cannot change it.
- `Node.call(from_node_id, message)` runs when a message arrives. **You write this method.** `from_node_id` is `None` when the message comes from outside the tree.

There are two kinds of message:

- `"request_count"` goes from a parent to a child and asks for the size of the child's subtree.
- `"reply_count"` goes from a child to its parent and carries the result.

These rules hold:

- A leaf replies with 1 at once.
- An inner server asks all its children, waits for all their replies, adds them up, adds 1 for itself, and replies to its parent.
- The root does the same, but it prints the total.
- Several messages can arrive at one server at the same moment, so shared data needs a lock.

In this bank the constructor takes two more arguments, so that tests can plug in a network: `Node(node_id, parent_id, children, network, print_result=print)`. The given `send_async` calls `network(from_node_id, to_node_id, message)`. The payload of a request is `{}`, and the payload of a reply is `{"count": <int>, "child_id": <id of the sender>}`.

## Examples

This example comes from the source.

```text
        1
      / | \
     2  3  4
       / \
      5   6
```

The root prints `6`.

These examples are mine:

| Tree | Printed |
|---|---|
| Server 1 alone | 1 |
| Root 1 with children 2 and 3, where the reply of 3 arrives first | 3 |
| A chain of 3,000 servers | 3000 |

## Constraints

- The source gives no size limits. The tests use up to 3,000 servers in a chain and 2,999 children under one root.
- In Part 1 each message arrives exactly once, in any order.
- Two counts with different request ids can run at the same time.
- `call` must return without waiting for other servers.

## Variants

The source says that the interview usually has three parts. The problem above is Part 1.

**Part 2 (Repeated messages):** The network may deliver the same request or the same reply several times. No server may be counted twice, and the root still prints once per request id. Write it as `RepeatSafeNode`, with the constructor of `Node`.

**Part 3 (Lost messages):** The network may also drop messages. The count must still finish. Write it as `ReliableNode`, with one more constructor argument, `clock`, which returns seconds.

- The harness calls `on_timer_tick()` on every server again and again, for example every 100 ms.
- A message that needs a retry is sent again after 0.2 seconds. The wait then doubles each time, up to 2.0 seconds. These numbers come from the source.
- `is_idle()` returns `True` when the server has nothing left to send again.
- The message format between two `ReliableNode` servers is yours to design.

**2026 interface:** A newer report describes the same task with other names. Each server is a process on its own host. It knows its own id and the ids of its children, and the report does not mention a parent id. The given call is `sendAsync(to_node_id, message)`, and an arriving message triggers `receive(sender_id, message)`. Write it as `HostNode(node_id, children, network, print_result=print)`, and let it accept repeated messages.

## Follow-ups

These two come from the question page.

1. The network delivers a request or a reply more than once. How do you avoid counting a server twice?
2. Messages get lost. How do you make sure that the count still finishes?

This one comes from the May 2026 trend guide. The guide says that interviewers push cluster counting, like many other problems, in three directions.

3. How does your answer change with streaming input, with many threads, and with $O(1)$ extra space?

These four are mine, and they are likely next questions.

4. A server dies and never comes back. What should the root print?
5. A server restarts and loses its memory in the middle of a count. Does the count still finish?
6. Your servers remember old requests. How do you stop that memory from growing forever?
7. How many messages does a count send, and how long does it take?

## Assumptions

- **Start:** Someone outside calls `call(None, Message("request_count", request_id, {}))` on the root. The caller picks a new `request_id` for each new count.
- **Parent id:** `Node`, `RepeatSafeNode` and `ReliableNode` are told their parent. `HostNode` is not told, so it treats the sender of the first valid request as its parent, and `None` means that it is the root. Later requests must come from the same sender.
- **Wiring:** An id is a nonempty string. A constructor raises `ValueError` for a bad id, a repeated neighbor or a server that lists itself.
- **Wrong messages:** `call` raises `ValueError` and changes nothing in these cases:
  - The kind is unknown or the request id is empty.
  - A request does not come from the parent, or a reply does not come from a child.
  - `child_id` differs from the sender.
  - `count` is not an integer of at least 1. The value `True` is also rejected.
- **Unknown request id:** A reply to a count that this server is not running is ignored, because it can be a late copy.
- **Repeats in Part 1:** The behavior of `Node` for repeated messages is not defined.
- **Repeated request in Part 2:** While the count runs, the copy is ignored. After the count ends, the server sends its answer again, and the root stays silent.
- **Retry tie:** A retry whose time equals the current clock time is due. The next wait starts at the current clock time.
- **Faults in Part 3:** Messages can be lost, repeated, delayed and reordered, but they are not altered. Servers do not crash. The tree does not change during a count.
- **Empty tree:** No server exists, so nothing runs. The outside caller reports 0.
