# c024 solution: Fixed-size queue for a latency-sensitive path

**Clarifying questions:**

- How many threads write, and how many read? The whole design depends on this answer. I start with one of each.
- What should happen when the queue is full? Here `try_push` returns `False`, and the caller decides what to do.
- Is every message precious, or does only the newest value matter? This decides the overload policy.
- How large is a message, and is it cheap to move? A small, trivially copyable struct is the best case.
- Which numbers are measured, and which are guesses? The size is only as good as $B$, $\lambda$, $\mu$ and $T_{pause}$.
- Does the window $T$ include the pause? The source formula adds the pause on top of the window.

**Brute force:** Protect a `std::deque` with a mutex. The deque's own work is amortized $O(1)$ per call. The problem is the delay in the worst case. The operating system can stop a thread while it holds the lock, and the other thread then waits. The deque also allocates memory while it runs. For the sizing part, the brute force steps through time and tries every start of the pause. That takes $O(T^2)$ steps for a window of $T$ ticks.

**Optimal approach:** Use a ring buffer. This is an array that is allocated once and reused in a circle.

1. Keep two counters that only go up. `tail` counts pushes, and only the producer writes it. `head` counts pops, and only the consumer writes it.
2. The number of items is `tail - head`. The queue is empty at 0 and full at the capacity.
3. The array has $N$ slots, where $N$ is a power of two. Counter $c$ lives in slot `c & (N - 1)`, which is a cheap form of $c \bmod N$.
4. A push checks for space, writes the slot and then moves `tail`. A pop checks for an item, reads the slot and then moves `head`.

The key insight is that each counter has exactly one writer. No two threads compete to change the same variable, so no lock and no compare-and-swap are needed. The counters are not reduced modulo $N$, so full and empty look different and every slot can be used.

In C++ the counters are unsigned and wrap at $2^{64}$. The subtraction `tail - head` stays correct because unsigned arithmetic is modular and $N$ divides $2^{64}$. The C++ test starts the counters just below the largest value to check this.

**Memory ordering:**

| Operation | Order | Reason |
|---|---|---|
| Producer reads its own `tail` | relaxed | No other thread writes it. |
| Producer reads `head` | acquire | The consumer must have finished reading the slot before the producer overwrites it. |
| Producer stores `tail` | release | The slot must be written before the consumer sees the new `tail`. |
| Consumer reads its own `head` | relaxed | No other thread writes it. |
| Consumer reads `tail` | acquire | It pairs with the producer's release, so the item is visible. |
| Consumer stores `head` | release | It pairs with the producer's acquire, so the slot is safe to reuse. |

Sequential consistency is not needed, because each handoff involves one release and one acquire on the same variable. On x86-64 these acquire loads and release stores compile to ordinary moves. ARM needs its acquire and release instructions, so code that is wrong can still seem to work on x86-64.

**False sharing:** Two cores slow each other down when they write different variables in the same cache line. I put the producer's state and the consumer's state on separate lines with `alignas`. The source uses 64 bytes. My header uses 128 bytes on Apple silicon, because its cache lines are 128 bytes.

**Sizing the queue:** The base formula is

$$C \ge B + \lambda T_{pause} + \max(0, \lambda - \mu)\, T + \text{margin}.$$

- $B$ messages arrive before the reader can remove any of them.
- $\lambda T_{pause}$ messages arrive while the reader is stopped.
- When $\lambda > \mu$, the backlog also grows by $\lambda - \mu$ messages in each second of the window.
- When $\lambda \le \mu$, the last term is 0. The reader keeps up after the pause, so only the burst and the pause matter.

The source example gives $10{,}000 + 800{,}000 \times 0.005 = 14{,}000$. A power of two gives 16,384, which leaves about 17% of headroom. A margin of 25% needs 17,500, and that rounds up to 32,768.

**Safety margin:** The margin covers errors in the measured rates, scheduling jitter, page faults, failover and a second pause that starts before the backlog is gone. I would replay the busiest recorded day, take the peak backlog, and choose the margin from that data. Rounding up to a power of two happens after the margin is added, so it does not replace the margin.

**Why no fixed size works forever:** Suppose that $\lambda > \mu$ and that the reader never falls below its bound but also never beats it. After the pause the backlog at time $t$ is $B + \lambda T_{pause} + (\lambda - \mu)(t - T_{pause})$. This grows without limit, so it passes any fixed $C$ at some finite time. A larger queue only delays the loss.

**Why it is optimal:** Each push must store its item and each pop must return one, so each call needs at least constant work. The ring does constant work per call, so it matches this bound. Both calls are also wait-free, because they contain no loop and finish in a fixed number of steps.

The size is also tight in the stated model. Let $p(t)$ be the paused time up to $t$. While the queue never empties, the backlog is $B + (\lambda - \mu)t + \mu\, p(t)$. If it does empty, the count restarts from 0 and stays lower. There are two cases.

- When $\lambda \le \mu$, the backlog only grows during the pause, so it is at most $B + \lambda T_{pause}$. A pause at time 0 reaches this value.
- When $\lambda > \mu$, the backlog is largest at the end of the load period. With $T$ seconds of working time plus the pause, it is exactly the base formula.

A smaller capacity would therefore lose a message in the worst case. The model treats messages as a steady flow. Real messages are whole, so one more message can land on the edge of the pause, and the margin covers it.

**Complexity:** `try_push` and `try_pop` take $O(1)$ time in the worst case. The ring uses $O(C)$ space, and rounding up to a power of two less than doubles it. All sizing functions take a constant number of arithmetic operations.

**Variants:**

1. **MPSC and MPMC:** The one-writer code breaks because reading and moving `tail` are separate steps. Two producers can both read `tail = 5`, both write slot 5, and both store 6. One message is lost. Making `tail` atomic does not repair this, because the gap between the load and the store is still there.
   - **Reserve:** A producer claims a ticket with a compare-and-swap on `tail`. The source also mentions `fetch_add`. That instruction alone does not suit `try_push`, because a producer cannot simply give back a ticket after it finds the queue full.
   - **Publish:** After the reservation, the slot is claimed but still empty. The consumer must not read it yet, so each slot has its own stamp. In my version, stamp $2t$ means "free for ticket $t$" and stamp $2t + 1$ means "holds the item of ticket $t$". A pop sets the stamp to $2(t + C)$ for the next lap.
   - **Consumers:** In MPMC, consumers claim tickets with a compare-and-swap on `head` in the same way. An MPSC queue can skip this step, because its `head` has one writer. An SPMC queue can skip the compare-and-swap on the producer side.
   - **Cost:** All producers now fight for one cache line, so each call costs more than in SPSC. A producer that stalls between the two steps also blocks the items behind it. This design therefore has no mutex, but it is not lock-free in the strict sense.
   - **Alternative:** Give each producer its own SPSC ring, and let the consumer poll the rings in turn. This removes the contention but gives up one global order.
2. **Pause inside the window:** When the pause is part of $T$, the reader works for only $T - T_{pause}$. The exact peak is $B + \lambda T_{pause} + \max(0, \lambda - \mu)(T - T_{pause})$. If the pause is longer than the window, use $T$ in place of $T_{pause}$. For Example 2 this gives 35,000, while the base formula gives 36,000. The base formula is safe under both readings, so I would use it for planning. A randomized test compares both formulas with a simulation.

**Follow-ups:**

1. **Overload policy:** The right policy depends on the message.
   - Order messages and fills must not be lost silently. Use backpressure, or raise an alarm and stop trading in a controlled way.
   - Market data can often be coalesced, so that only the newest quote per symbol waits.
   - Logs and metrics can be sampled or dropped, with a counter for the drops.
   - If overload is normal, the lasting fix is a faster consumer or more consumers that split the symbols.
   - Dropping the oldest item is hard in SPSC. The producer would have to move `head`, which only the consumer may write. It is simpler to let the consumer skip ahead.
2. **Latest value per key:** Keep one waiting entry per key and replace its value in place. Memory is then bounded by the number of keys, whatever the arrival rate is. The Python model uses one dictionary, which keeps insertion order. A low-latency C++ version would give each symbol a preallocated slot with a sequence lock, plus a "waiting" flag and an SPSC ring of symbol ids.
3. **Time until loss:** If the queue fills during the pause, the time is $(C - B)/\lambda$. Otherwise it is $T_{pause} + (C - B - \lambda T_{pause})/(\lambda - \mu)$. With $C = 16{,}384$ and the numbers of Example 2, only 384 places are left after the pause. They last 1.92 ms, so the safe time is 6.92 ms. This number tells you how fast an alarm must react.
4. **Faster in practice:** My C++ version caches the other side's counter. The producer reads the real `head` only when its cached copy says that the queue is full, and the consumer does the same with `tail`. A stale copy is safe, because it can only make the queue look more full to the producer or more empty to the consumer. Other steps are to publish `tail` once per batch, to pin the threads to cores, and to touch the memory pages at startup. Slow work such as parsing or logging should stay out of the queue calls. Batching saves traffic but delays the first item of the batch. I would measure the 99.9th percentile before and after each change.
5. **Size and delay:** They are different goals. With a backlog of 14,000 and a reader at 1,000,000 messages per second, the last message waits 14 ms. The queue loses nothing, but a 14 ms old quote may be useless. To keep the wait below $L$, the backlog must stay below $\mu L$. When $B + \lambda T_{pause}$ is larger than $\mu L$, more capacity does not help. The fix is a shorter pause, a faster reader or coalescing.
6. **Repeated pauses:** A backlog of 14,000 drains at $\mu - \lambda = 200{,}000$ messages per second, so recovery takes 70 ms. A second pause inside those 70 ms starts from a backlog that is not empty. For $\lambda \le \mu$ and $k$ pauses, $B + k \lambda T_{pause}$ is a safe upper bound. When $\lambda = \mu$ the backlog never drains, so each pause adds to it permanently.

**Pitfalls:**

- Storing `tail` before writing the slot lets the consumer read an old item.
- Using relaxed order for the release stores is a data race. I weakened each of the four release stores in a copy, and ThreadSanitizer reported a race each time.
- Testing "full" with `head == tail` on wrapped indices confuses full with empty. Counters that only go up avoid this.
- The check `(N & (N - 1)) == 0` alone accepts $N = 0$, so the header also checks $N > 0$.
- A `try_push(T value)` that takes a moved object loses it when the push fails. The SPSC header takes `T&&` and moves only on success. The MPMC version keeps the simpler by-value form, so its caller must keep a copy to retry.
- The textbook stamps $t$, $t + 1$ and $t + N$ fail for $N = 1$, because "full" and "free for the next ticket" become the same number. The doubled stamps avoid this.
- A queue that is sized for the average rate has no room for the burst or the pause.
- Mixing milliseconds and seconds in $\lambda T_{pause}$ gives an answer that is wrong by a factor of 1,000. State the units out loud.

**How to say it in the interview:**

1. "First I need the number of producers and consumers. A claim such as lock-free means little until that is fixed. I will start with one of each, because then every counter has a single writer."
2. "I allocate a power-of-two array once. `tail` counts pushes and `head` counts pops. The queue is full when their difference is $N$ and empty when it is zero."
3. "The producer writes the slot and then stores `tail` with release. The consumer loads `tail` with acquire, so it sees the item. The same pair on `head` makes slot reuse safe. The two counters sit on separate cache lines."
4. "For the size I add the burst, the arrivals during the longest pause, and the growth when arrivals are faster than the reader. The example gives 14,000. I add a margin and then round up."
5. "If arrivals stay faster than the reader, every fixed size overflows in the end. Then I need a policy such as backpressure or coalescing."
6. "With more producers, I need an atomic reservation and a separate publish step per slot. I would also check the delay, because 14,000 waiting messages already mean 14 ms."

**Files:** `solution.py` holds the Python model and the sizing functions. `low_latency_queue.hpp` holds the C++17 SPSC and MPMC queues, and `low_latency_queue_test.cpp` tests them with real threads. The first line of the test file has the build command. The C++ tests pass on Apple silicon, and they also pass under ThreadSanitizer with no report.
