# c037 solution: Ring buffer with one producer and several consumers

**Clarifying questions:**

- Does each item go to one consumer or to every consumer? The answer changes the whole design, so I ask it first.
- What should happen when the buffer is full? The producer can wait, fail or overwrite old items.
- What should a consumer do when the buffer is empty? It can sleep, or it can return at once.
- How do the consumers learn that the producer has finished?
- Is a lock acceptable, or is this a path where every microsecond matters?
- Is the capacity known at compile time, and are the items cheap to copy or move?

**Brute force:** Keep a growing list behind a lock, and let the consumers poll it. Removing the first element of an array list shifts all the others, so a pop costs $O(n)$ for $n$ waiting items. Polling burns a full core for each idle consumer. The list also has no limit, so a slow consumer group can use up the memory.

**Optimal approach:** Use an array of $C$ slots, one mutex and two condition variables.

1. Keep two counters that only go up. `tail` counts pushes, and `head` counts pops. Item number $k$ lives in slot $k \bmod C$.
2. The buffer holds `tail - head` items. It is empty at 0 and full at $C$.
3. A push takes the lock and sleeps on `not_full` while the buffer is full. It then writes the slot, moves `tail` and wakes one consumer.
4. A pop takes the lock and sleeps on `not_empty` while the buffer is empty. It then reads the slot, moves `head` and wakes the producer.
5. `close` sets a flag and wakes every sleeping thread.

The key insight is that a consumer must check for an item and take it in one step. With several consumers, two threads can both see the last item. The lock joins the check and the removal, so only one of them gets it.

Each wait tests its condition in a loop. A woken thread does not own the item yet, because another consumer can take the lock first. C++ condition variables may also wake without a notification. `wait_for` in Python and `wait` with a predicate in C++ both contain this loop.

**Why it is optimal:** Each push must store one item and each pop must return one, so every call needs at least constant work. The ring does constant work per call apart from waiting, which matches this bound. A buffer that can hold $C$ separate items needs $C$ places, so the $O(C)$ memory also matches.

The design is also correct. Every change happens under one lock, so the pushes and pops form a single sequence. In that sequence, `head` moves by one for each removed item, so no item is delivered twice and none is skipped. A push needs `tail - head < C`, so it never overwrites an item that is still waiting.

**Complexity:**

| Call | Time without waiting | Extra space |
|---|---|---|
| `push`, `pop` and the `try` forms | $O(1)$ | $O(1)$ |
| `try_pop_many(limit)` | $O(k)$ for $k$ items returned | $O(k)$ |
| `close` | $O(w)$ for $w$ sleeping threads | $O(1)$ |
| Broadcast `try_push` | $O(1)$ when the old minimum still shows space, otherwise $O(R)$ for $R$ consumers | $O(1)$ |
| Broadcast and overwriting `try_pop`, overwriting `push` | $O(1)$ | $O(1)$ |
| Every `CircularDeque` call | $O(1)$ | $O(1)$ |

The storage is $O(C)$, plus $O(R)$ cursors in Variants 1 and 2.

**Variants:**

1. **Every consumer reads every item:** Give each consumer its own cursor, which is the number of the next item it will read. A place is free again only when the slowest consumer has passed it. The buffer is therefore full when `tail - min(cursors) = C`. Scanning the cursors on every push costs $O(R)$. I keep an old copy of the minimum and scan again only when that copy says "full". Cursors only go up, so an old copy is too low at worst. The error can cause an extra scan, but it cannot cause an overwrite. With a small capacity or a buffer that stays full, almost every push scans, so this trick helps only when the consumers keep up.
2. **The producer never waits:** The producer writes and moves on. Only the last $C$ items exist, so the oldest one has number `tail - C`. A consumer whose cursor is below that number jumps to it, and the size of the jump is the number of missed items. This suits market data for display, where a late price has little value. It does not suit orders or fills.
3. **Circular deque interface:** Keep the slot of the front item and the size. The back item is at `(front + size - 1) % C`. A push at the front moves `front` back by one. In Python, `-1 % C` gives `C - 1`. In C++, `-1 % C` with signed integers gives `-1` when `C` is above 1, so write `(front + C - 1) % C`. One producer with FIFO consumers needs only `push_back` and `pop_front`, and I would say this to the interviewer.
4. **No mutex:** `SpmcRing` in `spmc_ring.hpp` does this. The producer has no rival, so `tail` can be a plain integer. The consumers compete for `head`, so each one claims a ticket with a compare-and-swap.

   A shared `head` and `tail` alone are not enough here. Suppose that $C = 1$ and consumer X claims item 0 by moving `head` to 1. The buffer now looks empty, so the producer writes item 1 into the same slot. X then reads item 1 and item 0 is lost. Each slot therefore has its own stamp. Stamp $2t$ means "free for ticket $t$", and stamp $2t + 1$ means "holds the item of ticket $t$". A consumer sets $2(t + C)$ only after it has read the item.

| Operation | Order | Reason |
|---|---|---|
| Producer loads the stamp | acquire | The last consumer must have finished with the slot. |
| Producer stores $2t + 1$ | release | The item must be written before a consumer sees the stamp. |
| Consumer loads the stamp | acquire | It pairs with the producer's release, so the item is visible. |
| Consumer moves `head` by compare-and-swap | relaxed | It only decides who owns the ticket. The stamp protects the data. |
| Consumer stores $2(t + C)$ | release | The slot must be read before the producer reuses it. |

   This design has one weak point. A consumer that stops between the claim and the last store keeps its slot. The producer is then stuck when it comes back to that slot, even if the other slots are free. The code has no mutex, but it is not lock-free in the strict sense. Entry c024 covers the case of one consumer, where no compare-and-swap is needed.

**Follow-ups:**

1. **Cost of the lock:** An uncontended lock is cheap. The main costs come from contention, from sleeping and waking, and from a thread that is descheduled while it holds the lock. I would start with the lock, because it is easy to prove correct. I would replace it only after a measurement shows that it dominates the latency target. The lock-free version then needs a waiting plan. Consumers can spin on their own cores, or spin briefly and then sleep.
2. **No look at the front:** The answer could be out of date before the caller uses it, because another consumer may take that item. A check followed by a pop is a race. The same is true for `is_empty` and `is_full`. `len` is useful for monitoring only. In C++, a reference to the front item would be worse, because the slot can be reused while the caller reads it.
3. **Several items at once:** `try_pop_many` takes the lock once for the whole batch, so the cost of the lock is shared. A large batch has a price. One consumer can hold many items while the others are idle, and the last item of the batch waits longer. I would cap the batch size.
4. **Crashed or slow consumer:** In a broadcast buffer, the slowest consumer blocks the producer after at most $C$ more items. The remedy is a policy decision.
   - Watch `unread` for each consumer and raise an alarm early.
   - Call `detach` when a consumer is dead, so that its cursor no longer counts.
   - Use Variant 2 for a consumer that may miss data, and let it reload a snapshot after a gap.

   In the base design a dead consumer does not block the others. The item it was working on is lost, though, unless consumers confirm each finished item.
5. **Order per symbol:** The base design does not guarantee it. Consumer X can take the first update for a symbol and be paused. Consumer Y can then take the second update and finish first. The fix is to give each symbol one owner. The producer hashes the symbol and pushes to that consumer's own ring. Each ring then has one producer and one consumer, which also removes the competition for `head`. The price is uneven load when one symbol is very busy.
6. **More than one producer:** The locked version already works, because `push` holds the lock. The lock-free version does not. Two producers could read the same `tail` and write the same slot, so producers must also claim tickets with a compare-and-swap. `close` needs a rule as well, for example a count of active producers.
7. **Testing:** I use four layers.
   - Random calls from one thread are compared with a plain `deque`.
   - Tests for sleeping threads check that a push, a pop and a close each wake the right threads.
   - A stress test with several consumers checks that every item arrives exactly once, and that each consumer sees its items in push order. Small capacities such as 1 are the most useful.
   - ThreadSanitizer checks the C++ code. A passing stress test on x86-64 alone does not prove that the memory orders are right.

**Overwriting without a lock in C++:** Variant 2 is harder than it looks, because the producer may write a slot while a consumer reads it. For an ordinary struct this is a data race. A common answer is a sequence lock per slot. The consumer reads a version number, copies the item and reads the version again, and it retries when the number changed. The copied fields must themselves be atomics with relaxed order to avoid undefined behavior. I did not write this version.

**Pitfalls:**

- Using `if` in place of a loop around the wait lets a consumer pop from an empty buffer.
- Calling `notify` once in `close` leaves the other sleeping consumers blocked forever.
- Comparing wrapped indices with `head == tail` confuses a full buffer with an empty one. Counters that only go up avoid this.
- Returning `None` for "empty" confuses it with a stored `None`. Return a flag or a `std::optional`.
- Dropping the items that are left at `close` loses data. Drain them first.
- The simpler stamps $t$, $t + 1$ and $t + C$ fail for $C = 1$, because "full" and "free for the next ticket" become the same number.
- `head`, `tail` and the slots should sit on separate cache lines. Otherwise, cores slow each other down while they write different variables.
- A negative consumer label reads the wrong cursor in Python without any error, so the code checks labels.

**How to say it in the interview:**

1. "Before I design this, does each item go to one consumer or to all of them? And should the producer wait, fail or overwrite when the buffer is full?"
2. "I will write the interface first: `push`, `try_push`, `pop`, `try_pop` and `close`. I leave out `front`, because its answer can be out of date when several consumers run."
3. "The storage is a fixed array with two counters that only go up. Their difference is the size, so full and empty never look the same."
4. "I start with one mutex and two condition variables. The lock makes the check and the removal one step, and each wait sits in a loop. `close` wakes everyone, and the consumers drain what is left."
5. "If every consumer must see every item, each one gets a cursor, and the slowest cursor decides when a slot is free."
6. "If the lock is too slow, the producer keeps a private `tail`, and consumers claim `head` with a compare-and-swap. Each slot has a stamp, so that a slot is not reused while someone still reads it. I would check that code with ThreadSanitizer."

**Files:** `solution.py` holds the base class and Variants 1 to 3. `spmc_ring.hpp` holds three C++17 classes: `BlockingRing`, `SpmcRing` and `BroadcastRing`. `spmc_ring_test.cpp` tests them with real threads, and its first line has the build command. The C++ tests pass on this Mac, and they also pass under ThreadSanitizer with no report. I also weakened each of the four release stores in a copy, one at a time, and ThreadSanitizer reported a data race each time.
