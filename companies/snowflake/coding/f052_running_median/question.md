# f052: Median from a data stream

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** not shown | **Difficulty:** hard | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Snowflake interview (month not shown). Only a title and a one-sentence summary were available. The summary defines the median as the middle value of a sorted list of integers. The rest of the statement is the standard form of this well-known problem (LC 295) in my own words. The limits, the examples and the follow-ups are not from the source.

## Problem

Integers arrive one at a time, and nobody knows when the stream will end. Build an object that takes in each integer as it arrives. At any moment, a caller may ask for the median of every integer received so far.

The median is the middle value when the integers are put in increasing order. When the count is even, there are two middle values, and the median is their average.

Write a class `MedianFinder` with these methods:

- `addNum(num)` records one integer.
- `findMedian()` returns the current median as a float.

Adds and queries can be mixed in any order.

Also write `BaselineMedianFinder`, a simple correct version with the same two methods. State it first in the interview and compare against it.

## Examples

The source shows no examples. All of these are mine.

| Calls in order | Medians returned |
|---|---|
| add 1, add 2, query, add 3, query | `1.5`, `2.0` |
| add 5, query, add 2, query, add 10, query, add 4, query | `5.0`, `3.5`, `5.0`, `4.5` |
| add 7, add 7, add 7, add 1, query | `7.0` |
| add -3, add -8, query | `-5.5` |

## Constraints

- The source gives no limits. These practice limits are mine.
- There are up to $10^5$ calls in total, and the values lie between $-10^9$ and $10^9$.
- Reading all earlier integers again on every query is too slow for these limits.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. The first two are common ones for this problem, and the last two are mine. The first three have code in this bank.

1. **Small known range:** Every integer lies in a small range that you know in advance. What would you change? The bank's name is `BoundedMedianFinder(low, high)`.
2. **Mostly in the range:** About 99% of the integers lie in that range, and the rest can be anything. What would you change now? The bank's name is `MostlyBoundedMedianFinder(low, high)`.
3. **Recent values only:** Report the median of just the latest `size` integers, or of all of them while fewer have arrived. The bank's name is `WindowMedianFinder(size)`.
4. **Too much data for memory:** The stream is too long to store, or it is spread over many machines. What can you still promise? This one needs only a spoken answer.

## Assumptions

- **Names:** The source does not show a signature. The class and method names come from the standard form.
- **Empty stream:** `findMedian()` raises `ValueError` before the first `addNum`.
- **Return type:** `findMedian()` returns a float in every case, including an odd count.
- **Even count:** The median is the average of the two middle values. If they are equal, it is that value. The average is not rounded to an integer.
- **Duplicates:** Every arrival counts, so equal integers are kept separately.
- **Accepted values:** `addNum` takes only an int. A bool, a float (even `3.0`), `None` or a string raises `ValueError`.
- **Rejected values:** A rejected `addNum` leaves the object unchanged.
- **Size of values:** A median too large for a float is out of scope. That limit is about $1.8 \times 10^{308}$.
- **Queries:** `findMedian()` does not change the recorded integers, so repeated queries give the same answer.
- **Range:** Both ends are included, both must be ints, and `low` may equal `high`. Negative ends are allowed. A bad range raises `ValueError`.
- **Out of range:** `BoundedMedianFinder` raises `ValueError` for an integer outside the range. `MostlyBoundedMedianFinder` accepts it.
- **Meaning of 99%:** This is an expectation about the stream and not a guarantee at every moment. The answer must stay exact even if most values so far are outside the range.
- **Window:** `size` must be an int of at least 1, and anything else raises `ValueError`. A value leaves at the moment when `size` newer values have arrived. Rejected values do not take a place in the window.
- **Threads:** One thread uses an object at a time.
