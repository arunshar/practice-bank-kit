# o006 solution: Count machines and map the topology of a tree cluster by message passing

**Clarifying questions:**

- Does a message arrive exactly once in the first two tasks? I assume yes, in any order.
- Can I choose the message format? The source says yes.
- Does `receiveMessage` run one message at a time on each machine? I assume yes, so I need no locks.
- How should a lone root print its map? The source prints `1`, while a leaf inside a tree prints as `4[]`.
- Can the same cluster be asked twice, or asked for a count and a map at once? I support both.
- Can the cluster be empty? Then no machine can receive the start message, so the caller must report 0.

**Brute force:** Let every machine send its own id up to the root, one hop at a time, and let the root collect the ids. A machine at depth $d$ causes $d$ upward messages. The total is the sum of all depths, which is $O(n^2)$ messages on a chain. The root also cannot tell when the last id has arrived, so it does not know when to print.

**Optimal approach:** Each machine answers for its whole subtree with one message. The pattern is often called broadcast and convergecast.

1. A machine that receives a request forwards it to every child and records an empty set of answers. A leaf has no child to wait for, so it answers at once.
2. A machine that receives a child's answer stores it under that child's id.
3. When every child has answered, the machine combines the answers with its own part. It sends the result to its parent, or prints it when it is the root.

The key insight is that waiting becomes stored state. A recursive function would pause on the call stack until its children return. Here `receiveMessage` returns at once, and the dictionary of answers remembers how far the machine has come.

Only the combine step differs between the tasks. For a count it is 1 plus the sum of the answers. For a map it is the list of the children's fragments in the order of the child list. The JSON form also joins finished text fragments, so no machine walks a deep object.

**Why it is optimal:** Any correct protocol sends at least $2(n-1)$ messages when nothing is lost, and this one sends exactly $2(n-1)$. The argument looks at one edge between a parent and a child.

- A machine acts only when it receives a message, and only the root hears from outside. The child's subtree can therefore do nothing until a message crosses the edge downward.
- Suppose no message crosses the edge upward. Attach one more machine under a machine in that subtree. Everything above the edge behaves as before, because the parent still sees the same child list. The root prints the same total for two trees of different sizes, so one total is wrong.

Each of the $n-1$ edges needs one message in each direction, which gives the bound.

**Complexity:** Let $n$ be the number of machines, $h$ the height of the tree and $c$ the number of children of a machine.

| Measure | Count | Topology |
|---|---|---|
| Messages | $2(n-1)$ | $2(n-1)$ |
| Time, if each hop takes one unit | $2h$ | $2h$ |
| Memory per machine | $O(c)$ numbers | the text of its subtree |
| Local work per machine | $O(c^2)$, because each reply scans the tuple of children (a set makes it $O(c)$) | the same, plus building the text of its subtree |
| Total text sent | $O(n)$ numbers | $O(nh)$ ids, because an id is repeated on each hop to the root |

The code runs no recursion on its own. A test harness that delivers inside `sendAsyncMessage` would nest calls, and Python's default limit of 1000 frames would then stop it on a deep tree. A harness with a queue has no such limit.

**Variants:**

**Task 3 (Unreliable messages):** `ReliableMachine` adds four rules.

- **A request id on every message:** All state is stored under the pair of kind and request id. A late reply from an old request cannot enter a new one.
- **One answer per child:** A machine stores the first answer of each child for a request and ignores later copies. This rule prevents double counting.
- **A saved answer:** A machine that has finished keeps its answer. When its parent asks again, the machine sends the saved answer and does no new work.
- **A retry by the parent:** `on_timer()` asks again each child that has not answered. This repairs a lost request and a lost reply in the same way, because the parent cannot tell them apart.

The result is correct for a simple reason. The network repeats messages but does not alter them, and the tree is fixed. Every copy of a child's answer therefore holds the same value, and the parent uses it once. If each send has a fixed positive chance to arrive, independent of the others, then the retries succeed with probability 1.

The sketch in the source keeps one set of handled request ids and drops any message whose id is in the set. That sketch has two problems. Replies from different children carry the same request id, so the second child's reply would be dropped. A repeated request would also be dropped, so a lost reply would never be sent again. The identity of a reply has to be the request id, the message type and the sender.

The source also lists sequence numbers as an option. A number per link lets a receiver drop repeats and restore the order. This protocol does not need the order, so one slot per child and request is enough.

**Message format:** The interviewer may ask why you chose strings or JSON. Bare words and numbers are easy to trace on a whiteboard, and they are enough for the count. JSON handles any character in an id and is easy to extend, but it is longer. The string map forbids the delimiter characters in ids for this reason.

**Follow-ups:**

1. **Lost or repeated messages:** Delivery is at least once because the parent retries. The effect is exactly once because each child fills one slot per request. I would not add to a running total on arrival without checking that slot.
2. **Empty cluster:** There is no root, so no code of mine runs. The caller that holds the root's address checks for this case and reports 0. A machine never reports 0, because it counts itself.
3. **A child that never answers:** Retries alone would wait forever. I would give each request a deadline and let each machine use a shorter one than its parent. At the deadline a machine replies with a partial result and the ids of the silent children. The root then prints "at least 41, no answer from 7", because a wrong exact number is worse than an honest partial one. A slow machine and a dead machine look the same from outside, so this answer stays a guess about which one it is.
4. **Messages and time:** The protocol sends $2(n-1)$ messages when nothing is lost, and it takes $2h$ hops of delay. Retries add messages. I would use exponential backoff with random jitter, so that a slow subtree does not receive a flood of repeated requests.
5. **A very large map:** One reply would hold a whole subtree. I would stream small records of the form (machine, parent) up the tree, each with a sequence number, and end each stream with the number of records. The root writes the records to disk and checks the counts. The total traffic is still $O(nh)$ ids, but no single message or inner machine has to hold a full subtree.
6. **Changes and cycles:** With joins and leaves, the answer describes no single instant unless we fix one. I would tag each request with a membership version and restart when the version changes. For a network with cycles, a machine takes the first sender of a request as its parent. It tells every later sender "I am already counted". This builds a spanning tree, and the same counting then works on it.

I would also expect a question about memory. Saved answers grow with the number of requests. If the root's caller uses increasing request numbers, each machine can delete old rounds and ignore every number below a stored limit. Without that limit, a very late duplicate start could make the root print again.

A machine other than the root can restart with empty memory. Its parent asks again, it asks its own children again, and they send their saved answers. The tests cover this case. A restarted root needs its request ids on disk, or a new start from the caller.

**Pitfalls:**

- The machine forgets to count itself.
- The code adds a repeated reply to the total.
- The code treats a sender of `None` as a special case in many places. Comparing the sender with `self.parent` covers the root and the inner machines with one test.
- The map lists children in arrival order, so the output changes from run to run.
- The state is cleared after the result is sent. A harness that delivers at once could then start a new round on old state, so clear it first.
- The parser uses `str.isdigit`, which also accepts digits outside ASCII.
- One pending list serves both the count and the map, so two overlapping requests corrupt each other.

**How to say it in the interview:**

1. "I will draw the six-machine tree and trace the messages before I write code."
2. "Each machine answers for its whole subtree. It asks its children, waits for all of them, and then sends one answer up."
3. "The call returns right away, so I keep the waiting in a dictionary from child to answer. The machine is done when that dictionary has one entry per child."
4. "Count and topology share this flow, and only the combine step changes. I list children in their given order, so the output is stable."
5. "This costs two messages per edge. That is the minimum, because each subtree must be woken and must report."
6. "For failures I add a request id, keep one slot per child, save my answer for repeated requests, and let the parent retry on a timer."
