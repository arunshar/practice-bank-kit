# g105: Device event deduplication and ranking by best 300-second window

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** software engineer | **Level:** not stated | **Round:** AI coding and behavioral interview | **Reported month:** Dec 2026 | **Mentions:** 1

This is a reported Google interview (Dec 2026). Only a rough outline of the question was reported, without the scoring formula. The full statement below is a reconstruction, so treat the scoring rule, the input format and the limits as practice assumptions. The report does not say which AI tool the round allowed.

## Problem

Several devices send events. An event has a device id, a timestamp in whole seconds and an integer value. The events can arrive in any order, and the same event can be sent more than once.

1. **Repeated events:** Two events are copies of each other when the device id, the timestamp and the value all match. Count one of them as unique and each extra copy as a duplicate.
2. **Window score:** Take one device and one of its event timestamps `t`. The window `[t, t+300)` includes `t` and excludes `t+300`. Its score is the sum of the values of the device's unique events inside it.
3. **Device score:** The score of a device is the largest window score over all of its event timestamps.
4. **Ranking:** List the devices from the highest score to the lowest. Devices with equal scores are listed by device id in ascending lexicographic order.

Write two functions.

- `rank_devices(events)` takes a list of `(device_id, timestamp, value)` tuples. It returns `((total, unique, duplicates), ranking)`, where `ranking` is a list of `(device_id, score)` pairs with the top device first.
- `solve(text)` takes the whole program input as one string and returns the whole output as one string, with lines joined by `\n` and no final newline.

**Input format:** The first line holds `n`, the number of events. Each of the next `n` lines holds `device_id timestamp value`, separated by spaces.

**Output format:** The first line holds `total unique duplicates`. Then there is one line `device_id score` for each device, in rank order.

## Examples

Example 1 comes from the source. Examples 2 to 4 were written for this bank.

**Example 1 (source):**

Input:

```
5
a 0 10
a 100 20
a 300 5
b 50 40
a 100 20
```

Output:

```
5 4 1
b 40
a 30
```

The window of `a` that starts at 0 holds the values 10 and 20. The event at 300 is outside it. The second copy of `a 100 20` adds nothing.

**Example 2 (bank):** Two events share a device and a time but differ in value, so both count.

```
rank_devices([("x", 7, 1), ("x", 7, 2)])  ->  ((2, 2, 0), [("x", 3)])
```

**Example 3 (bank):** Equal scores are ordered by device id, compared as text.

```
rank_devices([("d2", 0, 5), ("d10", 9, 5)])  ->  ((2, 2, 0), [("d10", 5), ("d2", 5)])
```

**Example 4 (bank):** No events.

```
solve("0\n")  ->  "0 0 0"
```

## Constraints

These limits come from the reconstruction and are not confirmed.

- `0 <= n <= 1000000`
- `0 <= timestamp <= 1000000000`
- `0 <= value <= 10000`
- The expected running time is `O(n log n)`.

## Variants

The source shows no variants. This bank added these three for practice.

1. **Live board:** Events arrive one at a time and the answers are needed between arrivals. Write a class `LiveScoreboard` with `add(device_id, timestamp, value)`, which returns `False` for a repeated event and `True` otherwise. It also has `score(device_id)` (or `None` for an unknown device), `counts()` and `ranking()`.
2. **Shorter windows and negative values:** Values now lie between `-10000` and `10000`. A window may start at any second and have any length from 1 to 300 seconds, and it must hold at least one event. Write `rank_devices_any_length(events)`, which returns the same shape as `rank_devices`.
3. **Top k only:** Write `top_devices(events, k)`, which returns the first `k` pairs of the ranking.

## Follow-ups

The source shows no follow-ups. This bank added these for practice.

1. Why is it enough to start windows at event timestamps? What changes if values can be negative?
2. The report must also say where each device's best window starts. How do you do that?
3. The events do not fit in memory. What do you do?
4. The work must run on many machines. How do you split it?
5. Repeated events can arrive at most one hour late. How does that limit the memory used to detect them?
6. An AI assistant wrote the first version of your code. How do you check it?

## Assumptions

- **Copies:** All three fields must match. Events with the same device and time but different values are separate events.
- **Duplicate count:** `duplicates` equals `total - unique`, so three copies of one event add 2.
- **Window edges:** The start is inside the window and `t+300` is outside it. Events at 0 and 299 share a window, and events at 0 and 300 do not.
- **Device ids:** An id is a non-empty string with no whitespace. Ids are compared by character code, so `Z` comes before `a` and `d10` comes before `d2`.
- **Zero values:** A device whose values are all 0 has score 0 and still appears in the ranking.
- **Empty input:** The output is the single line `0 0 0`.
- **Bad input:** The functions raise `ValueError` for a timestamp or value outside its range, for a non-integer number and for a bad id. `solve` also raises it when the number of event lines differs from `n`. Numbers in the text use the digits 0 to 9 only, with no sign. Blank lines after the last event are ignored.
- **Window length:** The functions accept an optional `window` argument, 300 by default, which must be a positive integer.
