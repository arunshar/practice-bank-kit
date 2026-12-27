# s132: Answer bank

Everything here is our own answer, because the source did not show its answers. Say the one-breath answer first and then stop. Use the rest only when the interviewer asks for more.

## The four answers in about four minutes

1. **Thread safe:** Code is thread safe when it stays correct under any interleaving of threads, and callers do not need to add their own locking. An unprotected `count += 1` is not thread safe, because two threads can read the same old value and lose an update.
2. **Deadlock:** A deadlock is a state where each thread in a group waits for something that only another thread in the group can release, so none of them can ever proceed. The standard example has thread 1 holding lock A and wanting B, while thread 2 holds B and wants A.
3. **Fixes:** I prevent it by taking locks in one global order, by using timeouts with back-off, or by never holding one lock while waiting for another. If it can still happen, I detect the cycle, abort one participant, release its locks and retry.
4. **Arrays and linked lists:** An array is contiguous, so indexing is $O(1)$ and scans use the cache well, but a middle insert shifts elements. A linked list scatters its nodes, so reaching a position is $O(n)$, but an insert or delete at a node I already hold is $O(1)$. I default to an array.

## Concept 1: Thread safety

**One-breath answer:** A piece of code is thread safe if it behaves according to its specification when many threads use it at once, whatever the scheduling, with no extra coordination by the caller.

**Example:** The statement `count += 1` is a read, an add and a write. Two threads can both read 5 and both write 6, so one increment is lost.

**The math:** Suppose two threads each run $n$ increments on a counter that starts at 0. With a lock, the result is always $2n$. Without a lock, and with separate atomic reads and writes, the final value $c$ for $n \ge 2$ can be anywhere in

$$
2 \le c \le 2n
$$

The low end happens as follows. Thread 1 reads 0 and pauses. Thread 2 finishes $n-1$ increments, and then thread 1 writes 1. Thread 2 reads that 1 for its last increment and pauses. Thread 1 finishes all its work, and then thread 2 writes 2.

**Intuition:** The bug is a gap between reading shared state and writing it back. Another thread can act inside that gap. Thread safety means closing the gap or having nothing shared to protect.

**Ways to get it:**

- **Share nothing:** Keep data local to one thread, or pass messages through a queue.
- **Make it immutable:** Data that never changes after it is safely published needs no lock.
- **Use a lock:** A mutex makes the whole read, change and write step exclusive.
- **Use an atomic operation:** A compare-and-swap or fetch-and-add works well for a single variable.

```python
import threading

class SafeCounter:
    def __init__(self):
        self._lock = threading.Lock()
        self._value = 0

    def increment(self):
        with self._lock:          # the read, add and write are one step
            self._value += 1

    def value(self):
        with self._lock:
            return self._value
```

**Next follow-up: If every method of a class is thread safe, is code that uses the class thread safe?** No. Two safe calls can still have a gap between them. For example, `if key not in cache: cache.put(key, make())` can run `make()` twice, because another thread can insert the key after the check. The fix is to hold one lock across both steps, or to offer a single atomic method such as `putIfAbsent`.

**Second follow-up: Does Python's global interpreter lock make code thread safe?** No. In the standard build, that lock lets one thread run bytecode at a time. The statement `count += 1` takes several bytecodes, and the language does not promise that no switch falls between them. Some CPython versions rarely switch there, so a test may pass and still prove nothing. It protects the interpreter's own state. My invariants still need a lock, and free-threaded builds do not have the global lock at all.

## Concept 2: Deadlock

**One-breath answer:** A deadlock is a cycle of waiting. Each thread holds a resource that the next one needs, and no thread will let go, so none of them can move.

**Example:** A transfer from account A to B locks A and then B. A transfer from B to A at the same moment locks B and then A. Each holds one lock and waits forever for the other.

**The math:** Four conditions, known as the Coffman conditions, must all hold for a deadlock:

1. **Mutual exclusion:** Only one thread can hold the resource at a time.
2. **Hold and wait:** A thread keeps what it has while it waits for more.
3. **No preemption:** Nobody can take a resource away from its holder.
4. **Circular wait:** The threads wait on each other in a cycle.

The wait-for graph has one vertex per thread and an edge $T_i \to T_j$ when $T_i$ waits for a resource that $T_j$ holds. When every resource has a single instance, there is an exact test:

$$
\text{deadlock} \iff \text{the wait-for graph contains a cycle}
$$

A resource with several instances, such as a pool of 5 connections, breaks the reverse direction. A cycle is then necessary but not sufficient, because a thread outside the cycle may return an instance.

**Intuition:** Two people meet in a narrow hallway, and each waits for the other to back up. All four conditions are needed, so removing any one of them is enough to prevent the deadlock.

**Next follow-up: How does a deadlock differ from livelock and starvation?** In a deadlock the threads are blocked and do nothing. In a livelock they keep running and reacting to each other, but no useful work gets done. In starvation the system makes progress, but one thread never gets its turn.

**Second follow-up: Can one thread deadlock by itself?** Yes. If it takes a non-reentrant lock twice, the second attempt waits for a release that only the same thread could make. A reentrant lock (`threading.RLock` in Python, `synchronized` in Java) avoids this case.

## Concept 3: Preventing and resolving a deadlock

**One-breath answer:** Before the fact, I break one of the four conditions, and a global lock order is my default. After the fact, I detect the cycle, abort a victim, release its locks and retry it.

**Three prevention strategies to name first:**

| Strategy | Condition it breaks | Cost |
|---|---|---|
| Take locks in one global order | Circular wait | Every code path must follow the order |
| Use a timed or try lock, then release everything and back off | No preemption, because a thread that fails gives up the locks it holds | Retries, and livelock without random back-off |
| Take all locks at once, or hold only one at a time | Hold and wait | Less concurrency, and the needs must be known early |

A fourth strategy removes mutual exclusion, through immutable data, atomic operations or a single owner thread fed by a queue.

**The math:** Lock ordering works because of a short proof. Give each lock $L$ a unique rank $r(L)$, and let every thread request only locks with a higher rank than all the locks it holds. Suppose a cycle $T_1 \to T_2 \to \dots \to T_k \to T_1$ exists, and $T_i$ waits for lock $L_i$, which $T_{i+1}$ holds. Thread $T_{i+1}$ holds $L_i$ and waits for $L_{i+1}$, so $r(L_i) < r(L_{i+1})$. Following the cycle gives

$$
r(L_1) < r(L_2) < \dots < r(L_k) < r(L_1)
$$

This is impossible, so no cycle can form.

**Intuition:** If everyone climbs the same staircase and only ever moves up, nobody can wait in a circle. The thread that holds the highest lock is never blocked by the others, so it finishes and frees its locks.

```python
import threading

class Account:
    def __init__(self, account_id, balance):
        self.account_id = account_id      # unique, so it can rank the locks
        self.balance = balance
        self.lock = threading.Lock()

def transfer(src, dst, amount):
    if amount <= 0:
        raise ValueError("amount must be positive")
    if src is dst:
        return                            # the same lock twice would block forever
    first, second = sorted((src, dst), key=lambda a: a.account_id)
    with first.lock, second.lock:
        if src.balance < amount:
            raise ValueError("insufficient funds")
        src.balance -= amount
        dst.balance += amount
```

**Next follow-up: How would you resolve a deadlock that is happening now?** I go through four steps.

1. **Confirm it:** I take a thread dump and look for a cycle of threads that each wait on a lock another one holds. Java's `jstack` reports such cycles for monitor locks and for `ReentrantLock`. In Python, `faulthandler` prints the stack of every thread.
2. **Recover:** I abort one participant. A database picks a victim transaction, rolls it back and returns an error, and the client retries. Threads in one process have no safe rollback, and killing a thread can leave shared data half changed, so the usual recovery is to restart the process.
3. **Fix the cause:** I find the two code paths that take the locks in opposite orders, and I give them one order.
4. **Guard it:** I add a stress test, lock timeouts that log, and a lock-order checker where the platform has one.

**Second follow-up: What is deadlock avoidance?** The system grants a request only when the resulting state is safe. A state is safe if some order exists in which every thread can get its maximum need and finish. The Banker's algorithm checks this in $O(m n^2)$ time for $n$ threads and $m$ resource types. It needs the maximum demands in advance, so general-purpose systems rarely use it.

**Third follow-up: What if the locks have no natural order?** I can add a unique id to each object when it is created and sort by that id. In C++, `std::scoped_lock` takes several mutexes with a built-in deadlock avoidance algorithm.

## Concept 4: Arrays and linked lists

**One-breath answer:** An array gives constant-time indexing and fast scans from contiguous memory. A linked list gives constant-time insert and delete at a known node, and it pays with slow access, extra pointers and poor cache use.

| Operation | Dynamic array | Singly linked list |
|---|---|---|
| Memory layout | One contiguous block | Separate nodes joined by pointers |
| Read index $i$ | $O(1)$ | $O(i)$, so $O(n)$ in the worst case |
| Search by value, unsorted | $O(n)$ | $O(n)$, with more cache misses |
| Search by value, sorted | $O(\log n)$ | $O(n)$ |
| Insert at the front | $O(n)$ | $O(1)$ |
| Append | $O(1)$ amortized | $O(1)$ with a tail pointer |
| Insert or delete in the middle, given an index | $O(n)$ for the shift | $O(n)$ for the walk |
| Insert after a node I hold | Not applicable | $O(1)$ |
| Delete a node I hold | Not applicable | $O(1)$ if doubly linked, or $O(n)$ to find the previous node |
| Extra memory | Spare capacity | One or two pointers per node, plus allocator overhead |

**The math:** An array computes an address directly from the base address $b$ and the element size $s$:

$$
\text{address}(i) = b + i \cdot s
$$

A linked list has no such formula, so it must follow $i$ pointers.

Appending to an array that doubles when full is cheap on average. The copies made during $n$ appends add up to

$$
1 + 2 + 4 + \dots + 2^{k} < 2n, \qquad 2^k < n
$$

The total work is below $3n$ with the $n$ writes included, so each append costs $O(1)$ amortized. A single append can still cost $O(n)$.

The cache explains the gap between scans. With a cache line of $B$ bytes, a cold scan of $n$ elements of size $s$ causes about

$$
\frac{n s}{B} \ \text{misses for an array, and up to } n \ \text{misses for a list}
$$

With $s = 8$ and $B = 64$, the array misses once per 8 elements. The hardware prefetcher often hides even some of those misses.

**Intuition:** An array is a row of numbered lockers, so I can walk straight to number 57. A linked list is a treasure hunt, where each clue tells me only where the next clue is.

**When I would pick a list:** I use one when I already hold the node and must move or remove it often. An LRU cache is the standard case, because a hash map finds the node and a doubly linked list moves it to the front in $O(1)$. I also mention that elements in a list do not move in memory, so pointers to them stay valid.

**Next follow-up: If middle inserts are frequent, is a linked list faster?** Often it is not. The list still walks $O(n)$ nodes to find the position, and each step can miss the cache. The array shifts $n/2$ elements on average for a random position, but a block move is very fast. The list wins only when I already hold the node, or when the elements are large and costly to move.

**Second follow-up: How would you build a queue?** I would use a circular buffer on an array, which gives $O(1)$ enqueue (amortized if it grows) and $O(1)$ dequeue with good cache use. In Python I use `collections.deque`, because `list.pop(0)` shifts every element.

## Rapid-fire questions

1. **What is a race condition?** The result depends on the timing of threads, and some timings give a wrong result.
2. **What is a data race?** Two threads access the same memory at once without synchronization, and at least one of them writes. In C++ this is undefined behavior.
3. **Can a program have a race condition without a data race?** Yes. A check followed by an action can use two properly locked calls and still go wrong between them.
4. **What is a critical section?** It is the code that must run in one thread at a time because it touches shared state.
5. **How do a mutex and a semaphore differ?** A mutex has one owner, and the owner releases it. A semaphore is a counter that admits up to $k$ threads, and any thread may signal it.
6. **When do you use a condition variable?** I use one when a thread must sleep until some state becomes true. I always wait in a loop, because wakeups can be spurious and the state can change again.
7. **What is a reentrant lock?** The thread that holds it can take it again without blocking, and it must release it the same number of times.
8. **When does a read-write lock help?** It helps when reads are much more common than writes and each read holds the lock for a while. Otherwise its bookkeeping costs more than it saves.
9. **What does Java's `volatile` do?** It makes writes visible to other threads and restricts reordering. It does not make `count++` atomic.
10. **What is compare-and-swap?** It is an atomic instruction that writes a new value only if the current value equals the expected one. A caller retries in a loop when it fails.
11. **What is the ABA problem?** A value changes from A to B and back to A, so a compare-and-swap succeeds although the state changed. A version counter fixes it.
12. **How do a process and a thread differ?** A process has its own address space. Threads in one process share the heap, but each has its own stack and registers.
13. **How do concurrency and parallelism differ?** Concurrency means that tasks overlap in time. Parallelism means that they run at the same instant on different cores.
14. **What are the four conditions for a deadlock?** They are mutual exclusion, hold and wait, no preemption, and circular wait.
15. **What is priority inversion?** A high-priority thread waits for a lock held by a low-priority one, while medium-priority threads keep the holder from running. Priority inheritance fixes it.
16. **How large should a thread pool be?** For compute-bound work, use about the number of cores $N$. For work that waits, a common estimate is $N(1 + W/C)$, where $W$ is wait time and $C$ is compute time.
17. **What limits the speedup from more threads?** Amdahl's law gives $S = 1 / ((1-p) + p/N)$ for a parallel fraction $p$. With $p = 0.9$ the speedup can never pass 10.
18. **What does a hash map cost?** Lookup, insert and delete are $O(1)$ on average. The worst case is $O(n)$ when keys collide, or $O(\log n)$ in Java 8 and later when a large bucket becomes a tree of comparable keys.
19. **How do a stack and a queue differ?** A stack removes the newest item first, and a queue removes the oldest item first.
20. **How do you find a cycle in a linked list?** Move one pointer by one step and another by two. They meet exactly when a cycle exists, in $O(n)$ time and $O(1)$ space.
21. **How do Java's `HashMap` and `ConcurrentHashMap` differ?** `HashMap` is not thread safe. `ConcurrentHashMap` lets reads run without locking and lets writers to different buckets proceed together.
22. **Why does binary search need an array?** It jumps to the middle in $O(1)$. A linked list needs $O(n)$ steps to reach the middle, so the advantage is lost.

## Mistakes to avoid

- **Vague definition:** "Thread safe means it works with threads" says nothing. Mention correctness under any interleaving.
- **Stopping at the deadlock definition:** The next question is almost always about fixes, so have three strategies ready.
- **Claiming that list inserts are always $O(1)$:** That holds only when you already have the node.
- **Forgetting back-off:** Timed locks without random back-off can turn a deadlock into a livelock.
- **Talking too long:** Each extra minute here comes out of the coding time.
