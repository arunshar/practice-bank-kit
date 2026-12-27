# f019: Most credit from at most K non-overlapping classes

**Metadata:** kind coding | topic dynamic programming on sequences, knapsack and intervals | roles SWE | level untagged | round phone screen, 45 min | reported Jun 2026 | mentions 2 | difficulty medium | frequency low

**Source:** a reported Snowflake interview (Jun 2026). The full question page was available. It gives the statement, two variants, one follow-up and the edge cases. It gives no worked example and no numeric limits.

## Problem

A student chooses classes from a list. Each class is a triple `(start_time, end_time, credit)`. The student may take at most `K` classes, and no two chosen classes may overlap in time. Return the largest total credit that the student can earn.

The classes have no prerequisites, so this is a different question from the course-order problems LC 207 and LC 210.

Write `max_credits(classes, k)`, which returns one integer. The function name is mine.

In this base form, a class may start at the exact moment when another one ends. The source leaves that rule open, so confirm it with the interviewer.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** `classes = [(9, 11, 4), (10, 12, 7), (11, 13, 5), (13, 15, 3)]`

| `k` | Result | Best choice |
|---|---|---|
| 0 | 0 | No class may be taken. |
| 1 | 7 | `(10, 12, 7)` |
| 2 | 10 | `(10, 12, 7)` and `(13, 15, 3)` |
| 3 | 12 | `(9, 11, 4)`, `(11, 13, 5)` and `(13, 15, 3)` |
| 9 | 12 | The larger limit changes nothing. |

**Example 2:** `classes = [(0, 10, 5), (1, 9, 8), (2, 8, 6)]` with `k = 3` returns 8, because all three classes overlap.

**Example 3:** `classes = [(0, 10, 10), (0, 5, 9), (5, 10, 9)]` with `k = 2` returns 18, from the second and third classes.

**Example 4:** `classes = []` with `k = 2` returns 0.

## Constraints

- `K` can be 0, and it can be larger than the number of classes `N`.
- The input list is in no particular order.
- The source gives no sizes. My working size is `N` up to $10^5$ and `K` up to 10.

## Variants

1. **Events with inclusive days (from the source):** `events[i] = [startDay, endDay, value]`, and you may attend at most `k` events. You must attend a chosen event for all of its days, and the end day belongs to the event. Two events that share a boundary day therefore conflict. Return the largest total value. The source says that this form has been given word for word as LC 1751. Write `max_event_value(events, k)`.

   My example uses the numbers of Example 1 as days. `k = 2` returns 10. `k = 3` also returns 10, because `[9, 11]` and `[11, 13]` now share day 11, and `[11, 13]` and `[13, 15]` share day 13.

2. **No values, count the events attended (from the source):** Each event is `[startDay, endDay]`. The source only says that the prompt drops the values and asks for the largest number of events attended. I use the rule of LC 1353: you attend an event by showing up on any one of its days, and you can attend one event per day. Write `max_events_attended(events)`. Question f045 of this bank covers this form on its own.

   My example is `[[1, 1], [1, 1], [1, 4], [2, 2]]`, which returns 3. The two events on day 1 compete for that day, `[2, 2]` takes day 2, and `[1, 4]` takes day 3.

## Follow-ups

1. **The limit disappears (from the source):** The interviewer removes `K` in the middle of the round. Any number of non-overlapping classes may be taken, which gives LC 1235. Write `max_credits_unlimited(classes)`.
2. **Return the classes (mine):** Return which classes to take as well as the total. Write `pick_classes(classes, k)`, which returns input positions in order of start time.
3. **Less memory (mine):** How little memory does the total need?
4. **Streaming (mine):** Classes arrive one at a time, in order of end time. Report the best total after each arrival.
5. **Threads (mine):** Which parts of the work can run in parallel?
6. **A tempting shortcut (mine):** Suppose you charge a fixed price for each class, drop the limit, and search for the price that leads to exactly `K` classes. Does this always give the right answer?

The trend guide says that Snowflake interviewers often follow a coding problem with streaming input, multi-threading or tighter space. That is why I added follow-ups 3 to 5. The report for this question does not mention them.

## Assumptions

1. **Touching classes:** In `max_credits`, `pick_classes` and `max_credits_unlimited`, a class that ends at time `t` does not conflict with one that starts at `t`. The source says to ask. In `max_event_value`, a shared day is a conflict, and the source states this rule.
2. **Zero-length input:** A class needs `start_time < end_time`, and anything else raises `ValueError`. An event may have `startDay == endDay`, which means a one-day event, and `startDay > endDay` raises `ValueError`.
3. **Credits:** Credits and values are integers that are zero or more. A negative one raises `ValueError`.
4. **Limit:** `K = 0` returns 0. A negative `K` raises `ValueError`.
5. **Times:** Times and days are integers, and they may be negative.
6. **Duplicates:** Two identical triples are two separate classes, and they overlap each other.
7. **Ties:** Several sets can reach the same best total. `pick_classes` may return any of them.
8. **Input:** The functions do not change the input list.
