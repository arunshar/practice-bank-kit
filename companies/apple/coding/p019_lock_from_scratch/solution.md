# Solution p019: Lock without built-in primitives

**Clarifying questions:**

- Which building blocks may I use? I would ask for an atomic compare-and-swap or test-and-set. If even that is banned, I need the versions with plain reads and writes.
- How many threads compete, and is that number known in advance?
- How long is the protected code? A short section suits spinning, and a long one needs sleeping.
- Must the lock be fair, reentrant or support a timeout?
- May a thread release a lock that another thread holds?
- Which language and which memory model do we assume?

**Brute force:** The first idea is a flag: wait while `held` is true, then set it to true. Each step costs $O(1)$, but the lock is wrong. Threads A and B can both read `held` as false before either one writes it, and then both enter. The read and the write must happen as one step.

**Optimal approach:** Use one atomic operation that writes the flag and also reports what was there before. If the flag was free, the caller now holds the lock. If it was taken, nothing changed for the holder, and the caller tries again. When several threads run the operation at the same moment, the hardware puts them in some order, so exactly one of them sees "free".

1. `acquire` runs the atomic step. On success it returns.
2. On failure it yields the processor. After 32 failures it sleeps for a short time that doubles up to one millisecond.
3. `release` checks that the caller is the holder, and then clears the flag.

In `solution.py` the atomic step is `dict.setdefault(key, claim)`. It stores my claim if the key is missing, and it returns the claim that is in the dict afterwards. I hold the lock exactly when the returned object is mine. The claim is a new list for each call, and I compare with `is`. A comparison of thread ids would let the holder take its own lock twice.

This is a model of a hardware instruction. It works because the standard CPython build does not switch threads inside that C call. The interpreter's own lock gives that promise, so I would say this openly. `spin_lock.hpp` holds the real version on `std::atomic`.

**Why it is optimal:** An uncontended `acquire` and a `release` each take a constant number of steps, so only the constant could improve. Two short arguments show that the parts are needed.

- **A shared write is needed:** Suppose thread A could take a free lock without writing any shared memory. Pause A inside the protected code. Thread B sees the same memory as if A had never run, so B also enters. That breaks exclusion.
- **One bit of state is needed:** A single attempt must fail on a held lock and succeed on a free lock. The two cases must therefore look different in shared memory. One flag bit does this, and the owner id is extra data for error checks.

**Complexity:** Let $n$ be the number of threads.

| Class | Uncontended acquire | Release | Shared memory | Order |
|---|---|---|---|---|
| `BasicLock` | $O(1)$ | $O(1)$ | $O(1)$ | none |
| `FairLock` | $O(1)$ | $O(1)$ | $O(1)$ | first come, first served |
| `ReentrantLock` | $O(1)$ | $O(1)$ | $O(1)$ | none |
| `TwoThreadLock` | $O(1)$ | $O(1)$ | $O(1)$ | a waiting side is passed at most once |
| `ManyThreadLock` | $O(n)$ | $O(1)$ | $O(n)$ | first come, first served after the number is visible |

The waiting time under contention depends on how long the holders keep the lock. `BasicLock` has no upper limit on the number of attempts.

**Variants:**

- **Arrival order (`FairLock`):** This is a ticket lock. An atomic counter hands out tickets, and a thread enters when `serving` equals its ticket. Only the holder adds one to `serving`, so that addition needs no protection. `release` clears the owner before it advances `serving`. The other order could erase the owner id that the next thread has just written.
- **Repeated acquire (`ReentrantLock`):** It adds an owner and a depth to `BasicLock`. The check `owner == me` runs without the lock and is still safe. Only this thread ever writes its own id there, so no other thread can make the check true.
- **Two threads (`TwoThreadLock`):** This is Peterson's algorithm. Each side announces that it wants the lock, and then gives the turn to the other side. It waits while the other side wants the lock and has the turn. Suppose both are inside. Both announcements are true, and `turn` has one value. The side that wrote `turn` last gave the turn away, and it did so after both announcements were visible. It would still be waiting, which is a contradiction.
- **Fixed number of threads (`ManyThreadLock`):** This is Lamport's bakery algorithm. A thread takes a number one larger than every number it sees, and the smallest number goes first. Two threads can pick the same number, so the slot breaks the tie. The `choosing` flag covers a thread that has read the numbers but has not yet published its own. Without the flag, that thread could later appear with an equal number and a smaller slot, and enter beside the current holder. The numbers can grow without limit while the lock stays busy. Python integers handle that, but a fixed-width integer could overflow.

**Follow-ups:**

1. **Cost of waiting:** A waiting thread burns processor time and does no useful work. On one core, pure spinning is worst, because the holder cannot run until the waiter's time slice ends. On many cores, each failed compare-and-swap pulls the cache line away from the holder. Waiting with plain loads and backing off reduces that traffic. Spinning pays off when the expected wait is shorter than the cost of going to sleep and waking up.
2. **Fairness:** `BasicLock` is not fair. A thread can lose every race, and with backoff a long-waiting thread tries less often than a new one. That is starvation. The ticket lock fixes the order. Its price is that a paused thread at the head of the line blocks everyone behind it, so throughput drops when there are more threads than cores.
3. **TLS:** TLS gives secrecy, integrity and proof of the server's identity on top of TCP. In TLS 1.3 the client sends its supported ciphers, a random value and a Diffie-Hellman key share. The server answers with its choice and its own key share, and both sides compute the same secret. The server then sends its certificate, a signature over the handshake and a Finished message, all encrypted. The client checks the certificate chain, the host name, the dates and the signature, and sends its own Finished message. The data then uses fast symmetric encryption with authentication, such as AES-GCM. A full handshake takes one round trip, while TLS 1.2 usually takes two. The temporary key shares give forward secrecy, so a stolen server key does not reveal old recorded traffic. Resumption can send early data with no extra round trip, but an attacker can replay that data.
4. **Sleeping:** Keep the fast path as one atomic step in user space, and ask the kernel to park the thread only when the lock is busy. Linux offers this as a futex. The lock below uses three states, and `unlock` makes a wake-up call only if someone may be asleep. The kernel puts the thread to sleep only if the value is still 2, so a release just before the sleep is not missed.
5. **Memory order:** Taking the lock needs acquire order, so later reads and writes cannot move above it. Releasing needs release order, so earlier ones cannot move below it. Together they make each holder see everything that the previous holder wrote. Peterson and the bakery need more. A processor may let a load pass an earlier store to a different address, and then both sides can miss the other's announcement. They need sequentially consistent atomics or full fences.
6. **C++ and many cores:** `spin_lock.hpp` has a compare-and-swap spin lock that waits on plain loads, and a ticket lock. With many cores, every waiter on one variable still rereads the same cache line after each release. A queue lock such as MCS gives each waiter its own variable, so a release touches only the next waiter.
7. **Testing:** I check four things: exclusion, progress, order and misuse. Plain stress tests can pass by luck. `test_solution.py` therefore also moves the threads one bytecode at a time under a seeded random scheduler, which makes a failure repeatable. Random schedules missed two of the bugs that I planted: Peterson with its two writes swapped, and the bakery without `choosing`. A second test pauses one thread after every single bytecode of `acquire` while the other thread enters, and it targets both bugs. A third test starts the workers in strict turns, so two of them draw the same number. It catches a bakery that drops the slot tie-break, and the seeded random schedules catch that bug too. In C++ I add ThreadSanitizer. A model checker could cover every interleaving of a small case.
8. **Death of the holder:** The lock stays held, because no other live thread may release it. The Python model has one more weakness here. CPython may give the dead thread's id to a new thread, and the owner check would then accept that new thread as the holder. The `with` form covers exceptions. For locks shared between processes, a robust mutex records the owner. The kernel then tells the next thread that the owner died, and that thread must repair the data first. In a distributed system, use a lease that expires and a growing fencing number that the storage checks.

This is the sleeping lock from follow-up 4. It needs C++20 for `wait` and `notify_one`. I compiled it as C++20 and ran a four-thread counter test, which passed. It is not part of the test files here.

```cpp
class ParkingLock {
 public:
  void lock() {
    int seen = 0;  // 0 free, 1 held, 2 held and someone may be asleep
    if (state_.compare_exchange_strong(seen, 1, std::memory_order_acquire)) return;
    while (state_.exchange(2, std::memory_order_acquire) != 0) state_.wait(2);
  }
  void unlock() {
    if (state_.exchange(0, std::memory_order_release) == 2) state_.notify_one();
  }

 private:
  std::atomic<int> state_{0};
};
```

**Pitfalls:**

- A separate check and set lets two threads in. This is the bug that the question looks for.
- In Peterson's algorithm, writing `turn` before the announcement breaks exclusion.
- Strict turn taking without the announcement hangs when the other side never comes back.
- A release by a thread that is not the holder can let two threads in, so check the owner.
- In a reentrant lock, clear the owner before you free the inner lock. The other order can erase the next holder's id.
- `volatile` in C++ gives neither atomicity nor ordering between threads. Java's `volatile` gives ordering, but it does not make a check followed by a write atomic.
- An asynchronous exception such as Ctrl-C can arrive just after the atomic step and before the `with` body starts. The lock then stays held. The Python code does not handle this case, or a Ctrl-C while a thread waits in `FairLock`.
- The Python version relies on the global interpreter lock. I did not test it on a free-threaded build.

**How to say it in the interview:**

1. "Which atomic operations may I use? I will assume compare-and-swap, and I can also show a version with plain reads and writes."
2. "A plain flag fails, because two threads can both read it as free before either one writes." Show that interleaving on the board.
3. "I join the read and the write into one atomic step, so exactly one thread sees the lock as free." Write acquire and release, with acquire and release memory order.
4. "Waiting costs processor time, so I spin on plain loads and back off. For long sections I would park the thread with a futex."
5. "This lock is not fair. A ticket lock serves threads in order, and it costs throughput when a waiting thread is paused."
6. "I would test exclusion, progress and misuse, with seeded interleavings and ThreadSanitizer."

**Files:** `solution.py` and `test_solution.py` hold the Python model. `spin_lock.hpp` and `test_spin_lock.cpp` hold the C++17 version, which compiled without warnings under `-Wall -Wextra` and passed its test. The same test also ran under ThreadSanitizer with no report.
