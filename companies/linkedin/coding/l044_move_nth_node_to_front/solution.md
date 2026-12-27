# l044 solution: Move the nth node of a linked list to the front

**Clarifying questions:**

1. Does the position start at 0 or 1? I assume 1, so `n = 1` is the head.
2. Can `n` be out of range, and what should happen then? I raise an error and leave the list unchanged.
3. Can the list be empty? The source says that it has at least one node. I still reject `None`.
4. Must I relink nodes, or may I move values? The source asks for links to change.
5. Is the list singly linked and free of cycles? I assume yes to both.

**Brute force:** Copy the $m$ node references into an array. Take out the entry at index $n - 1$, insert it at index 0, and then rewrite every link from the array. This is correct, but it takes $O(m)$ time and $O(m)$ extra space, and it rewrites links that did not need to change.

**Optimal approach:** Only one node moves, so very few links change. A singly linked list cannot step backward. To remove a node, I therefore need the node just before it.

1. If `n` is 1, return the head.
2. Walk $n - 2$ steps from the head. This reaches position $n - 1$, and I call that node `before`.
3. Save `target = before.next`. If it is `None`, the position is out of range.
4. Set `before.next = target.next`. This removes the target from its old place.
5. Set `target.next = head`, and return `target`.

The key insight is that the move is one removal and one insertion at the head, and both take constant time once `before` is known. No other link is touched, so the other nodes keep their order.

Here is a dry run on `[1, 2, 3, 4, 5]` with `n = 3`.

| Step | State |
|---|---|
| Walk $n - 2 = 1$ step | `before` is node 2 |
| Save the target | `target` is node 3 |
| `before.next = target.next` | 1 → 2 → 4 → 5, and node 3 still points to 4 |
| `target.next = head` | 3 → 1 → 2 → 4 → 5 |

**Why it is optimal:** The caller gives only the head. The only way to reach a new node is to read the `next` field of a node already reached. Position $n$ is $n - 1$ links away, so any correct method reads at least $n - 1$ links to return that node. The walk is therefore $\Omega(n)$ in this model, and the method above matches it. For $n \ge 2$, two links must also change. The node at position $n - 1$ must stop pointing to the target, and the target must start pointing to the old head. The method writes exactly those two links.

**Complexity:** The time is $O(n)$, where $n$ is the position, and the extra space is $O(1)$. The text version takes $O(m)$ time and space, because it builds and prints the whole list of $m$ nodes.

**Variants:**

1. **Count from the end:** Use two references with a fixed gap. Move `lead` forward $n$ steps from the head. If it falls off the list exactly at that point, the list has $n$ nodes and the target is already the head. Otherwise start `before` at the head and move both until `lead` is the last node. The node after `before` is then the nth from the end, and the same relinking step finishes the job. This takes $O(m)$ time and $O(1)$ space. Any method must read every link here, because an unread link could lead to more nodes and change which node is the nth from the end.
2. **Text version:** Parse the JSON, build the list, call the base function and print the values. The list logic stays separate from the input and output code.

**Follow-ups:**

1. **Code structure:** I split the work into three parts. One part checks the input, one part finds the node before the target, and one part relinks. The relinking helper takes `head` and `before`, so the version that counts from the end reuses it unchanged. Each part can be tested alone, and the text parsing stays outside the list code. If the interviewer keeps returning to structure, I would ask directly whether they mean naming, helper functions, a class for the list, or the handling of special cases. A placeholder node before the head is another option. It removes the special case for `n = 1` from the search, but the target must then link to the placeholder's new next node, read after the gap closes. Linking to the old head would make the head point to itself.
2. **Invalid position:** I raise `ValueError` before any link changes, so a failed call has no side effect. Returning the list unchanged is also a reasonable contract, but it hides a caller's mistake. The choice belongs to the interviewer, so I state mine and ask.
3. **Many moves:** Running the function $q$ times costs $O(qm)$ in the worst case, for example when every move takes the last node. If all moves are known in advance, I can use a Fenwick tree (an array that keeps prefix counts) over $m + q$ slots. The original nodes fill the last $m$ slots, and the $q$ slots before them start empty. Each move finds the nth filled slot, empties it, and puts that node in the next free slot on the left. Each move costs $O(\log(m + q))$, and one final pass relinks the list. If moves arrive without a known limit, a balanced tree that stores subtree sizes gives $O(\log m)$ per move.
4. **Direct handle:** In a singly linked list, a reference to the target does not give me the node before it, so I still have to walk. In a doubly linked list, the target knows both neighbors, and the move takes $O(1)$ time. An LRU cache works this way: a hash map gives the node, and the node moves to the front on each access.
5. **Concurrent callers:** Between the two writes, the target is missing from the list, so a reader that starts at the old head skips it. Two writers can also overwrite each other's links and lose nodes. The simplest fix is one lock around the search and the relinking together, because a position found before the lock may be stale. The head reference must be updated under the same lock. A read-write lock helps when reads are much more common than moves.

**Pitfalls:**

- Walking $n - 1$ steps lands on the target, and then the node before it is lost.
- Setting `target.next = head` before `before.next = target.next` loses the rest of the list and creates a cycle.
- Running the general steps for `n = 1` fails, because no node comes before the head.
- Returning the old head hides the moved node from the caller.
- Comparing only values in tests misses a wrong move when values repeat. The tests here compare node objects.
- In Python, `range` of a negative number runs zero times. A position of 0 or below would then move the second node without any error, so the code checks `n` first.

**How to say it in the interview:**

1. "I will confirm the contract first. Positions start at 1, the list is not empty, and I should relink nodes and leave values alone."
2. "Copying to an array works in linear space, but only two links need to change."
3. "I need the node before the target, so I walk $n - 2$ steps. Position 1 is a special case, and I return the head."
4. "I save the target, close the gap, point the target at the old head, and return the target. The order matters, because the target's link is the only path to the rest of the list."
5. "Code cannot run here, so I will trace `[1, 2, 3, 4, 5]` with `n = 3`, and then check `n = 1`, the last node, and a position past the end."
6. "This takes $O(n)$ time and $O(1)$ space. I kept the search and the relinking apart, so counting from the end reuses the second part."
