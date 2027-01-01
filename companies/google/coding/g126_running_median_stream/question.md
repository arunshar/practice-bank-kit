# g126: Median of a number stream, with small-range and k-th smallest follow-ups

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE | level not stated | round technical screen (no duration shown) | reported Aug 2026 (last asked 2026-08-03) | mentions 1 | difficulty medium

**Source note:** This is a reported Google interview (Aug 2026). The page labels the frequency as a single report. It gives the stage as a technical screen, while the title of its one related discussion speaks of an onsite in November 2025. The median part starts from the answer in the amazon bank (a026).

## Problem

Numbers arrive one at a time, and the stream has no known end. At any moment, a caller may ask for the median of all numbers received so far.

The median is the middle value when the numbers are put in increasing order. When the count is even, it is the average of the two middle values.

The source calls this a nearly unchanged version of LC 295. Write a class `MedianStream` with these methods:

- `add(value)` records one number. LC 295 calls it `addNum`.
- `median()` returns the current median as a float. LC 295 calls it `findMedian`.
- `count()` returns how many numbers have been recorded. The bank added this one.

The base part needed complete working code, a dry run by hand, and the time and space costs.

## Examples

The source shows no examples. All of these are mine.

| Calls in order | Medians returned |
|---|---|
| add 5, median, add 2, median, add 10, median, add 4, median | `5.0`, `3.5`, `5.0`, `4.5` |
| add 1, add 2, median, add 3, median | `1.5`, `2.0` |
| add 7, add 7, add 7, add 1, median | `7.0` |
| add -3, add -8, median | `-5.5` |

## Constraints

- The source states no limits. For practice, assume up to $10^5$ calls, with values between $-10^9$ and $10^9$.
- Adds and queries can be mixed in any order.
- Sorting all numbers again for every query is too slow.

## Variants

1. **The plan is known in advance (mine):** You receive the whole list of calls at once, so you can look at it before you answer. Write `answer_kth_calls(calls)`. Each call is `("add", value)` or `("kth", k)`. Return the answers of the `"kth"` calls in order.
   - Example: `[("add",5), ("add",2), ("kth",1), ("add",0.5), ("kth",1), ("kth",3)]` gives `[2, 0.5, 5]`.

## Follow-ups

Follow-ups 1 and 2 come from the source. In the report, the first stopped at a design with pseudocode, and the second was only discussed because time ran out. The bank asks for code for both. Follow-ups 3 and 4 are mine and need only a spoken answer.

1. The values come from a very small range. How do the stored data and the query change? Write `BoundedMedianStream(low, high)` with `add`, `median`, `count` and `kth_smallest`.
2. The query now asks for the `k`-th smallest number, and `k` can be different each time. What has to change?
   - Write `KthSmallestStream()` for any numbers, with `add`, `kth_smallest(k)` and `count`.
   - Write `BoundedKthStream(low, high)` for ints in a known range, with the same methods. It should stay fast when the range is large.
   - Example: after adding 5, 2, 10, 4 and 2, the answers for `k` from 1 to 5 are 2, 2, 4, 5 and 10.
3. Only the latest $w$ numbers count. What changes?
4. The stream is too long to keep in memory. What can you still promise?

## Assumptions

- **Empty stream:** `median()` raises `ValueError` before the first `add`, and `count()` returns 0.
- **Return type:** `median()` returns a float, also for an odd count. `kth_smallest(k)` returns the number as it was recorded.
- **Duplicates:** Every arrival counts, so equal numbers are kept separately.
- **Meaning of k:** `k = 1` is the smallest number. A `k` that is not an int from 1 to the current count raises `ValueError`.
- **Accepted values:** `add` takes an int or a finite float. A boolean, a NaN, an infinity or any other type raises `ValueError`.
- **Size of values:** The sum of two values must fit in a float. Larger values are out of scope.
- **Range classes:** Both ends of the range are included, both must be ints, and `low` may equal `high`. A bad range raises `ValueError`. These classes accept only ints inside the range, so `3.0` raises `ValueError` too.
- **Rejected calls:** A rejected `add` or query changes nothing.
- **Known calls:** `answer_kth_calls` takes any iterable of calls, and this includes an iterator that can be read only once. An unknown call name, a bad value or a bad `k` raises `ValueError`.
- **Threads:** One thread uses an object at a time.
- **Limits:** The code does not enforce the practice limits.
