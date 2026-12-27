# o026: ModalLock and FairModalLock

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Roles:** SWE, MLE (ML infrastructure)
- **Level:** untagged
- **Round:** onsite coding
- **Reported month:** Aug 2026
- **Mentions:** 2 linked discussions, trend count 1 from Aug to Oct 2026, frequency label "low", difficulty "hard"
- **Source:** a reported OpenAI interview (Aug 2026)

The source shows the full starter file, with its test harness and expected results.

## Problem

You receive a Python file that is complete except for four method bodies. The story is about a frog that wants to balance its time in water and on land. The real task is to build two locks for threads. You may read the documentation of Python's `threading` module.

**Part 1: `ModalLock`**

| Call | Meaning |
|---|---|
| `acquire(mode: str)` | Block until the caller holds the lock in `mode`. |
| `release(mode: str)` | Give up one hold on `mode`. |

- Any number of threads may hold the lock together when they all use the same mode.
- Threads with different modes never hold it at the same time.
- An idle lock accepts any mode.
- While the lock is held in one mode, a new request for that mode succeeds at once, and a request for another mode blocks.
- When the last holder leaves, the lock is idle again and blocked threads get their chance.
- Fairness is not required. If water threads keep arriving, a land thread may wait forever.

**Part 2: `FairModalLock`**

This lock has the same two methods and the same sharing rule. It also grants modes in the order in which they were requested.

- An acquire must never succeed before an earlier acquire that asked for a different mode.
- Suppose that water holds the lock and a land thread is waiting. A water thread that arrives now must wait until land has acquired and released the lock.
- Threads with the same mode should still run together whenever the first rule allows it.

**How the supplied tests work**

- Each worker thread runs the calls from its own job queue, one after another. A queued release therefore runs only after that thread's blocked acquire has returned.
- The main thread moves a logical clock forward. It sleeps for 10 ms before and after each step.
- The harness records four events for each thread: it starts to acquire, it holds, it starts to release, it is idle. A test compares the clock times of all events with a fixed table.
- Each test has a limit of 2 seconds. When it runs out, the harness asks whether you have a deadlock. A flag in the file, off at the start, also prints the timeline so far.
- An exception in a worker thread is raised again when the main thread joins that worker.
- Five tests unlock one at a time. At the start only the first one is active.

## Examples

All examples come from the source. I rewrote the schedules in a short notation.

- `a1L` means that thread 1 calls `acquire` with land, and `r1L` means that it calls `release` with land.
- `W` is `"water"`, `L` is `"land"` and `V` is `"lava"`. A dot is one clock step, and the clock starts at 0.
- A result `1/7/9` means that the thread asked at time 1, got the lock at time 7 and released it at time 9.

**Sketches:** Above `FairModalLock`, the file draws two staggered arrival patterns, `W L W L` and `W L L W L`. Each new thread starts one step after the previous one. The drawings carry no expected times.

**Usage example:** Two water tasks and two land tasks start in four threads. The two water tasks may overlap, and so may the two land tasks. Water never overlaps land.

**Simple test, `ModalLock`** (it is switched off in the file):

`a0W . a1L . . r0W . . r1L`

| Thread | Result |
|---|---|
| 0 | 0/0/3 |
| 1 | 1/3/5 |

**Level 1, `ModalLock`, and level 2, `FairModalLock`**, use the same schedule:

`a0W . a1L . a2W . . r0W . r1L . a3L a4L . r2W . . r3L r4L . a0W r0W`

| Thread | `ModalLock` | `FairModalLock` |
|---|---|---|
| 0 | 0/0/4, then 10/10/10 | 0/0/4, then 10/10/10 |
| 1 | 1/7/7 | 1/4/5 |
| 2 | 2/2/7 | 2/5/7 |
| 3 | 6/7/9 | 6/7/9 |
| 4 | 6/7/9 | 6/7/9 |

**Level 3, staggered arrivals, `FairModalLock`:**

`a0W . a1L . a2W . a3W . a4L . a5L . a6W . a7L . r7L . r0W . r1L . r2W . r3W . r4L . r5L . r6W`

| Thread | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Result | 0/0/9 | 1/9/10 | 2/10/11 | 3/10/12 | 4/12/13 | 5/12/14 | 6/14/15 | 7/15/15 |

**Level 4, a burst of one mode, `FairModalLock`:**

`a0W . a1L r1L a2L r2L a3L r3L a4L r4L . r0W . a0W . a1L r1L a2L r2L a3L r3L a4L r4L . r0W`

| Thread | Result |
|---|---|
| 0 | 0/0/2, then 3/3/5 |
| 1, 2, 3, 4 | 1/2/2, then 4/5/5 |

**Level 5, three modes, `FairModalLock`:**

`a0W . a1L . a2V . a3W . a4L . a5V . a6L . a7W . r0W . r1L . r2V . a0W . a1W . a2L . a8V . r3W . r4L . r5V . r6L . r7W . r0W . r1W . r2L . r8V .`

| Thread | Result |
|---|---|
| 0 | 0/0/8, then 11/18/20 |
| 1 | 1/8/9, then 12/18/21 |
| 2 | 2/9/10 (lava), then 13/21/22 (land) |
| 3 | 3/10/15 |
| 4 | 4/15/16 |
| 5 | 5/16/17 |
| 6 | 6/17/18 |
| 7 | 7/18/19 |
| 8 | 14/22/23 |

Some long result lines are cut off in the source. I read the missing times from the timeline drawings in the same file.

## Constraints

- Only the four method bodies are yours to write. The signatures are fixed.
- Use the tools in Python's `threading` module.
- The number of modes is not fixed, and a mode can be any string.
- The source states no limit on threads and no required complexity. The largest test uses 9 threads.

## Variants

The source has two classes and five levels.

1. **Level 1:** `ModalLock` shares within a mode, blocks across modes and wakes the blocked threads after the last release.
2. **Level 2:** `FairModalLock` does not let a later water request pass a waiting land request.
3. **Level 3:** Several groups with different modes wait at the same time.
4. **Level 4:** A burst of waiting threads with one mode enters together.
5. **Level 5:** A third mode shows that nothing is fixed to two modes.

I added one extension, which the source does not ask for.

6. **Giving up:** `TimedFairModalLock.acquire(mode, timeout=None)` returns `True` when the caller holds the lock. It returns `False` when the time runs out first. A caller that gave up no longer counts as an earlier request.

## Follow-ups

The source lists no follow-up beyond the five levels. These are mine.

1. Can a thread wait forever in `FairModalLock`?
2. How many threads does one release wake, and can you wake fewer?
3. What happens if a thread acquires the lock twice in the same mode?
4. How do you make sure that an exception does not leave the lock held?
5. How does this lock compare with a reader-writer lock?
6. What does strict request order cost, and how could you get more throughput?
7. How would you test a lock without tests that fail at random?
8. What changes if the holders run on different machines?

## Assumptions

These choices are mine where the source is silent.

1. **Request order:** The order of two acquires is the order in which they enter the lock's internal critical section. Two calls that race have no order that a caller could rely on.
2. **Joining a held mode:** In `FairModalLock`, a caller joins the current holders at once only when nobody is waiting. If anybody waits, some waiter asked earlier for another mode, so the caller waits too.
3. **Release and ask again:** If the last water holder releases and at once asks for water again while land waits, land goes first.
4. **Same mode, but apart:** Two waiters with the same mode enter together when no request for another mode came between them. Otherwise the request in between goes first.
5. **`ModalLock` after the last release:** Any waiting mode may win. The source tests never depend on the winner.
6. **Wrong release:** A release raises `RuntimeError` and changes nothing if the lock is idle or is held in another mode. The solution shown in the source does the same.
7. **Who may release:** The lock counts holds and does not record owners. A different thread may release, as with `threading.Lock`.
8. **Repeated acquire:** The lock is not reentrant. Each acquire is a new request and needs its own release.
9. **Modes:** Every string is a mode, including the empty string, and case matters. Any other type raises `ValueError`.
10. **Timeout in the extension:** A timeout of 0 tries once and does not wait. A negative value, NaN, or a value above `threading.TIMEOUT_MAX` raises `ValueError`. If the lock is granted before the waiter has noticed that its time is over, the result is `True`.
11. **Interrupted wait:** Only the extension cleans up when an exception, such as `KeyboardInterrupt`, ends a wait. The source does not ask for this.
