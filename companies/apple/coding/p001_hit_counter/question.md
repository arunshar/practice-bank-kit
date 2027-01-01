# p001: Hit counter over the last five minutes

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, Infra Eng | **Level:** ICT4 in one report, untagged elsewhere | **Round:** phone screen and onsite coding | **Difficulty:** medium | **Reported:** Oct 2026, also Aug and Sep 2026 | **Mentions:** 3

**Source:** a reported Apple interview (Oct 2026). The question page and two reports give a full statement. The onsite event system in Variant 3 comes from a one-line summary only.

## Problem

A website wants to know how many hits it received during the last five minutes, which is 300 seconds. Write a class `HitCounter` with two methods.

- `hit(timestamp)` records one hit at the given second.
- `getHits(timestamp)` returns the number of hits whose second lies in the inclusive range [timestamp - 299, timestamp].

Timestamps are whole seconds. Several hits may carry the same second. Calls to both methods arrive in time order, so a timestamp is never smaller than the one before it.

## Examples

Examples 1 to 4 come from the source. Example 5 is mine.

**Example 1:**

| Call | Result |
|---|---|
| hit(1), hit(2), hit(3) | none |
| getHits(4) | 3 |
| hit(300) | none |
| getHits(300) | 4 |
| getHits(301) | 3 |

**Example 2:** After hit(1), hit(1), hit(1), the calls getHits(1) and getHits(300) both return 3.

**Example 3:** After hit(1), hit(2), hit(300), the call getHits(300) returns 3 and getHits(301) returns 2.

**Example 4:** After hit(1), hit(1), hit(2), the calls getHits(2) and getHits(300) return 3, and getHits(301) returns 1.

**Example 5:** After hit(1000), the call getHits(1299) returns 1 and getHits(1300) returns 0.

## Constraints

- Each timestamp satisfies 1 <= timestamp <= 2 * 10^9.
- Timestamps never decrease across the whole sequence of calls.
- One page allows at most 300 calls in total. Another report allows at most 10^5 calls.
- Two reports ask you not to store one record per hit. One of them asks for constant time per call and for memory that depends only on the 300-second span.

## Variants

- **Second build:** The preparation notes suggest building the counter in two different ways. Write `HitCounterAlternative` with the same methods and results as `HitCounter`.
- **Variant 1, command form:** The first line holds the number of operations. Each later line is `hit t` or `get t`. Produce one result for every `get`. Here the function `run_commands(text)` returns the results as a list. Example 3 in this form is `5`, `hit 1`, `hit 2`, `hit 300`, `get 300`, `get 301`, and the results are 3 and 2.
- **Variant 2, clock form:** The phone screen usually names the methods `increment()` and `getValue()`. They take no timestamp and read the clock themselves. The span is still five minutes. The interviewer accepts a timestamp argument while you code, because it makes testing possible. Write `WallClockCounter(clock)`.
- **Variant 3, event system:** An infrastructure onsite asked for an event system over a given time span, and it had to be safe when many threads call it. The report gives no method names or limits. Write `EventWindow(window_seconds, clock)` with `record(event)`, `count()` and `events()`. I chose this interface. The round then moved to distributed systems basics.

## Follow-ups

1. What changes when `increment()` is called hundreds of millions of times? The class `HighRateCounter(clock)` is the coding form of this question.
2. Can you avoid bookkeeping for every single hit without losing any hits?
3. What does that choice cost in accuracy?
4. What would you do if the counts must be exact?
5. What would you do at extreme scale, beyond one machine?
6. A reader of one report asked whether a map from timestamp to count would also work. Does it?

The source gave follow-ups 1 to 5 as titles only, with no answers.

## Assumptions

- **Range edges:** A hit of age 299 seconds counts, and a hit of age 300 seconds does not.
- **Order:** One time order covers both methods, so `getHits(20)` followed by `hit(19)` is an error. Equal timestamps are fine.
- **Bad input:** A timestamp that is not an integer, is below 1, or goes back in time raises `ValueError`. The rejected call changes nothing. A boolean is not accepted as an integer.
- **Upper limit:** The code does not reject timestamps above 2 * 10^9, because Python integers do not overflow.
- **Call limit:** The two call limits disagree, so I design for the larger one.
- **Span length:** The constructor takes an optional `window_seconds`, a positive integer that defaults to 300. A bad value raises `ValueError`.
- **Command form:** The header must match the number of operation lines, blank lines are skipped, and numbers use the ten ASCII digits only. Anything else raises `ValueError`.
- **Clock form:** `clock()` returns seconds as a number, and it is rounded down to a whole second. The result covers the current second and the 299 seconds before it. The default clock is `time.monotonic`, because system time can jump.
- **Clock that steps back:** The counter keeps using the latest second that it has seen. For `HighRateCounter` I promise this only within one thread, and I assume a clock that never goes back when several threads write.
- **Event system:** Times are not rounded here. For this class `window_seconds` is required, and it may be any positive finite number, including a fraction. Zero, a negative number, infinity and NaN raise `ValueError`. An event is kept while its age is strictly less than `window_seconds`. Reading the clock and storing the event are one step, so the stored order is the time order.
