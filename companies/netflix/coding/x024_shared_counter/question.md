# x024: Counter shared by many threads

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** Software Engineer, Data Platform
- **Level:** not stated
- **Round:** onsite multithreading round
- **Reported month:** Mar 2026 (the report dates the interview to Oct to Dec 2025)
- **Mentions:** 1 full report. The trend guide counts 2 for a joint row on concurrency basics, which this question shares with x025 and x026.
- **Source:** a reported Netflix interview (Mar 2026)

## Problem

Many threads of one process share a single counter. Write the class `AtomicCounter`, which starts at 0 and has two methods.

| Method | Task |
|---|---|
| `increment() -> int` | Add 1 as one atomic step, and return the new value. |
| `get() -> int` | Return the current value. |

You may use a `synchronized` method, or the matching mutex of your language.

After the code works, talk about speed. Explain what becomes the bottleneck when many threads call the counter at once. Then discuss possible improvements, such as compare-and-set (CAS) and Java's `LongAdder`. The source asks for this part as a discussion, without code.

## Examples

The source shows no examples. All of these are mine.

**Example 1 (one thread):**

```text
get()        -> 0
increment()  -> 1
increment()  -> 2
increment()  -> 3
get()        -> 3
```

**Example 2 (two threads):** Two threads call `increment()` once each at the same moment. One of them gets 1 and the other gets 2, in either order. A later `get()` returns 2. The results 1 and 1, or 2 and 2, are wrong.

**Example 3 (reported scale):** 100 threads call `increment()` 10,000 times each. Together the calls return every integer from 1 to 1,000,000 exactly once, and `get()` then returns 1,000,000.

## Constraints

- At least 100 threads share the counter (from the source).
- There are up to $10^6$ operations in total (from the source).

## Variants

The source lists no coding variant. The first two turn its discussion topics into code, and the third is mine.

1. **No mutex in the counter:** `AtomicCell` holds one integer and offers `get()` and `compare_and_set(expected, new) -> bool`. Write `CompareAndSetCounter(cell=None)` with the same contract as `AtomicCounter`, using only these two methods. In the exercise you also write the small `AtomicCell` model.
2. **Many writers, few readers:** Write `WriteHeavyCounter(parts=16)`. Its `increment()` returns nothing. It keeps the count in `parts` pieces, so that threads on different pieces do not wait for each other. `get()` returns the total, and `part_values()` returns the count held by each piece.
3. **A limit:** Write `BoundedCounter(limit)`. Its `try_increment()` returns the new value, or `None` when the counter already stands at the limit. The counter must never pass the limit.

## Follow-ups

The first one is from the source, and the rest are mine.

1. How would you improve performance under heavy contention?
2. Can the `LongAdder` idea still return the exact new value from `increment()`?
3. Callers only need unique numbers, and the order does not matter. What changes?
4. Is the total of `WriteHeavyCounter` a value that the counter really had? What if you add `add(n)`?
5. Does `get()` need the lock?
6. Is the global interpreter lock (GIL) enough to make `self.value += 1` safe in Python?
7. How do you test that the counter is thread-safe?
8. The counter must now be shared by 50 servers. What do you do?

## Assumptions

- **Start value:** The source does not give one, so the counter starts at 0. `CompareAndSetCounter` starts at the integer that its cell holds.
- **Atomic:** Every call takes effect at one moment between its start and its end. A call that ends before another one starts also takes effect first.
- **Ties:** Two increments never return the same number, even when they start together. The source does not say who goes first, so either order is accepted.
- **Fairness:** No waiting order is promised.
- **Size of the number:** Python integers do not overflow. In Java, $10^6$ fits in an `int`, and I would still use `long`.
- **Scope:** The threads live in one process, and the count is lost when the process stops.
- **Parts:** `parts` must be an integer of at least 1. The first `parts` threads that increment get different parts, and later threads share them.
- **Limit:** `limit` must be an integer of at least 0. The value may equal the limit. A limit of 0 refuses every call.
- **Validation:** A bad `parts`, `limit` or `initial` raises `ValueError`. A boolean does not count as an integer.
- **Source gaps:** The hint and test case panels were closed in the source pages, and the solution panel was empty.
