# w014: Find and fix a misused lock (solution)

The source gives only a summary, so this page solves the practice program in question.md. The source does say that knowing the RAII lock guard was enough for the candidate, and that candidate passed the round.

**Clarifying questions:**

- Which data does this lock protect? Do all other functions that touch `counts` take the same lock?
- May I change the signature, or must I keep the callers unchanged?
- Is the mutex a normal one, or is it reentrant?
- Can an exception leave this function?
- Do threads read `counts` without the lock anywhere else?

**The three mistakes:**

1. **The lock is passed by value:** Each call locks its own copy, so no call waits for another call. POSIX also leaves the use of a copied `pthread_mutex_t` undefined. Two threads can both read 5 at depot 0, and both can subtract 5. The count becomes -5. The fix is to pass `pthread_mutex_t*`.
2. **One return path keeps the lock:** A move to a full depot returns false without an unlock. The by-value copy hides this mistake at first. Once the lock is a pointer, the next caller waits forever. This explains the hang after the first attempt at a fix.
3. **The source check runs before the lock:** This mistake remains even with a pointer. Thread A sees 5 vehicles and then waits for the lock. Thread B takes all 5 and unlocks. Thread A gets the lock, trusts its old check, and subtracts 5 more. The unlocked read is also a data race, which is undefined behavior in C++.

**Brute force:** Keep manual calls. Pass a pointer, move the lock call above the first read, and add an unlock before every return. This is correct and costs $O(1)$ time per move. It is fragile, because a later edit that adds a return or a throwing call brings mistake 2 back.

**Optimal approach:** Tie the lock to a scope. A small guard object takes the lock in its constructor and releases it in its destructor. C++ runs the destructor when the scope ends through a return or through an exception that a caller catches. The key insight is that the check and the update form one decision. They must happen in one unbroken period while the same shared lock is held.

```cpp
bool move_vehicles(int* counts, int size, int capacity,
                   int source, int target, int amount,
                   pthread_mutex_t* lock) {
    check_move(size, capacity, source, target, amount);
    MutexGuard guard(lock);
    return move_while_held(counts, capacity, source, target, amount);
}
```

The full C++ code is in `lock_fix.hpp`, and its tests are in `test_lock_fix.cpp`. The Python model is in `solution.py`. Its context manager does the job of the guard.

**What was run:** The C++ tests passed with `c++ -std=c++17 -Wall -Wextra -pthread`. They also passed under ThreadSanitizer with no reports. The practice program from question.md ran in a stress test with 4 threads and 20,000 moves per thread. It gave a wrong total in all 20 runs on this machine. A separate ThreadSanitizer run of it reported data races.

**Why it is correct:** Every read and write of `counts` happens while the one shared mutex is held. Two calls therefore never overlap inside the guarded part. The result equals the result of running the calls one at a time, in the order in which they took the lock. Each single call keeps every count between 0 and `capacity`, and it keeps the total the same.

**Why it is optimal:** Each call does a constant number of steps, so no method has a better growth rate than $O(1)$. When this mutex is the only protection, a call that reads the counts must take it at least once. The fix takes it exactly once and holds it only for the checks and two updates.

**Complexity:** The work per call is $O(1)$ time and $O(1)$ extra space. Waiting time is separate. When $P$ threads each make one call at the same moment, the guarded parts run one after another, so the last call waits for $P-1$ others. `read_counts` takes $O(n)$ time and space for $n$ depots.

**Variants:**

1. **Any block of work:** `run_while_locked` puts `action()` inside the same guard. If `acquire()` itself fails, the guard does not release, because the thread never got the lock.
2. **A reader:** `read_counts` copies the list while it holds the lock. Returning the original list or pointer would let the caller read it later without the lock. A reader needs the lock too, because it could otherwise see a vehicle after it left one depot and before it reached the next.
3. **One lock per depot:** A move needs both locks. If one thread moves 0 to 1 and another moves 1 to 0, each can hold one lock and wait for the other. The fix is a fixed order, in which every call takes the lower index first. Suppose a cycle of waiting threads existed. Each thread in it waits for a higher index than the one it holds. The indices would then rise all the way around the cycle and still return to the start. That is a contradiction, so no cycle exists. When source equals target, the call takes the single lock once.

**Follow-ups:**

1. **Multithreading in general:** I look for four problems. A data race happens when two threads touch the same memory without synchronization and at least one of them writes. A race condition is a wrong result that depends on timing. It can exist even when every access is locked, for example when the check and the update use separate locked parts. A deadlock is a cycle of threads that wait for each other. Starvation means that one thread keeps losing. The tools are mutexes, condition variables, atomics, thread-safe queues, and designs that avoid sharing. In Python, `x[i] -= 1` also needs a lock, because that line is several steps.
2. **Lock design and analysis:** The simplest lock is one atomic flag. A thread swaps in 1 and enters if the old value was 0. The swap uses acquire ordering and the unlock store uses release ordering, so the next owner sees all earlier writes. A pure spin wastes the processor when the wait is long. A practical mutex tries the swap first and then asks the operating system to put the thread to sleep, for example with a futex on Linux. I judge a lock by five points: mutual exclusion, progress, fairness, cost when the lock is free, and cost when many threads want it. A ticket lock adds first-come order. For the code that uses the lock, I write down which lock protects which data, the lock order, and how long each lock is held.
3. **Finding the bug in a large code base:** I run the tests under ThreadSanitizer, which reports data races and lock-order problems on paths that actually run. Clang's thread safety annotations can check at compile time that a field is used with its lock. I also search for `pthread_mutex_t` parameters without a pointer and for manual unlock calls. For a hang, I take the stack of every thread and look for the lock that nobody releases. A mutex of type `PTHREAD_MUTEX_ERRORCHECK` returns an error when a thread locks it twice or unlocks it without owning it.
4. **One lock, many locks, or none:** I start with one lock, because it is easy to reason about. I move to one lock per depot only when a profile shows long waits. A full count then needs all locks, taken in index order. A reader-writer lock can help when reads are long and writes are rare. A single counter can be atomic. Making each of two linked counters atomic is not enough, because another thread can see the state between the two updates.
5. **Waiting for enough vehicles:** I use a condition variable with the same mutex. The waiting thread checks the count in a `while` loop around `pthread_cond_wait`, because it can wake up early or lose the vehicles to another thread. The wait call releases the mutex while the thread sleeps. Each move that adds vehicles calls broadcast, because waiting threads may need different amounts.
6. **The C++ standard library:** I use `std::mutex` with `std::lock_guard<std::mutex>`. A `std::mutex` cannot be copied, so passing an existing one by value does not compile. For two locks, `std::scoped_lock` takes both without deadlock. It needs two different mutexes, so I still handle the same-depot case separately.

**Pitfalls:**

- Fixing only the missing unlock leaves the by-value lock in place, and the counts still have no protection.
- `MutexGuard{lock};` without a variable name creates a temporary object. It unlocks at the end of that same line, so the rest of the scope is not protected. Always give the guard a name.
- A copyable guard unlocks twice. Delete the copy constructor and the copy assignment.
- Releasing the lock between the check and the update brings the race back, even though every access is locked.
- Calling unknown code or doing slow input and output under the lock makes all other threads wait.
- A passing stress test does not prove that a race is absent. The Python tests therefore use locks that record their owner, and counts that reject any access without the lock.
- In C++, `counts[target] + amount` can overflow. The check `counts[target] > capacity - amount` cannot overflow, because both values on the right are at least 0.

**How to say it in the interview:**

1. "First I will state the rule. This mutex protects `counts`, so every read and write needs this same mutex."
2. "The parameter is a copy, so each thread locks its own mutex. I will pass a pointer."
3. "Now I follow every exit. This return keeps the lock, so the next caller hangs."
4. "This check runs before the lock. Another thread can take the vehicles between the check and the update, so both belong in one locked part."
5. "I will use a guard object. The constructor locks, the destructor unlocks, and I delete the copy operations. Now every return releases the lock, and so does an exception."
6. "I would test this with several threads, check that the total stays the same, and run ThreadSanitizer. If one lock becomes slow, I would use one lock per depot and always take the lower index first."
