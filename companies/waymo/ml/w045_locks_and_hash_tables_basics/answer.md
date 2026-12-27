# Answer bank for w045: locks, threads and hash tables

Give the one-breath answer first and then stop. Let the interviewer choose where to go deeper. Only the prompts in `question.md` were reported, and the follow-ups below are practice material.

## 1. Threads and race conditions

**One-breath answer:** Threads in one process share the heap, the globals and the open files, but each thread has its own stack and registers. Sharing makes communication cheap, and it also allows data races. A data race occurs when two threads access the same memory location without ordering, at least one access is a write, and at least one access is not atomic. In C++ a data race is undefined behavior. I prevent it by not sharing, by making the data immutable, by using atomics, or by holding a lock.

**Math:** Amdahl's law limits the gain from threads. Let $s$ be the fraction of the work that must run serially, and let $p$ be the number of threads.

$$
S(p) = \frac{1}{s + \frac{1-s}{p}}, \qquad \lim_{p \to \infty} S(p) = \frac{1}{s}
$$

With $s = 0.1$ and $p = 8$, the speedup is $1 / (0.1 + 0.9/8) \approx 4.7$. It can never pass 10.

**Intuition:** The statement `count++` is a read, an add and a write. Two threads can both read 7 and both write 8, so one increment is lost. A critical section keeps those three steps together, but the time spent inside it is serial work.

**Next follow-up:** What is the difference between a data race and a race condition?

**Answer:** A data race is a rule violation on one memory location. A race condition is any result that depends wrongly on timing. Suppose that one thread checks `if (!q.empty())`, releases the lock, and then locks again to pop. Every access is locked, so there is no data race. The queue can still become empty between the two steps, so there is a race condition. The check and the pop must share one critical section.

## 2. How to design a lock

**One-breath answer:** A lock must give mutual exclusion, and it should also give progress and some fairness. I need one atomic state word, an atomic read-modify-write to claim it, acquire ordering on lock and release ordering on unlock. A thread that fails to get the lock must either spin or sleep. A practical mutex takes a fast path in user space and asks the kernel to put the thread to sleep only under contention.

**Math:** The state word of a sleeping mutex has three values.

$$
\text{state} \in \{0: \text{free},\ 1: \text{held},\ 2: \text{held, waiters possible}\}
$$

The mutual exclusion argument is short. A thread enters only when its own atomic operation changes the state from $0$ to a nonzero value. Atomic operations on one word have a single total order, so only one thread can see the $0$ before the holder writes $0$ again.

**Spinlock:** The inner loop only reads, so waiting cores share the cache line and do not fight over it.

```cpp
class SpinLock {
    std::atomic<bool> held_{false};
public:
    void lock() {
        while (held_.exchange(true, std::memory_order_acquire)) {
            while (held_.load(std::memory_order_relaxed)) { /* CPU pause hint */ }
        }
    }
    void unlock() { held_.store(false, std::memory_order_release); }
};
```

**Sleeping mutex (C++20):** The `wait` call puts the thread to sleep while the state is still 2.

```cpp
class SleepingMutex {
    std::atomic<int> state_{0};
public:
    void lock() {
        int seen = 0;
        if (state_.compare_exchange_strong(seen, 1, std::memory_order_acquire)) return;
        while (state_.exchange(2, std::memory_order_acquire) != 0) {
            state_.wait(2, std::memory_order_relaxed);
        }
    }
    void unlock() {
        if (state_.exchange(0, std::memory_order_release) == 2) state_.notify_one();
    }
};
```

**Intuition:** Acquire and release act like the door of a room. Work done inside the room cannot move out past either door. The next thread to enter therefore sees everything that the previous thread wrote.

**Next follow-up:** Why is a plain `bool` not enough?

**Answer:** Two threads can both read `false` and both write `true`, so both enter. The test and the set must be one atomic step. A plain `bool` is also a data race, so the compiler may read it once and loop forever. It gives no ordering for the protected data either.

**Second follow-up:** Is this mutex fair?

**Answer:** It is not. A running thread can take the lock before a woken thread does, and a waiter can starve in theory. A ticket lock is first come, first served, because each thread takes a number and waits for its turn. The cost is that all waiters stall when the operating system pauses the thread whose turn is next.

## 3. How to analyze a lock

**One-breath answer:** I check correctness first and performance second. For correctness I ask about mutual exclusion, deadlock and starvation. For performance I ask how long the lock is held, how often it is requested, and how much a handoff costs. If utilization is close to one, waiting time grows sharply, so I shorten the critical section or split the lock.

**Math:** Let $\lambda$ be the request rate and $h$ the mean hold time. The utilization is $\rho = \lambda h$, and it must stay below 1. A simple M/M/1 queue model gives the mean wait before entry.

$$
W_q = \frac{\rho}{1-\rho}\, h
$$

With $h = 1\ \mu s$ and $\lambda = 800{,}000$ requests per second, $\rho = 0.8$ and $W_q = 4\ \mu s$. At $\rho = 0.95$ the wait is $19\ \mu s$. The model assumes random arrivals and random hold times, so I use it as a guide and then measure.

Spinning wastes the wait time $w$, and sleeping costs a fixed amount $C$ for the switches. A thread that spins for at most $C$ and then sleeps pays at most twice the best possible cost.

$$
\text{cost}(w) \le 2 \min(w, C)
$$

**Intuition:** Spinning is like waiting at the counter, and sleeping is like going home until someone calls. Waiting at the counter makes sense only when the wait is shorter than the trip. On a single core, spinning is useless while the holder is not running.

**Next follow-up:** What causes a deadlock, and how do you prevent it?

**Answer:** A deadlock needs four conditions together. They are mutual exclusion, hold and wait, no preemption, and a circular wait. The easiest one to break is the circular wait, so I give all locks one global order. In C++17, `std::scoped_lock guard(a, b);` takes several locks with a deadlock avoidance algorithm.

**Second follow-up:** How do you reduce contention?

**Answer:** I move slow work such as I/O out of the critical section first. I then split the data into shards with one lock each, or I give each thread its own copy and merge at the end. A reader-writer lock helps only when reads are common and hold the lock long enough to pay for its extra bookkeeping.

## 4. The RAII lock guard

**One-breath answer:** RAII ties a resource to the lifetime of an object. The guard's constructor takes the lock and its destructor releases it. C++ runs the destructor on every normal exit from the scope, including an early return, and also when a caught exception unwinds the stack. The unlock can therefore not be forgotten.

```cpp
class PthreadGuard {
    pthread_mutex_t* mu_;
public:
    explicit PthreadGuard(pthread_mutex_t* mu) : mu_(mu) {
        int rc = pthread_mutex_lock(mu_);
        if (rc != 0) throw std::system_error(rc, std::generic_category());
    }
    ~PthreadGuard() { pthread_mutex_unlock(mu_); }
    PthreadGuard(const PthreadGuard&) = delete;
    PthreadGuard& operator=(const PthreadGuard&) = delete;
};

bool add_all(pthread_mutex_t* mu, const int* values, size_t n, long* total) {
    PthreadGuard guard(mu);
    for (size_t i = 0; i < n; ++i) {
        if (values[i] < 0) return false;  // The destructor still unlocks here.
        *total += values[i];
    }
    return true;
}
```

**Math:** The invariant is a balance of calls. For every guard that finishes construction, the following holds after its scope ends.

$$
\#\text{lock} - \#\text{unlock} = 0
$$

With manual calls, a function with $k$ exit paths needs $k$ correct unlock calls. With a guard it needs none.

**Intuition:** The guard is a promise that the compiler keeps. You write the lock once, and the closing brace writes the unlock.

**Next follow-up:** Why is copying deleted, and why does the guard hold a pointer?

**Answer:** A copied guard would unlock the same mutex twice, which is an error. The mutex itself must not be copied either, because a copy is a different object that excludes nobody. All threads must refer to the same mutex, so the guard stores a pointer or a reference to it.

**Second follow-up:** How can a guard still be used wrongly?

**Answer:** I check four things.

- An unnamed temporary such as `std::lock_guard<std::mutex>{mu};` unlocks at the end of that statement, so the next line is unprotected.
- A local mutex gives each call its own lock, so it protects nothing that is shared.
- A guard on one mutex does not help if another thread uses a different mutex, or no mutex, for the same data.
- A pointer or reference to the protected data can escape the scope and be used after the unlock.

**Third follow-up:** When do you need `std::unique_lock`?

**Answer:** I use it when the lock must be released before the scope ends, or moved to another owner. A condition variable needs it, because `wait` must unlock the mutex, sleep, and lock it again.

## 5. The weakness of a hash table

**One-breath answer:** A hash table maps each key to one of $m$ buckets with a hash function, and different keys can map to the same bucket. The average lookup is $O(1)$ only while the keys spread well. If all keys fall into one bucket, a chained table becomes a linked list and each lookup costs $O(n)$. The table also pays for hashing, rehashing, pointer chasing and unordered output.

**Math:** The load factor is $\alpha = n/m$ for $n$ keys. Under simple uniform hashing with chaining, a failed search has expected cost $\Theta(1 + \alpha)$. If all keys collide, building the table with a duplicate check compares this many pairs.

$$
\sum_{i=0}^{n-1} i = \frac{n(n-1)}{2} = \Theta(n^2)
$$

Collisions start early, by the birthday bound.

$$
P(\text{some collision}) \approx 1 - e^{-n(n-1)/(2m)}
$$

With $m = 65536$ buckets, about 300 random keys already give a 50% chance of a collision.

**Intuition:** Picture a wall of mailboxes. It works well when letters spread out. If every letter goes into one box, you must read the whole pile to find yours.

**Next follow-up:** Can a better hash function remove the worst case?

**Answer:** No fixed function can. If the key universe has more than $m(n-1)$ possible keys, the pigeonhole principle gives some set of $n$ keys that share one bucket. A random function from a universal family makes the bad case unlikely for any fixed input, because two distinct keys collide with probability at most $1/m$. Some tables also turn a long bucket into a balanced tree, which limits a lookup to $O(\log n)$ comparisons. Java's `HashMap` does this for ordered keys.

**Second follow-up:** Can this happen by accident in C++?

**Answer:** It can. Common standard libraries hash an integer to itself and then take it modulo the bucket count. Keys that are all multiples of the bucket count then share one bucket. An attacker can choose such keys on purpose, so untrusted input needs a seeded hash.

**Third follow-up:** How do chaining and open addressing differ?

**Answer:** Chaining stores a list in each bucket, so it tolerates $\alpha > 1$ but follows pointers. Open addressing stores the keys in the array itself, so it uses the cache well but slows down as it fills. For linear probing, the expected number of probes for a failed search is about

$$
\frac{1}{2}\left(1 + \frac{1}{(1-\alpha)^2}\right)
$$

This is 2.5 probes at $\alpha = 0.5$ and 50.5 probes at $\alpha = 0.9$, so the table must resize before it is nearly full.

## 6. Avoiding collisions when the range is small

**One-breath answer:** If every value is an unsigned 16-bit integer, I use a direct-address table. I allocate an array with $2^{16} = 65536$ counters and use the value itself as the index. Different values have different indexes, so a collision is impossible. Each update is $O(1)$ in the worst case, and a scan of the array gives the output in sorted order.

```cpp
std::vector<uint32_t> count_values(const uint16_t* nums, size_t n) {
    std::vector<uint32_t> freq(1u << 16, 0);
    for (size_t i = 0; i < n; ++i) ++freq[nums[i]];
    return freq;
}
```

**Math:** The index function is the identity $h(x) = x$, which is one-to-one.

$$
h(x) = h(y) \iff x = y, \qquad T(n) = O(n + U), \qquad \text{space} = O(U), \qquad U = 2^{16}
$$

With 4-byte counters the table takes $65536 \times 4 = 262144$ bytes, which is 256 KiB. The count can reach $10^6$, so a 16-bit counter would overflow.

**Intuition:** Every possible value owns one labeled box. Nothing has to be hashed, compared or resized.

**Next follow-up:** Does the array size depend on the length of the input or on the range of values?

**Answer:** It depends on the range of values. A short array can still hold the value 65535, so a table sized by $n$ would be read out of bounds. The bound on $n$ only decides how wide each counter must be.

**Second follow-up:** What changes for 32-bit or 64-bit values?

**Answer:** A 32-bit range needs $2^{32} \times 4$ bytes, which is 16 GiB, so direct addressing is rarely a good choice. I would sort in $O(n \log n)$, use a radix sort, or go back to a hash table. With 16-bit digits, the radix sort needs two passes for 32-bit values and four passes for 64-bit values. If all the keys are known in advance, a perfect hash function also avoids collisions.

**Third follow-up:** When is a hash table still better on 16-bit values?

**Answer:** It can be better when $n$ is tiny and the count runs many times, because clearing and scanning 65536 entries then costs more than the counting does.

## 7. Joining the two topics: counting with several threads

**One-breath answer:** I give each thread its own slice of the input and its own table of 65536 counters. No thread writes shared data during the count, so no lock is needed. After joining the threads, I add the tables together.

**Math:** With $p$ threads and a serial merge, the time and space are as follows.

$$
T = O\!\left(\frac{n}{p} + pU\right), \qquad \text{space} = O(pU)
$$

With $n = 10^6$ and $p = 8$, each thread counts 125,000 values, but the merge adds $8 \times 65536 = 524{,}288$ entries. The gain at this size is therefore small, and I would measure before adding threads.

**Intuition:** Each person counts one pile on their own sheet, and the sheets are added once at the end. Nobody waits for a shared pen.

**Next follow-up:** Why not use one shared table of atomic counters?

**Answer:** It is correct, and relaxed ordering is enough for the increments if the threads are joined before the read. It is slow when the values repeat, because the cores pass the same cache line back and forth. Neighboring counters also share a line, so two threads can slow each other down on different values. That effect is called false sharing.

**Second follow-up:** What about one lock for the whole table?

**Answer:** It is correct, but almost all of the work is inside the lock. The serial fraction is close to 1, so Amdahl's law predicts almost no speedup. The locking cost can make it slower than one thread.

## Rapid-fire questions

1. **Do threads share the stack?** Each thread has its own stack, but another thread can still reach it through a pointer.
2. **Process or thread?** Processes have separate address spaces, and threads of one process share one address space.
3. **Does `volatile` make C++ code thread-safe?** It does not. It gives neither atomicity nor ordering between threads.
4. **Is `count++` on a `std::atomic<int>` safe?** Yes. It is one atomic read-modify-write.
5. **Mutex or semaphore?** A mutex has an owner that must unlock it. A semaphore is a counter that any thread may signal.
6. **What happens if you lock a `std::mutex` twice in one thread?** The behavior is undefined, and it often deadlocks.
7. **What does a recursive mutex allow?** The same thread may lock it again, and it must unlock it the same number of times.
8. **Why does a condition variable wait in a loop?** A thread can wake without a signal, or another thread can change the condition first. The loop checks the condition again.
9. **Does a reader need the lock?** Yes, if any other thread may write at the same time.
10. **What is priority inversion?** A high-priority thread waits for a lock held by a low-priority thread, while medium-priority threads keep the holder from running. Priority inheritance is the usual fix.
11. **What is a livelock?** Threads keep reacting to each other and stay busy, but none makes progress.
12. **What does `std::lock_guard` cost over manual calls?** It normally costs nothing extra in optimized code, because the calls are inlined.
13. **Should a destructor throw if the unlock fails?** It should not. Destructors are `noexcept` by default, so a throw ends the program.
14. **How do you find a data race?** I run the tests under ThreadSanitizer with `-fsanitize=thread`. It reports only races on paths that actually ran.
15. **What does `pthread_mutex_lock` return?** It returns 0 on success and an error number on failure. It does not set `errno`.
16. **What is the load factor?** It is the number of keys divided by the number of buckets.
17. **Why is insertion amortized $O(1)$ when the table resizes?** Doubling copies $n$ keys only after about $n$ insertions, so the average copy cost is constant.
18. **Is `std::unordered_map` thread-safe?** Concurrent reads are safe. A write needs exclusive access.
19. **What does `std::map` offer in exchange?** It gives $O(\log n)$ worst-case operations and sorted iteration.
20. **What is lost when C++ passes an array as a pointer?** The length is lost, so it must be passed separately. `sizeof` then gives the size of the pointer.
21. **How would you make a 16-bit signed value a valid index?** I add 32768 to it, which maps the range to 0 through 65535.
22. **What if you only need to know which values are present?** A bitset of 65536 bits is enough, and it takes 8 KiB.

## Traps to avoid

- **Stopping at "O(1)":** Say that this is the expected cost, and state the worst case.
- **Sizing the table by n:** Index by value and size the table by the value range.
- **Offering a lock without its data:** Always say which data the lock protects.
- **Starting with lock-free code:** Give the RAII guard first, because the reported candidate found that pattern enough. Go to atomics only when asked.
