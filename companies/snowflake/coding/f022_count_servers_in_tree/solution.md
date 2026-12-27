# f022 solution: Count the nodes of a tree of servers by message passing

**Clarifying questions:**

- Does every message arrive exactly once in the first part? I assume yes, in any order.
- Does a server know its parent, or does it learn the parent from the first request? The code supports both.
- Can two counts run at once? I assume yes, so all state is stored under the request id.
- Can `call` run on several threads for one server? The source says yes, so I need a lock.
- Can a server crash for good? I assume no at first, because then no retry loop can finish the exact count.

**Brute force:** Every server sends its own id toward the root, one hop at a time, and the root collects the ids. A server at depth $d$ causes $d$ upward messages. The total is the sum of all depths, which is $O(n^2)$ messages on a chain. The root also cannot tell when the last id has arrived, so it does not know when to print.

**Optimal approach:** Each server answers for its whole subtree with one message. This pattern is often called broadcast and convergecast.

1. A request arrives. A leaf replies 1 at once. An inner server stores a record for the request id and then asks every child.
2. The record holds the requester, the set of children that still owe a reply, and a total that starts at 1.
3. A reply arrives. The server removes the child from the set and adds its count to the total.
4. When the set is empty, the server deletes the record. It sends the total to the requester, or prints it if the requester is outside.

The key insight is that waiting becomes stored state. A recursive function would pause until its children return. Here `call` returns right away, and the record remembers how far the count has come.

**Locking rule:** The lock covers each full decision: look up the record, change it, and test whether the set is empty. Exactly one thread can empty the set, so exactly one thread reports. The lock is released before any send or print. A network that delivers inside `send_async` would otherwise come back to the same server and block on its own lock.

**Why it is optimal:** In Parts 1 and 2 a server acts only when a message arrives. Any correct protocol of this kind sends at least $2(n-1)$ messages, and this one sends exactly $2(n-1)$ when nothing is repeated or lost. Look at one edge between a parent and a child.

- Only the root hears from outside. The child's subtree can do nothing until a message crosses the edge downward.
- Suppose that no message crosses the edge upward. Attach one more server below some server in that subtree. Everything above the edge behaves as before, because the parent still sees the same child list. The root prints the same total for two trees of different sizes, so one total is wrong.

Each of the $n-1$ edges therefore needs one message in each direction. The source speaks of one message per edge, but its own code also sends two.

**Complexity:** Let $n$ be the number of servers, $h$ the height of the tree and $c$ the number of children of one server.

| Measure | Cost |
|---|---|
| Messages, Parts 1 and 2 without faults | $2(n-1)$ |
| Messages, Part 3 without faults or early retries | $4(n-1)$, because every message gets an ACK |
| Time, if each hop takes one unit | $2h$ |
| Work per reply | $O(1)$ expected, plus one check of the sender in the child list |
| Memory per server and running count | $O(c)$ |
| Memory for finished counts, Part 2 | $O(1)$ per request id and server |
| Memory for handled message ids, Part 3 | $O(c + 1)$ per request id and server |

The code checks the sender with a scan of the child list, which costs $O(c)$. A stored set of children makes that check $O(1)$ if a server has very many children. The code does not recurse, so a deep tree is safe on a network that uses a queue. A test network that delivers inside `send_async` nests the calls, and Python's default limit of 1000 frames would stop it on a long chain.

**Variants:**

**Part 2 (`RepeatSafeNode`):** Handling a message twice must have the same effect as handling it once.

- **Repeated reply:** The child is no longer in the pending set, or the record is gone. The copy is ignored.
- **Repeated request during the count:** The record exists, so the copy is ignored. The running count will answer it.
- **Repeated request after the count:** The server sends its saved total again. It does no new work.
- **Repeated start at the root:** The saved total exists, so the root stays silent and prints once.

The page keeps a separate set of request ids that the root has printed. My code does not need that set, because one lock block decides between finished, running and new. The page checks "finished" and "running" in two separate lock blocks. A count can finish between them, and the server then runs the same count a second time. The result stays correct, but the work is wasted.

**Part 3 (`ReliableNode`):** This class adds a small transport layer below Part 2.

1. Every message gets a unique id and goes into an outbox before it is sent.
2. The receiver handles the message and then sends an ACK with that id. The sender removes the message from the outbox.
3. `on_timer_tick` sends every message again whose wait is over. The wait doubles from 0.2 to 2.0 seconds.
4. The receiver remembers the ids that it has handled. It confirms a copy again, because the first ACK may be lost, but it does not handle the copy again.

If each send has a fixed positive chance to arrive, independent of the others, then every message arrives after finitely many retries with probability 1. Part 2 makes the copies harmless, so the count is exact.

My code differs from the page in these places.

- **Order of the ACK:** The page sends the ACK before it handles the message. If the handler then fails, the sender has already dropped its copy and the count hangs. I confirm after the work is done.
- **Backoff formula:** The page computes `0.2 * 2 ** attempts` and then takes the minimum with the cap. In Python this raises `OverflowError` after about 1,000 attempts, which is about half an hour of a silent child. I store the last wait and double it, so the value never passes the cap.
- **Checks on packets:** A packet without a message id raises `ValueError`. Otherwise all such packets would look like copies of one message, and a real reply could be dropped. An ACK also counts only when it comes from the server that the message was sent to.

**2026 interface (`HostNode`):** The logic is the same. The server learns its parent from the first request, and a request from outside marks it as the root. This is one more reason to store the requester in the record.

**Follow-ups:**

1. **Repeated messages:** I make the handlers idempotent. Each child fills one slot per request id, and a finished server sends its saved answer again. The network then delivers at least once, but the effect on the count happens once.
2. **Lost messages:** I add ids, an outbox, ACKs and timed retries, as in Part 3. A simpler choice is an end-to-end retry: the parent asks again each child that has not replied, and Part 2 resends the saved answer. That needs no ACKs and no outbox. But a parent cannot tell a lost request from a slow subtree, so it sends useless requests while a deep subtree works. ACKs confirm each hop quickly, so only real losses cause retries when the timeout is longer than a round trip.
3. **Streaming, threads and space:**
   - **Streaming:** Suppose servers join and leave all the time. Each server keeps the latest subtree total of each child. When its own total changes, it sends the new total and a version number to its parent. The parent keeps only the highest version. The root then holds a running total that lags by up to $h$ hops.
   - **Threads:** One lock per server is enough, because servers share no memory. The critical section is a few dictionary steps, and sends happen outside it. Different request ids could use different locks if one server handles very many counts.
   - **$O(1)$ extra space:** Ask the children one at a time and keep only an index and a total. A reply counts only if it comes from the child at the index, so late copies are still ignored. The cost is time, because the subtrees no longer work in parallel. The delay grows from $2h$ to $2(n-1)$ hops. If each message arrives exactly once, a plain counter of missing replies also works and keeps the parallelism.
4. **A dead server:** Retries alone wait forever. I would give each count a deadline, with a shorter one at each lower level. At the deadline a server replies with a partial total and the ids of the silent children. The root prints "at least 41, no answer from 7". A dead server and a slow one look the same from outside, so the root must not present a partial total as exact.
5. **A restart with lost memory:** Part 3 as written can hang. The restarted server has already confirmed the request, so its parent will not send it again. There are two repairs. The server can write its record and outbox to disk before it sends the ACK. Or the parent can also ask again end to end after a long timeout. The restarted server then asks its own children again, and they send their saved answers.
6. **Memory growth:** The saved totals and the handled ids grow with every count. If the outside caller uses increasing request numbers, each server keeps a lowest valid number. It deletes everything below that number and ignores older messages. A plain time limit is simpler, but a copy that arrives after the limit would start the count again.
7. **Messages and time:** A count sends $2(n-1)$ messages and takes $2h$ hops. The ACKs double the messages but do not add to the delay. I would add random jitter to the retry waits, so that many children of one server do not retry at the same moment. A root with very many children becomes the bottleneck, and a layer of helper servers would spread that load.

**Pitfalls:**

- The server forgets to count itself.
- The server sends requests before it stores the record. A fast reply then finds no record and is lost.
- The code holds the lock during a send. This can block forever on a network that delivers at once.
- The code drops a repeated request after the count has ended. If the reply was lost, the parent then waits forever.
- The code uses the request id alone to detect copies. Replies from different children share that id, so the second child would be ignored.
- The receiver does not confirm copies. A lost ACK then causes retries without end.
- The code stores one pending set for the whole server, so two counts at the same time mix their totals.

**How to say it in the interview:**

1. "I will draw the six-server tree and trace the messages before I write code."
2. "Each server answers for its whole subtree. It asks its children, waits for all of them, and sends one number up."
3. "The handler must return right away, so I keep the waiting in a record per request id: who asked, which children are missing, and a total that starts at 1."
4. "I hold the lock while I update the record and test for the last reply. I release it before I send."
5. "For repeated messages, a child counts only while it is in the missing set, and a finished server resends its saved answer."
6. "For lost messages, I add a message id, an outbox, an ACK and a retry with backoff. The retries create copies, and the previous step already makes copies safe."
