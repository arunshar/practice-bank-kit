# x026: Solution

**Clarifying questions:**

- Which building blocks may I use? I assume a mutex and condition variables, and no ready-made concurrent queue.
- Is the queue bounded, and should a full queue block the caller, drop the value or return an error? I assume that it blocks.
- How many producers and consumers are there? I assume many of each.
- Do you need time limits, shutdown or fairness between waiting threads? I leave them out of the first version and offer them later.
- Are all the threads in one process? I assume so.

**Brute force:** Protect a list with one mutex and poll it. A `dequeue` takes the mutex, looks at the list, and releases the mutex if the list is empty. It then tries again in a loop. The result is correct, but a blocked thread uses CPU time for as long as it waits. If each failed check costs $O(1)$ and a thread checks $p$ times, then one call costs $O(p)$, and $p$ has no upper limit. A short sleep between checks saves CPU time but adds delay to every hand-over. Removing the front of a Python list also costs $O(n)$, where $n$ is the number of stored values.

**Optimal approach:** The guide's own keywords for this row are wait and signal, and they point to condition variables. Use a deque, one mutex and two condition variables named `not_full` and `not_empty`.

- `enqueue` takes the mutex. While the queue is full, it waits on `not_full`. It then appends the value and signals `not_empty`.
- `dequeue` takes the mutex. While the queue is empty, it waits on `not_empty`. It then removes the front value and signals `not_full`.
- `size` takes the mutex and returns the length of the deque.

The key insight is that both condition variables share the same mutex. The wait operation releases the mutex and puts the thread to sleep as one atomic step. No other thread can change the queue between "I saw that it is empty" and "I am now registered as a waiter". A wake-up therefore cannot fall into that gap and get lost.

A signal is only a hint that the state changed. The thread that wakes up must take the mutex again, and another thread may have taken the value first. For this reason the check sits in a `while` loop.

One signal per operation is enough. One enqueue adds one value, and one value can serve only one consumer. If a newcomer takes that value first, the woken consumer finds an empty queue and correctly goes back to sleep.

**Why it is optimal:** Every call must do at least a constant amount of work, and this design does $O(1)$ work per successful pass. The queue must also be able to return `capacity` different values that it accepted earlier. It has to store all of them, so $\Omega(\text{capacity})$ space is needed in the worst case. A sleeping thread uses no CPU time, whereas a polling thread does.

**Complexity:** Each `enqueue` and each `dequeue` takes $O(1)$ time without counting the time spent blocked or waiting for the mutex. `size` also takes $O(1)$ time, because the deque stores its own length. A thread that loses a race repeats the $O(1)$ check. The queue uses $O(\text{capacity})$ space, plus $O(1)$ space for each blocked thread.

**Variants:**

- **Variant A, time limits and shutdown:** The code turns the timeout into a deadline on the monotonic clock once, at the start of the call. Each wait uses only the time that is left, so repeated wake-ups cannot extend the limit. The code checks the queue before it checks the deadline. This order matters because a signal can reach a thread just as its time runs out. If that thread gave up without looking at the queue, it would waste the signal, and another waiter could sleep next to an available value. `close()` sets a flag and wakes all waiters, because the new state concerns every one of them.
- **Variant B, fair service with plain locks only:** Each blocked call creates a private lock that is already held, joins a waiting line and tries to take that lock again. This puts it to sleep. The call that serves it removes it from the front of the line, completes its work and releases its private lock. An enqueue hands its value straight to the oldest waiting consumer. A dequeue moves the value of the oldest waiting producer into the free slot. The work is done before the mutex is released, so no newcomer can overtake the line. No `while` loop is needed, because a woken call has already been served. Both operations stay $O(1)$. This version has no time limit. If I added one, a call that gives up would first have to leave its waiting line under the mutex, or a value could be handed to nobody.
- **Lock type in Variant B:** Python lets one thread release a `threading.Lock` that another thread took. A C++ `std::mutex` and a normal pthread mutex do not allow that. In those languages I would use a binary semaphore for each waiter.

**Java version:** The guide advises practice in Java as well as Python. This sketch shows the same design. I did not run it, because this machine has no Java runtime.

```java
import java.util.ArrayDeque;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.ReentrantLock;

final class BoundedBlockingQueue<T> {
    private final ArrayDeque<T> items = new ArrayDeque<>();
    private final int capacity;
    private final ReentrantLock lock = new ReentrantLock();
    private final Condition notFull = lock.newCondition();
    private final Condition notEmpty = lock.newCondition();

    BoundedBlockingQueue(int capacity) {
        if (capacity < 1) throw new IllegalArgumentException("capacity must be at least 1");
        this.capacity = capacity;
    }

    void enqueue(T item) throws InterruptedException {
        lock.lockInterruptibly();
        try {
            while (items.size() == capacity) notFull.await();
            items.addLast(item);  // ArrayDeque rejects null.
            notEmpty.signal();
        } finally {
            lock.unlock();
        }
    }

    T dequeue() throws InterruptedException {
        lock.lockInterruptibly();
        try {
            while (items.isEmpty()) notEmpty.await();
            T item = items.removeFirst();
            notFull.signal();
            return item;
        } finally {
            lock.unlock();
        }
    }

    int size() {
        lock.lock();
        try {
            return items.size();
        } finally {
            lock.unlock();
        }
    }
}
```

**Follow-ups:**

1. **Why check again after waking up?** There are two reasons. POSIX allows a wait to return without any signal, which is called a spurious wake-up. More often, a third thread takes the value between the signal and the moment when the woken thread gets the mutex back. With `if` in place of `while`, a consumer could then remove from an empty queue.
2. **Could one condition variable do the job?** Yes, but each operation should then use `notify_all`. With a single `notify`, an enqueue could wake another producer while a consumer sleeps, and the program could hang. Waking everyone is correct, but with $w$ waiters it causes up to $w$ wake-ups for one value. Two condition variables send each signal to the right group.
3. **Signal while holding the mutex, or after?** Both are correct for this queue in C++ or with pthreads, because the state changed under the mutex. Signaling after the release can avoid waking a thread that must wait for the mutex at once. Signaling inside is easier to reason about. It is also safer when a woken thread may destroy the queue. Python requires the caller to hold the lock, and `notify` raises `RuntimeError` otherwise.
4. **Is it fair?** The values are first in, first out, but the threads are not. A new caller can take the mutex before a woken waiter does, so a waiter can starve in theory. Variant B fixes the order among registered waiters. The cost is that each hand-over depends on one particular thread being scheduled, which often lowers throughput.
5. **How do you stop the consumers?** One way is a special end marker, with one marker for each consumer, sent after all producers finish. The other way is `close()`, as in Variant A. I prefer `close()` because it needs no count of consumers and also releases blocked producers.
6. **How would semaphores work?** Use a semaphore `free` that starts at `capacity`, a semaphore `used` that starts at 0, and a mutex for the deque. An enqueue takes `free`, appends under the mutex and then releases `used`. A dequeue does the reverse. The order matters. A thread that takes the mutex first and then waits on a semaphore can cause a deadlock, because nobody else can enter to release it.
7. **What if the mutex is the bottleneck?** I would measure first. The cheapest change is to move values in batches, so that one lock operation covers many values. A linked queue can use one lock for the head and one for the tail. With exactly one producer and one consumer, a ring buffer with atomic head and tail indices needs no lock. Another option is one queue per consumer with work stealing, which gives up a single global order.
8. **Can a caller trust `size()`?** The number is correct at the moment when the call holds the mutex, but it can be out of date as soon as the call returns. It suits metrics and logs. A caller must not write "if the size is below the capacity, then enqueue" and expect no blocking. An attempt with a time limit of 0, as in Variant A, does the check and the change in one step.
9. **What about separate processes?** The buffer must live in shared memory, and the mutex and condition variables must be marked as shared between processes. A crash while holding the mutex is the hard case, and a robust mutex lets the next owner detect it. A pipe or a socket is often simpler, because the kernel already provides a bounded buffer that blocks.
10. **How do you test it?** I check that an enqueue blocks exactly at the capacity and that a dequeue blocks on an empty queue. I then run many producers and consumers with a tiny capacity. Those runs check that no value is lost or duplicated and that the values of each producer stay in order. Every join has a time limit, so a deadlock fails the test. I also inject false wake-ups. Passing tests do not prove that the code has no race, so I would add a thread sanitizer in C++.

**Pitfalls:**

- Using `if` in place of `while` around the wait.
- Giving each condition variable its own mutex. The check and the change are then no longer atomic.
- Relying on the global interpreter lock in Python. A single `append` is atomic in CPython, but "check the size and then append" is two steps.
- Signaling the wrong condition variable, which can leave every thread asleep.
- Signaling only when the queue stops being empty or stops being full. Two enqueues in a row then send one signal, and a second waiting consumer sleeps next to an available value.
- Accepting a capacity of 0. Every enqueue would then block forever.
- Using a value such as `None` to mean "empty", which breaks when a caller stores `None`.
- Restarting the full timeout after each wake-up.
- Saying that first in, first out also means fair to the threads.

**How to say it in the interview:**

1. "I will confirm the rules first. The queue is bounded, both calls block, there are many producers and consumers, and I may use a mutex and condition variables."
2. "The shared state is a deque. The rule that must hold is that its size stays between 0 and the capacity. I change it only while I hold one mutex."
3. "A producer waits for room and a consumer waits for a value. These are two different conditions, so I use two condition variables on the same mutex."
4. "I write each wait in a `while` loop, because a wake-up is only a hint. After an enqueue I signal one consumer, and after a dequeue I signal one producer."
5. "Each call is $O(1)$ apart from blocking, and the space is $O(\text{capacity})$. I will trace capacity 2 with the values 4, 1 and 7, where the third enqueue blocks until the first dequeue."
6. "For production I would add a deadline and a `close()` method. I would then stress it with a capacity of 1, many threads and a time limit on every join."
