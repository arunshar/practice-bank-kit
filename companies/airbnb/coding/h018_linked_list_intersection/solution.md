# h018: Intersection of two linked lists that may have cycles, solution

**Clarifying questions:**

- Can either list contain a cycle? Ask this first, because the interviewer does not offer the answer. The well-known version of this problem has no cycles, and its usual solution can run forever here.
- Does "share a node" mean the same node object, or only an equal value?
- Can a head be empty, and can both heads be the same node?
- Do you want a boolean or the shared node? If you want the node, which one is "first" when the lists enter one cycle at different places?
- May I change the lists? Is $O(1)$ extra space required, or may I start with a set?

**Brute force:** Walk list B and put each node into a set by identity. Stop at `None` or at the first repeated node. Then walk list A in the same way and return the first node that is in the set of B. A second set, for A, detects the repeat in A. With $n$ and $m$ distinct nodes, this takes $O(n + m)$ expected time and $O(n + m)$ space. The source accepts it as a warm-up, and it handles every cycle case without extra work. The tests use it as the reference.

**Optimal approach:** Every node has exactly one `next` field. So once two lists share a node, they share everything after it. Two lists that intersect therefore have the same ending, and it is enough to compare the endings.

First find out how each list ends. A slow pointer moves one step at a time and a fast pointer moves two (Floyd's method). If the fast pointer reaches `None`, there is no cycle. If the two pointers meet, the meeting node lies on the cycle. Three cases remain for the boolean question:

| List A | List B | Test |
|---|---|---|
| ends at `None` | ends at `None` | The last nodes are the same object. |
| has a cycle | ends at `None` (or swapped) | The answer is `False`. |
| has a cycle | has a cycle | Walk one lap from B's meeting node and look for A's meeting node. |

The boolean version needs only a node on each cycle. It does not need the cycle entry, so it is short enough to write first.

**Why it is optimal:** Take two acyclic lists that share nothing. Suppose a correct algorithm answers `False` without reading the `next` field of some node $u$ in B. Change that field so that $u$ points to `head_a`. The algorithm sees the same data as before, so it still answers `False`. The lists now share `head_a`, which is a contradiction. The same argument works for a node of A. So a correct algorithm reads all $n + m$ `next` fields on such an input, and $O(n + m)$ time is the best possible up to a constant factor. Constant space cannot be improved by more than a constant either.

**Complexity:** Let $\mu$ be the number of nodes before the cycle and $\lambda$ the cycle length. After $t \ge 1$ steps the pointers meet exactly when $t \ge \mu$ and $\lambda$ divides $t$. The first such $t$ is at most $\mu + \lambda$, which is the number of distinct nodes. The checks for the last node and for one lap are also linear. The total is $O(n + m)$ time and $O(1)$ space.

**Variants:**

1. **Return the node:** Now the cycle entry matters. The meeting happens at a step $t$ that is a multiple of $\lambda$. Restart one pointer at the head and move both pointers one step at a time. After $\mu$ steps the first pointer is at the entry. The other pointer is at position $t + \mu$, which is the entry plus whole laps, so they meet there. They cannot meet earlier, because the first pointer is still outside the cycle. The five cases then become:

   | Case | What the code sees | Answer |
   |---|---|---|
   | Neither list has a cycle | both entries are `None` | the meeting point of the two walks, or `None` |
   | Exactly one list has a cycle | one entry is `None` | `None` |
   | Separate cycles | the entries differ, and B's entry is not on A's cycle | `None` |
   | One cycle, different entries | the entries differ, and B's entry is on A's cycle | A's entry |
   | Shared tail into one cycle | the entries are the same node | the meeting point of the two walks, at the entry or before it |

   The first and last rows use the same code. Both paths lead to one common stop, which is either `None` or the shared entry. Each pointer walks its own path to the stop and then walks the other path. Say A has $a$ own nodes, B has $b$ own nodes, and $c$ shared nodes come before the stop. If the pointers have not met earlier, both reach the first shared position after $a + b + c + 1$ steps. When $a = b$ they meet there on the first pass. When nothing before the stop is shared, they meet at the stop itself, which is the correct answer in both rows.

   The source describes a second method for the first row. Measure both lengths, move the pointer of the longer list ahead by the difference, and walk both together. It works for the last row too when the lengths are measured up to the entry.

   In the fourth row, the parts before the cycles share nothing. A shared node there would lead both lists to the same entry. So A's first node that B can reach is A's own entry.
2. **Bounded streams:** `streams_share_item` takes one item from each stream in turn and keeps one set per stream. An item that is already in the other set proves a match. Whichever copy of a matching pair arrives second triggers the return, so no pair within the limit is missed. This takes $O(\text{limit})$ expected time and space.

**Follow-ups:**

1. **Constant space:** The code above does this. Two pointers find each cycle, and one lap compares the two cycles.
2. **Infinite generators:** The linked-list argument fails, because equal items in two streams do not force the later items to be equal. A generator also has no cycle to find by node identity, and it cannot be restarted. A search can confirm a match when it sees one, but reading a finite part never proves that no match will come. So the honest answers are "yes" or "not within the first $k$ items". The source suggests streaming with a Bloom filter to remove duplicates. That saves memory, but its "maybe seen" answers can be false positives, so a hit is only a candidate that needs an exact check. A filter of fixed size also fills up on an infinite stream, so I would use a time window or rotate filters. A one-sentence version is: "I would read both streams in turn, keep exact sets up to a limit, and move to Bloom filters with an exact check when memory runs out."
3. **One cycle only:** No. Suppose the lists share node $x$. Both lists then follow the same path from $x$. That path either reaches `None` or it never does, so both lists end or neither does.
4. **Swapping the arguments:** The answer changes exactly when both lists enter one cycle at different nodes. Each order then returns the entry of its first argument. In every other intersecting case the lists merge into one path at a single node, and both orders return that node.
5. **Tests by hand:** I would build a helper that attaches a list of values to an existing tail, and a helper that builds a ring. Then I would test in this order: two tails into one chain, equal values in separate nodes, an empty list, one cycle only, two separate cycles, one cycle with two entries, and a shared tail into a cycle. A shared head and a node that points to itself come last.

**Pitfalls:**

- Assuming that there are no cycles is the main trap. A walk that waits for `None` never ends on a cycle.
- Comparing values fails on Example 3. In Python, use `is` and not `==`.
- Check `fast.next` before `fast.next.next`, or a list without a cycle raises an error.
- Compare the slow and fast pointers after they move. They start on the same node, so an earlier check reports a cycle in every list that is not empty.
- Do not compare only the two cycle entries. Different entries can lie on the same cycle, as in Example 2.
- Do not compare only the two meeting nodes. They can differ on one shared cycle, so walk a full lap.
- Two empty lists both end at `None`, but `None` is not a node. The boolean answer is `False`.
- Stop the lap when it returns to its start, and check the start node itself. A cycle of length one needs both.

**Time plan:** The source warns that the solution, the hand-built tests and the version that returns the node rarely all fit into 45 minutes. It suggests writing the version without cycles in less than 10 minutes and then adding the cycle cases. The interviewer's own tests may be in another language, so practice the two test helpers from follow-up 5 as well. Be able to write Floyd's method from memory, for both the meeting node and the cycle entry.

**How to say it in the interview:**

1. "Before I start, can either list contain a cycle? And does sharing mean the same node object?"
2. "The simple solution puts the nodes of B into a set and scans A, and it stops at repeats. It is linear in time and memory. I can write it as a warm-up, and then I will remove the memory."
3. "Each node has one next pointer, so two lists that meet share the same ending. I only need to compare endings."
4. "I find a cycle in each list with a slow and a fast pointer. With no cycles I compare the last nodes. With one cycle the answer is no. With two cycles I walk one lap and look for the other list's node."
5. "To return the node, I also need the cycle entries. If the entries match, I treat the entry as the end and find the merge point. If they differ but lie on one cycle, I return A's entry, and I will confirm that definition with you."
6. "It takes linear time and constant space. I will build the test shapes by hand now, starting with two tails into one chain and a tail into the middle of a cycle."
