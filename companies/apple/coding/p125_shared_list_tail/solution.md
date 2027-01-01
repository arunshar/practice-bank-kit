# p125 solution: First shared node of two linked lists

**Clarifying questions:**

- Does "intersect" mean the same node objects, or only equal values? The source says that identity decides.
- Can either list contain a cycle? I assume no, because the source's test format cannot build one.
- Can a head be empty? The source allows lists of length 0.
- May I change the lists for a moment and restore them? I assume no.
- Is $O(1)$ extra space wanted, or may I use a set? The source does not say.

**Brute force:** For each node of A, walk the whole of B and compare identities. This takes $O(mn)$ time and $O(1)$ space. With $3 \cdot 10^4$ nodes in each list, that is up to $9 \cdot 10^8$ comparisons. A set of the nodes of A improves the time to $O(m + n)$ on average, but it needs $O(m)$ extra space.

**Optimal approach:** Let A have $a$ nodes of its own, let B have $b$ nodes of its own, and let the shared part have $c$ nodes. The difficulty is that $a$ and $b$ can differ, so two pointers that start together reach the shared part at different times.

The key insight is that each pointer can walk both lists. Pointer `p` walks A and then B, and pointer `q` walks B and then A.

- `p` reaches the shared part for the second time after $a + c + 1 + b$ steps. The 1 is the step out of `None` onto the other head.
- `q` reaches the same node after $b + c + 1 + a$ steps, which is the same number.

So both pointers stand on the first shared node at the same moment. When $c = 0$, both stand on `None` at that moment, and `None` is the correct answer.

```python
p, q = head_a, head_b
while p is not q:
    p = p.next if p is not None else head_b
    q = q.next if q is not None else head_a
return p
```

The pointers cannot stop too early at a wrong place:

- Suppose they meet on a node while both are on their first list. That node is shared, and both reached it after the same number of steps, so $a = b$. In that case they already met at the first shared node, which is correct.
- Suppose they meet on `None` after their first lists. Then both lists have the same length, so $a = b$. A shared part would have stopped them earlier, so $c = 0$ and `None` is correct.
- Suppose only `p` has switched to B. It is then behind `q` on the same list, so they are on different nodes. The case with the roles swapped is the same.
- Suppose both have switched but have not reached step $a + b + c + 1$. Then `p` is among the nodes that only B has, and `q` is among the nodes that only A has, so they differ.

**Why it is optimal:** Take two lists that share nothing, and suppose that a correct algorithm answers `None` without reading the `next` field of some node $u$ in B. Change that field so that $u$ points to `head_a`. Both lists are still acyclic, and the algorithm sees exactly the same data, so it still answers `None`. The correct answer is now `head_a`, which is a contradiction. The same argument works for a node of A. So a correct algorithm reads all $m + n$ `next` fields on such an input. The time $O(m + n)$ and the space $O(1)$ therefore cannot be improved by more than a constant factor.

**Complexity:** The loop makes at most $m + n + 1$ steps, so the time is $O(m + n)$. The space is $O(1)$, because the code keeps only two pointers.

A second solution with the same bounds measures both lengths, moves the pointer of the longer list ahead by the difference, and then walks both together. It takes more code, but some people find it easier to explain.

**Variants:**

1. **Build the test case:** `build_lists` checks the skip counts and the values after them. It builds the shared part once and then attaches both prefixes to it, so the tails are the same objects. Building each list on its own would give equal values and no shared node. The time and the space are $O(m + n)$. The value `list_a[skip_a]` is already the answer when the shared part is not empty, but reading it would skip the exercise. `intersection_value` therefore builds the lists and calls the base function.
2. **Lists that may contain cycles:** Find the cycle entry of each list with a slow and a fast pointer (Floyd's method). Every node has one `next` field, so two lists that share a node have the same ending. This leaves four cases.
   - Neither list has a cycle. This is the base problem.
   - Only one list has a cycle. The endings differ, so the answer is `None`.
   - Both have the same entry. The lists merge at the entry or before it. The same two-pointer walk works when the entry takes the place of `None` as the stopping point.
   - The entries differ. The parts before the cycles share nothing, because a shared node there would lead both lists to the same entry. Walk once around A's cycle. If B's entry is on it, the answer is A's entry. If it is not, the answer is `None`.

   Each step is linear, so the total is $O(m + n)$ time and $O(1)$ space. Here $m$ and $n$ count the distinct nodes of each list.
3. **Many lists:** The part that two lists share is itself a list. Intersect the first two lists, then intersect the result with the third list, and continue. The result after list $i$ is never longer than list $i$. The cost of each step is therefore at most the length of the previous list plus the length of the next one, and each list is counted at most twice. The total is linear in the sum of the lengths. The function copies the heads into a list, so it uses $O(k)$ space for $k$ heads.

**Follow-ups:**

1. **With extra memory:** Put the nodes of A into a set by identity, and return the first node of B that is in the set. This version is easy to read, and it needs no proof about step counts. It also ends on lists with cycles if the walk stops at the first repeated node. I would use it in ordinary code when the memory does not matter.
2. **Ending without a shared node:** Yes, the loop ends. Each pointer visits `None` once after its first list and again after its second list. The second visit happens for both at step $m + n + 1$, so `p is q` holds there and the loop returns `None`. The code must let the pointers stand on `None`. If it jumps from the last node straight to the other head, disjoint lists never give `None` and the loop does not end.
3. **Quick test:** Compare the last nodes. Two acyclic lists share a node exactly when their last nodes are the same object, because everything after a shared node is shared too. One pass over each list finds the last nodes and the lengths, and this leads directly to the second solution above.
4. **A cycle in the base solution:** A pointer in a cycle never reaches `None`, so it never switches lists. The loop may then run forever, for example when one list is a cycle and the other list shares nothing with it. Variant 2 finds the cycles first.
5. **Lowest common ancestor:** The path from a tree node up to the root is a linked list whose `next` field is the parent pointer. The two paths merge at the lowest common ancestor. The same code solves that problem, with time proportional to the two depths.
6. **Concurrent changes:** The step count argument needs lists that do not change during the walk. I would hold a lock that writers also take, or read an immutable snapshot. When nodes are never changed after they are published, readers need no lock. If only appends at the end are possible, both passes could still see different lengths, so the lock or the snapshot is still needed.

**Pitfalls:**

- Comparing values gives the wrong answer on the first source example. Both lists have a separate 1 just before the shared 8.
- In Python, use `is` and not `==`. A node class that defines equality by value would break `==`.
- Test `p is not None` when the class might define `__len__` or `__bool__`. A plain `if p` is fine for a simple node class.
- Switch a pointer when it is on `None`. Switching when `p.next` is `None` causes the endless loop from follow-up 2.
- Reversing or marking the lists breaks the rule that the lists stay unchanged.
- A skip count of -1 is a marker for separate lists. In Python, `list_a[-1:]` is the last element, so a builder that forgets the marker shares one node by mistake.

**How to say it in the interview:**

1. "I will confirm that sharing means the same node objects, that there are no cycles, and that I must not change the lists."
2. "The simple solution stores the nodes of A in a set and scans B. It is linear in time, but it uses linear memory."
3. "The lists differ only in the length before the shared part. If each pointer walks its own list and then the other one, both walk the same total distance."
4. "So they arrive at the first shared node together. If nothing is shared, they arrive at `None` together, and the loop ends."
5. "I will write the loop and trace it on the first example, where the lists have two and three nodes of their own. Then I will trace two lists that share nothing."
6. "The time is $O(m + n)$ and the space is $O(1)$. If cycles were possible, I would find both cycle entries first."
