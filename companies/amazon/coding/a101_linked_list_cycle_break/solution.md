# Solution: a101 Detect and break a linked-list cycle

**Clarifying questions:**

- What should I return: a yes or no answer, the head, or the node that I changed?
- May I change the list only by cutting the one bad pointer? May I add a mark to the nodes?
- Can the last node point to itself or to the head?
- Can values repeat? If so, I compare nodes by identity.
- Is there a limit on extra memory?
- Can another thread change the list while I run?

**Brute force:** Walk from the head and put every node in a hash set. Keep the previous node as you go. If the next node is already in the set, it is the entry, and the previous node is the last node of the cycle. Set its `next` to null. This takes expected $O(n)$ time and $O(n)$ extra memory, where $n$ is the number of nodes. It is short and correct, so mention it first.

**Optimal approach:** Use Floyd's method, which is also called the tortoise and the hare. It has three phases and keeps only a few pointers.

1. **Meet:** Start `slow` and `fast` at the head. Move `slow` one node and `fast` two nodes at a time. If `fast` reaches null, there is no cycle. If the two pointers land on the same node, there is a cycle.
2. **Find the entry:** Put one pointer back on the head and leave the other at the meeting node. Move both one node at a time. They meet at the entry.
3. **Cut:** Walk around the cycle from the entry until `last.next` is the entry. Set `last.next` to null.

The key insight is about distances. Let $\mu$ be the number of nodes before the entry and $\lambda$ the number of nodes in the cycle, so $n = \mu + \lambda$. Suppose the pointers meet after $t$ rounds. Then `slow` has made $t$ steps and `fast` has made $2t$ steps. Both are on the same node of the cycle, so the difference $2t - t = t$ is a multiple of $\lambda$.

Now take $\mu$ more steps from the meeting node. That pointer has made $t + \mu$ steps from the head in total. Whole laps do not change the position, so it stands where $\mu$ steps from the head would stand, and that is the entry. A pointer that starts at the head also needs $\mu$ steps to get there. The two cannot meet earlier, because the pointer from the head is still outside the cycle.

**Trace:** Take Example 1, with values `3, 7, 1, 9, 4` and the last node pointing to the node with value 1. Here $\mu = 2$ and $\lambda = 3$.

| Phase | Positions |
|---|---|
| Meet | `(slow, fast)` goes `(3, 3)`, `(7, 1)`, `(1, 4)`, `(9, 9)`. They meet at 9 after $t = 3$ rounds. |
| Find the entry | `(walker, meeting)` goes `(3, 9)`, `(7, 4)`, `(1, 1)`. The entry is 1. |
| Cut | `last` goes 1, 9, 4. The next node after 4 is the entry, so `4.next` becomes null. |

**Why it is optimal:** Any correct method must read the `next` pointer of all $n$ nodes. Nodes can be reached only by following `next` from the head. Suppose a method stops and has not read the pointer of some reachable node. Take the first such node on the walk. Everything read so far is a plain chain that ends at this node. That pointer could be null, or it could lead back into the chain, and the method would give the same answer in both cases. One of the two answers is wrong. So $\Omega(n)$ reads are needed, and Floyd's method uses $O(n)$. Its extra memory is $O(1)$ pointers, which cannot be improved by more than a constant factor.

**Complexity:** The time is $O(n)$ and the extra memory is $O(1)$.

| Phase | Reads of `next`, at most |
|---|---|
| Meet | $3t$, where $t \le n$ |
| Find the entry | $2\mu$ |
| Cut | $\lambda$ |

With a cycle, the total is at most $3n + 2\mu + \lambda \le 5n$ pointer moves. This counts moves along `next`, and repeated tests of the same pointer add only a constant factor.

**Variants:**

1. **Detect only (`has_cycle`):** Run the first phase and stop. A list without a cycle takes about $n/2$ rounds.
2. **Find the entry (`cycle_entry`):** Run the first two phases.
3. **Measure the cycle (`cycle_length`):** Run the first phase, then count one lap from the meeting node. The entry is not needed, because any node of the cycle gives the same count.
4. **Slots in place of pointers (`break_cycle_in_links`):** The same three phases work on indices. Two details change. Slot 0 is a real slot but is falsy in Python, so test against `None`. A negative index would silently read from the end of the list, so check every slot first. The check makes the time $O(m)$ for an array of $m$ slots, and the extra memory stays $O(1)$.

**Follow-ups:**

1. **Constant extra memory:** Yes. The three phases above replace the hash set with a few pointers.
2. **Proof that it stops and is correct:** After $\mu$ rounds, both pointers are inside the cycle. Each round then closes the gap from `fast` to `slow` by exactly one node, so `fast` cannot jump over `slow`. The gap is less than $\lambda$, so they meet within $\lambda$ more rounds. Without a cycle, `fast` reaches null. The distance argument above shows that the second phase stops at the entry, and the third phase walks one lap.
3. **Worst-case reads:** They meet at the first positive $t$ that is a multiple of $\lambda$ and is at least $\mu$. That value is at most $n$. The total is then at most $5n$ pointer moves, as the table shows.
4. **Entry at the head:** Here $\mu = 0$, so the pointers first meet at the head itself after $\lambda$ rounds. The second phase takes no steps. A common shortcut compares `walker.next` with `meeting.next` in order to find the last node directly. It fails here for every cycle longer than one node, because both pointers already stand on the head and it cuts `head.next`. My third phase avoids this special case at the cost of one lap.
5. **Another thread changes the list:** The proof needs a fixed list. I would hold the lock of the list for the whole call. If that takes too long, I would detect on a snapshot, then take the lock, check that the snapshot is still current, and cut.
6. **Is the cut enough in production?** It stops the endless loop, but it does not find the cause. The wrong write may also have replaced a pointer to more nodes, and those nodes are now lost. I would log the entry and the last node, compare the count with the expected size, and look for the cause, such as a double insert or a missing lock.
7. **Slow reads:** Each phase reads some pointers again. If memory allows, the hash set method reads each pointer exactly once, which matches the lower bound of $n$ reads. If memory is tight, Brent's method is another choice. It moves only one pointer during detection and saves its position at steps 1, 2, 4, 8 and so on. It learns $\lambda$ directly, and it reads one pointer per step where Floyd's method reads three per round.

**Pitfalls:**

- Compare the pointers after the move. Both start at the head, so a test before the first move reports a cycle in every non-empty list.
- Test both `fast` and `fast.next` before the double step. Otherwise a list without a cycle crashes.
- The meeting node is usually not the entry. Cutting the pointer there can drop nodes from the list.
- Compare nodes with `is`. Equal values do not show a cycle. If the node class is a dataclass, its generated `==` also compares the `next` fields, so it can recurse around the cycle until Python raises `RecursionError`.
- Do not print or compare a whole list before it is repaired, because that walk may never end.
- Recursion along the list passes Python's default limit of 1,000 on long lists. All the code here uses loops.

**How to say it in the interview:**

1. "I want to confirm three points. I return true if I broke a cycle, I compare nodes by identity, and the last node may point to the head or to itself."
2. "The simple method stores visited nodes in a hash set. It takes linear time and linear memory. I can bring the memory down to a constant."
3. "I move one pointer by one node and another by two. If the fast one reaches null, there is no cycle. Inside a cycle the gap shrinks by one each round, so they must meet."
4. "At the meeting point the number of rounds is a multiple of the cycle length. So a pointer from the head and a pointer from the meeting node reach the entry together."
5. "From the entry I walk one lap to the last node and set its next pointer to null. This also covers a cycle that starts at the head and a node that points to itself."
6. "Let me trace `3, 7, 1, 9, 4` with the last node pointing to 1. Then I will check an empty list, one node, and a full circle. The time is linear and the extra memory is constant."
