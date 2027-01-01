# p134: Solution

The task, the first two examples and the limits come from the source. The memory rule, the variants and the follow-ups are mine.

**Clarifying questions:**

- Does "odd" mean the position or the value of the node?
- Does the first node have position 1?
- May I change the links of the input list, or do you want a new list?
- Must each group keep its order?
- Can the list be empty?

**Brute force:** Copy all the nodes into an array. Take the entries at indexes 0, 2, 4 and so on, then the entries at 1, 3, 5 and so on, and link them in that order. This takes $O(n)$ time, but it also needs $O(n)$ extra memory for $n$ nodes.

**Optimal approach:** Build the two groups at the same time by changing links. Keep three references.

- `odd` is the last node of the odd group so far.
- `even` is the last node of the even group so far.
- `even_head` is the first even node. It is needed at the end to join the groups.

While `even` exists and has a next node, do two steps.

1. The node after `even` has an odd position. Link `odd` to it and move `odd` forward.
2. The node after the new `odd` has an even position, or it is missing. Link `even` to it and move `even` forward.

After the loop, link `odd` to `even_head`.

The key insight is that the next odd node sits directly after the last even node. In the same way, the next even node sits directly after the last odd node. Each link that we need is therefore one step away.

This is the trace for `[1,2,3,4,5]`.

| Moment | Odd group | Even group |
|---|---|---|
| Before the loop | 1 | 2 |
| After round 1 | 1, 3 | 2, 4 |
| After round 2 | 1, 3, 5 | 2, 4 |
| After the join | 1, 3, 5, 2, 4 | |

The last node of the result needs no extra step. With an odd length, the final round sets `even.next` to `odd.next`, which is `None`. With an even length, `even` is the original last node, and its link is `None` already.

**Why it is optimal:** Take a list with $n \ge 3$ nodes. The result must link the last odd node to node 2. That last odd node is the last node or the one before it. A singly linked list can be entered only at the head, so any method follows at least $n - 2$ links to reach that node. This gives $\Omega(n)$ time, and the loop takes $O(n)$ time. The extra memory is constant.

**Complexity:** The time is $O(n)$. For $n \ge 1$, the loop runs $\lfloor (n-1)/2 \rfloor$ times and writes two links each time, and the join writes one more. The extra memory is $O(1)$.

**Variants:**

| Function | Time | Extra memory |
|---|---|---|
| `odd_then_even` | $O(n)$ | $O(1)$ |
| `group_by_step` with step $k$ | $O(n)$ | $O(\min(k, n))$ |
| `odd_values_first` | $O(n)$ | $O(1)$ |
| `restore_positions` | $O(n)$ | $O(1)$ |

- **More than two groups:** Keep a first and a last node for each group. Append node number $i$, counted from 0, to group $i \bmod k$. At the end, link the last node of each group to the first node of the next group. A group is created only when its first node arrives, so a huge step costs no extra memory.
- **Group by value:** The next odd value can be anywhere, so the alternating steps of the base problem do not apply. Read the nodes once and append each one to the odd or the even group. Then join the groups and end the list with `None`. Either group can be empty, so check for that before the join.
- **Undo the change:** The first $\lceil n/2 \rceil$ nodes are the odd group. Find the last of them with two references, where one moves one node at a time and the other moves two. Cut the list there and take nodes from the two parts in turn.

**Follow-ups:**

1. **Constant memory and one pass:** Yes. The loop visits each node once and keeps three references. The head of the result is the original head, because node 1 is odd.
2. **Nodes or values:** Copying values gives the same printed list. However, other code may hold a reference to a node, and it then sees a different value there. It also costs more when a node holds a large record. Moving links avoids both problems.
3. **Doubly linked list:** Each time a node gets a new predecessor, set its `prev` link too. The join needs the same care, because `even_head.prev` must become the last odd node. The time and memory stay the same.
4. **A cycle in the input:** The base loop never ends. It stops only when it reads `None`, and it only copies links that already exist. A list with a cycle has no `None` link, so none can appear. If the input is not trusted, I first look for a cycle with one slow and one fast reference.
5. **The same task on an array:** In Python, `values[0::2] + values[1::2]` gives the answer with $O(n)$ extra memory. Doing it inside the array is harder, because elements must move over long distances. A divide-and-conquer method with block rotations takes $O(n \log n)$ time.
6. **A reader in another thread:** The reader can follow a link that has already changed. It may then skip nodes or see them in a mixed order. Use a lock for both sides, or build a new list and replace the head reference in one step.

**Pitfalls:**

- Forgetting to save `even_head` loses the whole even group.
- Checking only `even.next` in the loop fails on a list of odd length, because `even` itself becomes `None`.
- Setting `even.next` before `odd` moves forward links the wrong node.
- In the value variant, leaving the old link on the last even node can create a cycle.
- In C++ and Java, `-3 % 2` is -1, so the test `val % 2 == 1` misses negative odd values. Use `val % 2 != 0`.
- Sorting by value or by parity of the value answers a different question.

**How to say it in the interview:**

1. "I want to confirm that the position decides the group, and that the first node counts as odd."
2. "An array copy is simple and linear, but it uses linear memory."
3. "I can grow both groups by changing links. The next odd node comes right after the last even node, and the other way around."
4. "I save the first even node, because I need it to join the groups at the end."
5. "The loop runs while the even node and its next node both exist. I will trace lengths 4 and 5 to check both endings."
6. "This takes linear time and constant extra memory. An empty list, one node and two nodes come back unchanged."
