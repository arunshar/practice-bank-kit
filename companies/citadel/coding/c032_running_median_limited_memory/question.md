# c032: Median of a growing stream with little memory

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** quant researcher, quant finance | **Level:** new grad with a PhD tag | **Round:** researcher interview for a newly formed team | **Reported month:** Jun 2026 | **Mentions:** 1

**Source:** a reported Citadel interview (Jun 2026). The candidate reported only one line, which asks how to keep a cumulative median with limited memory. The source page expanded that line into three parts and an example, and the candidate did not confirm the expansion. The class names, the function name and the exact rules below were written for this bank. The candidate added that the interview had no standard practice-site problems. The same interview also asked c064.

## Problem

Numbers arrive one at a time, and the stream is very long. At any moment you may be asked for the median of everything that has arrived so far. This is called the running median or cumulative median. You want to use far less memory than the number of values seen.

The discussion has three parts:

1. **Exact answer for real numbers:** The values are arbitrary real numbers in $[0, 1]$. Can you report the exact median without keeping essentially all of the data? Give the reason.
2. **Approximate answer:** Suppose a small error is allowed. Say precisely what the error means, and then keep an answer within that error using little memory.
3. **Exact answer for small integers:** The values are integers from $0$ to $M$. Can the median be exact now? How much memory does it need?

Answer the three parts aloud before you read on, because the function contracts below reveal part of the answers.

The code for this bank covers each part:

- `ExactMedian()` accepts any finite numbers. It has `add(value)`, `median(rule)` and `len()`. It may keep all the data, and it is the reference for the other two.
- `separating_suffix(first, second, low, high)` turns part 1 into something you can run. Two streams have equal length and hold different values. Return more values in `[low, high]` that, when added to both streams, make the two medians differ.
- `ApproximateMedian(epsilon)` has `add(value)`, `median()`, `len()` and `stored_count()`. With $n$ values so far, the target is the lower median, whose rank in sorted order is $\lfloor (n+1)/2 \rfloor$. The answer must be a value from the stream whose rank is at most $\lfloor \varepsilon n \rfloor$ away from the target. This must hold after every value, for any input order.
- `BoundedIntegerMedian(max_value)` has `add(value)`, `median(rule)` and `len()`. It is exact, and its memory must not depend on the length of the stream.

An odd count has one middle value. An even count has two, so the caller names a rule: `LOWER`, `UPPER` or `AVERAGE`.

## Examples

**Example 1 (from the source):** The stream is `5, 1, 9, 3, 8`. The source gives the lower and upper answers. This bank added the average column.

| Values so far | `LOWER` | `UPPER` | `AVERAGE` |
|---|---|---|---|
| 5 | 5 | 5 | 5 |
| 5, 1 | 1 | 5 | 3 |
| 5, 1, 9 | 5 | 5 | 5 |
| 5, 1, 9, 3 | 3 | 5 | 4 |
| 5, 1, 9, 3, 8 | 5 | 5 | 5 |

**Example 2 (written for this bank):** The stream is `1, 2, ..., 10` and `epsilon` is 0.2. The target rank is 5 and the allowed distance is 2. Any of the values 3, 4, 5, 6 and 7 is a correct approximate answer.

**Example 3 (written for this bank):** The streams `[0.2, 0.5, 0.7]` and `[0.2, 0.5, 0.9]` both have median 0.5. Add `1, 1` to each one. The medians become 0.7 and 0.9.

## Constraints

- The source gives no numeric limits. It says only that memory must be much smaller than the number of values seen.
- This bank asks `ApproximateMedian(0.01)` to hold at most 2,000 stream values at any time during the 100,000-value streams in the tests.
- The length of the stream is not known in advance.
- `epsilon` satisfies $0 < \varepsilon < 1/2$.
- `separating_suffix` must return fewer values than the length of one input stream.

## Variants

These three variants come from the source page:

- **Arbitrary reals, exact:** This is part 1. The tests cover it with `ExactMedian` and `separating_suffix`.
- **Approximate:** This is part 2. The source gives $\varepsilon = 0.01$ as an example of the allowed error.
- **Bounded integers, exact:** This is part 3.

## Follow-ups

The source has no follow-ups beyond the three parts. These were written for this bank:

1. Rank error and value error are different. When would you want each one, and what changes if a value error is enough for reals in $[0, 1]$?
2. Can randomness make the approximate version simpler?
3. The stream is split over many machines. How do you combine the results?
4. The median must cover only the last $W$ values. What breaks?
5. You are allowed to read the data a second time. Can the answer be exact with little memory?
6. In part 3, $M$ is about $10^9$. What do you do?

## Assumptions

- **Even counts:** The default rule is `LOWER`. For an odd count every rule returns the same middle value. An unknown rule raises `ValueError`.
- **Average:** For an even count, `AVERAGE` returns an exact `Fraction`, so nothing is rounded. `Fraction(3) == 3` is true in Python.
- **Values:** `ExactMedian` and `ApproximateMedian` accept any `int` or finite `float`, because the source example has values above 1. Booleans, NaN, infinities and other types raise `ValueError`.
- **Integer range:** Both 0 and `max_value` are valid in `BoundedIntegerMedian`. A value of -1, a value of `max_value + 1` or a `float` such as `3.0` raises `ValueError`. A `max_value` of 0 is allowed.
- **Failed calls:** A rejected value leaves the object unchanged.
- **Empty stream:** `median` raises `ValueError` before the first value.
- **Ties and rank:** Equal values each count. A value that appears several times occupies several neighboring ranks, and the nearest of them counts for the error.
- **Touching the error limit:** A distance of exactly $\lfloor \varepsilon n \rfloor$ is allowed. The answer must be the exact lower median while $\varepsilon n < 1$.
- **Epsilon:** It is a `float` or a `Fraction`. The values 0 and 1/2 are rejected, and so are integers.
- **Memory:** Memory is counted in stored values or counters. One counter is one machine word.
- **Suffix function:** It raises `ValueError` when the lengths differ, when a value is outside `[low, high]`, or when both streams hold the same values with the same counts. Order inside a stream does not matter.
