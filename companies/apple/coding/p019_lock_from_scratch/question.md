# p019: Lock without built-in primitives

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, Infra Eng (compute infrastructure) | **Level:** untagged | **Round:** virtual onsite, round 4 of the loop | **Difficulty:** hard | **Reported:** Oct 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Oct 2026). Only a short summary was available. It gives the task and the ban on library locks, but no interface, examples or limits. The report places the interview itself between Jul and Sep 2026.

**Round context:** The candidate had expected design and behavioral rounds at this stage. The report also says that the topics announced by the recruiter did not match the real rounds, so prepare all three tools of this loop (p017, p018 and p019).

## Problem

Write a lock yourself. A lock lets at most one thread at a time run a protected piece of code. You may not use any lock or other synchronization tool from a library. The round then moves to fundamentals questions, and the report names TLS.

The source says nothing more, so I chose this interface for practice. Write a class `BasicLock`.

- `acquire(timeout=None)` returns `True` once the calling thread holds the lock. With `None` it waits without a limit. With a number it waits at most that many seconds and returns `False` when the time runs out. With 0 it makes one attempt.
- `release()` frees the lock.
- `locked()` tells whether some thread holds the lock at this moment.
- The lock also works in a `with` statement.

## Examples

The source shows no examples. Both examples are mine.

**Example 1:** Four threads share one lock and one counter that starts at 0. Each thread runs this 10,000 times: take the lock, add 1 to the counter, free the lock. The final counter is 40000.

**Example 2:** Threads A and B share one new lock.

| Step | Call | Result |
|---|---|---|
| 1 | locked() | False |
| 2 | A: acquire() | True |
| 3 | locked() | True |
| 4 | B: acquire(timeout=0) | False |
| 5 | B: release() | RuntimeError |
| 6 | locked() | True |
| 7 | A: release() | None |
| 8 | B: acquire(timeout=0) | True |

## Constraints

- The source rule is that no existing lock primitive is allowed. The source gives no other limit.
- For Python practice I also ban `threading.Lock`, `RLock`, `Condition`, `Semaphore`, `Event`, `Barrier`, `queue` and `multiprocessing`. From `threading` you may use only `get_ident`.
- You may rely on a single call to a built-in dict, list or iterator method running without interruption on the standard CPython build. Ask your interviewer for the same kind of permission.
- A waiting thread must give other threads a chance to run.

## Variants

The question page groups three tools that one loop asked in separate rounds. The bounded blocking queue is p017 and the cyclic barrier is p018. This entry covers the lock only.

I added these variants for practice.

- **Variant 1, arrival order:** Write `FairLock` with `acquire()` and `release()`. Threads get the lock in the order in which they asked for it.
- **Variant 2, repeated acquire:** Write `ReentrantLock` with the same methods as `BasicLock`. The holder may acquire it again, and it needs one release for each acquire.
- **Variant 3, two threads:** Write `TwoThreadLock` with `acquire(slot)` and `release(slot)`. One thread uses slot 0 and the other uses slot 1. You may use only plain reads and writes of shared variables.
- **Variant 4, a fixed number of threads:** Write `ManyThreadLock(slots)` with the same two methods and the same ban. Each thread uses its own slot from 0 to slots - 1.

## Follow-ups

Follow-ups 1 to 3 come from the source, which names the topics but not the exact wording. The others are mine.

1. What does your lock cost while a thread waits?
2. Is your lock fair, and what happens if it is not?
3. Explain the main steps of TLS.
4. How would you make waiting threads sleep, so that they use no processor time?
5. What must the lock promise about the order of memory reads and writes?
6. How does the design change in C++ or on many cores?
7. How would you test a lock?
8. What happens when a thread dies while it holds the lock?

## Assumptions

- **Building block:** The real interview needs one atomic instruction, such as compare-and-swap. Python has no public one, so the constraint about single built-in calls replaces it.
- **Python build:** The code targets the standard CPython build with a global interpreter lock.
- **Owner:** Only the holder may release. Any other call to `release()` raises `RuntimeError` and changes nothing. The check uses the thread id. CPython may reuse the id of a finished thread, so a thread must not end while it holds a lock.
- **Second acquire by the holder:** `BasicLock` is not reentrant. The holder gets `RuntimeError` for `acquire()` with no limit, because that call could never return. With a finite timeout the holder waits and gets `False`. An infinite timeout would never return, so a holder must not pass it. `FairLock` also raises `RuntimeError`.
- **Timeout edges:** One attempt is made before the clock is checked, so `acquire(timeout=0)` succeeds on a free lock. A negative number, NaN, a boolean or a value that is not a number raises `ValueError`. The wait can run slightly past the limit, but it never ends early with `False`.
- **Timeouts elsewhere:** `FairLock` and the two slot locks have no timeout.
- **Meaning of arrival:** In `FairLock` a thread arrives when it draws its place in line. In the slot locks a thread arrives when its announcement is visible to the others.
- **Slots:** A slot must be an integer in range. A negative value, a boolean or another type raises `ValueError`. Two live threads never share one slot, and the code cannot detect that misuse in every case.
- **Slot misuse:** Releasing a slot that does not hold the lock raises `RuntimeError`, and so does acquiring a slot that already holds it.
- **Progress:** A holder releases after a finite time, and the operating system keeps running every thread.
- **`locked()`:** The answer can be out of date as soon as it returns, so it is for tests and logs only.
