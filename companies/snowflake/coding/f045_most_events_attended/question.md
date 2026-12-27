# f045: Maximum number of events that can be attended

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE | level untagged | round untagged | reported month untagged | mentions 1 | difficulty medium | frequency single report

**Source:** a reported Snowflake interview. Only a title and a one-line summary were available. The summary gives the input format, a list of `[startDay, endDay]` pairs, and nothing else. The rules below follow the standard form of this problem (LC 1353), so confirm them with the interviewer.

## Problem

You have a list of events. Event `i` is a pair `[startDay, endDay]`, and it runs on every day from `startDay` to `endDay`, including both ends.

You attend an event by showing up on any one of its days. You can attend only one event on each day. Return the largest number of different events that you can attend.

Write `max_events(events)`, which returns one integer. The function name is mine.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** `events = [[1, 2], [1, 2], [1, 6], [3, 3]]` returns 4. The first two events take days 1 and 2, `[3, 3]` takes day 3, and `[1, 6]` takes day 4.

**Example 2:** `events = [[2, 3], [2, 3], [2, 3], [5, 5]]` returns 3. Three events share only two days, so one of them is missed. Day 5 serves the last event.

**Example 3:** `events = [[1, 4], [2, 2], [2, 3], [3, 3]]` returns 3. Three of the events fit only on days 2 and 3, so one of them is missed.

**Example 4:** `events = []` returns 0.

## Constraints

- The source gives no limits.
- The usual limits for the standard form are up to $10^5$ events and days from 1 to $10^5$.
- The list is in no particular order, and it can hold equal events.
- As an extra requirement of mine, the code should also handle days that are very far apart, such as 0 and $10^{12}$.

## Variants

The source lists no variants. These are mine.

1. **Return the plan:** Return the day on which you attend each event. Write `plan_days(events)`, which returns one entry for each event in input order. The entry is a day, or `None` for an event that you miss. Example 2 can return `[2, 3, None, 5]`.
2. **Several events per day:** You can attend up to `per_day` different events on each day. Write `max_events_with_daily_limit(events, per_day)`. Example 2 returns 4 with `per_day = 2`.
3. **Attend the whole event:** You must be present on every day of an event that you choose, and one day still serves only one event. Write `max_whole_events(events)`. Examples 1, 2 and 3 each return 2.

Question f019 of this bank covers a related form, where each event has a value, must be attended in full, and counts toward a limit of `k` events.

## Follow-ups

The source lists no follow-ups. These are mine. The trend guide says that Snowflake interviewers often add streaming input, multi-threading or tighter space, so follow-ups 1 to 3 cover those.

1. **Streaming:** The events are announced one at a time. How do you keep the answer current?
2. **Memory:** How little memory do you need if the events arrive in order of start day?
3. **Threads:** Which parts of the work can run in parallel?
4. **Values:** Each event has a value, and one day of attendance still earns it. How do you get the largest total value?
5. **Small day range:** The days run only from 1 to $D$, and $D$ is about the size of the list. Can you use that to run faster?

## Assumptions

1. **Meaning of attend:** One day of presence is enough in the base problem and in variants 1 and 2. The summary does not say this, so it is the first question to ask.
2. **Touching days:** The end day belongs to the event. In the base problem, `[1, 2]` and `[2, 3]` can both be attended. In `max_whole_events`, they conflict because both need day 2.
3. **Zero-length events:** `startDay == endDay` is a valid event of one day. `startDay > endDay` raises `ValueError`.
4. **Days:** Days are integers, and they may be zero or negative. An entry that is not a pair of integers raises `ValueError`.
5. **Duplicates:** Two equal pairs are two different events, and each one counts.
6. **Repeat visits:** An event counts once, even if you could show up on several of its days.
7. **Daily limit:** `per_day = 0` returns 0. A negative or non-integer `per_day` raises `ValueError`.
8. **Ties:** Several plans can reach the largest count. `plan_days` may return any of them.
9. **Input:** The functions do not change the input list.
