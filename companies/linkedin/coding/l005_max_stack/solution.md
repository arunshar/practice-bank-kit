# Solution l005: Max stack with popMax

**Clarifying questions:**

- Does `popMax` remove the newest copy when the maximum appears more than once? The source says yes, and it advises checking.
- What should each call do on an empty stack? I raise `IndexError`.
- Which operations must take constant time, and how often is `popMax` called? The answer picks the design.
- Is the stack used by one thread or by several threads?
- Are the values plain integers? I assume that they are.

**Brute force:** Keep a plain list. `push`, `pop` and `top` take $O(1)$ time. `peekMax` scans the list in $O(N)$ time. `popMax` scans from the top for the newest copy of the maximum and closes the gap, which also takes $O(N)$ time.

**Warm-up to state first:** Store the maximum so far next to each value, which is the same as keeping two stacks. Then `peekMax` also takes $O(1)$ time. `popMax` must still lift off the elements above the maximum and push them back, so it takes $O(N)$ time in the worst case. The source suggests that you can write this version in under six minutes. It is `RarePopMaxStack` in `solution.py`.

**Optimal approach:** The stack needs two orders at once. `pop` and `top` need push order, and `popMax` needs value order. One structure cannot serve both orders well, so I keep two structures that share the same nodes.

1. A doubly linked list holds the nodes in push order. It can drop a node from the middle in $O(1)$ time, because a node knows its two neighbors. An array would have to shift elements.
2. An ordered index finds the largest value. In Java this is a `TreeMap` from a value to the list of its nodes. Python has no sorted map in its standard library, so I use a heap keyed on `(value, serial)`. The serial number counts pushes, so the newest copy wins a tie.

The key insight is that both kinds of removal are the same operation. `pop` picks the last node of the list, `popMax` picks the node at the heap root, and both call one helper that removes a given node from everywhere.

A heap cannot cheaply delete an entry from its middle. The helper therefore unlinks the node and marks it as dead. It then drops dead entries from the heap root until a live entry is there. This cleaning happens inside every removal, so the heap root is the true maximum after every call. The helper also rebuilds the heap when dead entries outnumber live ones, which keeps memory at $O(N)$.

**Why it is optimal:** Suppose that values can only be compared with each other. Push $n$ distinct values and then call `popMax` $n$ times. The output is the input in sorted order. A comparison sort needs at least $\log_2(n!) = \Omega(n \log n)$ comparisons in the worst case. So `push` and `popMax` cannot both have an amortized cost of $o(\log n)$ comparisons. The design meets this bound, because both take $O(\log N)$ amortized time. This argument covers the pair of operations in the comparison model only. It does not cover small bounded integers, where other structures can do better.

**Complexity:** $N$ is the number of stored values.

| Operation | Heap version (`MaxStack`) | `TreeMap` version | Max so far (`RarePopMaxStack`) |
|---|---|---|---|
| `push` | $O(\log N)$ | $O(\log N)$ | $O(1)$ amortized |
| `pop` | $O(\log N)$ amortized | $O(\log N)$ | $O(1)$ amortized |
| `top` | $O(1)$ | $O(1)$ | $O(1)$ |
| `peekMax` | $O(1)$ | $O(\log N)$, or $O(1)$ with a cached maximum | $O(1)$ |
| `popMax` | $O(\log N)$ amortized | $O(\log N)$ | $O(1 + k)$ amortized, with $k$ elements above the maximum |
| Space | $O(N)$ | $O(N)$ | $O(N)$ |

The amortized bound has a short proof. Each heap entry is added once and dropped once, so dropping costs $O(\log N)$ per push. The heap has no dead entries right after a rebuild. The next rebuild needs dead entries to outnumber live ones, so the removals since the last rebuild already number at least half of the heap. Those removals pay for the linear rebuild. A single removal can still be slow, because it may clear many dead entries. Choose the `TreeMap` version when each call needs a worst-case bound.

**The source's cost claim:** The page says that every operation except `popMax` takes $O(1)$ time with a linked list and a `TreeMap`. That is not right for `push` and `pop`. Both must update the ordered map, and that costs $O(\log N)$ in general. State this correction calmly if the interviewer repeats the claim. The source example itself is correct, and the code reproduces it.

**Variants:**

- **`peek` instead of `top`:** Only the name changes. `MaxStack.peek` calls `top`.
- **Min Stack style with $O(1)$ operations:** Without a `popMin` or `popMax` call, the ordered index is not needed. Store the minimum so far with each value. A push compares one value with the stored minimum below it, and a pop exposes the older minimum again. This is `MinStack`. If the interviewer also wants `popMax` in $O(1)$ time, use the sorting argument above to explain the conflict with an $O(1)$ `push`.

**Follow-ups:**

1. **`popMax` is not a frequent call:** I would drop the ordered index and use `RarePopMaxStack`. The common calls become $O(1)$ array operations with good memory locality. The rare `popMax` lifts off the $k$ elements above the maximum, removes the maximum and pushes the $k$ elements back. The push step recomputes each stored maximum, so the invariant holds without a special fix. I would ask for the real call mix and measure both versions before choosing. The warning sign is a large value that stays near the bottom while `popMax` calls keep coming.
2. **Concurrency:** I would start with one lock around every public call, as `ThreadSafeMaxStack` does. Every update touches both the list and the heap, and a reader must never see one changed without the other. Reads take the lock too. A caller that checks the length and then calls `pop` has a race between the two calls, so I offer `pop_or_none`, which does both under one lock hold. A blocking version would add a condition variable. Separate locks for the list and the heap add deadlock risk and gain little, because every update needs both. If one lock becomes the bottleneck, I would ask whether strict stack order across threads is required. When it is not, each thread or shard can own a stack, and a global `popMax` becomes more expensive or approximate.
3. **Can `push` and `popMax` both take constant time?** They cannot in the comparison model, by the sorting argument above. `RarePopMaxStack` makes `push` cheap and pays in `popMax`. A sorted map pays on both sides.

**Pitfalls:**

- The reports say that interviewers check whether every operation keeps the maximum correct. A common bug recomputes it only in `peekMax` and forgets it after `pop` or `popMax`. A shared removal helper prevents this.
- The reports also say that graders dislike a patch that lives only inside `popMax`. State one invariant and restore it in one place.
- The heap key needs the serial number with the right sign. Otherwise `popMax` on `[7, 1, 7, 2]` may remove the older 7.
- `popMax` must relink both neighbors. A sentinel node removes the special cases for the top, the bottom and the last element.
- Dead heap entries can pile up under one large live maximum. A long run of `push` and `pop` calls would then grow memory without limit. The rebuild step prevents this.
- A removed node must drop its own links. Otherwise one dead node that waits in the heap keeps its old neighbor in memory, that neighbor keeps the next one, and the chain can grow without limit.
- In the max-so-far version, the moved elements need new stored maxima. Pushing the old pairs back would keep the removed maximum alive.
- The thread test can expose a race, but a pass does not prove that no race exists. The proof is that every access to the shared state happens under the lock.

**How to say it in the interview:**

1. "Let me confirm the rules. `popMax` removes the newest copy on a tie, and calls on an empty stack raise an error."
2. "My warm-up stores the maximum so far with each value. Everything is constant time except `popMax`, which is linear."
3. "The hard part is that `popMax` removes from the middle. I need push order and value order together, so I use a linked list plus an ordered index over the same nodes."
4. "My invariant is that the index root is the maximum of the live values. `pop` and `popMax` both go through one `remove(node)` helper that restores it."
5. "`push`, `pop` and `popMax` take logarithmic time, and `top` and `peekMax` take constant time. In Python the removal bounds are amortized, because I delete lazily from a heap."
6. "Let me trace 5, 1, 5 by hand. `popMax` removes the second 5, `top` is 1, `popMax` removes the first 5, and the maximum is 1."
