# p012 solution: Count the nodes in a chain from any node

**Clarifying questions:**

1. Can I hold any node, or do I hold an end? I assume any node.
2. Can the chain close into a ring? I assume that it cannot, and I offer the ring version as a variant.
3. Can the chain be empty, and does that return 0? I assume yes to both.
4. Do links agree in both directions? I assume that they do.
5. May I mark or change nodes, and is extra memory allowed? I assume that I may not change them and that extra space is O(1).

**Brute force:** Treat the chain as a graph. Start from the given node, follow both links of every node, and store each visited node in a set. The answer is the size of the set. This takes $O(n)$ expected time and $O(n)$ space. It also handles rings and bad links, but it breaks the space rule.

**Optimal approach:** Every node is in exactly one of three groups. It is the start node, or it is strictly to the left of the start, or it is strictly to the right. The answer is therefore $1 + L + R$.

1. Return 0 when there is no start node.
2. Set the total to 1 for the start node.
3. Walk left from `start.left` until the link is null, and add 1 for each node.
4. Go back to the start. Walk right from `start.right` until the link is null, and add 1 for each node.

The key insight is that the set is not needed. The chain has no ring, so a walk in one direction never meets the same node twice. The two walks also cover separate sides.

Another correct method walks to the left end first and then counts while walking right. It is also $O(n)$, but it passes over the nodes to the left of the start twice.

**Why it is optimal:** The visited nodes form one unbroken stretch around the start, because each new node is reached through a neighbor. Suppose an algorithm answers before it reads the null link at the right end of the chain. Then a chain with one more node on the right looks the same in everything the algorithm has read, but its count is different. One of the two answers must be wrong. The left end works the same way. A correct algorithm must therefore reach both ends, which means that it visits all $n$ nodes. The time is $\Omega(n)$, and this method matches it.

**Complexity:** The time is $O(n)$, with exactly one visit per node. The extra space is $O(1)$, for one pointer and one counter. The array form needs $O(n)$ memory for the input itself.

**Variants:**

- **The chain may be a ring:** Walk right from the start. If the walk returns to the start, the lap has seen every node, so return the total. If the walk reaches null, the shape is a chain, so walk left as before. The time is $O(n)$ and the extra space is $O(1)$.
- **Why the ring check needs only the start node:** Comparing with the start is enough only when links agree in both directions. Suppose the first repeated node on the right walk is some node $x$ other than the start. Then two different nodes have $x$ as their right neighbor. The left link of $x$ can point back to only one of them. The code checks `following.left is node` on every step, so it raises `ValueError` in this case and never loops forever.

**Follow-ups:**

1. **Write the test cases:** I would write these by hand, in this order.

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
2. **Corrupted links:** Check each link when you follow it. If the right neighbor of A is B, then the left neighbor of B must be A. Raise an error at the first mismatch, because a guessed count would hide the damage. This check sees only the links that the walk follows. For example, if A points to B but B has a null left link, a count that starts at B cannot see A at all.
3. **Each node is a machine:** The start sends a "count" message to each neighbor. Each machine passes the message outward. An end machine replies 1, and every other machine adds 1 to the reply that it receives and passes that back. The start returns 1 plus the two replies. This takes about $2(n-1)$ messages. The time depends on the longer side, because both sides run at once. Each machine needs a timeout, and a lost neighbor should give a "count unknown" result. A ring needs an extra rule. The start puts its own ID in the message, and it recognizes that ID when the message comes back.
4. **Other threads change the chain:** A plain walk can miss nodes, count nodes that have since been removed, or follow a link that is half updated. The simple fix is one lock around the count and around every change. A read-write lock lets several counts run together. A snapshot or a versioned copy avoids blocking writers, but it costs memory. I would first ask whether the caller needs an exact count at one moment or only an estimate.
5. **Frequent counts:** Keep the count in a shared chain object and update it on each insert and remove. A read then takes $O(1)$ time. The cost is that every change must go through that object. Splitting or joining chains also needs care, because the size of a split part is not known without a walk.

**Pitfalls:**

- The start node is counted twice when both walks begin at the start and both count it.
- The second walk must begin from the start node again. A single pointer that stays at the left end gives a wrong total.
- A recursive walk fails on long chains, because Python's default recursion limit is 1000.
- In the array form, -1 is a valid Python index. Compare with -1 before you index, and reject IDs such as -2.
- `len(left)` gives the right number on clean input, but it ignores the point of the question and breaks the stated rule.
- Compare nodes by identity (`is`). Two nodes with equal contents are still two nodes.
- The base function does not end on a ring. Say this aloud, even if the interviewer rules rings out.

**How to say it in the interview:**

1. "Before I code, I want to check three things. Can I hold any node, can the chain be a ring, and does an empty chain return 0?"
2. "Every node is the start, or on its left, or on its right. The answer is one plus the two sides."
3. "I walk left until null, come back to the start, and walk right until null." Write the code while you explain each line.
4. "Each node is visited once, so time is linear and extra space is constant. I must reach both ends to know the count, so linear time is needed."
5. "Now I will write the tests: no node, one node, left end, middle, right end, and a long chain." Run them, because the report says that test cases were required.
6. "If rings were possible, I would stop when I return to the start, and I would check that each link is returned." The report says that this hiring manager cared most about communication and fluent coding, so keep talking while you type.
