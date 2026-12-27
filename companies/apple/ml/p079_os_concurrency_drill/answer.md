# p079: answer bank

**How to use this file:** Say the one-breath answer first, and stop. The interviewer will choose the next step. Give the math or the intuition only when the question goes deeper.

**Source of the answers:** The report gives topics and no model answers. Everything below is standard computer science written for this bank. Check platform details, such as Apple or Linux internals, against current documentation before you rely on them.

**Contents:**

1. Processes and threads
2. Context switches
3. CPU scheduling
4. Mutex
5. Semaphore
6. Condition variable
7. Producer-consumer by hand
8. Readers-writers by hand
9. Race conditions
10. Deadlock conditions and prevention
11. Deadlock detection and recovery
12. Deadlock avoidance
13. Memory visibility and ordering
14. Atomics
15. Memory barriers
16. Cache coherence
17. Lock design on many cores
18. TLS handshake
19. Networking basics
20. Distributed-systems basics
21. The single-core to multi-core escalation
22. Rapid-fire questions
23. Mistakes that cost points

## 1. Processes and threads

**One-breath answer:** A process is a running program with its own virtual address space and its own resources, such as file descriptors. A thread is one flow of execution inside a process. Threads share the code, heap, globals and open files, and each thread has its own stack, registers and thread-local storage.

**When to use each:** I choose processes when I need fault isolation, security boundaries or separate privileges. I choose threads when tasks share a lot of data and need cheap communication.

**Math:** Let $T$ be the number of workers, $M_s$ the shared data and $M_p$ the private memory per worker. Threads need about

$$
M_{\text{threads}} = M_s + T\,M_p
$$

Processes that each build their own copy need about $T\,(M_s + M_p)$. After `fork`, copy-on-write keeps shared pages common until someone writes them, so the real cost lies between these two values.

**Intuition:** A process is a house with its own walls. Threads are people who live in the same house, so they share the kitchen easily and can also ruin each other's dinner.

**Next follow-up:** What happens if one thread crashes?

**Answer:** An unhandled fault, such as a bad memory access, normally ends the whole process, because all threads share one address space. A browser puts sites in separate processes for this reason.

**Next follow-up:** What does `fork` do in a program with many threads?

**Answer:** The child gets only the thread that called `fork`. A lock that another thread held stays locked in the child forever. The child should call only async-signal-safe functions until it calls `exec`. Using `posix_spawn` avoids most of this problem.

## 2. Context switches

**One-breath answer:** The kernel saves the registers, program counter and stack pointer of the running thread, picks another thread, and restores its state. A switch between processes also changes the page tables. That can cost extra TLB misses, although address-space tags let the processor avoid a full TLB flush.

**Math:** With time slice $q$ and switch cost $s$, the share of time lost under round robin is

$$
\text{overhead} = \frac{s}{q+s}
$$

For $q = 4$ ms and an assumed $s = 5$ microseconds, the loss is about $0.125\%$. For $q = 50$ microseconds, the loss is about $9.1\%$.

**Intuition:** The direct cost is saving registers. The indirect cost is often larger, because the new thread starts with cold caches and must reload its data.

**Next follow-up:** Is a system call a context switch?

**Answer:** No. A system call moves the same thread from user mode to kernel mode. A context switch happens only if the scheduler then runs a different thread, for example because the call blocks.

**Next follow-up:** What is the difference between a voluntary and an involuntary switch?

**Answer:** A voluntary switch happens when a thread blocks on I/O or a lock. An involuntary switch happens when the kernel preempts a thread that could still run. Many involuntary switches suggest too many runnable threads for the cores.

## 3. CPU scheduling

**One-breath answer:** A scheduler trades throughput, response time and fairness against each other. First come first served is simple but lets a long job block short ones. Shortest job first minimizes average waiting time but needs to know the future and can starve long jobs. Round robin gives good response time at the cost of more switches. Real systems use priorities or weighted fair sharing with preemption.

| Policy | Strength | Weakness |
|---|---|---|
| First come first served | It is simple and has few switches. | Short jobs wait behind long ones, which is the convoy effect. |
| Shortest job first | It gives the lowest average wait when all jobs arrive together. | It needs burst predictions, and long jobs can starve. |
| Shortest remaining time first | It handles later arrivals better. | It adds preemption, and long jobs can still starve. |
| Round robin | It bounds the delay before each thread runs. | A small slice wastes time, and a large slice acts like first come first served. |
| Strict priority | Urgent work runs first. | Low priorities starve unless the system ages them. |
| Multilevel feedback queue | It learns which jobs are interactive. | It has many settings, and programs can game it. |
| Weighted fair sharing | Each thread gets a share that matches its weight. | It does not guarantee deadlines. |
| Earliest deadline first | It meets every deadline on one core when that is possible. | It degrades badly under overload. |

**Math:** Take three jobs that arrive at time 0 with bursts $A=20$, $B=4$ and $C=2$. The average waiting times are

$$
W_{\text{FCFS}} = \frac{0+20+24}{3} \approx 14.7, \qquad
W_{\text{SJF}} = \frac{6+2+0}{3} \approx 2.7, \qquad
W_{\text{RR},\,q=4} = \frac{6+4+8}{3} = 6
$$

The terms are in the order $A$, $B$, $C$, and switch cost is zero. With $n$ runnable threads, a round-robin thread waits at most $(n-1)(q+s)$ plus its own switch before it runs again.

A fair scheduler tracks virtual runtime. It charges thread $i$ with weight $w_i$ for real time $\Delta t$ as

$$
\Delta v_i = \Delta t \cdot \frac{w_0}{w_i}
$$

A heavier thread gains virtual time more slowly, so it runs more often.

For periodic real-time tasks with compute time $C_i$ and period $T_i$ equal to the deadline, earliest deadline first works on one core exactly when $\sum_i C_i/T_i \le 1$. Rate-monotonic priorities are guaranteed to work when the sum is at most $n(2^{1/n}-1)$, which falls toward $\ln 2 \approx 0.693$.

**Intuition:** Shortest job first wins because a short job placed first delays few others by a small amount. Swapping a long job ahead of a short one always adds more waiting than it removes.

**Next follow-up:** What does Linux use?

**Answer:** The default class was the Completely Fair Scheduler, which picks the smallest virtual runtime from a red-black tree. Since version 6.6, that class uses EEVDF. It considers only threads that are owed service and picks the earliest virtual deadline, which gives better control of latency.

**Next follow-up:** What changes on a phone with fast and efficient cores?

**Answer:** The scheduler must also choose the type of core. Apple platforms let a program state a quality-of-service class, and the system uses it to choose priority and core placement. Background work can then run on efficiency cores and save energy.

**Next follow-up:** What is priority inversion?

**Answer:** A high-priority thread waits for a lock that a low-priority thread holds, while medium-priority threads keep the holder off the CPU. Priority inheritance fixes this by lending the waiter's priority to the holder until it unlocks.

## 4. Mutex

**One-breath answer:** A mutex lets at most one thread at a time run a critical section. The thread that locks it owns it and must unlock it. It also gives ordering, so everything done before an unlock is visible to the next thread that locks the same mutex.

**Math:** Let $\text{in}_i$ be 1 when thread $i$ is inside the critical section. The mutex keeps the invariant

$$
\sum_i \text{in}_i \le 1
$$

The ordering promise is $\text{unlock}_k(m) \rightarrow \text{lock}_{k+1}(m)$, where the arrow means "happens before".

**Intuition:** A mutex protects a rule about data, not a piece of code. I name the rule first, such as "count equals the list length", and I hold the lock whenever the rule may be broken.

**Next follow-up:** What does a mutex guarantee compared with a condition variable?

**Answer:** The mutex gives exclusion and visibility. The condition variable gives neither. It only lets a thread sleep until another thread signals that shared state may have changed. The two work together because the state that the thread waits on needs the mutex.

**Next follow-up:** Does a mutex guarantee fairness?

**Answer:** Not by default. A running thread can take the lock again before a woken waiter gets the CPU. This helps throughput, but it can starve waiters. A ticket or queue lock gives first-in order.

**Next follow-up:** When is a recursive mutex a good idea?

**Answer:** It is rarely a good idea. It lets one thread lock again, but it can hide the fact that the inner call sees a half-updated state. I prefer to split a public function that locks from a private one that expects the lock to be held.

## 5. Semaphore

**One-breath answer:** A semaphore is a counter of permits with two atomic operations. Wait takes a permit or blocks until one exists. Post adds a permit and wakes a waiter if there is one. It suits a pool of $N$ equal resources or a signal from one thread to another.

**Math:** Let $S_0$ be the starting value. The value after some completed operations is

$$
S = S_0 + \#\text{post} - \#\text{wait}_{\text{done}} \ge 0
$$

**Why it is more than a counter:** The test and the decrement form one atomic step, so two threads cannot take the same last permit. A thread sleeps when the value is zero, and a post wakes it without a lost wakeup. A post also orders memory before the wait that it allows. A plain integer gives none of these.

**Intuition:** Think of a parking garage with a gate. The number on the sign counts free places, but the gate makes cars queue and lets one in when one leaves.

**Next follow-up:** Is a binary semaphore the same as a mutex?

**Answer:** No. A mutex has an owner, and a semaphore does not. Any thread may post, which is why a semaphore works for signaling. The missing owner also means that the kernel has no thread to boost, so priority inheritance does not work. I use a mutex for exclusion.

**Next follow-up:** How does a semaphore differ from a condition variable?

**Answer:** A semaphore remembers a post that comes before the wait. A condition variable has no memory, so a signal with no waiter is lost. That is why a condition variable always needs a shared predicate.

## 6. Condition variable

**One-breath answer:** A condition variable lets a thread sleep until a predicate over shared state may be true. The wait call releases the mutex and goes to sleep as one atomic step with respect to signals. It takes the mutex again before it returns. The caller must check the predicate in a loop.

**Math:** Let $P$ be the predicate. The loop `while not P: wait()` gives, at exit, with the mutex held,

$$
\text{lock held} \wedge P
$$

An `if` gives only "lock held and $P$ was probably true at some time", which is not enough.

**Why the loop is needed:** There are three reasons.

1. POSIX allows spurious wakeups, so a wait may return without a signal.
2. Another thread may take the lock first and make the predicate false again.
3. A broadcast wakes several threads, and only some of them can proceed.

**Intuition:** A signal is a hint to look again. It is not a promise that the condition holds.

**Next follow-up:** Why must wait release the mutex and sleep in one step?

**Answer:** Suppose a thread unlocked first and slept second. A signal could arrive between the two steps, find no sleeper and be lost. The thread would then sleep forever.

**Next follow-up:** When do you use signal, and when broadcast?

**Answer:** I use signal when all waiters wait on the same predicate and one change lets only one proceed. I use broadcast when waiters have different predicates, or when a change lets many proceed, such as shutdown. Broadcast is always safe with a loop, but it can wake a crowd for nothing.

**Next follow-up:** Can you signal after you unlock?

**Answer:** Yes, if the shared state changed under the lock. Signaling after unlock can save a wakeup that runs straight into a held lock. Signaling while holding the lock is easier to reason about, and it is safer when a waiter may destroy the condition variable.

## 7. Producer-consumer by hand

**One-breath answer:** I use one mutex, one buffer and two condition variables. Producers wait on "not full", and consumers wait on "not empty". Each side changes the buffer under the lock and then signals the other side.

```python
import threading
from collections import deque

class BoundedQueue:
    def __init__(self, capacity):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._items = deque()
        self._capacity = capacity
        self._closed = False
        self._lock = threading.Lock()
        self._not_full = threading.Condition(self._lock)
        self._not_empty = threading.Condition(self._lock)

    def put(self, item):
        with self._lock:
            while len(self._items) == self._capacity and not self._closed:
                self._not_full.wait()
            if self._closed:
                raise RuntimeError("queue is closed")
            self._items.append(item)
            self._not_empty.notify()

    def get(self):
        """Return (True, item), or (False, None) once closed and drained."""
        with self._lock:
            while not self._items and not self._closed:
                self._not_empty.wait()
            if not self._items:
                return False, None
            item = self._items.popleft()
            self._not_full.notify()
            return True, item

    def close(self):
        with self._lock:
            self._closed = True
            self._not_full.notify_all()
            self._not_empty.notify_all()
```

**Math:** The invariant is $0 \le |Q| \le C$ for capacity $C$. In a steady state, Little's law links the average queue length $L$, the arrival rate $\lambda$ and the average time in the queue $W$:

$$
L = \lambda W
$$

At $\lambda = 2000$ items per second and $L = 100$ items, an item waits $50$ ms on average.

**Intuition:** The bound is the useful part. A full queue makes producers wait, so a slow consumer slows the producers and memory does not grow without limit.

**Next follow-up:** Why use two condition variables?

**Answer:** With one variable and a single signal, a producer could wake another producer. That thread would sleep again, and the consumer that could make progress would never wake. One variable is correct only with broadcast.

**Next follow-up:** Can you write it with semaphores?

**Answer:** Yes. I use `empty` starting at $C$, `full` starting at 0, and a mutex. A producer waits on `empty`, locks, appends, unlocks and posts `full`. The order matters. A producer that locks before it waits on `empty` can hold the lock while it sleeps, so the consumer can never free a place.

**Next follow-up:** Does the wait still work if a producer dies?

**Answer:** Consumers would wait forever if no one closes the queue. I close it in a cleanup path, and I add a timeout where the caller needs one.

## 8. Readers-writers by hand

**One-breath answer:** Many readers may share the data, but a writer needs it alone. I keep a count of active readers, a flag for an active writer and a count of waiting writers. New readers wait when a writer is active or waiting, so writers do not starve.

```python
import threading

class ReadWriteLock:
    """Writer-preferring lock. It is not reentrant."""

    def __init__(self):
        self._lock = threading.Lock()
        self._can_read = threading.Condition(self._lock)
        self._can_write = threading.Condition(self._lock)
        self._readers = 0
        self._writer = False
        self._waiting_writers = 0

    def acquire_read(self):
        with self._lock:
            while self._writer or self._waiting_writers > 0:
                self._can_read.wait()
            self._readers += 1

    def release_read(self):
        with self._lock:
            self._readers -= 1
            if self._readers == 0:
                self._can_write.notify()

    def acquire_write(self):
        with self._lock:
            self._waiting_writers += 1
            try:
                while self._writer or self._readers > 0:
                    self._can_write.wait()
            except BaseException:
                self._waiting_writers -= 1
                self._wake_next()      # blocked readers may be free to go now
                raise
            self._waiting_writers -= 1
            self._writer = True

    def release_write(self):
        with self._lock:
            self._writer = False
            self._wake_next()

    def _wake_next(self):
        """Call with the lock held. Woken threads check their predicate again."""
        if self._waiting_writers > 0:
            self._can_write.notify()
        else:
            self._can_read.notify_all()
```

**Math:** Let $r$ be active readers and $w$ active writers. The invariant is

$$
w \in \{0,1\}, \qquad r \ge 0, \qquad w = 1 \Rightarrow r = 0
$$

**Intuition:** Reading does not change the data, so readers cannot harm each other. A writer breaks the data's rules for a moment, so nobody else may look.

**Next follow-up:** Why does the interrupted writer wake other threads?

**Answer:** New readers wait while the count of waiting writers is above zero. If the last waiting writer leaves because of an exception, that count reaches zero and nobody else would signal the readers. They would sleep although the data is free to read.

**Next follow-up:** Who can starve?

**Answer:** Readers can starve here if writers never stop arriving. A version that prefers readers can starve writers. A fair version queues both kinds in arrival order and admits neighboring readers as one batch.

**Next follow-up:** Is a read-write lock always faster than a mutex?

**Answer:** No. Every reader still writes the shared reader count, so its cache line moves between cores. For short critical sections, a plain mutex often wins. For data that is read almost all the time, RCU or an immutable snapshot behind an atomic pointer lets readers avoid shared writes.

**Next follow-up:** What happens if a reader tries to upgrade to a writer?

**Answer:** Two readers that both try will deadlock, because each waits for the other to leave. A safe design releases the read lock, takes the write lock and checks the state again.

## 9. Race conditions

**One-breath answer:** A race condition means that the result depends on the timing of events. A data race is a narrower case. Two threads access the same memory at the same time, at least one writes, and no synchronization orders them. In C and C++, a data race on ordinary variables is undefined behavior.

**Math:** The statement `count += 1` is a load, an add and a store. Two threads with three steps each have

$$
\binom{6}{3} = 20
$$

possible interleavings. Only the 2 fully serial ones give the right total, because in every other order both threads load the old value. The other 18 lose an update. The interleavings are not equally likely, so tests can pass for months.

**Common shapes:** There are three common patterns.

- **Read, modify, write:** Two threads update a counter, and one update is lost.
- **Check, then act:** A thread tests that a file or key is absent and then creates it. Another thread creates it in between.
- **Unsafe publication:** A thread shares a pointer before other cores can see the finished object.

**Ways to prevent it:** I first avoid sharing, through thread confinement, immutable data or message passing. If I must share, I protect the whole invariant with one lock. For a single word, I use an atomic read-modify-write operation.

**Intuition:** The bug is a gap between looking and acting. Every fix closes that gap or makes sure that nobody else can use it.

**Next follow-up:** Can code have a race condition with no data race?

**Answer:** Yes. Suppose each access to a balance takes the lock, but the check and the withdrawal take it separately. No data race exists, yet two withdrawals can both pass the check. The lock must cover both steps.

**Next follow-up:** How do you find races?

**Answer:** I run ThreadSanitizer, which tracks happens-before relations and reports conflicting accesses that have none. It sees only the paths that run, so I add stress tests with varied timing. I also state which lock guards each field, and Clang's thread safety analysis can check those notes at compile time.

**Next follow-up:** Does the global interpreter lock in Python prevent races?

**Answer:** No. It protects the interpreter's own state. The language never promises that `count += 1` is one step. Recent CPython versions switch threads at fewer points, so the bug can stay hidden in tests. The free-threaded build has no such lock at all.

## 10. Deadlock conditions and prevention

**One-breath answer:** Deadlock needs mutual exclusion, hold and wait, no preemption and circular wait, all at the same time. Prevention removes at least one of them by design. In practice, I give locks a global order, which removes circular wait.

| Condition | Meaning | Concrete way to break it |
|---|---|---|
| Mutual exclusion | Only one thread can use the resource. | Share immutable snapshots, or give each thread its own copy. |
| Hold and wait | A thread holds one resource and waits for another. | Take all locks in one step, or release everything before waiting. |
| No preemption | Nobody can take a resource away. | Use `trylock`, and release held locks and retry with random backoff on failure. |
| Circular wait | The waits form a cycle. | Give every lock a rank, and always lock in increasing rank. |

**Math:** Let $\rho(\ell)$ be the rank of lock $\ell$. A cycle of threads, each holding $\ell_i$ and waiting for $\ell_{i+1}$, would need

$$
\rho(\ell_1) < \rho(\ell_2) < \dots < \rho(\ell_k) < \rho(\ell_1)
$$

This is impossible, so ordered locking cannot create a cycle.

There is also a counting rule for identical units. If $n$ threads each need at most $k$ units, taken one at a time, then

$$
m \ge n(k-1) + 1
$$

units are enough to rule out deadlock. Even if every thread holds $k-1$ units, one unit is left, and some thread can finish.

**Intuition:** Two people each hold one chopstick and wait for the other one. If both must always pick up the lower-numbered chopstick first, one of them waits with empty hands.

**Next follow-up:** How do you transfer money between two accounts safely?

**Answer:** I lock both accounts in order of account id, whatever the direction of the transfer. If the ids are equal, I lock once or reject the request. C++ code can use `std::scoped_lock` with both mutexes, which avoids deadlock for that call.

**Next follow-up:** How do deadlock, livelock and starvation differ?

**Answer:** In deadlock, the threads are blocked and none can move. In livelock, threads keep running but keep undoing their progress, such as two threads that retry in step. In starvation, the system moves forward but one thread never gets its turn.

**Next follow-up:** Can one thread deadlock alone?

**Answer:** Yes. It can lock a non-recursive mutex twice, or join itself where the library does not detect that. The cycle then has length one.

## 11. Deadlock detection and recovery

**One-breath answer:** Detection lets deadlock happen and then looks for it. The system keeps a wait-for graph with an edge from each waiting thread to the thread it waits for. With one unit of each resource, a cycle means deadlock. Recovery aborts a victim or takes back a resource.

**Math:** With one instance per resource, the graph $G=(V,E)$ satisfies

$$
\text{deadlock} \iff G \text{ contains a cycle}
$$

A depth-first search finds a cycle in $O(|V|+|E|)$ time. With several instances per resource, a cycle is necessary but not sufficient. The system then runs a reduction like the safety check in section 12, using current requests in place of maximum needs. That takes $O(n^2 m)$ time for $n$ threads and $m$ resource types.

**Intuition:** I follow the question "who are you waiting for?" from thread to thread. If I come back to the start, nobody in that loop can ever move.

**Next follow-up:** Where is detection used in practice?

**Answer:** Databases use it, because a transaction can roll back cleanly. A general program usually cannot undo half of a critical section, so operating systems and applications prefer prevention.

**Next follow-up:** How would you debug a hung process?

**Answer:** I capture the stacks of all threads with a debugger or a sampling tool. I look for threads blocked in lock calls and find the owner of each lock. Then I draw the wait-for graph. If there is no cycle, I check for a lost wakeup or an owner that is blocked on I/O.

## 12. Deadlock avoidance

**One-breath answer:** Avoidance allows all four conditions but checks each request before it grants it. The Banker's algorithm grants a request only if the system stays in a safe state. A state is safe when some order lets every thread get its maximum need and finish.

**Math:** Let $\text{Need}_i = \text{Max}_i - \text{Alloc}_i$. An order $p_1,\dots,p_n$ is safe when, for every $i$,

$$
\text{Need}_{p_i} \le \text{Avail} + \sum_{j<i} \text{Alloc}_{p_j}
$$

**Worked example:** A system has 10 units of one resource.

| Thread | Maximum | Holds | Still needs |
|---|---|---|---|
| P | 7 | 3 | 4 |
| Q | 5 | 2 | 3 |
| R | 8 | 2 | 6 |

Three units are free. Q can finish and return its units, which makes 5 free. P can then finish, which makes 8 free. R finishes last, so the state is safe.

Now R asks for 1 more unit. Granting it leaves 2 free, and the needs become 4, 3 and 5. No thread is sure to finish, so the state is unsafe and R must wait.

**Intuition:** A careful banker lends only if some order of repayments still lets every customer reach the agreed limit.

**Next follow-up:** Does an unsafe state mean deadlock?

**Answer:** No. It means that the system can no longer guarantee an escape. Threads may still ask for less than their maximum and finish.

**Next follow-up:** Why do real kernels not use it?

**Answer:** It needs a fixed set of threads and known maximum needs. It also runs an $O(n^2 m)$ check on each request. Real programs do not know these numbers, and lock ordering is much cheaper.

## 13. Memory visibility and ordering

**One-breath answer:** On many cores, a write by one core is not instantly visible to the others, and different cores can see writes in different orders. Compilers reorder code, and cores hold writes in store buffers. A memory model defines what is allowed. Synchronization creates a happens-before relation, and only that relation makes a write reliably visible.

**Math:** Happens-before is the transitive closure of program order and the synchronizes-with relation:

$$
\text{hb} = (\text{po} \cup \text{sw})^{+}
$$

Here po is the order inside one thread. The relation sw links a release store to an acquire load that reads its value. This simple form leaves out dependency ordering, which C++ treats separately.

**Litmus test 1, message passing:** Start with `data = 0` and `ready = 0`.

| Thread 1 | Thread 2 |
|---|---|
| `data = 42` | `while (ready == 0) {}` |
| `ready = 1` | `print(data)` |

With relaxed atomics, ARM64 may print 0. The x86-64 hardware keeps these stores in order and these loads in order, but the compiler may still reorder them. Making the store to `ready` a release and the load an acquire fixes both.

**Litmus test 2, store buffering:** Start with `x = y = 0`. Thread 1 runs `x = 1` and then `r1 = y`. Thread 2 runs `y = 1` and then `r2 = x`. The result $r_1 = r_2 = 0$ is possible on both ARM64 and x86-64, because each write can sit in a store buffer while the load runs. Release and acquire do not forbid it. Sequential consistency does.

**Intuition:** Each core writes in a private notebook first and copies to the shared board a little later. Other cores can see only the board.

**Next follow-up:** Does `volatile` fix this in C or C++?

**Answer:** No. It stops the compiler from removing or merging those accesses, and it is meant for device registers. It gives no atomicity and no ordering between threads. In Java, `volatile` does give ordering and visibility, so I name the language.

**Next follow-up:** Why does code that works on an Intel machine fail on Apple silicon?

**Answer:** The x86-64 model is stronger, because it only lets a later load pass an earlier store to another address. ARM64 lets most independent accesses reorder. A missing release or acquire can stay hidden on x86-64 and fail on ARM64.

**Next follow-up:** Can this happen on a single core?

**Answer:** Hardware reordering is not visible to threads on one core, because a core sees its own accesses in program order. The compiler can still reorder code, and preemption can still split a read-modify-write.

## 14. Atomics

**One-breath answer:** An atomic operation happens as one step that no other thread can split. Hardware offers atomic loads and stores, and read-modify-write operations such as exchange, fetch-and-add and compare-and-swap. Atomicity covers one operation on one object. Ordering with other memory is a separate choice.

**Math:** Compare-and-swap does this in one step:

$$
\text{CAS}(a, e, n): \quad \text{if } *a = e \text{ then } *a \leftarrow n,\ \text{return true} \quad \text{else return false}
$$

If a retry succeeds with an independent probability $p$, the expected number of attempts is $1/p$. That is why heavy contention makes CAS loops slow.

| Order | What it gives | Typical use |
|---|---|---|
| Relaxed | It gives atomicity and one agreed order per variable. | A statistics counter |
| Acquire | Later accesses cannot move before this load. | Taking a lock |
| Release | Earlier accesses cannot move after this store. | Releasing a lock |
| Acquire-release | It gives both on one read-modify-write. | Dropping a reference count |
| Sequentially consistent | All such operations also fit one total order. | The default, and store-buffering patterns |

**Intuition:** CAS says "change this only if nobody touched it since I looked". If someone did, I look again and retry.

**Next follow-up:** What is the ABA problem?

**Answer:** A thread reads A, and others change the value to B and back to A. The CAS succeeds although the world changed. In a lock-free stack, a freed node can return at the same address and corrupt the list. A version number beside the pointer fixes the comparison. Hazard pointers or epochs fix the reuse of memory.

**Next follow-up:** Why does weak compare-and-swap exist?

**Answer:** Some ARM cores build CAS from a load-exclusive and store-exclusive pair. The store can fail for unrelated reasons, such as an interrupt. The weak form exposes that failure, so it suits a loop. Newer ARM cores also have direct atomic instructions.

**Next follow-up:** Does lock-free mean fast?

**Answer:** No. Lock-free means that some thread always makes progress, even if another is paused. Wait-free is stronger, because every thread finishes in a bounded number of steps. Speed under contention may be no better than a good lock, since both fight over the same cache line.

**Next follow-up:** How should a reference count use memory order?

**Answer:** The increment can be relaxed, because the caller already holds a reference. The decrement needs release, and the thread that reaches zero needs acquire before it frees the object. That makes every earlier use happen before the free.

## 15. Memory barriers

**One-breath answer:** A memory barrier is an instruction or a compiler marker that limits how accesses move across it. An acquire keeps later accesses after it, and a release keeps earlier accesses before it. A full barrier also stops a store from being passed by a later load.

**Math:** Four pairs of accesses can reorder:

$$
\{\text{LL},\ \text{LS},\ \text{SL},\ \text{SS}\}
$$

Here SL means a store followed by a load. The x86-64 model allows only SL for ordinary memory. ARM64 allows all four for independent accesses. Acquire on a load covers LL and LS. Release on a store covers LS and SS. Only a full barrier, or sequential consistency, covers SL.

**Intuition:** Acquire and release act like the two doors of a room. Work can move into the room from outside, but it cannot leak out.

**Next follow-up:** Does a barrier flush the cache?

**Answer:** No. Caches are already coherent. A barrier makes the core order its own accesses, for example by waiting for its store buffer to drain. Cache flushes matter for devices that do not take part in coherence.

**Next follow-up:** Where do barriers belong in a lock?

**Answer:** The lock operation needs acquire, and the unlock operation needs release. Work inside the critical section then stays inside. Normal lock users never write a barrier, because the lock already contains it.

**Next follow-up:** Why was double-checked locking broken?

**Answer:** The first check read the pointer without a lock and without ordering. A thread could see the new pointer but old field values. The fix is an acquire load and a release store on the pointer. A C++11 function-local static or `std::call_once` is simpler.

## 16. Cache coherence

**One-breath answer:** Coherence makes all cores agree on the order of writes to each single location. In the MESI protocol, a line is modified, exclusive, shared or invalid in each cache. A core must own a line alone before it writes, so a write invalidates the other copies.

**Math:** For each line, the protocol keeps the single-writer, multiple-reader rule:

$$
\#\{\text{M or E copies}\} \le 1, \qquad \#\{\text{M or E}\} = 1 \Rightarrow \#\{\text{S}\} = 0
$$

Coherence orders writes to one address. Consistency, which the memory model defines, orders accesses to different addresses.

**Intuition:** A shared document may have many readers. Before anyone edits it, all other copies must be thrown away.

**Next follow-up:** If caches are coherent, why do we need barriers?

**Answer:** Coherence covers one location at a time, and it starts when a write reaches the cache. Store buffers and early loads act before that point. The order between `data` and `ready` therefore still needs a barrier or an acquire and release pair.

**Next follow-up:** What is false sharing?

**Answer:** Two threads write different variables that sit on the same cache line. The line moves between cores on every write, although the threads share no data. I align hot per-thread data to separate lines. The line is usually 64 bytes on x86-64, and Apple silicon reports 128 bytes, so I do not hard-code 64.

**Next follow-up:** How do you make a counter scale?

**Answer:** I give each core or thread its own padded counter and add them up on read. Writes become local, while reads cost more and give an approximate value during updates.

## 17. Lock design on many cores

**One-breath answer:** A good lock is cheap when nobody else wants it, creates little cache traffic when many do, and does not burn CPU for long waits. Most modern mutexes try one atomic operation in user space, may spin briefly, and then sleep in the kernel.

**A test-and-test-and-set spinlock in C11:**

```c
#include <stdatomic.h>
#include <stdbool.h>

typedef struct { atomic_bool held; } spinlock_t;   /* start with held = false */

static void spin_lock(spinlock_t *l) {
    for (;;) {
        if (!atomic_exchange_explicit(&l->held, true, memory_order_acquire))
            return;
        while (atomic_load_explicit(&l->held, memory_order_relaxed)) {
            /* a CPU pause or yield hint belongs here */
        }
    }
}

static void spin_unlock(spinlock_t *l) {
    atomic_store_explicit(&l->held, false, memory_order_release);
}
```

The inner loop only reads, so waiters keep a shared copy of the line and stay quiet until the holder unlocks.

| Lock | Strength | Weakness |
|---|---|---|
| Test-and-set | It is tiny. | Every try writes the line, so traffic is constant. |
| Test-and-test-and-set | Waiters spin on a local copy. | All waiters rush at each release, and there is no fairness. |
| Ticket | It serves threads in order. | All waiters still watch one line, and a paused next waiter blocks everyone. |
| MCS queue | Each waiter spins on its own line, in order. | It needs a node per waiter, and uncontended use costs a little more. |
| Futex-style mutex | It sleeps when waits are long. | A contended path pays for system calls and switches. |

**Math:** Let $C$ be the cost of blocking and waking a thread. If a thread spins for time $C$ and then blocks, its cost is at most twice the best choice made with full knowledge:

$$
\text{cost} \le 2 \cdot \min(t, C)
$$

Here $t$ is the time until the lock becomes free. If $t \le C$, spinning was the best choice. If $t > C$, the thread pays $C$ to spin and $C$ to block.

The lock also limits speedup. If a share $p$ of the work runs in parallel on $n$ cores, Amdahl's law gives

$$
S(n) = \frac{1}{(1-p) + p/n}
$$

With $p = 0.95$ and $n = 16$, the speedup is about $9.1$. It can never pass $20$.

**Intuition:** On one core, spinning is useless, because the holder cannot run while I spin. On many cores, the holder may finish in less time than a sleep would take.

**Next follow-up:** When is a spinlock wrong?

**Answer:** It is wrong when the holder can be preempted or can block, and in most user-space code. The waiters then burn whole time slices. On Apple platforms, the old user-space spinlock was replaced by `os_unfair_lock`. That lock sleeps in the kernel under contention and records its owner, so the system can resolve priority inversion.

**Next follow-up:** How do you reduce contention without a new lock?

**Answer:** I shorten the critical section first and move I/O and allocation out of it. Then I split the data so that each lock guards one shard. After that, I look at per-thread data or immutable snapshots. I measure hold time and wait time before each step.

**Next follow-up:** How does a futex avoid lost wakeups?

**Answer:** The wait call passes the value that the thread expects to see. The kernel checks that value and queues the thread as one atomic step with respect to wakes. If the value has changed, the call returns at once and the thread tries again.

**Next follow-up:** What about an interrupt handler?

**Answer:** It cannot sleep, so it needs a spinlock. A thread that shares this lock must disable interrupts on its own core while holding it. Otherwise the handler could interrupt the holder and spin forever on the same core.

## 18. TLS handshake

**One-breath answer:** TLS 1.3 agrees on fresh keys with an ephemeral Diffie-Hellman exchange, proves the server's identity with a certificate and a signature, and then protects all data with authenticated encryption. A full handshake takes one round trip before the client can send data. Entry p081 has the full version.

**The steps:**

1. The client sends ClientHello with a random value, its cipher suites, the server name and its key share.
2. The server replies with ServerHello and its own key share. Both sides can now compute the shared secret and the handshake keys.
3. The server sends EncryptedExtensions, its Certificate, a CertificateVerify and a Finished message. All of these are encrypted.
4. The client checks the certificate chain, the host name and the validity dates. It then checks the CertificateVerify signature over the transcript, which proves that the server holds the private key.
5. The client checks the server's Finished message, which is a MAC over the transcript. It then sends its own Finished message and can send application data.

**Math:** With private values $a$ and $b$ and generator $g$, both sides compute

$$
Z = (g^{b})^{a} = (g^{a})^{b}
$$

HKDF turns $Z$ and hashes of the transcript into separate keys for each direction. Each record uses the nonce $\text{IV} \oplus \text{sequence number}$, so a nonce never repeats under one key.

For time cost, TCP plus TLS 1.3 takes 2 round trips before the client sends its request. At a 50 ms round trip, that is 100 ms. A full TLS 1.2 handshake usually needs one more round trip.

**Intuition:** The key exchange gives a private room with a stranger. The certificate and signature prove who the stranger is. Both parts are needed.

**Next follow-up:** Why is a certificate alone not proof of identity?

**Answer:** Certificates are public, so anyone can copy one. The signature over this handshake proves possession of the matching private key, and it cannot be replayed in another handshake.

**Next follow-up:** What is forward secrecy?

**Answer:** The key exchange uses temporary values that both sides delete. If the long-term private key leaks later, recorded sessions still cannot be read. The old RSA key transport lacked this property, and TLS 1.3 removed it.

**Next follow-up:** What is the risk of 0-RTT data?

**Answer:** An attacker can replay it, because it arrives before the server adds anything fresh. It also lacks full forward secrecy. I allow it only for requests that are safe to repeat.

## 19. Networking basics

**One-breath answer:** IP delivers packets on a best-effort basis. TCP adds a connection, ordered and reliable bytes, flow control and congestion control. UDP adds little more than ports and a checksum, so it suits real-time traffic or protocols that build their own reliability, such as QUIC.

**Math:** A sender can have at most one window $W$ of data in flight per round trip, so

$$
\text{throughput} \le \frac{W}{\text{RTT}}, \qquad \text{BDP} = \text{bandwidth} \times \text{RTT}
$$

A 1 Gbit/s path with a 40 ms round trip needs $5$ MB in flight to stay full. A 64 KiB window on that path gives only about $13$ Mbit/s.

**Intuition:** Flow control protects the receiver from a fast sender. Congestion control protects the network from all senders together.

**Next follow-up:** Why does TCP need three messages to open?

**Answer:** Each side must send its starting sequence number and learn that the other side received it. The middle message does two of these jobs at once, so three are enough. The exchange also rejects old duplicate requests.

**Next follow-up:** What is TIME_WAIT for?

**Answer:** The side that closes first waits for twice the maximum segment lifetime. It can then resend the last ACK if it was lost, and late packets cannot confuse a new connection on the same ports.

**Next follow-up:** How does one thread serve thousands of connections?

**Answer:** It uses nonblocking sockets and an event interface, such as `epoll` on Linux or `kqueue` on macOS. The kernel reports which sockets are ready, so idle connections need no thread. Slow CPU work must move to a worker pool.

## 20. Distributed-systems basics

**One-breath answer:** Machines fail separately, messages can be lost or late, and clocks disagree. A slow node and a dead node look the same from outside. Systems handle this with timeouts, retries, idempotent operations, replication and consensus.

**Math:** With $N$ replicas, a read quorum $R$ and a write quorum $W$ always overlap when

$$
R + W > N
$$

Majority consensus that must survive $f$ crashed nodes needs $N = 2f+1$ nodes. Five nodes survive two crashes. Quorum overlap alone does not give linearizable reads, because concurrent or partial writes still need rules.

**Intuition:** Any two majorities share at least one member. That member carries the newest decision into the next round.

**Next follow-up:** What does the CAP theorem say?

**Answer:** During a network partition, a system must give up either linearizable consistency or availability at every live node. It says nothing about normal operation, where the trade is between latency and consistency.

**Next follow-up:** Can you get exactly-once delivery?

**Answer:** Not over an unreliable network in general, because a sender cannot tell a lost request from a lost reply. I use at-least-once delivery and make processing idempotent with a request id. The effect then happens once.

**Next follow-up:** Why is a distributed lock harder than a mutex?

**Answer:** The holder can pause or lose the network, so the lock needs a lease that expires. The old holder may then wake up and still write. A fencing token fixes this. Each grant has a larger number, and the storage rejects writes with an older one.

**Next follow-up:** How do you order events in a time window across machines?

**Answer:** I use the event time and accept late data up to a stated limit, often with a watermark. Wall clocks can disagree, so they cannot prove cause and effect. Lamport or vector clocks track that relation.

## 21. The single-core to multi-core escalation

The interviewer often starts with one core and then adds real parallelism. This path shows each step for one shared counter.

1. **One core, no lock:** The update can still break, because a timer interrupt can switch threads between the load and the store.
2. **One core, interrupts disabled:** This works inside a kernel, because nothing else can run on that core.
3. **Many cores, interrupts disabled:** This fails, because it does not stop the other cores.
4. **Many cores, plain flag as a lock:** This fails, because two cores can both read "free" before either one writes "held".
5. **Many cores, atomic exchange:** Exclusion now works, but the lock also needs acquire and release ordering to protect the data.
6. **Many cores, heavy contention:** The lock is correct but slow, because its cache line moves between cores. I shorten the critical section, use a queue lock or split the counter.
7. **More threads than cores:** Spinning fails when the holder is not running. The waiters must sleep, and the owner should inherit the highest waiting priority.

**A sentence to say aloud:** "On one core I worry about interleaving. On many cores I also worry about visibility, ordering and cache traffic."

## 22. Rapid-fire questions

Aim for one or two sentences on each.

1. **What do threads of one process share?** They share code, globals, heap and open files. Each has its own stack, registers and thread-local storage.
2. **What is a zombie process?** It is a finished process whose parent has not read its exit status with `wait`. It holds only a process table entry.
3. **What is an orphan process?** It is a process whose parent ended first. The init process or a chosen reaper adopts it.
4. **What is a page fault?** The processor finds no valid mapping for an address. The kernel loads or creates the page, or it stops the program if the access is illegal.
5. **What does the TLB do?** It caches translations from virtual to physical pages, so most accesses skip the page-table walk.
6. **What is thrashing?** The active pages do not fit in memory, so the system spends its time moving pages and does little useful work.
7. **What is copy-on-write?** Two processes share pages marked read-only, and the kernel copies a page only when one of them writes.
8. **What is the fastest way for processes to exchange data?** Shared memory is usually fastest for large data, because it avoids copies. It still needs synchronization.
9. **Is `i++` atomic?** No, not on an ordinary variable. It is a load, an add and a store.
10. **Mutex or semaphore for ten database connections?** I use a semaphore with ten permits, plus a mutex for the list of free connections.
11. **Why wait in a `while` loop?** Wakeups can be spurious, and another thread can change the state before I get the lock back.
12. **What is a thundering herd?** Many threads wake for one event, one of them wins, and the others go back to sleep.
13. **What are the four deadlock conditions?** They are mutual exclusion, hold and wait, no preemption and circular wait.
14. **What is the simplest way to prevent deadlock?** I take locks in one global order everywhere.
15. **What is the convoy effect?** Short jobs queue behind one long job, so the average wait grows.
16. **What fixes starvation under priorities?** Aging fixes it, because a waiting thread slowly gains priority.
17. **What does reentrant mean?** A reentrant function can be interrupted and called again safely, because it uses no shared mutable state. A thread-safe function may use locks, so it need not be reentrant.
18. **What may a signal handler do?** It may call only async-signal-safe functions. Calling `malloc` or `printf` there can deadlock.
19. **What is the difference between coherence and consistency?** Coherence orders accesses to one address. Consistency orders accesses to different addresses.
20. **What is false sharing?** Threads write different variables on one cache line, so the line keeps moving between cores.
21. **How many threads should a pool have?** CPU work needs about one per core. For mixed work, a starting point is cores times $(1 + \text{wait time}/\text{compute time})$, followed by measurement.
22. **What is the difference between concurrency and parallelism?** Concurrency means that tasks overlap in time. Parallelism means that they run at the same instant.
23. **What is a user-space thread or coroutine?** The program's runtime schedules it without the kernel. It is cheap to switch, but a blocking system call can stall its whole kernel thread.
24. **TCP or UDP for a video call?** UDP suits it, because late audio or video has no value and a retransmission would delay newer data.
25. **What does a load balancer need from a service?** It needs a health check and, ideally, stateless servers, so any server can take any request.
26. **What makes an operation idempotent?** Running it twice has the same effect as running it once.
27. **Why add jitter to retries?** Random delay stops all clients from retrying at the same moment.
28. **Does TLS hide the server's address?** No. The IP address stays visible, and the server name is visible too unless Encrypted Client Hello is used.

## 23. Mistakes that cost points

- **Saying that a mutex only gives exclusion:** It also makes the previous holder's writes visible.
- **Saying that a condition variable stores a signal:** It stores nothing. The predicate holds the state.
- **Calling a binary semaphore a mutex:** Ownership is the difference, and priority inheritance depends on it.
- **Saying that coherent caches make barriers unnecessary:** Coherence does not order accesses to different addresses.
- **Saying that `volatile` makes C code thread-safe:** It gives no atomicity and no ordering between threads.
- **Saying that an unsafe state is a deadlock:** It is only a state with no guarantee.
- **Listing facts without a choice:** End each answer with the option that you would pick and the reason for it.
