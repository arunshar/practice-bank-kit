# f046 solution: Design a circular queue

The source shows only a title, one line and the tags. The base problem therefore uses the standard form, and there is no source example to check. The variant and the follow-ups were added for practice.

**Clarifying questions:**

- Is the capacity fixed, or must the queue grow?
- What should a full `enQueue` and an empty `deQueue` do: return a flag, raise an error, or wait?
- Can `-1` be a real value? If so, should `Front` on an empty queue return something else?
- Can the capacity be 0?
- Will one thread use the queue, or several?

**Brute force:** Keep the front at index 0 of an array and shift every element left on each removal. An `enQueue` is $O(1)$ and a `deQueue` is $O(n)$ for $n$ stored values, so draining a full queue costs $O(k^2)$ moves. The space is $O(k)$.

**Optimal approach:** A queue changes only at its two ends, so the values in the middle never need to move. Allocate $k$ cells once. Store `head`, the index of the oldest value, and `size`, the number of values.

The value at offset $i$ from the front lives in cell $(\text{head} + i) \bmod k$. The modulo joins the last cell to the first one, and this is why the queue is called circular.

- `enQueue` writes at offset `size` and adds 1 to `size`.
- `deQueue` clears the cell at `head`, moves `head` one step with the modulo, and subtracts 1 from `size`.
- `Front` reads offset 0, and `Rear` reads offset `size - 1`.

Here is a short trace with $k = 3$. After adding 10, 20 and 30, `head` is 0 and `size` is 3. One removal gives `head` 1 and `size` 2. Adding 40 then writes cell $(1 + 2) \bmod 3 = 0$, which is the cell that 10 left free.

**Why it is optimal:** Each operation does a constant number of steps, and any operation needs at least one step. The queue must be able to hold $k$ independent values at once, so it needs room for $k$ values. The class uses exactly $k$ cells and three integers.

**Complexity:**

| Design | Add | Remove | Space |
|---|---|---|---|
| Shifting array | $O(1)$ | $O(n)$ | $O(k)$ |
| `CircularQueue` | $O(1)$ | $O(1)$ | $O(k)$ |
| `GrowableQueue` | $O(1)$ amortized, $O(n)$ worst | $O(1)$ amortized, $O(n)$ worst | fewer than $4n$ cells once above the minimum size |

The constructor takes $O(k)$ time, because Python fills the $k$ cells with `None`.

**Variants:**

*Variant A, a queue without a fixed limit.* Double the array when it is full, and halve it when it is at most a quarter full. Copy the values in queue order, and set `head` to 0.

The total copying is small. A resize that produces capacity $c$ leaves at most $c/2$ values in it.

- The next growth copies $c$ values, and at least $c/2$ pushes must come first. That is at most 2 copies per push.
- The next shrink copies at most $c/4$ values, and at least that many pops must come first. That is at most 1 copy per pop.
- The very first growth from a minimum of $m$ cells copies $m$ values after at least $m$ pushes.

Each call is charged for only one resize, so the total number of copies is at most $2 \cdot \text{pushes} + \text{pops}$. The random test checks this bound after every step.

The gap between "full" and "a quarter full" matters. If the array shrank at one half, a pop and a push at that boundary could copy the whole queue on every pair of calls.

**Follow-ups:**

1. *How do you tell full from empty?* With only `head` and `tail` indices, both states give `head == tail`. I store `size`, which lets all $k$ cells hold values. A second way allocates $k + 1$ cells and calls the queue full when `(tail + 1) % (k + 1) == head`. A third way keeps two counters that only increase, and the size is their difference. The second and third ways matter for two threads, because each index then has a single writer.

2. *What changes when it must grow?* Variant A is the answer. The average cost per call stays constant, but one push at a resize costs $O(n)$. If a slow call is not acceptable, I would use a linked list of fixed-size blocks, because no value ever moves there. The cost is one pointer per block and some idle cells in the two end blocks.

3. *What if a full queue must drop its oldest value?* When `size == k`, the cell at `head` holds the oldest value, and it is also the next cell to write. So I overwrite that cell, move `head` one step, and leave `size` unchanged. This keeps the last $k$ values, which suits recent log lines or a moving average. I would tell the caller about the lost value, for example by returning it.

4. *How do you support several threads?* I would guard the array, `head` and `size` with one mutex. To make callers wait, I would add two condition variables on that mutex, `not_full` and `not_empty`. An adding thread waits in a `while` loop as long as the queue is full, then writes and signals `not_empty`. A removing thread does the mirror image. The loop is needed because another thread may change the state before the woken thread gets the lock. Separate `isEmpty()` and `Front()` calls are not atomic together, so I would offer one call that removes and returns the value.

5. *Can one adder and one remover avoid the lock?* Yes, in a language with atomic operations. The shared `size` must go, because both threads write it. I would use two counters that only increase, so only the adder writes `tail` and only the remover writes `head`. The adder writes the cell first and then publishes `tail` with a release store. The remover reads `tail` with an acquire load before it reads the cell. The same rule holds for `head` in the other direction. Placing the two counters on different cache lines avoids false sharing.

6. *How do you read position `i`?* Check that $0 \le i < \text{size}$, and then read cell $(\text{head} + i) \bmod k$ in $O(1)$. The check is needed in Python, because a bad index would otherwise return a wrong cell without an error.

**Pitfalls:**

- `head == tail` alone cannot separate a full queue from an empty one.
- `Rear()` needs offset `size - 1`. A stored tail index that points at the next free cell needs `(tail - 1 + k) % k` in C++ or Java, because `%` can give a negative result there.
- `Front()` on an empty queue must check the size first. Otherwise it returns `None` or an old value.
- A capacity of 1 is a good test, because the front and the rear share the same cell.
- A removed cell that still holds a reference keeps the object alive.
- On a resize, a raw copy of the array breaks the order when the values wrap around. Copy by offset from `head`, and then reset `head` to 0.

**How to say it in the interview:**

1. "Let me agree on the interface first: a fixed capacity, flags for full and empty, and `-1` for `Front` and `Rear` on an empty queue."
2. "Shifting an array makes each removal linear. A queue changes only at its ends, so I can leave the values in place and move an index."
3. "I keep `head` and `size`. The value at offset `i` is in cell `(head + i) mod k`. Storing the size also separates full from empty."
4. "I will write the six methods now. Each one is a check plus one array access."
5. "I will trace capacity 3 with a wrap, and then capacity 1, an empty removal and a full add."
6. "Every call is constant time with `k` cells. If you want more, I can make it grow, or make it safe for several threads."
