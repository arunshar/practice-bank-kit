# g074: Zero-Even-Odd concurrency (LC 1116)

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles not stated | level not stated | round coding round | reported Aug to Oct 2026 window | mentions 1

**Source:** a reported Google interview (Oct 2026), from a trends summary that covers Aug to Oct 2026. The report gave only the problem name and the tags concurrency and threading. No full statement was available, so the statement below is the standard form of the problem.

## Problem

You are given a class that holds an integer `n` and exposes three methods: `zero`, `even` and `odd`. Each method receives a callback `print_number(x)` that writes one integer to a shared output. Three separate threads run at the same time. Thread A calls `zero`, thread B calls `even`, and thread C calls `odd`.

Your job is to add synchronization inside the class so that the combined output is the sequence `0 1 0 2 0 3 ... 0 n`. Thread A must print every 0, thread B must print every even number, and thread C must print every odd number. The threads may start in any order, and the operating system may pause any thread at any moment.

## Examples

| n | Output |
|---|--------|
| 2 | `0102` |
| 5 | `0102030405` |
| 1 | `01` |

For `n = 2`, thread A prints 0, thread C prints 1, thread A prints 0, and thread B prints 2.

## Variants

1. **Condition variable version:** solve it with one lock and one condition variable instead of semaphores.
2. **Two-thread odd/even:** two threads print 1 to n in order, one thread printing odd numbers and the other printing even numbers.
3. **Round robin with k threads:** k threads print 1 to n in order, and thread i prints every number x with x mod k equal to i mod k (threads numbered 1 to k).

## Follow-ups

1. Why does a plain shared flag with busy waiting work poorly, and what goes wrong without a lock?
2. Prove that your solution cannot deadlock and always ends.
3. How would you extend the design to k worker threads in a fixed rotation?
4. Compare semaphores and condition variables for this task, including spurious wakeups.
5. Does the Python GIL make the synchronization unnecessary?
6. How would you test a concurrent program like this one?

## Assumptions:

- `n` is an integer with $1 \le n \le 1000$, as in the standard problem. For safety, `n = 0` prints nothing and every thread returns at once.
- The callback writes to a shared sink, and its output order is the order of the calls.
- Each method is called exactly once, by its own thread, and the three threads may start in any order.
- Python 3 with the `threading` module is the target language. Semaphores, locks and condition variables are all allowed.
- The output is checked as one concatenated string with no separators.
