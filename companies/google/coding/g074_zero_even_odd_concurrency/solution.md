# g074: Zero-Even-Odd concurrency, solution

**Clarifying questions:**

- Which language and which primitives may I use? Are semaphores allowed, or only locks and condition variables?
- Is each method called exactly once, each from its own thread?
- What range does `n` take, and should `n = 0` be handled?
- Is `print_number` itself thread safe, or must I guard the output too?
- Should the threads block while they wait, or is busy waiting acceptable?

**Brute force:**

Keep a shared counter and let each thread spin in a loop, checking whether the counter says it is its turn. This gives the right output only when every read and write of the counter is atomic and visible across threads, which needs a lock or a memory barrier. Total work is $O(n)$ prints, but each waiting thread burns CPU on every check, so wasted CPU time grows with how long the threads wait. Without a lock, two threads can read a stale value and print out of order.

**Optimal approach:**

Treat the right to print as a single token that passes between threads. I use three semaphores, `zero`, `odd` and `even`. The `zero` semaphore starts with one permit, and the other two start with zero permits.

- The zero thread loops for `i = 1..n`. It acquires `zero`, prints 0, and then releases `odd` when `i` is odd or `even` when `i` is even.
- The odd thread loops over `1, 3, 5, ...`. It acquires `odd`, prints the number, and releases `zero`.
- The even thread loops over `2, 4, 6, ...`. It acquires `even`, prints the number, and releases `zero`.

The key insight is that there is exactly one token. It is either a permit in one of the three semaphores or held by the one thread that just acquired it. So only one thread can print at a time, and that thread's release picks the next owner. The zero thread decides which number thread runs next, because it knows `i`. Blocked threads sleep inside `acquire`, so they use no CPU.

The condition variable version (variant 1) keeps one integer `step` from 0 to $2n$. An even `step` belongs to the zero thread. An odd `step` prints the number $(step+1)/2$, and its parity says whether the odd or the even thread owns it. Each thread waits with `wait_for(predicate)`, prints, increments `step`, and calls `notify_all`.

**Why it is optimal:**

The output has $2n$ items, so any correct solution does $\Omega(n)$ work. Each item needs at least one hand-off between threads, because consecutive items always come from different threads. The semaphore solution does exactly one acquire and one release per printed item, so it meets that bound up to a constant. It also uses $O(1)$ extra memory, which no solution can beat.

**Complexity:**

Time is $O(n)$ total operations, with one acquire and one release per printed number. Space is $O(1)$ for three semaphores. The condition variable version is also $O(n)$ prints, but `notify_all` can wake two threads when only one of them owns the next step. The other one rechecks and goes back to sleep, so this version does a constant factor more work.

**Variants:**

- **Condition variable version:** use the `step` state machine above. The `wait_for` loop rechecks the predicate after every wakeup, which handles spurious wakeups. Use `notify_all`, because `notify` could wake the wrong number thread and stall the program.
- **Two-thread odd/even:** use two semaphores, `odd` with one permit and `even` with zero. Each thread acquires its own semaphore, prints, and releases the other one.
- **Round robin with k threads:** use $k$ semaphores in a ring. Semaphore 0 starts with one permit. Worker $w$ prints $w, w+k, w+2k, \dots$, acquiring semaphore $w-1$ and releasing semaphore $w \bmod k$. When $k > n$, the extra workers have no numbers and return at once. Time is $O(n + k)$ and space is $O(k)$.

**Follow-ups:**

1. **Busy waiting and missing locks:** A spin loop wastes a CPU core per waiting thread, and in Python it also competes for the GIL, which slows the thread that holds the turn. Without a lock or atomic access, a thread can read a stale counter, and the check and the print are not one atomic step. Two threads can then both decide it is their turn.
2. **No deadlock, and it ends:** The invariant is that the permits in the semaphores plus the token held by a running thread always add up to exactly 1. Every acquire is followed by exactly one release, so the token never disappears and never duplicates. The token follows the fixed path zero, odd, zero, even and so on, so each thread's next acquire is always reached. Each thread loops a fixed number of times ($n$, $\lceil n/2 \rceil$ and $\lfloor n/2 \rfloor$), so every thread ends after $2n$ hand-offs.
3. **k workers:** use the ring of $k$ semaphores shown in variant 3. The pattern generalizes to any fixed schedule. Each thread's release names the semaphore of the next owner in the schedule.
4. **Semaphores compared with condition variables:** Semaphores encode the hand-off directly, need no shared state, and wake only the next owner. Condition variables need a shared state variable and a predicate loop, because wakeups can be spurious and `notify_all` wakes threads that must go back to sleep. Condition variables are more flexible when the rule for the next owner depends on complex state.
5. **The GIL:** The GIL keeps the interpreter's own data structures safe, but it gives no ordering guarantee between threads. The interpreter can switch threads between any two bytecodes, so the ordering logic still needs real synchronization.
6. **Testing:** Run the threads many times with randomized start order and small random sleeps inside the callback, and compare each output with the expected string. Join every thread with a timeout so a deadlock fails the test and does not hang it. Stress with large `n`, and on other runtimes use tools such as ThreadSanitizer.

**Pitfalls:**

- Giving the initial permit to the wrong semaphore makes every thread wait forever.
- The zero thread must choose `odd` or `even` from `i`, and checking the wrong parity prints `0 2 0 1`.
- Loop bounds must match. The odd thread runs $\lceil n/2 \rceil$ times and the even thread runs $\lfloor n/2 \rfloor$ times. An extra iteration blocks forever.
- In the condition variable version, using `if` in place of a `while` loop (or `wait_for`) breaks on spurious wakeups.
- Using `notify` in place of `notify_all` can wake the wrong thread. That thread goes back to sleep and the right one never wakes, so the program stalls.
- For `n = 1`, the even thread has no work and must return at once.

**How to say it in the interview:**

1. "I will restate the goal. Three threads must print `0 1 0 2 ... 0 n`, so I need to enforce a strict order between them."
2. "A shared counter with busy waiting is the naive version. It wastes CPU and needs a lock to be correct, so I will use blocking primitives."
3. "I will model the right to print as one token held by one of three semaphores. Zero starts with it, and every print passes it to the next owner."
4. "The zero thread knows `i`, so it releases the odd or the even semaphore. The number threads always hand the token back to zero."
5. "Correctness follows because there is exactly one token, either free in a semaphore or held by one thread, and the loop counts match the work. That rules out deadlock and double prints."
6. "Time is $O(n)$ and space is $O(1)$. I can show a condition variable version and a k-thread ring if you want."

**Note on the source:** The report named only the problem and its tags. No example in the record conflicts with the standard problem, so the code follows the standard statement.
