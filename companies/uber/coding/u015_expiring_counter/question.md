# u015: Counter whose entries expire after a time window

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** Senior for the onsite report, untagged for the phone screen | **Round:** phone screen, and the second onsite coding round | **Difficulty:** medium | **Reported:** Jul 2026 | **Mentions:** 1

**Source:** a reported Uber interview (Jul 2026). The phone screen page gives a full statement with two examples. The onsite report is a short summary with method names only. It was posted in July, and its heading places the interview in June. The answer adapts a related entry in the amazon bank (a041).

## Problem

Build a class `Counter` that remembers copies of elements for a limited time. Each copy has the same lifetime, which is fixed when the object is created.

- `Counter(window)` sets the lifetime to `window` seconds.
- `put(timestamp, element)` adds one copy of `element` at second `timestamp`. It returns nothing.
- `getCount(timestamp, element)` returns how many copies of `element` are live at second `timestamp`.
- `getTotalCount(timestamp)` returns how many copies are live at second `timestamp`, over all elements.

A copy that was added at second `s` is live at second `t` only while `t - s < window`. When the difference reaches `window`, the copy no longer counts. Adding the same element again creates a separate copy with its own lifetime.

The calls arrive in time order, so a timestamp is never smaller than the one before it. Several calls may share a timestamp.

## Examples

Examples 1 and 2 come from the source. Examples 3 and 4 are mine.

**Example 1:** `window = 10`

| Call | Result |
|---|---|
| put(1, "a"), put(3, "a"), put(5, "b") | none |
| getCount(6, "a") | 2 |
| getTotalCount(6) | 3 |
| getCount(12, "a") | 1 |
| getTotalCount(12) | 2 |

**Example 2:** `window = 2`

| Call | Result |
|---|---|
| put(1, "x"), put(1, "x"), put(2, "y") | none |
| getCount(2, "x") | 2 |
| getTotalCount(3) | 1 |
| getCount(3, "x") | 0 |

Both copies of "x" have age 2 at second 3, so they are gone.

**Example 3:** `window = 1`. After put(5, "a"), the call getCount(5, "a") returns 1 and getCount(6, "a") returns 0.

**Example 4:** `window = 300`. After put(1, "a"), the call getCount(300, "a") returns 1, getCount(301, "a") returns 0 and getCount(301, "zzz") returns 0.

## Constraints

- 1 <= window <= 10^9
- 1 <= timestamp <= 10^9
- Timestamps never decrease across the whole sequence of calls.
- An element is made of lowercase English letters.
- There are at most 10^5 calls to the three methods in total.

## Variants

The demands come from the source. The class names, the `copies` argument and the `parallelism` argument are mine.

1. **Very high input rate (phone screen and onsite):** The system now receives about one million puts per second or more. Write `HighRateCounter(window)` with the same methods and results as `Counter`. Its memory must not grow when the same element is put many times within one second. Its `put` also takes an optional third argument `copies`, which adds several copies in one call.
2. **Clock and threads (onsite):** The onsite report names the methods `put()`, `get_count()` and `get_total_count()`. The window, for example 300 seconds, is given to the constructor, and time handling was not the focus. Write `ConcurrentCounter(window, clock, parallelism)` with `put(element)`, `get_count(element)` and `get_total_count()`. The object reads the time from `clock()`, and many threads may call it at once. The candidate discussed threads only verbally, so the code is extra practice.

## Follow-ups

These come from the source. The onsite ones were discussed verbally.

1. How do you handle about one million inputs per second or more?
2. How do you make `put()` as cheap as possible when the request rate is very high?
3. What changes in a production environment?
4. How do you handle many threads?

I add one more:

5. What is the slowest single call, and how do you shorten it?

## Assumptions

- **Edge rule:** A copy of age `window - 1` counts, and a copy of age `window` does not. The source states this rule.
- **Same second:** A put and a query may share a second. The query sees every put that was called before it.
- **Order:** One time order covers all three methods. After getTotalCount(20), the call put(19, "a") is an error.
- **Bad input:** A window or timestamp that is not an integer of at least 1 raises `ValueError`. A boolean is not accepted. A timestamp that goes back in time raises `ValueError`. A rejected call changes nothing, and it does not move the time forward.
- **Elements:** Any non-empty string is accepted, because nothing depends on the alphabet. An empty string or another type raises `ValueError`. An element that was never added has count 0.
- **Upper limits:** The code does not reject values above 10^9.
- **Copies:** `copies` is an integer of at least 1, and anything else raises `ValueError`.
- **Onsite methods:** The report does not say what the counts cover. I read `get_count` as the count for one element and `get_total_count` as the count for all elements, as on the phone screen page.
- **Clock:** `clock()` returns seconds as a number, and it is rounded down to a whole second. The same edge rule then applies to whole seconds. The default is `time.monotonic`.
- **Clock that steps back:** Within one thread, the counter keeps using the latest second that it has seen. I assume that the clock does not step back when several threads write.
- **Reads during writes:** A read that runs beside active writers may include some of their puts and miss others. The result is exact when no writer is active and the clock stays inside one second during the read.
- **Parallelism:** `parallelism` is an integer of at least 1 that hints at how many threads write at once. It never changes a result.
