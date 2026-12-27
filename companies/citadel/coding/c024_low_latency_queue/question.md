# c024: Fixed-size queue for a latency-sensitive path

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** Master's | **Round:** GQS onsite round 2 in C++, 60 min | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Citadel interview (Jul 2026). The candidate reported only two facts: the task was a low-latency queue, and it included an analysis of the maximum size. An expanded problem card added the detailed rules below, so treat those rules as a likely version of the question.

## Problem

Messages arrive on a path where delay matters, and another part of the program reads them. Build an in-memory queue with a fixed capacity between the two sides, and then work out how large that capacity must be. The interview is in C++. The practice file is a Python model of the same behavior.

**Part 1, the queue:** First say how many threads write and how many threads read, because the design depends on it. The base case has exactly one writer thread and one reader thread. Write these two calls.

- `try_push(item)` adds an item at the back. It fails at once when the queue is full.
- `try_pop()` removes the oldest item. It fails at once when the queue is empty.

Neither call may wait, take a mutex or allocate memory while the program is running normally. The queue must stay correct however many items pass through it. Be ready to explain which C++ memory ordering each atomic operation needs, and how you keep the two threads from slowing each other down through the CPU cache.

The practice file puts these calls in the class `BoundedQueue(capacity)`. In Python, `try_push` returns `True` or `False`, and `try_pop` returns a pair `(found, item)`. `len(queue)` is the number of items held.

**Part 2, the size:** You are given five numbers.

| Symbol | Meaning |
|---|---|
| $B$ | largest burst, in messages |
| $\lambda$ | steady arrival rate after the burst, in messages per second |
| $\mu$ | safe lower bound on the reader's rate, in messages per second |
| $T_{pause}$ | longest time that the reader stops |
| $T$ | length of the load period in which no message may be lost |

Give the capacity that is needed when $\lambda \le \mu$ and when $\lambda > \mu$. Explain what safety margin you add. Explain why no fixed capacity is enough when $\lambda > \mu$ lasts forever.

The practice file calls this `minimum_capacity(burst, arrival_rate, service_rate, pause_us, window_us)`. Times are whole microseconds. `provisioned_capacity(required, headroom_percent)` then adds the margin and rounds up to a power of two.

## Examples

**Example 1 (from the source):** This is the size before any margin.

```text
B = 10,000   lambda = 800,000/s   mu = 1,000,000/s   T_pause = 5 ms
10,000 + 800,000 x 0.005 = 14,000
```

The source gives no window here. The window does not change the answer when $\lambda \le \mu$.

**Example 2 (mine):** The arrival rate is now above the reader's rate.

```text
B = 10,000   lambda = 1,200,000/s   mu = 1,000,000/s   T_pause = 5 ms   T = 100 ms
minimum_capacity -> 36,000
```

**Example 3 (mine):** The margin is added before the rounding.

```text
provisioned_capacity(14,000, 0)   -> 16,384
provisioned_capacity(14,000, 25)  -> 32,768
```

**Example 4 (mine):** These are queue calls with capacity 2.

```text
try_push("a")  -> True
try_push("b")  -> True
try_push("c")  -> False
try_pop()      -> (True, "a")
try_push("c")  -> True
try_pop()      -> (True, "b")
try_pop()      -> (True, "c")
try_pop()      -> (False, None)
```

## Constraints

- The source gives no limits on capacity, item size or target delay.
- The normal data path uses no mutex and no dynamic allocation. Memory may be allocated once at construction.
- Both calls return at once in every state.
- My target for practice is 200,000 push and pop pairs in less than 4 seconds of Python. The tests check this limit.

## Variants

1. **Several writers or several readers (from the source):** Explain what must change for MPSC (many writers, one reader) and for MPMC (many writers, many readers). Explain why the one-writer code cannot be reused as it is. The practice file calls the queue `SharedQueue(capacity)`. It splits each operation into two calls so that a test can switch threads between them.
   - `begin_push()` returns a ticket, or `None` when no place is free. `finish_push(ticket, item)` stores the item.
   - `begin_pop()` returns a ticket, or `None` when the next item in line is not ready. `finish_pop(ticket)` returns the item and frees its place.
2. **Pause inside the window (mine):** The formula in the source adds the pause and the whole window. Suppose that the pause happens inside the window $T$. Return the exact largest backlog as `peak_backlog`, with the same arguments as `minimum_capacity`.

## Follow-ups

1. **Overload policy (from the source):** What should the system do when the queue is full and messages keep coming?
2. **Keep only the newest value (from the source's list of policies):** Several updates for the same key can wait at once, and only the newest one matters. The practice file calls this `LatestPerKeyQueue(capacity)`, with `try_push(key, value)` and `try_pop()`.
3. **Time until loss (mine):** The arrival rate is above the reader's rate. For a given capacity, how long can the system run before it may lose a message? The practice file calls this `safe_run_time_us(capacity, burst, arrival_rate, service_rate, pause_us)`.
4. **Faster in practice (from the source):** Which changes reduce the traffic between the two cores further?
5. **Size and delay (mine):** Does a queue that never overflows also meet a latency target?
6. **Repeated pauses (mine):** What happens to the size when the reader pauses more than once?

## Assumptions

The source leaves these points open, so each choice below is mine.

- **Capacity:** The queue holds exactly `capacity` items, and the push after that fails. `capacity` is an integer of at least 1. Any other value, including a bool, raises `ValueError`.
- **Failed calls:** A failed push or pop changes nothing.
- **Items:** Any value may be stored, including `None`. The `found` flag tells an empty queue apart from a stored `None`.
- **Python model:** The Python code shows the index logic and the sizing. It cannot show C++ memory ordering, so the folder also has real C++ code with its own test.
- **Size inputs:** All inputs are integers of at least 0, and any other value raises `ValueError`. The arithmetic is exact, and a fraction of a message rounds up.
- **Traffic model:** The whole burst arrives at time 0, and arrivals then flow at a steady rate. The reader pauses once and otherwise works at rate $\mu$ whenever messages wait.
- **Equal rates:** $\lambda = \mu$ belongs to the case $\lambda \le \mu$, so the window adds nothing.
- **Window in the base formula:** `minimum_capacity` treats $T$ as the time in which the reader is working. The pause comes on top of it, as in the source formula.
- **Window in Variant 2:** The pause lies inside $T$. A pause that is longer than the window is cut to the length of the window.
- **Exact fit:** A backlog that equals the capacity is safe. Loss starts only above the capacity.
- **Margin:** `headroom_percent` is an integer of at least 0. The result is the smallest power of two that is at least `required` plus the margin. `required` = 0 gives 1.
- **Shared queue order:** Tickets are handed out in order, and items leave in ticket order. An unfinished push at the front makes `begin_pop` return `None`, even when a later push has finished.
- **Shared queue tickets:** A place becomes free only after `finish_pop`. A ticket that is not currently open raises `ValueError`. Each of the four calls runs as one step.
- **Latest per key:** The capacity counts keys. An update to a waiting key replaces its value, keeps its place in line, and succeeds even when the queue is full. `try_pop` returns `(True, (key, value))` or `(False, None)`.
- **Safe run time:** The pause starts at time 0, which is the worst case. The result is the largest whole number of microseconds for which the backlog cannot exceed the capacity. It is `None` when the backlog can never exceed it. A burst above the capacity raises `ValueError`.
