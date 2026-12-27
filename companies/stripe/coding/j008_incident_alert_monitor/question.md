# j008: Incident monitor: raise and clear error alerts

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** SWE. **Level:** not tagged, with a note that candidates with about three years of experience can get it. **Round:** online assessment on HackerRank, technical screen or phone screen, 60 minutes. **Reported month:** Oct 2026 (last asked 22 Oct 2026). **Mentions:** 7 related discussions, marked as medium frequency.

**Source:** a reported Stripe interview (Oct 2026). The full question page was available.

## Problem

A payments platform keeps a log of transaction outcomes. You read the log in time order and report when a merchant starts to have an incident and when that incident ends.

Write `detect_incidents(logs)`. Each log is one string in this format:

`timestamp,merchant_id,status_code,count`

- `timestamp` is a whole number of seconds.
- `status_code` is `200` for success, a 4xx code for a client error, or a 5xx code for a server error.
- `count` is how many transactions of that merchant had that outcome in that second.

You evaluate the rules each time a log arrives, over a sliding window of recent seconds. At time `T`, the prompt writes the window as `[T-29, T]` with both ends included.

An alert belongs to one pair of merchant and error code. One merchant can have several active alerts at the same time. A pair whose alert is active does not trigger a second time.

**Part 1:** Emit `TRIGGER` for a pair when the merchant has at least 5 failures with that error code in the window.

**Part 2:** A trigger now needs two conditions in the same window. The pair has at least 5 failures, and those failures are strictly more than 1% of the merchant's successful volume. The successful volume is the sum of `count` over the merchant's `200` logs.

**Part 3:** An active alert emits `RESOLVE` when a new log for that merchant arrives and the two conditions of Part 2 no longer hold. Time that passes without a new log for the merchant changes nothing. A resolved pair can trigger again later.

Return the events as strings in this format:

`timestamp,event_type,merchant_id,status_code`

Sort them in ascending order by timestamp, then merchant ID, then status code, then event type. `RESOLVE` therefore comes before `TRIGGER` when everything else is equal.

This bank uses one signature for all parts: `detect_incidents(logs, part=3, oldest_age=30)`. The `part` argument picks the rules. The `oldest_age` argument is the largest age in seconds that still counts, and the Assumptions section explains its default.

## Examples

Examples 1 to 3 come from the source. Examples 4 to 6 are ours.

**Example 1 (Part 1):**

```text
Input
10,merchant1,500,2
10,merchant2,500,1
15,merchant1,500,2
20,merchant1,500,1
20,merchant2,500,4

Output
20,TRIGGER,merchant1,500
20,TRIGGER,merchant2,500
```

**Example 2 (Part 2):**

```text
Input
10,merchant1,200,600
12,merchant1,500,6
15,merchant2,200,599
16,merchant2,500,6

Output
16,TRIGGER,merchant2,500
```

Six failures are exactly 1% of 600, so merchant1 does not trigger. Six failures are more than 1% of 599, so merchant2 does.

**Example 3 (Part 3):**

```text
Input
10,merchant1,500,6
16,merchant2,500,6
45,merchant1,200,1
46,merchant2,200,1

Output
10,TRIGGER,merchant1,500
16,TRIGGER,merchant2,500
45,RESOLVE,merchant1,500
```

The failure of merchant2 is exactly 30 seconds old at time 46, and the expected output has no `RESOLVE` for it. This disagrees with the written window `[T-29, T]`.

**Example 4 (Part 3, ours):**

```text
Input
5,m,200,1000
20,m,404,6
36,m,200,1

Output
36,TRIGGER,m,404
```

At time 20, six failures are below 1% of 1000. At time 36 the 1000 successes have left the window, so the 404 pair now qualifies.

**Example 5 (Part 3, ours):**

```text
Input
10,m,500,5
10,m,200,500

Output
10,RESOLVE,m,500
10,TRIGGER,m,500
```

The first log triggers the alert and the second log resolves it. The required sort order then puts `RESOLVE` first.

**Example 6 (Part 3 with `oldest_age=29`, ours):** The input of Example 3 also gives `46,RESOLVE,merchant2,500` as a fourth event.

## Constraints

- The source says that the input is valid and sorted by timestamp.
- The source says that no combination of timestamp, merchant and status code appears twice.
- The source gives no limits on the number of logs, the size of a count or the number of merchants.

## Variants

1. **Staged layout:** The assessment reveals the parts in order. Test cases 0 to 3 cover Part 1, the cases up to 8 also cover Part 2, and the full suite needs Part 3. Call `detect_incidents(logs, part=1)` or `part=2` for the early stages.
2. **All requirements at once:** In a less common layout, the page shows all three parts from the start and one function handles them. This is the default, `part=3`.
3. **Strict written window:** The interviewer confirms `[T-29, T]`, so a row that is 30 seconds old no longer counts. Call `detect_incidents(logs, oldest_age=29)`.
4. **Streaming interface (ours):** Logs arrive one at a time. Write a class `IncidentMonitor(part=3, oldest_age=30)` whose method `observe(log)` returns the events that this one log causes, sorted by status code.

An earlier report from Q1 2026 describes a phone screen on trigger and resolve events. It gives only the keywords transaction logs, threshold and queue. It is probably this question, but the source does not confirm that.

## Follow-ups

The source shows no follow-up questions. These are ours.

1. What changes if an alert must resolve on time, even when the merchant sends no more logs?
2. What if one merchant could have a very large number of distinct error codes?
3. How do you handle logs that arrive slightly out of order?
4. How do you bound memory when there are millions of merchants?
5. How do you run this on many machines and survive a restart?
6. How do you stop an alert that switches on and off many times near the threshold?

## Assumptions

1. **Window boundary:** The example wins over the written window, because hidden tests are likely to agree with the example. A row counts at time `T` when its age `T - timestamp` is at most 30. Age 30 counts and age 31 does not. Ask the interviewer, and pass `oldest_age=29` if the written rule wins.
2. **Evaluation per log:** The rules run after every single log, including logs that share a second. A pair can therefore trigger and resolve in the same second.
3. **Pairs that are checked:** Each log for a merchant re-checks every error code of that merchant. A `200` log, or a log with another error code, can trigger or resolve a pair.
4. **Ties:** Exactly 5 failures satisfy the first condition. Exactly 1% fails the second condition. With zero successes, any 5 failures satisfy both.
5. **Parts 1 and 2:** Only `RESOLVE` ends an alert, and those parts have none. A pair therefore triggers at most once under `part=1` or `part=2`.
6. **Sort order:** Timestamps and status codes sort as numbers. Merchant IDs sort as plain strings, so `m10` comes before `m2`.
7. **Bad input:** The source promises valid input. This version still raises `ValueError` for a wrong number of fields, an empty merchant ID, a number that is not written in the ten ASCII digits, a status code outside 200 and 400 to 599, or a timestamp that goes backward. Spaces are not trimmed.
8. **Zero and repeated rows:** A count of 0 is legal, and it still causes a check. If a timestamp, merchant and status code do repeat, their counts are added.
9. **Settings:** A `part` outside 1 to 3 or a negative `oldest_age` raises `ValueError`. With `oldest_age=0`, only rows from the current second count.
