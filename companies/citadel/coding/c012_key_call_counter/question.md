# c012: Count how often each key has been called

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** Citadel Securities phone screen, 60 min | **Reported month:** May 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Citadel interview (May 2026). The source gives a short prompt with three parts and no example. It says that the detail on part three is thin.

## Problem

Build a counter with one main operation, `count(key)`. Each call adds one to the number stored for that key and returns the new number. The caller therefore learns how many times this key has been called so far, and the current call is included.

The round has three parts, and each part builds on the one before it.

1. Write the basic counter for one thread. The class is `KeyCallCounter`.
2. Make the counter safe when many threads call it at once, and compare the ways to do that.
3. Explain how the counter should work when several applications on one host all call it. The source treats this part as a design discussion.

The bank adds a second method, `peek(key)`. It returns the current number without changing it, and it returns 0 for a key that was never called.

## Examples

The source shows no examples. Both examples below were written for this bank.

**Example 1:** Two keys are mixed.

| Call | Returns |
|---|---|
| `count("AAPL")` | 1 |
| `count("MSFT")` | 1 |
| `count("AAPL")` | 2 |
| `count("AAPL")` | 3 |
| `count("MSFT")` | 2 |

**Example 2:** `peek` does not count as a call.

| Call | Returns |
|---|---|
| `peek("AAPL")` | 0 |
| `count("AAPL")` | 1 |
| `peek("AAPL")` | 1 |
| `count("AAPL")` | 2 |

## Constraints

- The source states no limits on the number of keys, calls or threads. Ask about them.
- The source does not fix the key type. It could be text, an integer or an opaque id, so ask.
- The number returned must come from the same call that raised it. If N calls are made on one key, they must return each of 1 to N exactly once, in any mix of threads.

## Variants

Variants 1 and 3 are parts two and three of the source. Variant 2 comes from its preparation advice, and variant 4 comes from its question about exact or approximate counts. The class names and signatures are the bank's own.

- **Variant 1:** `ThreadSafeKeyCallCounter()` has the same two methods, and any number of threads may call them at once.
- **Variant 2:** `ConcurrentKeyCallCounter(concurrency_level=16)` gives the same answers. A slow call on one key must not hold up every other key. The argument says how many calls on different keys could run at the same time at best.
- **Variant 3:** `SharedKeyCallCounter(path, timeout_seconds=30.0)` is opened by several applications on one host, and all of them pass the same file path. They must see one common count per key, and the counts must survive a restart. Its method `count(key, request_id=None)` also accepts an id, so that a repeated request is counted once. It has a `close()` method too. The timeout says how long a call may wait for the other applications before it fails.
- **Variant 4:** `EstimatingKeyCallCounter(max_held=100)` serves callers that only need rough numbers. `record(key)` returns nothing, `estimate(key)` returns a number that may be a little low, and `flush()` publishes all that the calling thread still holds back. Each thread may hold back at most `max_held` calls.

## Follow-ups

These come from the source:

1. Which synchronization options exist for part two, and what does each one cost?
2. How would you use a mutex, a read-write lock or atomic counters here, and when is each one the right choice?
3. How does the speed change between one very hot key and many different keys? How would you measure it?
4. How do several applications on one host share the counter?
5. Must the counts be exact, or are approximate counts for telemetry enough? How does the answer change the design?
6. What happens after a crash or a restart, and must the counts be durable?
7. What happens when a client sends the same request twice?

The bank adds this one:

8. The set of keys never stops growing. What do you do about memory?

## Assumptions

- **Return value:** `count` returns the number after the increase, so the first call on a key returns 1. The source states this.
- **Key type in one process:** Any hashable Python value is a key, and Python equality decides whether two keys are the same. So `1`, `1.0` and `True` are one key, while `1` and `"1"` are two keys. An unhashable key raises `TypeError` and changes nothing.
- **Key type across applications:** Keys and request ids must be `str`, and any other type raises `TypeError`. Text is compared exactly, so case, spaces and different Unicode forms matter. The empty string is a valid key and a valid request id. Text that has no UTF-8 form, such as a lone surrogate, raises `ValueError` and changes nothing.
- **Exactness:** Every counter except variant 4 is exact.
- **Simultaneous calls:** Two calls that overlap on one key may take effect in either order, but they never return the same number.
- **Durability:** Counts in one process are lost when it stops. Variant 3 keeps its counts in the file.
- **Repeated request id:** The repeat returns the number that the first request got, even if the key has been called since. The same id with a different key raises `ValueError`.
- **Limits on arguments:** `concurrency_level` must be an integer of at least 1, and `max_held` must be an integer of at least 0. Anything else raises `ValueError`, and `True` and `False` are rejected too. With `max_held=0`, the estimate is exact as soon as `record` returns.
- **Removal:** There is no reset and no removal of keys.
