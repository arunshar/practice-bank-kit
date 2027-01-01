# u111: Count the hits of the last five minutes

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported month:** Jan 2026 | **Mentions:** 1, marked as a single report | **Difficulty:** medium

**Source:** a reported Uber interview (Jan 2026). The page gives a full statement with two examples. The answer is reused from the apple bank (p001) and was adapted. Entry u015 asks a wider question, in which each element has its own count and the window is a parameter.

## Problem

A service wants to know how many hits it received during the last five minutes, which is 300 seconds. Write a class `HitCounter`.

- `HitCounter()` creates a counter with no hits.
- `hit(timestamp)` records one hit at the given second. It returns nothing.
- `getHits(timestamp)` returns how many hits happened during the last 300 seconds, counted back from `timestamp`. These are the hits whose second lies in the inclusive range [timestamp - 299, timestamp].

Timestamps are whole seconds. Several hits may carry the same second. Calls to both methods arrive in time order, so a timestamp is never smaller than the one before it.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are extra examples of this bank.

**Example 1:**

| Call | Result |
|---|---|
| hit(1), hit(2), hit(3) | none |
| getHits(4) | 3 |
| hit(300) | none |
| getHits(300) | 4 |
| getHits(301) | 3 |

The source states the calls as a list of method names, `["HitCounter","hit","hit","hit","getHits","hit","getHits","getHits"]`, and a list of arguments, `[[],[1],[2],[3],[4],[300],[300],[301]]`. The output list is `[null,null,null,null,3,null,4,3]`.

**Example 2:** After hit(1), hit(1), hit(1), the calls getHits(1) and getHits(300) both return 3. Hits in the same second all count.

**Example 3:** After hit(1), hit(2), hit(300), the call getHits(300) returns 3 and getHits(301) returns 2.

**Example 4:** After hit(1), hit(1), hit(2), the calls getHits(2) and getHits(300) return 3, and getHits(301) returns 1.

**Example 5:** After hit(1000), the call getHits(1299) returns 1 and getHits(1300) returns 0.

## Constraints

These limits come from the source.

- `1 <= timestamp <= 2 * 10^9`
- Timestamps never decrease across the whole sequence of calls.
- There are at most 300 calls to the two methods.

## Variants

- **Second build:** The practice notes of the source ask you to build the counter in two different ways. Write `HitCounterAlternative` with the same methods and results as `HitCounter`.

The source shows no other variant. I kept these two from the earlier entry as practice.

- **Variant 1, the counter reads a clock:** Write `WallClockCounter(clock)` with `increment()` and `getValue()`. The methods take no timestamp, and many threads may call them. The window is still five minutes.
- **Variant 2, a very high hit rate:** Write `HighRateCounter(clock)` with the same methods and results as `WallClockCounter`. Many threads now call `increment()` all the time.

## Follow-ups

The practice notes of the source ask you to prepare question 1. The others are extra questions of this bank.

1. What happens to your design when the hit rate becomes very high?
2. Can you avoid bookkeeping for every single hit without losing any hits, and what does that cost in accuracy?
3. What would you do if the time has a resolution finer than one second and the count must be exact?
4. What would you do beyond one machine?
5. Would a map from timestamp to count also work?
6. How would you change the class if timestamps could arrive slightly out of order?

## Assumptions

- **Range edges:** A hit of age 299 seconds counts, and a hit of age 300 seconds does not. Example 1 shows this, because the hit at second 1 counts at 300 and not at 301.
- **Equal timestamps:** One sentence of the source says that timestamps increase, and its constraints say that they never decrease. The examples repeat timestamps, so equal ones are fine.
- **Order:** One time order covers both methods, so `getHits(20)` followed by `hit(19)` is an error.
- **Bad input:** A timestamp that is not an integer, is below 1, or goes back in time raises `ValueError`. The rejected call changes nothing. A boolean is not accepted as an integer.
- **Limits:** The code does not reject timestamps above 2 * 10^9, and it does not count the calls. I design for far more than 300 calls.
- **Window length:** Every constructor takes an optional `window_seconds`, a positive integer that defaults to 300. A bad value raises `ValueError`. In the clock forms it is the second argument, after `clock`.
- **Clock forms:** `clock()` returns seconds as a number, and it is rounded down to a whole second. The result covers the current second and the 299 seconds before it. The default clock is `time.monotonic`, because system time can jump.
- **Clock that steps back:** The counter keeps using the latest second that it has seen. For `HighRateCounter` I promise this only within one thread, and I assume a clock that never goes back when several threads write.
