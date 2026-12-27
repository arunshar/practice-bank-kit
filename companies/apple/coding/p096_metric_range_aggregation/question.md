# p096: Metric collection with time range aggregation

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** Software Engineer (from the title of a linked report) | **Level:** not stated | **Round:** phone screen (from the title of a linked report) | **Reported:** Dec 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Dec 2026).

## Problem

Build a store for metric readings. It supports two operations.

- `add(key, timestamp, value)` records that the metric `key` had the integer `value` at time `timestamp`. The value may be negative.
- `aggregate(key, start, end)` looks at every reading of `key` whose time lies in the closed range `[start, end]`. It returns `(count, sum, min, max, avg)`. It returns an empty result when the range holds no reading.

Readings may arrive in any time order. The source adds that keeping one plain integer total is not enough. You must decide what to store and how to combine it.

**Program form:**

- The first input line is `n`, the number of operations.
- Each of the next `n` lines is `ADD key timestamp value` or `AGG key start end`.
- Print one line for each `AGG`. The line is `count sum min max avg`, with `avg` shown with two decimals. Print `EMPTY` when the range holds no reading.

## Examples

**Example 1 (from the source):** The source shows this same example twice.

```text
Input
5
ADD a 1 10
ADD a 2 20
ADD a 3 30
AGG a 1 3
AGG a 2 2

Output
3 60 10 30 20.00
1 20 20 20 20.00
```

**Example 2 (mine):** Readings arrive out of time order, and values are negative.

```text
Input
5
ADD cpu 9 -4
ADD cpu 3 7
ADD cpu 5 -4
AGG cpu 3 5
AGG cpu 10 20

Output
2 3 -4 7 1.50
EMPTY
```

**Example 3 (mine):** One key reports twice at the same time. Both readings count under the base rule.

```text
Input
3
ADD a 1 10
ADD a 1 30
AGG a 1 1

Output
2 40 10 30 20.00
```

## Constraints

- `1 <= n <= 10^5`.
- Timestamps and values are 32-bit integers.

## Variants

The source page shows no variants. These are mine, for practice.

- **All operations known up front:** You receive the whole list of operations first and then produce every answer. The answers must match what the live store would return.
- **Deduplicated store:** The store takes a rule for repeated reports of one key at one time. The rules are listed under Assumptions.

## Follow-ups

The first follow-up is from the source. The others are mine.

1. How would you clean and deduplicate the data, for example when one key is reported many times at the same timestamp?
2. Your sum runs in a language with fixed-width integers. What can go wrong?
3. Memory grows with every reading. How do you keep it bounded?
4. Many threads add and query at once. What do you change?
5. One machine is not enough. How do you split the store, and how do you combine partial answers?
6. A user now asks for the median or the 99th percentile over a range. What changes?

## Assumptions

- **Repeated time, base rule:** Every `add` is its own reading, so two readings at one time both count. The source does not state this.
- **Duplicate rules:** The names are `all` (the base rule), `exact`, `first`, `last`, `min`, `max` and `sum`.
  - `exact` ignores a report whose key, time and value were all seen before.
  - `first` and `last` keep one reading for each key and time, the earliest or the latest to arrive.
  - `min`, `max` and `sum` also keep one reading for each key and time. Its value is the smallest, the largest or the total of the reports.
- **Range ends:** Both ends are included. A range with `start == end` covers one instant.
- **Reversed range:** A range with `start > end` holds nothing, so the result is empty.
- **Unknown key:** The result is empty.
- **Empty result:** The function returns `None`, and the program prints `EMPTY`.
- **Average rounding:** The average is rounded to two decimals from the exact sum and count. A half rounds away from zero. A result that rounds to zero prints as `0.00`, with no minus sign. The source states only the number of decimals.
- **Keys:** A key is a non-empty string with no whitespace. Keys are case sensitive.
- **Bad input:** A time or value that is not a 32-bit integer raises `ValueError`. So does a bad key, an unknown rule or a malformed program. Booleans are not accepted as integers.
- **Program integers:** An integer is an optional `-` followed by the digits `0` to `9`.
- **Blank lines:** Blank lines at the end of the program are ignored.
- **Sum width:** The sum is not limited to 32 bits.
