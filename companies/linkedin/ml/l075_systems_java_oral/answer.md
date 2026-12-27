# l075 answer bank: Spoken systems and Java fundamentals

## How to run the block

- **Shape of an answer:** Give a one-sentence definition of each side, then the rule about ownership or lifetime, and then one use case that shows the contrast.
- **Length:** Stop after 60 to 90 seconds. Coding comes next, so let the interviewer ask for more.
- **Scope:** Say when a statement is about Java and when it is about operating systems in general. This prevents most wrong claims.
- **Numbers:** The worked numbers below are practice data. They are not measurements.
- **Java code:** The snippets were not compiled for this bank, because the machine had no Java runtime. Compile them once as part of the practice drill.

## Part A: Memory

### 1. Heap and stack

**One breath:** Each thread has a stack of call frames that hold local variables, parameters and return information. The heap is a shared area for data whose lifetime does not follow one call. A frame disappears when its function returns, while a heap object stays until something frees it.

**Math:** Stack allocation moves one pointer, so it costs $O(1)$ and frees memory in last-in, first-out order. If the stack holds $S$ bytes and each frame uses $f$ bytes, the deepest recursion is about

$$
d_{\max} \approx \frac{S}{f}
$$

With $S = 1$ MiB and $f = 100$ bytes, $d_{\max} \approx 1{,}048{,}576 / 100 \approx 10{,}000$ calls.

| Point | Stack | Heap |
|---|---|---|
| Holds | Call frames, locals, parameters, return addresses | Dynamic objects and arrays |
| Freed by | Function return | Manual free, reference counting or a garbage collector |
| Shared | Normally used by one thread | Shared by all threads of the process |
| Speed | Very fast, with good cache locality | Usually slower, because an allocator or collector does work |
| Size | Small and fixed or bounded per thread | Large, limited by configuration and memory |
| Typical failure | Stack overflow | Leak, fragmentation or out of memory |

**Intuition:** The stack is like a pile of plates, because you only add or remove at the top. The heap is like a storage room, where any item can stay for any time but someone must track the free space.

**Failures to name:**

- Deep recursion or a very large local array overflows the stack.
- In C or C++, a missing free leaks memory. A pointer that is used after the free causes undefined behavior.
- Mixed object sizes can fragment the heap, so a large request may fail even though the total free space is enough.

**Next follow-up:** Is heap memory itself slower than stack memory?

**Answer:** No, both use the same physical memory. The stack is faster to allocate, and its top is usually already in the CPU cache. Heap data often needs an extra pointer step and may be spread out. A modern JVM also allocates small objects quickly, because each thread bumps a pointer inside its own buffer. The larger cost is garbage collection and cache misses.

### 2. The JVM view and garbage collection

**One breath:** In Java, each thread has frames that hold primitive locals and references, and objects and arrays live on the shared heap. When a method returns, its frame goes away, but an object that it created may live on. The collector may free an object only when no live thread can reach it.

**Math:** Let $R$ be the set of roots, such as references in active frames, static fields and native handles. The live set is

$$
L = \{\, o : o \text{ can be reached by references from some } r \in R \,\}
$$

An object is eligible for collection when $o \notin L$. The mark phase visits live objects, so its cost grows with the size of $L$ and its references, and not with the amount of garbage.

**Intuition:** The end of a variable's scope and the end of an object's life are different events. A returned object is still reachable through the caller's reference.

**Where things live:**

- A primitive local is in the frame. A primitive field is inside its object on the heap.
- A local variable of a class type holds a reference. The object itself is on the heap.
- In HotSpot, static fields are stored with the `Class` object on the heap, and class metadata is in Metaspace, which is native memory.

**Next follow-up:** How can Java leak memory if it has a garbage collector?

**Answer:** A leak in Java is an object that the program no longer needs but still reaches. Common causes are a static map that only grows, a cache with no eviction, a listener that is never removed and a `ThreadLocal` value left in a pooled thread. I would compare two heap dumps, find the class that grows and follow its path back to a root. The fix is a size limit, an eviction rule or an explicit removal.

**Practice prompt:** A method creates an object, stores it in a static list and returns. The frame is gone, but the static field is a root and the list still holds the object. The collector cannot free it until the program removes it from the list.

**Deeper follow-up:** Does Java ever avoid the heap for an object?

**Answer:** The logical model puts objects on the heap. HotSpot's compiler can use escape analysis to prove that an object never leaves a method. It can then replace the object with its fields in registers or in the frame. The program's behavior stays the same, so I never rely on it for correctness.

### 3. Virtual memory

**One breath:** Virtual memory gives each process its own address space, and the hardware translates those addresses to physical memory. The operating system keeps the mapping in page tables with access permissions. This gives isolation, controlled sharing and loading on demand, and swapping to disk is only one use of it.

**Math:** With 4 KiB pages, the low 12 bits of an address are the offset inside the page. A 48-bit address therefore has $48 - 12 = 36$ bits of page number. A flat table with 8-byte entries would need

$$
2^{36} \times 8 = 2^{39} \text{ bytes} = 512 \text{ GiB per process}
$$

This is why x86-64 uses a tree of 4 levels with 9 bits each, and only the used parts exist. The TLB is a small hardware cache of recent translations. If $h$ is its hit rate, $t$ the TLB lookup time, $m$ the memory access time and $k$ the number of levels, the average access time is

$$
T = h\,(t + m) + (1-h)\,\bigl(t + (k+1)\,m\bigr)
$$

With $h=0.98$, $t=1$ ns, $m=100$ ns and $k=4$, we get $T = 0.98 \times 101 + 0.02 \times 501 = 109$ ns. This simple model ignores data caches and page-walk caches.

**Intuition:** The program uses apartment numbers, and the building office keeps the list that maps each number to a real room. Two buildings can both have apartment 12, and the office can also give two numbers the same room when sharing is wanted.

**Next follow-up:** What happens on a page fault?

**Answer:** The CPU finds no valid mapping or a permission problem, so it traps into the kernel. The kernel checks whether the address is legal for this process.

1. If the access is legal and the page only needs a mapping, the kernel assigns a frame. This is a minor fault, and first use of new memory is a common example.
2. If the data is on disk, the kernel reads it in first. This is a major fault, and it is much slower.
3. If a write hits a copy-on-write page, the kernel copies the page and maps the copy as writable.
4. If the access is illegal, the kernel sends a signal such as SIGSEGV, which normally ends the process.

In the first three cases, the CPU then runs the same instruction again.

**Deeper follow-up:** What is thrashing, and when do huge pages help?

**Answer:** Thrashing happens when the pages in active use do not fit in physical memory, so the system spends its time moving pages. The fix is less memory use, fewer processes or more memory. A 2 MiB huge page covers 512 times as much memory per TLB entry as a 4 KiB page. This helps large heaps and scans, but it can waste memory and make allocation harder.

## Part B: Threads and processes

### 4. Threads and processes

**One breath:** A process is a running program that owns a virtual address space and resources, such as open files and a security identity. A thread is a path of execution inside a process. Threads share the heap, the code and the open files, but each keeps a private stack, program counter and set of registers. Two threads can hold local references to the same heap object, so a shared object that changes still needs synchronization.

**Math:** Threads speed up only the parallel part of the work. If $s$ is the serial fraction and $N$ is the number of cores, Amdahl's law gives

$$
\text{Speedup}(N) = \frac{1}{s + \frac{1-s}{N}}
$$

With $s = 0.1$ and $N = 8$, the speedup is $1/(0.1 + 0.1125) \approx 4.7$. The limit for any number of cores is $1/s = 10$. Time spent waiting for a shared lock acts like serial work.

| Point | Threads in one process | Separate processes |
|---|---|---|
| Memory | Shared address space | Separate address spaces |
| Creation | Usually cheaper | Usually more expensive |
| Switching | No change of address space | Changes the address space, which can cost TLB misses |
| Communication | Direct reads and writes, with synchronization | Pipes, sockets, message queues or shared memory |
| Failure | A native crash or memory corruption can end them all | Other processes normally keep running |

**Intuition:** Threads are cooks in one kitchen. They hand things over quickly, but they can also collide. Processes are separate kitchens that exchange orders through a window.

**Next follow-up:** When would you choose processes?

**Answer:** I choose processes when a failure must stay contained, when parts need different permissions or when I run code that I do not trust. A browser that isolates sites is a good example. I choose threads when workers share a large in-memory structure and exchange data often. In standard CPython, the global interpreter lock lets one thread run Python bytecode at a time. CPU-heavy pure Python work therefore often uses processes.

**Deeper follow-up:** Does a crashing thread always end the process?

**Answer:** A memory fault in native code normally ends the whole process. An uncaught Java exception ends only its own thread. The JVM keeps running while another non-daemon thread is alive. The danger is that the dead thread may leave shared state half changed.

### 5. Communication between processes

**One breath:** Processes cannot read each other's memory by default, so they use a channel that the operating system provides. Pipes, sockets and message queues move messages, and shared memory maps the same physical pages into both processes.

**Math:** A pipe usually copies the data twice, once into the kernel and once out. For $n$ bytes at copy bandwidth $B$ with a fixed system call cost $c$ on each side, the cost is about

$$
T_{\text{pipe}} \approx 2c + \frac{2n}{B}
$$

Shared memory removes these two copies, but the processes still pay for synchronization. The gain therefore grows with $n$.

**Intuition:** A pipe is like mailing a copy of a document. Shared memory is like one whiteboard that both people can see, so they must agree on who writes.

**Next follow-up:** Which one would you choose?

**Answer:** I choose a socket if the two sides may later run on different machines. I choose a pipe for a simple stream between a parent and a child. I choose shared memory for large data on one machine when the copies are a measured cost. I then need a lock or semaphore that works across processes, and a plan for a process that dies while it holds the lock.

**Deeper follow-up:** What does `fork` copy?

**Answer:** It copies the page tables and marks private writable pages as copy-on-write, so the data is copied only when someone writes. In a program with many threads, only the calling thread exists in the child. A lock that another thread held stays locked in the child, so the child should call `exec` soon.

## Part C: Synchronization

### 6. Mutex and race conditions

**One breath:** A mutex lets one thread at a time enter a critical section. The thread that locks it owns it and should be the one that unlocks it. I use it to protect shared data that can change.

**Math:** Let $C(t)$ be the number of threads inside the critical section at time $t$. The mutex guarantees

$$
0 \le C(t) \le 1 \quad \text{for all } t
$$

Without it, `count++` is three steps, which are read, add and write. Two threads that each run it $n$ times can lose updates. For $n \ge 2$ and simple interleaving of these steps, the final value is anywhere from $2$ to $2n$. With $n = 1{,}000$, that is from 2 to 2,000.

**Trace of one lost update:** The counter starts at 5.

| Step | Thread A | Thread B | Counter |
|---|---|---|---|
| 1 | reads 5 | | 5 |
| 2 | | reads 5 | 5 |
| 3 | writes 6 | | 6 |
| 4 | | writes 6 | 6 |

Two increments ran, but the counter rose by only one.

**Intuition:** A mutex is the single key to a room. The person who took the key must bring it back.

**Next follow-up:** What does a lock give you besides exclusion?

**Answer:** It also gives visibility and ordering. In Java, an unlock happens before every later lock of the same monitor, so the next thread sees the earlier writes. A `volatile` field gives visibility too, but it does not make `count++` atomic. For a single counter I would use `AtomicInteger`, and for several fields that must agree I would use a lock.

**Deeper follow-up:** How do `synchronized` and `ReentrantLock` differ?

**Answer:** Both are reentrant, so the owner can lock again without blocking itself. A `synchronized` block releases its lock automatically, even when an exception leaves the block. A `ReentrantLock` needs `unlock()` in a `finally` block. In return it offers `tryLock`, a timeout, interruptible waiting and optional fairness.

### 7. Semaphore

**One breath:** A semaphore keeps a count of permits that never goes below zero. Acquire takes a permit or waits when none is left, and release returns a permit and may wake a waiter. I use it to limit how many threads use a resource, or to signal that something is ready.

**Math:** Let $P_0$ be the initial permits, $A$ the completed acquires and $R$ the releases. The available count is

$$
P = P_0 - A + R \ge 0
$$

If every release matches an earlier successful acquire, $A - R$ is the number of permits in use, and it never exceeds $P_0$. An extra release breaks this link. $P$ is then one too high, so one thread too many can enter.

Little's law helps choose $P_0$. With arrival rate $\lambda$ and mean holding time $W$, the mean number in use is

$$
N = \lambda W
$$

For 200 requests per second that each hold a connection for 50 ms, $N = 200 \times 0.05 = 10$. I would set the pool above 10 to absorb bursts, and keep it below the limit of the database.

**Intuition:** A semaphore is a parking lot with a counter at the gate. The counter tracks free spaces and does not record which car belongs to whom.

**Next follow-up:** Is a binary semaphore the same as a mutex?

**Answer:** No, because a binary semaphore does not automatically enforce an owner. One thread may acquire it and another may release it, which is useful for signaling. That freedom is a risk for a critical section, because a wrong release lets a second thread in. A mutex can also offer reentrancy and priority inheritance, since the system knows the owner. In Java, `ReentrantLock` throws `IllegalMonitorStateException` when a thread that is not the owner unlocks it. Java's `Semaphore` accepts the release, and its count can even rise above the starting value.

**Deeper follow-up:** How do you keep the count correct when a worker throws?

**Answer:** I acquire before the `try` block and release in `finally`. If the acquire is interrupted, the code never enters `try`, so it does not release a permit that it never had.

```java
semaphore.acquire();          // may throw, and then no permit is held
try {
    useConnection();          // may throw
} finally {
    semaphore.release();      // runs once for each successful acquire
}
```

With a timed `tryAcquire`, I enter the `try` block only when the call returns true.

**Trace of two workers with one permit:**

| Step | Event | Permits | In use |
|---|---|---|---|
| 1 | Start | 1 | 0 |
| 2 | Worker A acquires | 0 | 1 |
| 3 | Worker B waits | 0 | 1 |
| 4 | Worker A throws, and `finally` releases | 1 | 0 |
| 5 | Worker B acquires | 0 | 1 |
| 6 | Worker B finishes and releases | 1 | 0 |

There are two successful acquires and two releases, so the count returns to 1. Without `finally`, step 4 would keep the permit and worker B would wait forever. If worker A released twice, the count would end at 2 and the limit would be broken.

**When each one fits:** I use a mutex when threads change shared state and must take turns. I use a counting semaphore when up to $P_0$ threads may work at once, such as with a pool of database connections. The semaphore limits how many threads enter, so the pool's own list of free connections still needs a lock or a thread-safe queue.

### 8. Deadlock and other misuse

**One breath:** A deadlock is a cycle of threads in which each one holds something that the next one needs. The usual fix is to take all locks in one global order.

**Math:** Four conditions must hold together, which are mutual exclusion, hold and wait, no preemption and circular wait. Give each lock a rank $r$, and require that a thread holding lock $a$ may take lock $b$ only if $r(b) > r(a)$. A cycle would then need

$$
r(l_1) < r(l_2) < \dots < r(l_n) < r(l_1)
$$

This is impossible, so circular wait cannot occur among these locks.

**Intuition:** Two people meet, one has the pen and the other has the paper. Each waits for the other item, so nobody writes. If both must always take the pen first, one of them finishes.

**Next follow-up:** A service is stuck. How do you tell whether it is a deadlock?

**Answer:** I take several thread dumps a few seconds apart, for example with `jstack`. A deadlock shows the same threads blocked on each other in every dump, and the JVM reports cycles that involve monitors or `ReentrantLock`. It does not find a lost semaphore permit in this way, because a permit has no owner. For that case I log acquires and releases and watch the number of permits in use.

**Other failures to name:**

- **Missed release:** Other threads wait forever, so I release in `finally` or use a scoped lock.
- **Race condition:** One code path reads or writes the shared data without the lock. Every path must use the same lock.
- **Starvation:** One thread keeps losing the competition for a lock. A fair lock helps but lowers throughput.
- **Livelock:** Threads keep reacting to each other and make no progress. Random backoff helps.
- **Priority inversion:** A low-priority thread holds a lock that a high-priority thread needs. Priority inheritance raises the owner for a short time.

## Part D: Java objects and nested classes

### 9. Objects

**One breath:** A class is the definition, and an object is one instance of it at run time. An object has identity, state in its fields and behavior through its methods. A variable holds a reference to the object, and several references can point to the same object.

**Math:** Reference equality compares identity, and `equals` compares meaning. The required rule for hash collections is

$$
a.\text{equals}(b) \;\Rightarrow\; a.\text{hashCode}() = b.\text{hashCode}()
$$

The reverse does not hold, because two different objects may share a hash code.

**Intuition:** A class is a house plan, an object is a house and a reference is a note with the address. Copying the note does not build a second house, and losing one note does not remove the house.

**Next follow-up:** Is Java pass by reference?

**Answer:** No, Java always passes by value. For an object, the value is a copy of the reference. The method can change the object through that copy, and the caller sees the change. If the method assigns a new object to its parameter, the caller's variable does not change.

**Deeper follow-up:** Two variables refer to one object, and one goes out of scope. What happens?

**Answer:** Nothing happens to the object, because the other reference still reaches it. It becomes eligible for collection only when no live path reaches it. The collector then decides when to reclaim it, and Java gives no fixed time for this.

### 10. Inner and static nested classes

**One breath:** A non-static inner class belongs to one enclosing object and can use that object's fields directly. A static nested class has no enclosing object. I make a helper static by default, and I use an inner class only when each helper needs the state of its outer object.

**Math:** The choice affects the live set from concept 2. An inner object that uses its outer object holds a hidden reference to it, so

$$
\text{inner} \in L \;\Rightarrow\; \text{outer} \in L
$$

If a long-lived list keeps $n$ inner objects from $n$ different outer objects of size $s$, it can keep about $n \cdot s$ extra bytes alive.

**Intuition:** An inner class is like a remote control that is paired with one television. A static nested class is like a battery, which belongs to the same product line but works without a particular television.

**Example:** An iterator must read the collection that it walks over, so it is a natural inner class. A linked-list node only stores a value and a link, so it should be static.

```java
import java.util.Iterator;
import java.util.NoSuchElementException;

final class Bag implements Iterable<Integer> {
    private Node head;

    // A node needs no Bag, so it is static.
    private static final class Node {
        final int value;
        final Node next;
        Node(int value, Node next) { this.value = value; this.next = next; }
    }

    // A cursor reads the head of one particular Bag, so it is an inner class.
    private final class Cursor implements Iterator<Integer> {
        private Node current = head;      // this is Bag.this.head
        public boolean hasNext() { return current != null; }
        public Integer next() {
            if (current == null) throw new NoSuchElementException();
            int v = current.value;
            current = current.next;
            return v;
        }
    }

    void add(int value) { head = new Node(value, head); }

    public Iterator<Integer> iterator() { return new Cursor(); }

    static Bag create() {
        Bag local = new Bag();
        local.add(7);
        return local;                     // the frame ends, the object lives on
    }

    public static void main(String[] args) {
        Bag a = Bag.create();
        Bag b = a;                        // two references, one object
        b.add(9);
        for (int v : a) System.out.println(v);   // prints 9, then 7
    }
}
```

**Which references stay valid:** The variable `local` ends when `create` returns. The Bag object lives on, because `a` holds the returned reference. The variable `b` is a copy of that reference, so a change through `b` is visible through `a`.

**Next follow-up:** Why is static the better default?

**Answer:** An inner object can carry a hidden reference to its outer object, which costs memory and can keep a large outer object alive. It also needs an outer object before it can be created, with syntax such as `outer.new Inner()`. A static nested class shows its needs in its constructor and is easier to test. If it needs an outer object, I pass that object in explicitly.

**Deeper follow-up:** Do anonymous classes and lambdas behave the same way?

**Answer:** An anonymous class in an instance method has an enclosing object, much like an inner class. A lambda captures `this` only if its body uses `this` or an instance member. In both, a captured local variable must be final or effectively final. Recent `javac` versions can also drop the hidden field from an inner class that never uses it, but I do not depend on that.

## Rapid fire

1. **What is in a stack frame?** It holds the locals, the parameters, saved registers and the return address.
2. **Do threads share a stack?** No, each thread has its own stack. The stacks still sit in one address space, so native code can reach another thread's stack through a pointer.
3. **What does Java throw when recursion is too deep?** It throws `StackOverflowError`.
4. **What does Java throw when the heap is full?** It throws `OutOfMemoryError` after the collector cannot free enough space.
5. **Do 1,000 threads with 1 MiB stacks use 1 GiB of RAM?** They reserve about 1 GiB of virtual addresses. Physical memory is used only for the pages that they touch.
6. **What is fragmentation?** Internal fragmentation is waste inside an allocated block. External fragmentation is free space split into pieces that are too small.
7. **How does reference counting fail?** Objects that point to each other in a cycle never reach a count of zero, so a separate cycle collector or weak references are needed.
8. **What is the generational idea in garbage collection?** Most objects die young, so the collector checks a small young area often and the old area rarely.
9. **What is a context switch?** The kernel saves the state of one thread and loads the state of another. Cold caches often cost more than the switch itself.
10. **Concurrency or parallelism?** Concurrency means that several tasks make progress in the same period. Parallelism means that they run at the same instant on different cores.
11. **What is a thread pool for?** It reuses threads, limits how many run and avoids the cost of creating one per task.
12. **How large should a pool be?** CPU-bound work needs about one thread per core. Work that waits needs about $N_{\text{cores}} \times (1 + W/C)$ threads, where $W$ is wait time and $C$ is compute time.
13. **What is a Java virtual thread?** It is a light thread that the JVM schedules onto a few operating system threads. It became a final feature in Java 21 and suits work that mostly waits.
14. **When is a spinlock better than a mutex?** It is better when the wait is shorter than a context switch and the owner is running on another core.
15. **Mutex or condition variable?** A mutex protects state, and a condition variable lets a thread sleep until that state changes.
16. **Why call `wait` in a loop?** A thread can wake without a signal, or another thread can change the state first. The loop checks the condition again.
17. **What does a read-write lock do?** It allows many readers or one writer. It helps when reads are frequent and hold the lock long enough to cover its extra cost.
18. **Can one thread deadlock alone?** Yes, if it locks a non-reentrant lock twice or takes the only permit of a semaphore twice.
19. **What is compare-and-swap?** It is an atomic instruction that writes a new value only if the current value matches the expected one. Atomic counters are built on it.
20. **What does the TLB store?** It stores recent translations from virtual pages to physical frames.
21. **Can two processes use the same virtual address?** Yes, and it normally maps to different physical memory in each process.
22. **What is the difference between a segmentation fault and a page fault?** A page fault is a trap that the kernel can often resolve. A segmentation fault is what the program receives when the access is not allowed.
23. **What does `==` compare for Java objects?** It compares references, so it asks whether both sides are the same object.
24. **Can an object be garbage while objects still point to it?** Yes, if those objects cannot be reached from a root either. This is why cycles are not a leak in Java.
25. **Which JDK class is a static nested class?** `AbstractMap.SimpleEntry` is one, because an entry can exist without a map.
26. **How do you create an inner object from outside?** You write `outer.new Inner()`, because the inner object needs an enclosing object.

## Lines to avoid

- "Objects always live on the heap and locals on the stack." Say that this is Java's logical model, because the compiler may change the physical layout.
- "Virtual memory means swap." Lead with address translation and isolation.
- "A mutex is a semaphore with a count of one." Mention ownership.
- "Garbage collection prevents leaks." Say that it frees only objects that cannot be reached.
- "Threads are always faster than processes." Contention on a lock or a cache line can remove the gain.

## Self-check before the call

1. Each of the six reported topics has a spoken answer under 90 seconds.
2. Each answer names an owner or a lifetime rule.
3. Each answer ends with one concrete use case.
4. The mutex and semaphore answer mentions ownership, `finally` and lock order.
5. The inner class answer has an example that can be said without code.
