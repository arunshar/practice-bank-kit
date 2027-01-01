# m051 solution: Insert into a sorted circular linked list

**Clarifying questions:**

- Is the list sorted, and can it hold equal values? The short wording of the question leaves out "sorted". I assume non-decreasing order with duplicates.
- Can `head` be any node? The full statement says yes, so I cannot treat `head` as the minimum.
- What should I return, and what happens with an empty list? Any node is fine. For an empty list I return a node that links to itself.
- Where should a tie go? I assume that any place next to an equal value is fine.
- May I trust that the links come back to `head`? I assume yes, and I offer a separate check for broken input.

**Brute force:** Walk around once and copy the values into an array. Add the new value, sort the array, build a new circular list and return one of its nodes. This takes $O(n \log n)$ time and $O(n)$ extra memory. It also replaces every old node, so any reference that the caller holds becomes stale.

**Optimal approach:** I walk around the loop once and look at each gap between a node `cur` and its successor `nxt`. The new node goes into the first gap that fits. A gap can fit for three reasons:

1. **Ordinary gap:** `cur.val <= insert_val <= nxt.val`. The value sits between its neighbors.
2. **Drop gap:** `cur.val > nxt.val`. This is the link from the largest value back to the smallest. A value that is at least the maximum or at most the minimum fits here.
3. **Full trip:** `nxt is head`, and no earlier rule matched. Every value is then equal, so any gap works.

The key insight is that a sorted loop has at most one drop. If the values are not all equal, there is exactly one drop, and it marks the link from the maximum to the minimum. We can recognize it from two neighbors, so we never need to find the minimum first.

After the loop ends, one splice serves all three cases: `cur.next = Node(insert_val, nxt)`.

The third rule is complete for this reason. Suppose the values are not all equal. If `insert_val` is at least the maximum or at most the minimum, the drop gap accepts it. Otherwise it lies strictly between the minimum and the maximum. The path from the minimum to the maximum starts below it and ends above it, so some gap on that path has `cur.val <= insert_val <= nxt.val`. One of the first two rules therefore matches somewhere on the trip. If neither rule matches in any gap, all values must be equal.

**Why it is optimal:** We may only reach nodes by following links from `head`, and the old nodes must keep their values. Take a list of $n$ different values that starts at its minimum, and insert a value above the maximum. The only valid gap is the one after the last node, so the code must change the link of that node. The last node is $n - 1$ links away from `head`. Any correct algorithm therefore follows at least $n - 1$ links on this input, which gives a worst case of $\Omega(n)$. The walk matches this bound, and its $O(1)$ extra memory cannot be improved by more than a constant.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `insert` | $O(n)$ worst, and it stops early when a gap fits | $O(1)$ |
| `insert_and_return_min` | $O(n)$ | $O(1)$ |
| `delete_value` | $O(n)$ worst | $O(1)$ |
| `is_sorted_circular` | $O(n)$, where $n$ counts the reachable nodes | $O(1)$ |

**Variants:**

- **The short wording:** If the interviewer says that the list is not sorted and any position is fine, link the new node right after `head` in $O(1)$ time. Say this in one sentence, and then confirm that the sorted version is the real task.
- **Return the smallest node:** `insert_and_return_min` inserts first and then looks for the drop. The node after the drop is the start of the sorted order. If a full trip finds no drop, all values are equal and any node works.
- **Delete a value:** `delete_value` keeps a pointer to the node before the candidate, because a singly linked list cannot step back. It returns the node before the deleted one, so it stays correct when `head` itself is deleted. A list with one node needs its own check, because that node is its own predecessor.

**Follow-ups:**

1. **Test cases to trace:** I trace six cases. They are an empty list, a single node, a value in the middle, a new maximum or minimum, a `head` that is not the minimum, and a list of equal values with a different new value. The last case uses the full-trip rule, and so does a single node that receives a different value. The reported candidate forgot to check for the return to the start, and a list such as `[3, 3, 3]` with 5 exposes that mistake.
2. **Why the loop stops:** Each step moves `cur` one link forward. On a valid list, `nxt` becomes `head` after at most $n$ gaps, and the third rule then ends the loop. I compare nodes with `is`, because comparing values would stop too early when another node holds the same value as `head`.
3. **Broken input:** If the links end in `None`, `insert` can raise `AttributeError`. If they loop without coming back to `head`, `insert` can run forever. `is_sorted_circular` handles both. A slow pointer and a fast pointer either reach `None` or meet inside a loop. One trip around that loop then checks that `head` is on it and that it has at most one drop. I would run this check at a trust boundary or in debug builds. It costs a full pass, so I would not add it to each insertion.
4. **Many insertions:** For $m$ values that are known in advance, sort them and merge them into the list in one trip from the minimum. This takes $O(n + m \log m)$ time, while separate insertions take $O(m(n + m))$. If the values arrive over time, I would use a balanced search tree or a skip list, which inserts in $O(\log n)$ time. The successor of the largest key wraps to the smallest key, so the circular view survives.
5. **Several threads:** The simple answer is one lock around the whole operation. Without it, two threads can choose the same gap, and the second write to `cur.next` loses the first new node. A finer design locks `cur` and `nxt` while it moves. A circular list needs care here, because threads that lock hand over hand around a ring can wait for each other in a cycle. I would start with one lock and measure before I change it.

**Pitfalls:**

- **The source's solution loses nodes:** The solution in the source has a bug in its full-trip branch. It first moves `cur` to `nxt`, which is now `head`, and then links the new node to `nxt`. The new node then points to `head`, and `head` points to the new node. I ran that logic on `[3, 3, 3]` with 5, and the result was `[3, 5]`, so two nodes were lost. My version checks for `head` before it moves, so `nxt` is still the old successor of `cur`. The source's stated complexity and its two examples are correct.
- **Strict comparisons:** With `<` in place of `<=`, inserting 2 into `[1, 2, 2, 3]` finds no gap and falls through to the full-trip rule. The value then lands in the wrong place.
- **Half of the drop rule:** Code that handles only a new maximum fails for a new minimum.
- **Starting at `head` as the minimum:** `head` may be in the middle of the order, as in `[3, 4, 1]`.
- **Empty list:** The new node must link to itself. Leaving `next` as `None` breaks the circular contract.

**How to say it in the interview:**

1. "I will confirm the contract first. The list is sorted with possible duplicates, `head` can be any node, and I can return any node."
2. "I will walk around once and look at each pair of neighbors. The new node goes into the first gap that fits."
3. "A gap fits if the value lies between the neighbors. The one drop from the maximum to the minimum also accepts a new maximum or a new minimum."
4. "If I get back to the start without a match, all values are equal, so I can insert right there. This check also guarantees that the loop stops."
5. Write the empty case, the loop with its three exits, and the single splice after the loop.
6. "I will trace `[3, 4, 1]` with 2, then with 9, and then `[3, 3, 3]` with 5. The time is $O(n)$ and the extra space is $O(1)$."
