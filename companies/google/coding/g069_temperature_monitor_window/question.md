# g069: Temperature Monitor with Moving Average and O(1) Maximum

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles SWE, level L4, round Onsite Coding 1, reported Sep 2026 (asked Jul to Sep 2026), mentions 1. Source: a reported Google interview (Sep 2026).

## Problem

A sensor sends temperature readings one at a time, in time order. Build a class that keeps track of the most recent N readings, where N is fixed when the class is created. The class supports three operations.

1. `insert(t)` records a new integer reading `t`.
2. `get_moving_average()` returns the mean of the readings currently in the window.
3. `get_max_temp()` returns the largest reading currently in the window, and it must run in O(1) time.

The window holds the last N readings. When fewer than N readings have arrived, the window holds all of them.

### Practice specification

- `insert` runs in amortized O(1) time. Both queries run in O(1) time. Space is O(N).
- At least one reading exists before any query.
- Input format: the first line is `N Q`. Each of the next Q lines is `insert T`, `avg` or `max`. Each `avg` prints the window mean with two decimals. Each `max` prints the window maximum.
- Constraints: $1 \le N, Q \le 2 \cdot 10^5$ and $-10^9 \le T \le 10^9$.

## Examples (as data)

The record does not include a worked example. The examples below are built to match the specification.

Example 1, with N = 3:

| Operation | Window after | Output |
|---|---|---|
| insert 10 | [10] | |
| max | [10] | 10 |
| insert 20 | [10, 20] | |
| avg | [10, 20] | 15.00 |
| insert 5 | [10, 20, 5] | |
| max | [10, 20, 5] | 20 |
| insert 7 | [20, 5, 7] | |
| avg | [20, 5, 7] | 10.67 |
| insert 1 | [5, 7, 1] | |
| max | [5, 7, 1] | 7 |

Example 2, with N = 1: `insert -4`, `max` prints -4, `insert 9`, `avg` prints 9.00.

Example 3, with N = 2 and duplicate maxima: `insert 8`, `insert 8`, `insert 3`, `max` prints 8, because one 8 is still in the window.

## Variants

- **Day-based window:** The report's introduction speaks of the last N days, while the API speaks of the last N readings. In the day version each reading carries a timestamp, and a reading expires once it is more than N days older than the newest time. This version needs a rule for timestamps, expiry timing and ties.

## Follow-ups

1. Is the window a count of readings or a span of elapsed days? How does the design change for each?
2. What should a query return when the window is empty or only partly filled?
3. What is the worst-case cost of one `insert`, and what is the amortized cost?
4. How large can the running sum get, and what integer type does it need?
5. How would you also support the minimum in O(1)? (This is a bank addition. The report did not ask it.)

## Assumptions

- **Window type:** The base problem uses a count window of the last N readings. The day-based window is a separate class.
- **Partial window:** A partly filled window returns the mean and maximum of the readings it holds.
- **Empty window:** A query on an empty window raises `ValueError`. The practice input never does this.
- **Ties:** Duplicate values are allowed, and the maximum is the value itself, so ties need no special rule.
- **Average format:** The class returns a float. Only the text driver rounds to two decimals.
- **Day window rule:** Timestamps are non-decreasing integers in days. A reading at time $s$ stays while $s > now - N$, so the window covers the half-open span $(now - N, now]$. Queries take an optional `now` so that readings can expire without a new insert.
