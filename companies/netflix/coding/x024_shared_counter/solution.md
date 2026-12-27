# x024: Solution

**Clarifying questions:**

- Must `increment()` return the exact new value? This decides which speedups are allowed.
- Are there more increments or more reads?
- Do all the threads live in one process?
- Does the counter ever go down, reset, or add more than 1?
- Which language do you prefer? I would write Python and name the Java classes.

**Brute force:** Write `self.value += 1` with no lock. It takes $O(1)$ time, and it is wrong. The statement is three steps: read, add, write. Two threads can both read 5 and both write 6, so one increment is lost and both callers get 6.

**Optimal approach:** The key insight is that the read, the add, the write and the choice of the return value form one critical section.

1. Keep one integer and one lock.
2. `increment()` takes the lock, adds 1, and returns the value while it still holds the lock.
3. `get()` takes the same lock and returns the value.

Only one thread changes the value at a time, so the $k$-th increment to get the lock returns exactly $k$. That gives unique results with no gaps.

**Why it is optimal:** Each call does a constant amount of work, and no method can do less than constant work. The lock does make increments take turns. Some coordination is needed for this contract, and there is a short proof. Suppose two threads finish `increment()` at the same time, and neither has seen anything that the other wrote. Each one then behaves as if it were alone, so both return the same number. The contract forbids that. So a faster design can make the shared step cheaper, but it cannot remove it while `increment()` returns the exact value.

**Complexity:** Every call takes $O(1)$ work, plus the time it waits for the lock. If $T$ threads arrive together with one call each, the last one waits for $T - 1$ short critical sections. Space is $O(1)$.

**Variants:**

1. **CompareAndSetCounter:** Read the cell, then ask it to change `seen` into `seen + 1`. If another thread moved first, the call returns `False` and the loop starts again. Return `seen + 1` and never read the cell again, because it may have moved on. When one attempt fails, another thread has succeeded, so the group as a whole makes progress. A single unlucky thread can still retry many times. Pure Python has no CAS, so `AtomicCell` models it with a small lock. The class teaches the algorithm and is not faster in Python.
2. **WriteHeavyCounter:** This is the `LongAdder` idea. Each thread gets a home part, and each part has its own lock. An increment touches only its home part. A read adds up the parts and holds one lock at a time. An increment takes $O(1)$ time, and a read takes $O(P)$ for $P$ parts. Memory is $O(P)$. The real `LongAdder` starts with one cell and adds more only when it sees contention.
3. **BoundedCounter:** The check against the limit and the update share one lock hold. If they are split, two threads can both see `limit - 1` and both add 1.

This is the Java version. I did not run it, because this machine has no Java runtime.

```java
final class AtomicCounter {
    private long value;
    public synchronized long increment() { return ++value; }
    public synchronized long get() { return value; }
}

// The same contract without a lock.
final class LockFreeCounter {
    private final AtomicLong value = new AtomicLong();
    public long increment() { return value.incrementAndGet(); }
    public long get() { return value.get(); }
}

// For statistics: increment() returns nothing.
final class StatsCounter {
    private final LongAdder value = new LongAdder();
    public void increment() { value.increment(); }
    public long get() { return value.sum(); }
}
```

**Follow-ups:**

1. **Heavy contention:** The work inside the lock is tiny, so the handoff is the cost. Threads may be put to sleep and woken up, and the cache line that holds the value travels from core to core. I would go in this order.
   - Measure first. $10^6$ operations in total is small, and a plain lock may be enough.
   - Use the hardware atomic, which is `AtomicLong.incrementAndGet()` in Java. It avoids sleeping threads and still returns the exact value. All the cores still fight for one cache line.
   - If callers do not need the returned value, use `LongAdder`. Different threads then write to different cache lines.
   - If one thread adds many times, let it count locally and add the batch at the end.

   Small C++ versions were timed on an Apple M4 Pro while this bank was built, with 16 million increments split over the threads. The table gives nanoseconds of wall time per increment, as the range over six runs of two similar programs.

   | Threads | Mutex | Atomic add | CAS loop | 16 padded parts |
   |---|---|---|---|---|
   | 1 | 4.4 to 5.7 | 1.8 to 2.2 | 3.8 to 4.4 | 1.8 to 2.6 |
   | 8 | 15.3 to 17.0 | 18.7 to 30.8 | 68.4 to 103.2 | 0.3 to 0.9 |

   The CAS loop was slower than the mutex at 8 threads, because failed attempts are wasted work. So "lock-free" does not mean "faster under contention". These numbers hold for this one machine and this extreme loop, and a Java service will differ.
2. **Exact value from the LongAdder idea:** It does not work directly. A thread that touches only its own part cannot know the new total, by the proof above. Adding up the parts after each increment does not help either, because two threads can both add and then both read the same total. If the exact value is required, keep one atomic word. Another option is combining, where one thread collects the waiting requests, adds them in one step, and hands out the results.
3. **Unique numbers only:** Give each thread a block of numbers, such as 1,000 at a time. A thread touches the shared counter once per block. The numbers stay unique, but they are not in time order, and a thread that stops early leaves a gap.
4. **Is the total real?** Yes, for steps of 1. Let $S(t)$ be the true sum at time $t$, and let the read run from $s$ to $e$. Parts only grow, so the result lies between $S(s)$ and $S(e)$. The sum rises by exactly 1 at a time, so it equals the result at some moment in between. With `add(n)` this breaks. Start with parts 0 and 0. The reader sees 0 in the first part. Then one thread adds 5 there, and another adds 3 to the second part. The reader sees 3 and reports 3, but the true sums were 0, 5 and 8. The Java documentation also says that `sum()` is not an atomic snapshot.
5. **Lock on `get()`:** In Java, yes, unless the field is `volatile` or an atomic. Without either one, a reader may keep seeing an old value. A plain `long` may even be read in two halves under the language rules. In CPython, reading one attribute returns a whole and current value. I still take the lock, because it is cheap and stays correct when the state grows.
6. **The GIL:** It is not a promise of safety. It protects single interpreter steps, and `+= 1` is several steps. The details depend on the version. On Python 3.14.6, 100 threads with 10,000 unlocked increments each gave exactly 1,000,000 in three runs. The same code failed as soon as a test paused threads between bytecodes. The free-threaded build has no GIL at all.
7. **Testing:** A final total alone is weak, as item 6 shows. I use four checks.
   - All returned values together must be exactly 1 to $N$, and they must rise within each thread.
   - A trace function pauses threads at random between bytecodes, with a seeded choice of pauses.
   - Short random histories go to a brute-force checker, which looks for a legal one-at-a-time order.
   - A fake cell forces a CAS to lose, so the retry path runs every time.

   In Java I would name the `jcstress` tool. A passing stress test is evidence, and the argument about the critical section is the proof.
8. **50 servers:** Ask first whether the exact value is needed. For a metric, each server counts locally and sends its count, and a central store adds them up. For exact values, use one owner per counter, such as the atomic `INCR` command of Redis or a database row update. Add a request identifier, because a retry after a timeout can count twice. For unique numbers, lease blocks to the servers.

**Pitfalls:**

- Returning `self._value` after the lock is released. The total is right, but two callers can get the same number.
- Calling `counter.get() + 1` in the caller. This moves the race one level up.
- Marking a Java field `volatile` and then writing `value++`. `volatile` makes writes visible, and it does not make three steps atomic.
- Choosing a part with `get_ident() % parts`. On this Mac, that put the test threads on shared parts, so I assign parts in turn.
- Packing the parts of a Java or C++ version side by side. Parts on one cache line still slow each other down, which is called false sharing. Padding fixes it.
- Expecting any of these designs to make Python increments run in parallel. The standard build runs one thread of Python code at a time.

**How to say it in the interview:**

1. "I will confirm the contract first. `increment()` returns the exact new value, and all the threads are in one process."
2. "The risk is that read, add and write are separate steps. I put them in one critical section, and I return the value inside it."
3. Write the class in about ten lines, then check it aloud with two threads that both start at 0.
4. "My test collects every returned value from 100 threads and checks for 1 to $N$ with no repeats."
5. "Under contention the handoff is the bottleneck. An atomic add keeps the exact value. `LongAdder` spreads the writes, but it gives up the returned value."
6. "I would measure before changing it, because a million operations is small for one lock."
