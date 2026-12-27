# a026: Median of a data stream

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** not tagged, and one note mentions a new-grad loop | **Round:** onsite coding, second problem of a data structures and algorithms round, and one low-level design round | **Reported month:** Sep 2026 | **Difficulty:** hard | **Frequency:** low | **Mentions:** 2

**Source:** a reported Amazon interview (Sep 2026). The full question page was available, but it is short. The source names the problem as LC 295. It gives the task, notes and extensions, and it shows no examples, signature or input limits.

## Problem

Numbers arrive one at a time and the stream has no known end. Design a data structure that accepts each number as it arrives. At any moment, a caller may ask for the median of every number received so far.

The median is the middle value when the numbers are put in increasing order. When the count is even, there are two middle values, and the median is their average.

Write a class `MedianStream` with these methods:

- `add(value)` records one number.
- `median()` returns the current median as a float.
- `count()` returns how many numbers have been recorded.

Adds and queries can be mixed in any order. The bank chose the names and added `count()`.

In the reported round, this was the second problem, and the round also had two Leadership Principle questions. Plan about 20 minutes for it, which is my estimate.

## Examples

The source shows no examples. All of these are mine.

| Calls in order | Medians returned |
|---|---|
| add 5, median, add 2, median, add 10, median, add 4, median | `5.0`, `3.5`, `5.0`, `4.5` |
| add 1, add 2, median, add 3, median | `1.5`, `2.0` |
| add 7, add 7, add 7, add 1, median | `7.0` |
| add -3, add -8, median | `-5.5` |
| add 0.5, add 0.25, median | `0.375` |

## Constraints

- The source accepts an answer within $10^{-5}$ of the true median.
- The source gives no limits on the values or on the number of calls. For practice, assume up to $10^5$ calls in total, with values between $-10^9$ and $10^9$.
- Re-reading all earlier numbers on every query is too slow for these limits.

## Variants

1. **An API in a low-level design round:** A new-grad loop in Vancouver asked for the same thing as an API to write, right after a Leadership Principle question. The report gives no further detail, so the shape below is mine. Define one interface, `MedianTracker`, with `add`, `median` and `count`. Callers use only this interface. Then write `make_median_tracker(low=None, high=None, allow_outliers=False)`, which returns a suitable tracker:
   - With no range, it returns a tracker for any numbers.
   - With a range, it returns the tracker of follow-up 1.
   - With a range and `allow_outliers=True`, it returns the tracker of follow-up 2.

The bank also asks for a simple correct version, `BaselineMedianStream`, with the same methods. State it first in the interview and compare against it.

## Follow-ups

1. **Small bounded range:** Every value is an integer in a small known range. What would you change? The bank's name is `BoundedMedianStream(low, high)`.
2. **Mostly bounded:** Only 99% of the values fall in that range, and the rest can be anything. What would you change now? The bank's name is `MostlyBoundedMedianStream(low, high)`.
3. **Recent values only:** Report the median of just the latest $w$ values. This follow-up is mine, and it needs only a spoken answer.
4. **Too much data for memory:** The stream is too long to store, or it is spread over many machines. What can you still promise? This follow-up is mine, and it needs only a spoken answer.

## Assumptions

- **Empty stream:** `median()` raises `ValueError` before the first `add`. `count()` returns 0.
- **Return type:** `median()` returns a float in every case, including an odd count.
- **Even count:** The median is the average of the two middle values. If they are equal, it is that value.
- **Duplicates:** Every arrival counts, so equal numbers are kept separately.
- **Accepted values:** `add` takes an int or a finite float. A bool, a NaN, an infinity or any other type raises `ValueError`.
- **Rejected values:** A rejected `add` leaves the tracker unchanged.
- **Size of values:** Sums of two values fit in a float. Values near the float limit of about $1.8 \times 10^{308}$ are out of scope.
- **Queries:** `median()` does not change the recorded numbers, so repeated queries give the same answer.
- **Range:** The source does not give the size of the range. Both ends are included, both must be ints, and `low` may equal `high`. Negative ends are allowed. A bad range raises `ValueError`.
- **Values with a range:** The two range trackers accept only ints. A float raises `ValueError`, even `3.0`.
- **Out of range:** `BoundedMedianStream` raises `ValueError` for a value outside the range. `MostlyBoundedMedianStream` accepts it.
- **Meaning of 99%:** This is an expectation about the stream and not a guarantee at every moment. The answer must stay exact even if most values so far are outside the range.
- **Factory arguments:** Giving only one end of the range raises `ValueError`. So does `allow_outliers=True` without a range.
- **Threads:** One thread uses a tracker at a time.
