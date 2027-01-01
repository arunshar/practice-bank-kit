# g041: Solution notes

**Clarifying questions:**

- Should `tee` return a tuple of iterators, and is the default `n = 2` as in the standard library?
- Must the function be lazy, reading the source only when a consumer asks for a value?
- May I assume the caller stops using the original iterator after calling `tee`?
- What should happen for `n = 0`, a negative `n`, or a non-integer `n`?
- If the source raises an error partway through, should the other iterators keep working?
- Will several threads consume the iterators at the same time?
- Is the source possibly infinite? If so, memory must depend on the gap between consumers and not on the total length.

**Brute force:** Read the whole source into a list, then return `n` iterators that each walk the list with their own index. Each `next` call costs $O(1)$, but the setup costs $O(L)$ time and $O(L)$ space for a source of length $L$. This design is not lazy, and it never finishes on an infinite source. The first real baseline is the queue design: each iterator owns a deque, and a pull from the source appends the new value to all `n` deques. It is lazy and correct, but each pull costs $O(n)$ time and the deques hold $O(n \cdot g)$ values, where $g$ is the gap between the slowest and fastest consumer.

**Optimal approach:** Store each source value exactly once in one shared singly linked list. Each returned iterator keeps a pointer to the last node it consumed. On `next`, the iterator follows its node's `next` link. If that link is empty, this iterator is the fastest one, so it pulls one value from the source, wraps it in a new node, and links it in. Slower iterators will later find that node by following the same links.

The key insight is that memory cleanup comes for free. A node stays alive only while some cursor can still reach it. Once the slowest cursor moves past a node, nothing references it, and Python's reference counting frees it at once. CPython's own `tee` uses this idea, with nodes that hold small arrays of values.

An equivalent explicit version keeps one indexed deque plus one integer cursor per iterator. A dictionary counts how many cursors wait at each position. When no cursor waits at the head position, the head value is popped. Each value is pushed once and popped once, so trimming is amortized $O(1)$. This version is useful in an interview because `buffered_count()` makes the memory bound visible.

**Why it is optimal:** Every value must be read from the source once and returned once per consumer, so any design needs $\Omega(1)$ time per `next` call. The shared design matches that bound. For space, the slowest consumer still needs every value between its cursor and the fastest cursor, and those values cannot be read again from a one-shot source. So any correct design must hold at least $g$ values, plus $n$ cursors. The indexed deque holds exactly $g$ values. The linked list can also keep the last value that the slowest cursor consumed, so it holds at most $g + 1$ values. Both add $O(n)$ cursor state, so each uses $\Theta(g + n)$ space.

**Complexity:**

| Design | Time per `next` | Extra space |
|---|---|---|
| Materialize the list | $O(1)$ after $O(L)$ setup | $O(L)$ |
| One queue per iterator | $O(n)$ on a pull, else $O(1)$ | $O(n \cdot g)$ |
| Shared linked list | $O(1)$ | $O(g + n)$ |
| Shared indexed deque | amortized $O(1)$ | $O(g + n)$ |

**Variants:**

- **Simple design (one queue per iterator):** `tee_queues` in `solution.py`. When an iterator's queue is empty, it pulls one source value and appends it to every queue, then pops its own head. It is correct and lazy, but it copies each value into `n` queues.
- **Optimal shared-state design:** `tee` (linked list) and `SharedBufferTee` / `tee_indexed` (indexed deque with cursors). Both store each value once and free it after the slowest cursor passes it.

**Follow-ups:**

- **Laziness:** `tee` only calls `iter()` on the source at creation time. The first source read happens on the first `next` call of any returned iterator. The test `test_lazy_and_single_read` checks that the pull count stays at zero after creation and ends at exactly $L$.
- **Source exhaustion:** When the source raises `StopIteration`, a shared `done` flag is set. Each iterator still drains the values buffered ahead of it, and then it raises `StopIteration` on every later call. The flag also stops the code from calling `next` on a finished source again, which matters for sources that are not well behaved.
- **Invalid `n`:** A negative `n` raises `ValueError`, matching the standard library. A non-integer raises `TypeError`, and `n = 0` returns an empty tuple.
- **Concurrent consumption:** The base code is not thread safe, because two threads could both see an empty `next` link and both pull from the source, which would lose a value. The fix is one lock around the check-pull-link step, shared by all iterators from the same `tee` call. `tee(..., thread_safe=True)` does this. The standard library's `tee` objects are not thread safe either, so I would mention that callers must add their own lock there.
- **Copying an iterator (extra):** `copy.copy` on a `TeeIterator` gives a new cursor at the same node. It costs $O(1)$ and needs no new buffer.

**Pitfalls:**

- Writing the iterators as generators over a shared list without trimming is correct but leaks memory on long or infinite sources.
- Reading from the source in `tee` itself breaks laziness and fails on infinite sources.
- Forgetting the `done` flag makes some sources raise or misbehave when `next` is called after they are exhausted.
- Using the original iterator after `tee` bypasses the buffer and silently drops values for every consumer.
- Keeping a list of all nodes, or a head pointer in the shared state, defeats garbage collection because the first node then never dies.
- A generator-based iterator closes after any exception passes through it. A class with `__next__` can be called again after a source error.
- In the indexed version, trimming by scanning all cursors for the minimum costs $O(n)$ per call. The count dictionary makes it amortized $O(1)$.

**How to say it in the interview:**

1. Restate the contract: `n` independent iterators, same order, source read once, lazy, and memory that depends on the gap between consumers.
2. Give the baseline with one deque per iterator, and state its cost of $O(n)$ per pull and $O(n \cdot g)$ space.
3. Point out that the waste comes from copying each value `n` times, so store it once and give each consumer a cursor.
4. Code the linked-list version with a sentinel node, and explain that unreachable nodes are freed by reference counting.
5. Walk through two consumers at different speeds on `[1, 2, 3]`, and show the exhaustion path with the `done` flag.
6. Close with the follow-ups: argue the $\Theta(g + n)$ lower bound, add a lock for threads, and mention `__copy__`.
