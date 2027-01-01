# f009: Count events of one type inside a time range

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE | level untagged | round phone screen, 45 min | reported Aug 2026 and May 2026 | mentions 3 | difficulty medium | frequency low

**Source:** a reported Snowflake interview (Aug 2026). The full question page was available. It gives the statement, one example, one minority variant and one follow-up. It gives no numeric limits.

## Problem

Your service receives a stream of events. Each event has a type, which is a string, and a timestamp, which is an integer. Events of many types are mixed in one stream, and their timestamps never go down from one event to the next.

Write a class `EventCounter` with two methods.

- `receive(event_type, timestamp)` records one event and returns nothing.
- `count(event_type, start_time, end_time)` returns how many events of that type satisfy `start_time <= timestamp <= end_time`. Both ends belong to the range. A type that has never been received gives 0.

Calls to the two methods can be mixed in any order.

## Examples

**Example 1 (from the source):** The stream delivers these four events in this order.

| Call | Result |
|---|---|
| `receive("login", 100)` | none |
| `receive("click", 110)` | none |
| `receive("login", 120)` | none |
| `receive("login", 200)` | none |
| `count("login", 100, 150)` | 2 |
| `count("login", 100, 250)` | 3 |
| `count("click", 0, 1000)` | 1 |

**Example 2 (mine):** This example continues from the same four events.

| Call | Result | Reason |
|---|---|---|
| `count("login", 120, 200)` | 2 | Events exactly at both ends count. |
| `count("login", 121, 199)` | 0 | No login lies strictly between 120 and 200. |
| `count("logout", 0, 1000)` | 0 | This type was never received. |
| `count("login", 250, 100)` | 0 | The range is empty because the start is after the end. |
| `receive("login", 200)` | none | A second login arrives at the same second. |
| `count("login", 200, 200)` | 2 | Equal timestamps are separate events. |

## Constraints

- Timestamps never decrease over the whole sequence of `receive` calls, across all types.
- The number of events is large. The source says that a pass over every stored event for each `count` is not the answer it wants.
- The source gives no exact sizes. I use up to $10^5$ events and $10^5$ queries as a working size.

## Variants

1. **Only the most recent records (minority variant from the source):** A stream delivers `(timestamp, key)` records, and the object may keep only the `m` most recent ones. One operation records an event. A second operation counts the different keys that appear before a query timestamp. An extension returns the most frequent key before the query timestamp. The source tells you to ask three questions first. Is the cutoff strict? How do ties break? Does the frequency cover only the kept records?

   The class name comes from the source. The method names and the `inclusive` argument are mine. Write `RecentKeyWindow(capacity, inclusive=False)` with `record(timestamp, key)`, `count_unique_before(query_time)` and `most_frequent_before(query_time)`.

   My example uses `capacity = 3`. The records are (1, "a"), (2, "b"), (3, "b") and (5, "c"), so the record at 1 is dropped.

   | Call | Strict cutoff | Inclusive cutoff |
   |---|---|---|
   | `count_unique_before(5)` | 1 | 2 |
   | `count_unique_before(6)` | 2 | 2 |
   | `most_frequent_before(6)` | `"b"` | `"b"` |
   | `most_frequent_before(2)` | `None` | `"b"` |

2. **Events in any order (from the follow-up in the source):** Write `OutOfOrderEventCounter` with the same two methods and the same results, but let `receive` accept timestamps in any order. The class name is mine.

## Follow-ups

This one comes from the source, which says that interviewers ask it directly:

1. What changes if timestamps can arrive out of order?

These are mine. Follow-ups 2 and 3 match the general pattern in the trend guide, which says that Snowflake interviewers often add threads and a space limit:

2. Many threads call `receive` and `count` at once. How do you keep the class correct and fast?
3. Memory is limited. What can you drop or compress, and what does the caller lose?
4. When all timestamps arrive in order, why not use the more general structure anyway?
5. In variant 1, how would you answer faster if the query time were later than every record?
6. How would you run this service on many machines?

## Assumptions

- **Timestamps:** Any Python integer is valid, including 0 and negative values. A value of another type, or a boolean, raises `ValueError`. The same rule holds for query times.
- **Event types and keys:** They must be strings, and otherwise `ValueError` is raised. The comparison is exact, so `"Login"` and `"login"` are different. The empty string is a valid type.
- **Range ends:** Both ends count, so `count(e, t, t)` returns the events at exactly `t`.
- **Start after end:** The range is empty and the result is 0. No error is raised.
- **Equal timestamps:** Two events with the same type and the same timestamp are two events.
- **Broken order:** In `EventCounter` and `RecentKeyWindow`, a timestamp smaller than the previous one raises `ValueError`, even when the types differ. The rejected event leaves the object unchanged.
- **Queries:** A `count` call for an unknown type stores nothing.
- **Most recent `m` records:** The kept records are the last `m` that were recorded. If several records share the oldest timestamp, the one that arrived first is dropped first. A capacity below 1 raises `ValueError`, and so does a capacity that is a boolean or is not an integer.
- **Cutoff:** "Before" is strict by default, so a record at exactly the query time does not count. With `inclusive=True` it counts.
- **Frequency:** Only the kept records count. A dropped record never affects a result.
- **Frequency ties:** The smallest key in normal string order wins. When no record qualifies, the result is `None`.
- **Threads:** The base classes serve one thread. Follow-up 2 covers more.
