# p018: Reusable cyclic barrier, solution

**Clarifying questions:**

- Which tools may I use: a mutex and condition variable, only a mutex, or only atomic instructions?
- Do the same threads join every round, or can more threads than `parties` share the barrier?
- Should `wait()` return anything, such as the arrival index?
- Are timeouts, thread failures and a per-round action in scope?
- Are there more threads than cores? The answer decides whether polling is acceptable.

**Brute force:** Give every round its own counter that is never reset. A call takes the next ticket $k$, belongs to round $\lfloor k/P \rfloor$, and polls until that round has $P$ arrivals. This is correct because rounds share nothing. With an array of counters it needs $O(R)$ memory for $R$ rounds, and the waiting threads burn processor time. The test file uses a compact form of it as the reference.

**Optimal approach:** Keep two numbers under one mutex, which are the arrivals in the current round and a generation number that counts finished rounds.

1. A thread takes the mutex, copies the generation number and adds 1 to the arrivals.
2. If it is the last arrival, it sets the arrivals to 0, adds 1 to the generation and wakes everyone.
3. Otherwise it waits while the generation still equals its copy.

The key insight is that a waiter needs a condition that stays true once it becomes true. "The generation has moved past my copy" has this property. "The arrival count is 0" does not, because a fast thread can start the next round and make the count 1 before a slow waiter looks.

**Why it is optimal:** The barrier needs only a constant number of machine words, and some shared state is required. After $k$ arrivals in a round, for $k = 0, \dots, P-1$, the barrier must still wait for exactly $P-k$ more. These $P$ situations need different future behavior, so they need $P$ different states, which is at least $\lceil \log_2 P \rceil$ bits. For time, each of the $P$ calls must do at least one step, so a round costs $\Omega(P)$ total work. The design does $O(P)$ updates and wake-ups in a round, ignoring lock contention and wake-ups without a reason.

**Complexity:** Each call does $O(1)$ work under the mutex, except the last arrival, which wakes $P-1$ threads in $O(P)$. The barrier's own state is $O(1)$. The runtime also keeps a queue of up to $P-1$ waiting threads. The driver uses $O(P + R)$ memory for its threads and its counters. It does $O(PR)$ total work in the rounds, plus $O(P)$ work to start and join the threads.

**Variants:**

- **Plain locks only:** Each waiter creates its own lock, closes it, adds it to a shared list and then tries to take it again, so it blocks. The last arrival swaps the list for an empty one and releases every lock in the old list. No generation number is needed, because each waiter blocks on a lock that only its own round can open. The state is $O(P)$. This depends on `threading.Lock` allowing release by another thread. A C++ `std::mutex` does not allow that, so there you would use a semaphore. Python's own `Condition` is built in a similar way.
- **No sleeping:** The arrival step is the same, and the waiter reads the generation in a loop. `time.sleep(0)` gives up the time slice between reads. The lock covers only the counter update, where C++ would use one atomic instruction.
- **C++:** `cyclic_barrier.cpp` holds both versions and a small test. It builds with `c++ -std=c++17 -Wall -Wextra -pthread`. I ran it on macOS, plain and under ThreadSanitizer, and all checks passed. The atomic version decrements a counter with `fetch_sub`. The last arrival refills the counter first and then stores the new phase with release ordering. Waiters load the phase with acquire ordering.
- **Fixed team in the atomic version:** The decrement and the refill are two separate steps there. An extra thread could arrive between them and be lost. The mutex versions do both in one critical section, so they accept extra threads.

**Follow-ups:**

1. **Meaning of low-level:** Ask before coding. I would offer three levels, which are a mutex with a condition variable, plain locks or semaphores, and atomics with polling or a futex. The source gives no answer, so I would start with the first level and then go down.
2. **Fast thread re-enters:** With only a counter, the fast thread raises the count from 0 to 1. A slow waiter then sees a nonzero count and goes back to sleep. The next round can never fill, so the team is stuck. The generation number prevents this, because the old round's waiters compare against their own copy.
3. **Sleep and wake in the OS:** The waiter is put on a wait queue and marked as not runnable, so the scheduler gives its core to another thread. A wake-up makes it runnable again, and it must then take the mutex. On Linux these waits are built on the futex system call, which sleeps only if a memory word still holds an expected value. macOS offers a similar public call, `os_sync_wait_on_address`, from version 14.4. The macOS SDK I checked has no `pthread_barrier` functions, so a hand-built barrier is a realistic task there.
4. **Visibility of writes:** Yes. Each arrival releases the mutex, and each thread takes the mutex again before it returns. Everything written before any arrival therefore happens before every return in that round. In the atomic version, the acquire-release decrement and the release store of the phase give the same guarantee.
5. **Timeout or dead thread:** Add a broken flag to each generation. A waiter that times out marks its generation as broken, wakes everyone and raises an error. The other waiters also raise, because that round can no longer complete as planned. A `reset()` starts a fresh generation. One detail needs care: a waiter whose generation has already completed must return normally, even if its timer has also expired.
6. **Action per round:** The last arrival runs the action before it changes the generation, so the others are still held. If the action raises, the barrier must be marked as broken, or the rest would wait forever. Running it under the mutex is simple, but the action must not call `wait()` on the same barrier.
7. **Many cores:** All arrivals update one counter, so they run one after another and the shared cache line moves between cores. A tree of small barriers lets groups arrive in parallel, and the longest chain of steps falls from $O(P)$ to $O(\log P)$. Polling suits short waits with a core for each thread. Sleeping suits long waits or more threads than cores. A common mix polls briefly and then sleeps.
8. **Processes or machines:** Between processes, put the state in shared memory with process-shared synchronization objects. Between machines, a coordinator records which worker has arrived in which generation. Messages must carry the generation number and the worker id, so that a repeated message is not counted twice. Timeouts and membership changes then become part of the basic design.

**Pitfalls:**

- Do not wait on "the count is 0" or "the count equals P". Both can change again before a slow waiter looks.
- Use `while` and not `if` around the condition wait, because a wake-up may come without a reason.
- Call `notify_all`. A single `notify` wakes one waiter and leaves the rest blocked.
- Copy the generation before you add the arrival, inside the same critical section.
- Reset the count and advance the generation in one critical section.
- In the plain-lock version, close the gate before you add it to the list. Release the mutex before you block on the gate.
- A boolean phase works for a fixed team, because nobody can finish round $r+1$ until every thread has left round $r$. It is not safe when extra threads can fill two rounds while one waiter sleeps. A 32-bit phase can wrap around, but a fixed team is never more than one phase behind.
- Passing tests do not prove that concurrent code is correct. State the invariant and argue from it.

**How to say it in the interview:**

1. "First I want to confirm which building blocks I may use, because low-level could mean a mutex and condition variable, or only atomics."
2. "The hard part is reuse. A fast thread can re-enter before slow threads have left, so a counter alone mixes two rounds."
3. "I keep an arrival count and a generation number under one mutex. A waiter copies the generation and waits until it changes."
4. "The last arrival resets the count, advances the generation and wakes everyone, all in one critical section."
5. "I will trace two parties. A waits in generation 0, B completes it, and B re-enters generation 1 before A wakes. A sees 1, which differs from its copy of 0, so it leaves correctly."
6. "The state is constant, and each release wakes P minus 1 threads. If you want to go lower, I can replace the sleep with an atomic counter and a phase that waiters poll."
