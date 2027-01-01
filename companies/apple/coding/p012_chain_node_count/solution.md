# p012 solution: Count the nodes in a chain from any node

Form 1 is the messaging form, and Form 2 is the link-walking form. The source names the approach for Form 1 in one line: messages start from both ends, every node stores the total, and later requests are answered in $O(1)$. The details, the code and the other answers were written for this bank.

**Clarifying questions:**

Ask these for both forms:

1. Can I be asked at any node, or only at an end? I assume any node.
2. Can the chain close into a ring? I assume that it cannot.
3. Can the chain change while I count? I assume that it does not.

Ask these for Form 1:

4. Does each node run on its own thread or machine? I assume one thread and one queue of messages for each node.
5. Can messages be lost, repeated or delayed? I assume that each one arrives once, after an unknown delay.
6. May nodes do work at start-up, or only after a request? I assume that start-up work is allowed.
7. What should a request do when the count is not ready? I assume that it waits, with an optional time limit.

Ask these for Form 2:

8. Can the chain be empty, and does that return 0? I assume yes to both.
9. Do links agree in both directions? I assume that they do.
10. May I mark or change nodes, and is extra memory allowed? I assume that I may not change them and that extra space is $O(1)$.

**Brute force:** Let $n$ be the number of nodes.

- **Form 1:** The asked node sends a question to both sides. Each node passes the question outward. The end node replies 1, and every other node adds 1 to the reply and passes it back. The asked node returns 1 plus the two replies. This is correct, and it uses $2(n-1)$ messages because each link carries one question and one reply. Only the asked node learns the total, so a request at another node pays the same price again.
- **Form 2:** Treat the chain as a graph. Start from the given node, follow both links of every node, and store each visited node in a set. The answer is the size of the set. This takes $O(n)$ expected time and $O(n)$ space. It also handles rings and bad links, but it breaks the space rule.

**Optimal approach:** Every node is in exactly one of three groups. It is the asked node, or it is strictly to its left, or it is strictly to its right. The answer is therefore $L + 1 + R$ in both forms.

**Form 1:** Each node needs its own $L$ and $R$, and the two ends already know one of them.

1. The leftmost node has $L = 0$. It sends 1 to the right, which means "there is one node on my side, and I am in it".
2. A node that receives $c$ from the left stores $L = c$. If it has a right neighbor, it sends $c + 1$ to the right.
3. The rightmost node starts the same process toward the left with $R = 0$.
4. When a node knows both $L$ and $R$, it stores $L + 1 + R$ and wakes the requests that wait.
5. A request returns the stored total. If the total is not there yet, the caller waits.

For a chain of three nodes, the left end sends 1 and the middle node sends 2 to the right. The right end sends 1 and the middle node sends 2 to the left. The three nodes compute $0+1+2$, $1+1+1$ and $2+1+0$.

The code treats an end as if an empty side had reported 0. A chain of one node is both ends, so it needs no special case and no message.

Another correct design uses one sweep. The left end starts a count that travels to the right end. The right end then knows the total and sends it back. This also takes $2(n-1)$ messages, but the left end learns the total only after $2(n-1)$ message delays. The version with two starts needs $n-1$ delays.

**Form 2:** You can walk, so no node has to store anything.

1. Return 0 when there is no start node.
2. Set the total to 1 for the start node.
3. Walk left from `start.left` until the link is null, and add 1 for each node.
4. Go back to the start. Walk right from `start.right` until the link is null, and add 1 for each node.

The set is not needed. The chain has no ring, so a walk in one direction never meets the same node twice. The two walks also cover separate sides. Another correct method walks to the left end first and then counts while walking right. It is also $O(n)$, but it passes over the nodes to the left of the start twice.

**Threads in Form 1:** Each node has one thread and one inbox. Sending a message only puts it in the inbox of the neighbor. The thread of the neighbor takes it out and runs the receive method. Three facts make this safe.

- Only the thread of the node reads and writes its $L$ and $R$, so they need no lock.
- The inbox is a queue that is safe for several threads.
- The total is written once, before the event is set. A caller reads the total only after it has seen the event, so it never sees a half-finished result.

**Why it is optimal:**

- **Form 1:** Assume that messages can take any amount of time, so silence tells a node nothing. Take the link between two neighbors. If no message crosses it from right to left, then the nodes on its left act in the same way when the right part has one more node. Their answer would be wrong for one of the two chains. The same holds in the other direction. So if every node must learn the total, each of the $n-1$ links carries at least one message each way. That is $2(n-1)$ messages, and this method sends exactly that many. The waiting time cannot be shorter either. Each end must hear from the other end, which is $n-1$ links away.
- **Form 2:** The visited nodes form one unbroken stretch around the start, because each new node is reached through a neighbor. Suppose an algorithm answers before it reads the null link at the right end of the chain. Then a chain with one more node on the right looks the same in everything the algorithm has read, but its count is different. One of the two answers must be wrong. The left end works the same way. A correct algorithm must therefore reach both ends, which means that it visits all $n$ nodes. The time is $\Omega(n)$, and this method matches it.

**Complexity:**

| Form 1 | Cost |
|---|---|
| Messages in total | $2(n-1)$, one each way on every link |
| Waiting time when both ends begin together | the node at position $i$ (from 0) knows the total after $\max(i, n-1-i)$ message delays, so the ends wait longest, for $n-1$ |
| Work for each message | $O(1)$ |
| Later request | $O(1)$ and no message |
| Memory for each node | $O(1)$, because at most two messages ever arrive at a node |
| Threads in the practice setup | $n$, and building the chain takes $O(n)$ time |

For Form 2, the time is $O(n)$, with one visit per node. The extra space is $O(1)$, for one pointer and one counter. The array form has the same bounds, and its input already takes $O(n)$ memory.

**Variants:**

- **Multithreaded form (source):** The receive methods do not change. `start()` gives every node a thread that first calls `begin()` and then handles messages until the network stops. The logic is separate from the threads, so I can first test it by hand in any message order and then test it with real threads.
- **The chain may be a ring (Form 2):** Walk right from the start. If the walk returns to the start, the lap has seen every node, so return the total. If the walk reaches null, the shape is a chain, so walk left as before. The time is $O(n)$ and the extra space is $O(1)$.
- **Why the ring check needs only the start node:** Comparing with the start is enough only when links agree in both directions. Suppose the first repeated node on the right walk is some node $x$ other than the start. Then two different nodes have $x$ as their right neighbor. The left link of $x$ can point back to only one of them. The code checks `following.left is node` on every step, so it raises `ValueError` in this case and never loops forever.

**Follow-ups:**

1. **Write the test cases:** For Form 1, I would write these in order.

   | Case | Expected | Bug that it catches |
   |---|---|---|
   | One node | 1, with no message | The code treats "left end" and "right end" as exclusive cases. |
   | Two nodes, stepped by hand | 2 at both nodes | A node answers after it has heard from only one side. |
   | Request before any start-up message | The request waits and then returns the right total | The request returns an empty or partial count. |
   | Left end, middle and right end for several sizes | the chain size | A node forgets to add itself or adds itself twice. |
   | Messages handled in a random order | the chain size, after at most $2(n-1)$ messages | The code relies on one order of arrival. |
   | One end stays silent | no node knows the count | A node reports the part that it can see as the total. |
   | Many callers at once, and a repeated request | the chain size, with no new message | The stored total is not shared or is computed again. |

   For Form 2, I would write these.

   | Case | Expected | Bug that it catches |
   |---|---|---|
   | No node | 0 | The code reads a link of null. |
   | One node | 1 | The total starts at 0 or 2. |
   | Three nodes, start at the left end | 3 | The code handles only the left side. |
   | Three nodes, start at the right end | 3 | The code handles only the right side. |
   | Three nodes, start in the middle | 3 | The start is counted twice, or the right walk begins at the left end. |
   | IDs out of chain order | 3 | The code uses the ID as a position. |
   | 200000 nodes | 200000 | The code uses recursion and passes the limit. |

   I would then run every start position for sizes 1 to 7 and compare random chains with the set-based version. I would also check that the links are unchanged after the call.
2. **Threads and locks:** In my design, each node's data belongs to its own thread, and only the inbox and the event are shared. The other design calls the receive method of the neighbor directly. Then the left and the right neighbor can run the methods of one node at the same time, so the node needs a lock. If a node keeps its lock while it calls a neighbor, two neighbors can wait for each other forever. The direct calls also nest $n$ deep. A queue avoids all three problems.
3. **No start-up work:** The asked node sends a "wake up" message to both sides, and each node passes it outward once. An end starts its count when the wake-up reaches it. One request then costs $n-1$ wake-up messages and the usual $2(n-1)$ count messages, and every node knows the total afterward. If only one request will ever come, the question and reply method needs just $2(n-1)$.
4. **A node joins or leaves:** All stored totals become old. I would start a new round of counting and put a round number in every message, so that nodes ignore messages from older rounds. Two changes at the same time need different round numbers, for example a counter with a node ID. Until the new round ends, a request can return the old total or wait. I would ask which one the caller prefers.
5. **Lost messages and stopped nodes:** The sender repeats a message until the neighbor confirms it. A repeated message cannot change a count, because it carries the same number and the node stores the same value again. The code would pass it on again, so a node should drop a repeat to save messages. If a node stops for good, the count from behind it never arrives. The request must then end with a timeout and say that the count is unknown. A partial count should never look like a total.
6. **Ring:** No node is an end, so nobody would start. The asked node sends a message with its own ID and the number 1 to the right. Each node adds 1 and passes it on. When the asked node sees its own ID again, the number is the total. This takes $n$ messages, and the node IDs must be unique. A second lap can tell the total to everyone.
7. **Corrupted links:** Check each link when you follow it. If the right neighbor of A is B, then the left neighbor of B must be A. Raise an error at the first mismatch, because a guessed count would hide the damage. This check sees only the links that the walk follows. For example, if A points to B but B has a null left link, a count that starts at B cannot see A at all.
8. **Other threads change the chain:** A plain walk can miss nodes, count nodes that have since been removed, or follow a link that is half updated. The simple fix is one lock around the count and around every change. A read-write lock lets several counts run together. A snapshot or a versioned copy avoids blocking writers, but it costs memory. I would first ask whether the caller needs an exact count at one moment or only an estimate.
9. **Frequent counts:** Keep the count in a shared chain object and update it on each insert and remove. A read then takes $O(1)$ time. The cost is that every change must go through that object. Splitting or joining chains also needs care, because the size of a split part is not known without a walk.

**Pitfalls:**

- In Form 1, a chain of one node is the left end and the right end together. An `elif` between the two checks leaves that node waiting forever.
- A node must add itself exactly once. It sends $c + 1$ and stores $L + 1 + R$.
- A request must wait on the thread of the caller. If the node's own thread waits for the answer, nobody handles the messages that bring it.
- A loop that checks the total again and again wastes a core. Wait on an event or a condition.
- Form 1 does not resemble the usual LeetCode task. The source says that candidates who had prepared only such tasks, or a key-value store, found it unfamiliar. Spend the first minutes on the requirements.
- In Form 2, the start node is counted twice when both walks begin at the start and both count it.
- The second walk must begin from the start node again. A single pointer that stays at the left end gives a wrong total.
- A recursive walk fails on long chains, because Python's default recursion limit is 1000.
- In the array form, -1 is a valid Python index. Compare with -1 before you index, and reject IDs such as -2.
- `len(left)` gives the right number when every ID belongs to the chain, but it ignores the point of the question and breaks the stated rule.
- Compare nodes by identity (`is`). Two nodes with equal contents are still two nodes.
- `count_nodes` does not end on a ring. Say this aloud, even if the interviewer rules rings out.

**How to say it in the interview:**

For Form 1:

1. "Let me repeat the task. A node sees only its two neighbors, and any node can be asked for the total. Can the chain be a ring, can it change, and does each node run on its own thread?"
2. "For any node, the total is the nodes on its left, plus itself, plus the nodes on its right. The two ends already know that one side is empty."
3. "So both ends start. Each message says how many nodes are on the sender's side. A node stores that number, adds one and passes it on."
4. "When a node has heard from both sides, it stores the total. Every later request is a read. An earlier request waits on an event."
5. "Each node has one inbox and one thread, so its two numbers need no lock. That is $2(n-1)$ messages in total, one each way on every link."
6. "Now the tests: one node, two nodes, a request before the first message, and the left end, middle and right end of longer chains."

For Form 2:

1. "Before I code, I want to check three things. Can I hold any node, can the chain be a ring, and does an empty chain return 0?"
2. "The answer is one plus the two sides. I walk left until null, come back to the start, and walk right until null." Write the code while you explain each line.
3. "Each node is visited once, so time is linear and extra space is constant. I must reach both ends to know the count, so linear time is needed."
4. "Now I will write the tests: no node, one node, left end, middle, right end, and a long chain." Run them, because the report says that test cases were required.
5. "If rings were possible, I would stop when I return to the start, and I would check that each link is returned." The report says that this hiring manager cared most about communication and fluent coding, so keep talking while you type.
