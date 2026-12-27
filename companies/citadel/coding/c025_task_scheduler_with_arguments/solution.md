# Solution for c025: Scheduler that runs submitted functions with their arguments

**Clarifying questions:**

- In what order do waiting tasks run: arrival order, priority, or a set time?
- How does the caller get the result and any exception? Is `std::future` allowed, or should I build the handle?
- Is the number of workers fixed at construction?
- Does shutdown finish the waiting tasks, or drop them?
- What should `submit` do after shutdown has started?
- May the queue grow without limit, or should callers feel back pressure?
- Do tasks ever submit tasks and wait for them?
- Which C++ standard may I use?

**Brute force:** Start one new thread for each submission, as `std::async(std::launch::async, ...)` commonly does. The code is short, and $n$ tasks create $n$ threads. Thread creation costs far more than a queue operation, and $n$ live threads each need a stack. Nothing limits how many tasks run together. A second simple design gives idle workers a loop that keeps checking the queue, which burns a full core for each idle worker.

**Optimal approach:** Use a fixed set of workers, one FIFO queue, one mutex and one condition variable. The key insight is that the queue and the "accepting" flag form one piece of state, so one mutex must guard both. Every accept decision then falls clearly before or after shutdown.

1. `submit` packs the function and its arguments into a call with no parameters, and creates the handle. This happens outside the lock.
2. `submit` takes the lock, checks the flag, pushes the task and releases the lock. It then wakes one worker.
3. A worker sleeps until the queue has a task or the flag is off. It pops one task under the lock and runs it after it releases the lock.
4. A worker exits only when the flag is off **and** the queue is empty. This rule finishes the accepted work.
5. `shutdown` turns the flag off under the same lock, wakes all workers and joins them.

In C++, `std::packaged_task<R()>` links the call to its future and stores any exception. Tasks have many result types, so the queue holds `std::function<void()>`. That type needs a copyable target, and `packaged_task` can only be moved, so a `shared_ptr` wraps it.

**Why it is optimal:** Every submission must record at least the function and its handle, so it needs $\Omega(1)$ work. Every task must be handed to a worker once, which is also $\Omega(1)$. The design does a constant number of queue and lock operations for each, so it matches both bounds. If $n$ accepted tasks are waiting, all $n$ must be stored, so $\Omega(n)$ space is needed too. These bounds count operations. They do not count the time spent waiting for the lock.

**Complexity:** `submit` and picking up a task each take $O(1)$ amortized queue work, plus the cost of copying or moving the arguments. Space is $O(n + W)$ for $n$ waiting tasks and $W$ workers. `shutdown` wakes and joins $W$ workers, and it also waits for the remaining work to run.

**Variants:**

1. **Priority:** Replace the queue with a binary heap of (negated priority, arrival number, task). The arrival number settles ties and keeps the heap from comparing tasks. Each push and pop costs $O(\log n)$. Consider a comparison-based version in which one held worker receives $n$ tasks and is then released. The start order sorts the tasks by priority, so the pushes and pops need $\Omega(n \log n)$ comparisons in total in the worst case. The heap matches that. When there are only $P$ small priority levels, one queue per level costs $O(P)$ or less per pop.
2. **Set time:** Use a heap of (run time, arrival number, task). A worker sleeps until the earliest run time. A new task wakes one worker, because it may be due sooner than the deadline that worker had. When a worker takes a task and others remain, it wakes one more worker. Without that step, the notify could go to a worker that then gets busy, while an idle worker sleeps with no deadline. Python and C++ do not promise which waiter wakes, so the code does not rely on it.

In `solution.py`, both variants reuse the base class and replace only the store. The locking and shutdown rules stay the same.

**Follow-ups:**

1. **Destructor:** It calls `shutdown()`, so it blocks until all accepted work ends. The alternative is to drop waiting tasks, and then their futures report `broken_promise`. I would drain by default, because an accepted task is a promise to the caller. A slow or endless task blocks the destructor, so a real system may add a `shutdown_now()`. No thread may still be calling `submit` when the object is destroyed. That is a lifetime error that the internal mutex cannot fix. A task must not destroy its own scheduler either, because a worker cannot join itself.
2. **Exception safety:**
   - **Task:** `packaged_task` catches the exception and stores it in the future. The worker continues.
   - **submit:** Allocation, copying and the push can throw. If one does, no task was added and the caller sees the error. The notify comes last, and it does not throw.
   - **Constructor:** Starting the third thread can fail after two have started. The destructor does not run for a half-built object, and destroying a joinable `std::thread` calls `std::terminate`. My version catches the error, joins the started workers and throws again. The source page's version does not handle this case.
3. **Tasks that return nothing:** They need no special code. `std::packaged_task<void()>` gives a `std::future<void>`, and `get()` waits and rethrows. `return std::apply(...)` is also legal when the result is `void`. A handwritten promise would need a branch, because `set_value()` takes no argument for `void`. In Python the result is `None`.
4. **Race between shutdown and submit:** Suppose `submit` checked the flag before it took the lock. Shutdown could then finish between the check and the push, and the task would sit in the queue with no worker. Its caller would wait forever. With the check and the push in one critical section, the mutex orders each `submit` against the flag change. A submit that comes first is accepted, and its task runs. A submit that comes later throws. Two concurrent `shutdown()` calls are a second race. On the source page, the second call sees the flag off and returns before the workers have ended. My version makes every caller wait on a join mutex.
5. **Tasks that wait for tasks:** With $W$ workers, the scheduler deadlocks when all $W$ run tasks that wait for tasks still in the queue. One worker and one nested wait are enough. The best fix is to avoid blocking inside a task and to chain a continuation. Other fixes are a separate pool for the inner tasks, or a waiting worker that runs queued tasks in the meantime.
6. **Low latency:** The costs are the contended mutex, the system call that wakes a sleeping thread, the heap allocation for each task and the indirect call through `std::function`. I would measure first and look at the tail as well as the mean. Then I would store small tasks inline in preallocated slots, and give each worker its own bounded queue. Pinned workers that spin remove the wake-up cost, but they use a full core each. The problem forbids spinning, so I would ask before I made that trade.
7. **Overload:** The queue here has no limit, so memory grows and waiting time grows with it. A capacity limit gives three choices when the queue is full: block the caller, reject at once, or drop an old task and fail its handle. Blocking needs a second condition variable for free space, and shutdown must wake the blocked callers. A trading path usually prefers a fast rejection, because a late task may be worthless. That last point is my judgment and does not come from the source.

**Pitfalls:**

- **std::bind:** The source page binds the arguments with `std::bind`. The bound call passes stored values as lvalues, so a function that takes a `std::unique_ptr` by value does not compile. I stored the arguments in a tuple and used `std::apply` with a move.
- **Result type:** The task calls the function with its own decayed copies. The result type should therefore use `std::decay_t` on the function and arguments, as `std::async` does.
- **Dangling references:** Arguments are copied by default. `std::ref` shares the original, and the caller must then keep it alive until the task ends.
- **Running under the lock:** This makes the pool run one task at a time. A task that calls `submit` would also deadlock.
- **Waiting without a predicate:** Condition variables can wake with no reason, and another worker may take the task first. Recheck the state after every wake-up.
- **notify_one in shutdown:** Only one idle worker wakes, and the join then waits forever for the others.
- **Catching too little in Python:** `except Exception` misses `SystemExit`. The worker thread would die, and the caller would wait forever.
- **Python and the GIL:** On a standard build, threads do not speed up CPU-bound Python code. This model shows the coordination, and the C++ version shows the real use.

**How to say it in the interview:**

1. "The prompt says that users add tasks with parameters. Let me fix the order, the way results come back, and what shutdown does." I would write those three answers down.
2. "I will use a fixed pool with one queue. The queue and the accepting flag share one mutex, because that settles the race between submit and shutdown."
3. I write `submit` first and explain the type erasure: the arguments go into a tuple, the call goes into a `packaged_task`, and the queue stores `void()` functions.
4. I write the worker loop and say its two rules aloud. A task runs outside the lock, and a worker exits only when we are stopping and the queue is empty.
5. I write `shutdown` and the destructor. Then I test a value, a `void` task, an exception, a move-only argument, and submits that race with shutdown.
6. I close with the limits: one contended lock, one allocation per task, and an unbounded queue. I offer the priority or timed version, or a lower-latency design, as the next step.

**C++ version:** `task_scheduler.hpp` holds the base problem, and `test_task_scheduler.cpp` tests it. The two variants exist only in Python. All 217 checks passed with no compiler warnings, and a separate build with `-fsanitize=thread` reported no data race in the run. A clean run does not prove that no race exists. Run it from this folder:

```bash
c++ -std=c++17 -Wall -Wextra -pthread test_task_scheduler.cpp -o "$TMPDIR/c025" && "$TMPDIR/c025"
```
