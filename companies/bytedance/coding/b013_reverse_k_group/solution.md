# b013: Reverse a linked list in groups of k, with tail variants, solution

**Clarifying questions:**

1. What happens to a last group with fewer than `k` nodes? This rule changes between reports, so ask it first. I leave the group unchanged unless told otherwise.
2. May I change the links in place, and is an extra list forbidden? I relink the nodes and use $O(1)$ extra space.
3. Can `k` be larger than the list, or below 1? I leave the list unchanged in the first case and raise `ValueError` in the second.
4. Do you want whole nodes moved, or may I swap values? I move nodes, because a node can hold a large value or be referenced from elsewhere.
5. Does the editor provide `ListNode` and a way to build a list? If not, I write both.

**Brute force:** Copy all nodes into a Python list, reverse each full slice of `k` entries, and link the nodes again in the new order. This takes $O(n)$ time and $O(n)$ extra space. It is easy to get right, but interviewers often forbid the extra list. The tests use this method as the reference answer.

**Optimal approach:** Keep a pointer `anchor` at the last node that is already in its final place. A dummy node in front of the head is the first anchor, so the first group needs no special case. Repeat these steps:

1. Walk `k` nodes ahead from `anchor`. If the list ends during the walk, the group is short, so return `dummy.next`.
2. Save the first node of the group as `group_start`. The node after the group is `group_end.next`, and the reversal receives it as `stop`.
3. Reverse the links from `group_start` up to `stop`.
4. Link `anchor` to the new first node of the group, and move `anchor` to `group_start`.

The key insight is that the first node of a group becomes its last node. It is therefore the next anchor, and no search is needed to find it. The reversal also starts with `prev = stop` in place of `prev = None`. The first node is then linked to the rest of the list by the same loop, so the list is never cut in two.

Here is a trace on 1, 2, 3, 4, 5 with `k = 2`:

| Anchor | Group | Next node (`stop`) | List after the step |
|---|---|---|---|
| dummy | 1, 2 | 3 | 2, 1, 3, 4, 5 |
| 1 | 3, 4 | 5 | 2, 1, 4, 3, 5 |
| 3 | 5 is short | none | 2, 1, 4, 3, 5 |

**Why it is optimal:** Take $k \ge 2$, and assume that nodes are relinked and values stay in place.

- **When $k \le n$:** Every node in a full group must get a new `next` link. A node after the first one in its group must now point backward. The first node pointed to the second node of its group, and it must now point outside the group. Let $q$ be the number of full groups, so $n = qk + r$ with $r < k \le qk$. Then $qk > n/2$, so more than half of the links must change. That takes $\Omega(n)$ time.
- **When $k > n$:** The list must stay unchanged, but the algorithm has to learn that it is short. A singly linked list can only be read from the front, one link at a time. An algorithm that stops before the end cannot tell this list from a longer one with $k$ nodes, so it must follow all $n$ links.

The code takes $O(n)$ time, which matches both bounds. Its extra space is constant, so only the constant could improve.

**Complexity:** Let $n$ be the number of nodes.

| Function | Time | Extra space |
|---|---|---|
| `reverse_list` | $O(n)$ | $O(1)$ |
| `reverse_k_group` | $O(n)$, or $O(1)$ when `k` is 1 | $O(1)$ |
| `reverse_k_group_with_tail` | $O(n)$ | $O(1)$ |
| `reverse_group_order` | $O(n)$ | $O(1)$ |
| `from_list` and `to_list` | $O(n)$ | $O(n)$ |

The base function walks over each node at most twice, once to count and once to reverse. The total does not grow to $O(nk)$, because each walk starts where the last group ended.

**Variants:**

1. **Short tail reversed too:** Stop the walk at `k` nodes or at the end of the list, whichever comes first, and reverse what the walk covered. The loop ends when `anchor.next` is `None`.
2. **Two steps:** Write the plain reversal with a `stop` argument from the beginning. The warm-up is `_reverse_until(head, None)`, and the grouped version calls the same function with the next group's head. This avoids a rewrite in the middle of the round, and a rewrite is where debugging time is lost.
3. **Own scaffolding:** Write `ListNode`, `from_list` and `to_list` first, which takes about 15 lines. Add one check with a short tail and one with exact groups. In my version, `to_list` raises an error when it meets the same node twice. Practice the plain reversal, the grouped reversal and the reversed tail with `k = 2` and `k = 3`, on lists of even and odd length.
4. **Group order reversed:** Cut the list into groups from the front, and put each group in front of the result. The groups then come out in reverse order, and no link inside a group changes. The source suggests recording the head and tail of every group and joining them from last to first, which needs $O(n/k)$ space. Putting each group in front as soon as it is read needs only $O(1)$ space.
   - A second method uses the code from variant 1. Reverse every group including the short one, and then reverse the whole list. The full reversal turns the group order around and restores the order inside each group. The tests check that both methods agree.
5. **Short group kept last:** Remember the last node of the first group, because it becomes the end of the reversed part. Link the short group after that node.

**Follow-ups:**

1. **k = 1:** Each group holds one node, and one node reversed is itself. The groups keep their order, so the list is unchanged. The base code returns early, but the loop would also give the right answer. In variant 4 the result is different, because `k = 1` makes every node a group and the whole list is reversed.
2. **k larger than the list:** There is one short group, so the tail rule decides. The base version returns the list unchanged, and variant 1 reverses all of it. Handle this case even when the interviewer promises that $k \le n$, because the same check already protects every short last group. A huge `k` costs nothing extra, since the walk stops at the end of the list.
3. **Recursion:** The recursive version reverses one group, calls itself on the rest, and links the old first node to the result. It is short, but it uses $O(n/k)$ stack frames. Python's default recursion limit is 1000, so 2,000 nodes with `k = 2` already need more frames than that. The loop has no such limit, and it is the version that I would write.
4. **Groups counted from the end:** Count the nodes first and compute $r = n \bmod k$. Move the anchor past the first $r$ nodes, and then run the base code. The rest has a length that divides evenly by $k$, so every group is full. The time stays $O(n)$ and the extra space stays $O(1)$.

**Pitfalls:**

- Reversing before counting changes a short last group, and the code must then reverse it back.
- Starting the reversal with `prev = None` cuts the list after each group, unless the old first node is linked to the next group afterward.
- In the group order variant, forgetting to replace the `next` link of a group's last node leaves the old link in place. The first group would still point to the second one, and the list would contain a cycle. A printing loop then never ends.
- Moving the anchor to the new first node of the group is wrong. The anchor must be the new last node, which is the old first node.
- Returning `head` at the end is wrong when the first group was reversed. Return `dummy.next`.
- Comparing nodes by value fails on repeated values. Use `is` to compare nodes.
- A `k` of 0 or less must be rejected. In `reverse_k_group`, a walk of zero steps would report a full group with no nodes. The anchor would then move past the end of the list, and the code would fail with an `AttributeError`.

The one source example is correct, and `reverse_group_order` reproduces it.

**How to say it in the interview:**

1. "First, what should happen to a last group with fewer than k nodes? I will leave it alone unless you want it reversed."
2. "I could copy the nodes into an array, but I can do this in place with constant space."
3. "I will write a helper that reverses from one node up to a stop node. It solves the plain reversal, and the grouped version can call it."
4. "For each group I walk k nodes ahead to check that it is full. Then I reverse it, link it to the node before it, and move the anchor to the old first node."
5. Trace 1, 2, 3, 4, 5 with `k = 2` by hand, and then name the empty list, `k = 1`, exact groups and a `k` larger than the list.
6. "Each node is visited at most twice, so the time is $O(n)$ and the extra space is $O(1)$. For a reversed tail I drop the length check. For a reversed group order I put each group in front of the result."
