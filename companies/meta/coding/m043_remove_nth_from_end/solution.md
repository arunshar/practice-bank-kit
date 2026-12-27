# m043 solution: Remove the nth node from the end of a linked list

**Clarifying questions:**

- Does `n` start at 1 at the tail? The source says yes.
- Can `n` be larger than the list, or can the list be empty? The source does not say. I raise `ValueError` and leave the list unchanged.
- May I change the list in place? I assume yes, and I keep the original nodes.
- What does one pass mean here? I take it to mean that I do not walk the list again after I reach its end. Two references that move together are allowed.
- Can the list have a cycle? I assume no, because a list with a cycle has no end to count from.

**Brute force:** Walk the list once to count its $L$ nodes. Then walk $L - n$ links from an extra node in front of the head, and unlink the node after it. This takes $O(L)$ time and $O(1)$ memory, but it walks the list a second time, so it breaks the one-pass rule. Copying the node references into an array is another simple answer. It needs one walk and $O(L)$ memory.

**Optimal approach:** I keep two references that stay exactly $n$ links apart.

1. Create an extra node, called the dummy, whose `next` is the head. Start `lead` and `trail` there.
2. Move `lead` forward $n$ links. If the list ends early, `n` is too large, so raise `ValueError`.
3. Move both references one link at a time until `lead` is the last node.
4. Unlink the target with `trail.next = trail.next.next`.
5. Return `dummy.next`.

The key insight is that a fixed gap turns a distance from the end into a distance between two references. The last node is number 1. A node that is $n$ links behind it is number $n + 1$, which is the node just before the target. We need that node, because a singly linked list can only drop a node by changing the link before it.

The dummy gives the head a node in front of it. Removing the head is then the same operation as removing any other node.

**Check of the source notes:** The notes move the fast reference $n + 1$ links and then walk until it is null. My version moves it $n$ links and stops at the last node. Both leave the slow reference on the node before the target. Two phrases in the notes need care:

- They say that the fast reference is `n` ahead after the first loop. With $n + 1$ steps from a shared start, the gap is $n + 1$. The phrase matches my version, which takes $n$ steps.
- They call `slow.next` the predecessor of the target. At the end, `slow` is the predecessor and `slow.next` is the target.

Pick one version, and make the spoken invariant match its number of steps.

**Why it is optimal:** Any correct algorithm must read the `next` link of every node in a list of $L \ge n$ nodes. The algorithm receives only the head, so it can reach a node only by reading all the links before it. If it skips any link, it therefore never reads the link of the last node. Now attach one more node after the last one. The algorithm sees the same data and removes the same node, but the correct target is now one position later. This proves a bound of $L$ link reads, so $O(L)$ time cannot be improved beyond a constant factor. The extra memory is already $O(1)$.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `remove_nth_from_end` | $O(L)$ | $O(1)$ |
| `nth_from_end` | $O(L)$ | $O(1)$ |
| `remove_all_with_value` | $O(L)$ | $O(1)$ |

**Variants:**

- **Find without removing:** Use the same walk and return the node after `trail`. The code shares one helper between the two functions, so the boundary logic exists in one place.
- **Remove by value:** Use the dummy again, with one reference `kept` to the last node that stays. If the next node matches, unlink it and do not move. If it does not match, move forward. Standing still after a removal matters, because the new next node has not been checked yet.

**Follow-ups:**

1. **State the invariant:** Before the second loop, `lead` is $n$ links ahead of `trail`. Each round moves both by one link, so the gap stays $n$. The loop ends when `lead` is node number 1, so `trail` is number $n + 1$ and `trail.next` is the target. If $n = L$, the loop body never runs, `trail` is still the dummy, and the target is the head.
2. **Is it really one pass?** The leading reference makes one pass, and the code finishes as soon as it reaches the end. The trailing reference still follows $L - n$ links that were followed before. Counting first follows about the same number of links in total. The honest claim is therefore that both take linear time. The gap method avoids a second walk after the end, and it does not save half of the work.
3. **Handle a large `n`:** The first loop checks for the end before each step, so it stops after at most $L$ steps even if `n` is huge. It changes nothing before the check passes. If the interviewer prefers to return the list unchanged, I replace the `raise` with a return.
4. **Follow each link once:** Keep the last $n + 1$ nodes, including the dummy, in a queue of fixed size. At the end, the oldest entry is the node before the target. This follows each link once and uses $O(n)$ memory. If the nodes arrive as a stream and the output is also a stream, hold back the last $n$ items and emit an item only when a newer one pushes it out. At the end, drop the oldest held item and emit the rest.
5. **Doubly linked with a tail reference:** Walk back $n - 1$ links from the tail and unlink the node there by changing the links on both sides. This takes $O(n)$ time. If the length is also stored, start from the closer end, which takes $O(\min(n, L - n + 1))$ time.
6. **C++ details:** Save the target pointer, relink around it, and then delete the target if the list owns its nodes. Put the dummy on the stack so that it needs no cleanup. If other threads can read the list, the relink and the delete also need a lock or a safe reclamation scheme.

**Pitfalls:**

- The gap can be off by one. Trace a list of two nodes with `n = 1` and `n = 2` before you say that you are done.
- Returning `head` in place of `dummy.next` gives the wrong list when the head was removed.
- Without the dummy, `n = L` needs its own branch, and that branch is easy to forget.
- Moving `lead` without a check fails with an `AttributeError` on `None` when `n` is too large.
- `n = 0` would pass the first loop and then fail at the unlink step, so the code rejects it at the start.
- A recursive solution counts on the way back and is short, but it uses $O(L)$ stack space. In Python it fails near the default recursion limit of 1000.
- Copying the next value into the target does not work for the last node, and it breaks other references to the nodes.

**How to say it in the interview:**

1. "I will confirm that `n` counts from 1 at the tail, and I will ask what to do when `n` is larger than the list."
2. "The simple answer counts the nodes and walks again. You asked for one pass, so I will keep two references a fixed distance apart."
3. "I start both at a dummy node before the head. Then removing the head is not a special case."
4. "I move the lead `n` links. My invariant is that the lead stays exactly `n` links ahead of the trail."
5. "When the lead is on the last node, the trail is just before the target, so I change one link and return `dummy.next`."
6. "I will trace one node with `n = 1`, then two nodes with `n = 1` and `n = 2`. The time is $O(L)$ and the extra memory is $O(1)$."

The source says that interviewers judge clarity more than code on this question, so say step 4 aloud before you write the loop.
