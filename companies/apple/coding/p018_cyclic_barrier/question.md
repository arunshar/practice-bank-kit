# p018: Reusable cyclic barrier

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, Infra Eng (compute infrastructure) | **Level:** untagged | **Round:** phone round 3 | **Difficulty:** hard | **Reported:** Oct 2026, for a loop held between Jul and Sep 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Oct 2026). The candidate wrote only one line about this round: build a cyclic barrier, with very low-level requirements. The full statement below is a practice version that the source built from that line. Its interface, tool rules and limits are not confirmed as the interviewer's own.

**Round context:** Confirm the allowed building blocks before you start, because the ready-made tools of your language may be banned. The report also says that the topics announced by the recruiter did not match the real rounds, so prepare all three tools of this loop (p017, p018 and p019).

## Problem

A team of threads works in rounds. No thread may start the next piece of work until the whole team has finished the current one. Write a class `CyclicBarrier(parties)` with one method, `wait()`, that enforces this.

- Each round receives exactly `parties` calls to `wait()`.
- The first `parties - 1` calls block. The last call lets every call of that round return.
- The same object must work for round after round. A call that belongs to one round must never be counted in, or released by, another round.
- You may use mutexes and condition variables. You may not use a ready-made barrier such as `threading.Barrier`.

Also write the driver that checks it. `run_rounds(parties, rounds)` starts P threads that share one barrier. In each round, a thread records that it has arrived, calls `wait()`, and then checks that all P threads have arrived in that round. The result has two fields.

- `passed[r]` is the number of threads that got through round r.
- `valid` is true when no thread was let through too early.

`run_json(text)` does the same job for the JSON input `{"parties":P,"rounds":R}` and returns the result as JSON text.

## Examples

Example 1 comes from the source. Examples 2 and 3 are mine.

| Example | Input | Output |
|---|---|---|
| 1 | `{"parties":3,"rounds":2}` | `{"passed":[3,3],"valid":true}` |
| 2 | `{"parties":1,"rounds":4}` | `{"passed":[1,1,1,1],"valid":true}` |
| 3 | `{"parties":5,"rounds":0}` | `{"passed":[],"valid":true}` |

## Constraints

- 1 <= P <= 32
- 0 <= R <= 1000
- Every thread joins every round.
- Timeouts, cancellation, an action that runs once per round, and thread failures are out of scope.

## Variants

The source does not say what "very low-level" ruled out. Variants 1 to 3 are my readings of it.

- **Variant 1, plain locks only:** Condition variables, semaphores and events are banned too. Write `LockOnlyBarrier(parties)` with `threading.Lock` as the only tool.
- **Variant 2, no sleeping:** A waiting thread may not block on a lock or a signal until its round ends. Write `PollingBarrier(parties)`. A short lock around a counter update is allowed, because Python has no atomic add.
- **Variant 3, C++:** Write the base version with `std::mutex` and `std::condition_variable`. Then write a version that uses only `std::atomic`.
- **Sibling questions:** The same loop asked for a blocking queue (p017) and a lock (p019) in other rounds.

## Follow-ups

Follow-up 1 comes from the source, where a reader asked it and no answer is shown. The source reports no follow-ups from the interviewer. The queue and lock rounds of this loop also had OS, networking and TLS questions, so I added follow-ups 2 to 8 as likely ones.

1. What could "very low-level" mean here, and which building blocks would you ask about?
2. What goes wrong if a fast thread calls `wait()` again before the slow threads have left the previous round?
3. How does a thread sleep and wake inside the operating system when it waits?
4. After `wait()` returns, can a thread safely read what the other threads wrote before they called it?
5. How would you add a timeout, or handle a thread that dies?
6. How would you run one action per round, just before the team is released?
7. What limits this design on a machine with very many cores?
8. How would you build the barrier across processes or machines?

## Assumptions

- **Return value:** `wait()` returns None. The source does not define a return value.
- **What a round is:** The barrier counts calls and does not track thread identity. Call number k, counted from 0, belongs to round k // parties. More than `parties` threads may therefore share one Python barrier, and extra calls go to the next round.
- **One party:** With `parties` equal to 1, every call returns at once.
- **Unfinished round:** If too few calls arrive, the waiting calls block forever, because timeouts are out of scope.
- **Order of release:** Threads of one round may leave in any order. A fast thread may enter the next round before a slow one has left.
- **Bad parties:** A value that is not an integer, or is below 1, raises `ValueError`. A boolean is not accepted as an integer.
- **Upper limits:** The driver raises `ValueError` outside the limits on P and R. The classes themselves have no upper limit.
- **JSON input:** The object must hold exactly the two keys, in any order. Anything else raises `ValueError`. The output has no spaces.
- **Errors in the driver:** If `wait()` raises an error, the driver raises it again once every thread has ended.
- **C++ atomic version:** The same `parties` threads must join every round, as the question states. Extra threads are not supported there.
