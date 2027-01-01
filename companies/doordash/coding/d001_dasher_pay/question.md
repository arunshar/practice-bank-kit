# d001: Dasher pay from delivery events

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE, EM, and Staff SWE on one report title. **Level:** Staff on that title, and untagged elsewhere. **Round:** phone screen and onsite coding (Code Craft), 60 minutes. **Reported month:** Nov 2026, and a one-hour phone screen in Oct 2026. **Mentions:** 38. **Difficulty:** medium.

**Source:** a reported DoorDash interview (Nov 2026). The question page was available, but its approach section and its follow-up answers were closed. The follow-ups below are therefore built from their headings. The Oct 2026 report gives only the name of the problem.

A second question page, also from Nov 2026, gives a courier daily settlement version. It is variant 5 below. Its statement, limits and sample were available in full, but its hint and solution panels were closed.

## Problem

You receive the delivery events of one dasher for one day, in time order. Each event says that one order changed status at one moment. It has four fields:

| Field | Meaning |
|---|---|
| `order_id` | the order that changed |
| `dasher_id` | the dasher who holds the order |
| `timestamp` | when the change happened |
| `status` | `ACCEPTED`, `FULFILLED` or `CANCELED` |

An order is open from its `ACCEPTED` event until its `FULFILLED` or `CANCELED` event. Compute what the dasher earned that day.

- **Basic rule:** The dasher earns a base rate for each minute with at least one open order. The usual rate is $0.30 per minute. Two open orders pay the same as one.
- **Per-order rule:** In some versions, the rate is multiplied by the number of open orders.
- **Peak rule:** Inside a peak window, such as 17:00 to 19:00, the rate is doubled. An order may be open on both sides of a window edge. Only its time inside the window gets the double rate, and no time is paid twice.

The interviewer leaves the exact input shape open on purpose, so ask about it. In this bank the function is:

`dasher_pay(records, *, base_rate_cents=30, per_order=False, peak_windows=(), peak_multiplier=2, pay_canceled=True, day_end=None)`

It returns a whole number of cents. `peak_windows` is a list of `(start, end)` pairs. The last two options are explained under Constraints.

Two input helpers are also part of the task:

- `parse_event(record)` returns an `Event` for one raw record, and it raises `ValueError` for a bad record.
- `clean_events(records)` returns a list of `Event` objects sorted by timestamp, without exact repeats. Use it when the upstream does not promise a clean log.

## Examples

This fact comes from the source: three open orders for one minute at $0.30 pay $0.90 under the per-order rule.

I wrote the examples below. Each one uses 30 cents per minute, and the peak window is 17:00 to 19:00.

| Events | Basic | Per order | Reason |
|---|---|---|---|
| A accepted 09:00, A fulfilled 09:20 | 600 | 600 | One order is open for 20 minutes. |
| A accepted 09:00, B accepted 09:10, A fulfilled 09:20, B fulfilled 09:30 | 900 | 1200 | The dasher is busy for 30 minutes, which hold 40 order minutes. |
| A accepted 16:50, A fulfilled 17:10, with the peak window | 900 | 900 | Ten normal minutes pay 300, and ten peak minutes pay 600. |
| A accepted 16:50, B accepted 16:55, C accepted 17:05, A fulfilled 17:10, B fulfilled 17:20, C fulfilled 17:30, with the peak window | 2100 | 3750 | The basic rule has 10 normal and 30 peak minutes. The per-order rule has 15 normal and 55 peak order minutes. |
| no events | 0 | 0 | Nothing was delivered. |

The source gives this sequence for the active-time version (variant 1), but it gives no expected answer: 8:30am pickup, 9:10am dropoff, 10:20am pickup, 12:15pm pickup, 12:45pm dropoff, 2:25pm dropoff. I derived 285 minutes, which is 40 minutes plus 245 minutes.

The next example comes from the source and belongs to variant 5. The first line gives 4 events and a rate of 3.

```
4 3
A 1 ACCEPTED
B 3 ACCEPTED
A 4 DELIVERED
B 6 DELIVERED
```

The output is `24`. A runs from minute 1 to 4 and B from minute 3 to 6. The total is (2x1 + 2x2 + 2x1) x 3, because only minutes 3 and 4 hold two deliveries.

I wrote these examples for variant 5, with a rate of 10:

| Events (id, minute, status) | Result | Reason |
|---|---|---|
| A 7 ACCEPTED, A 7 DELIVERED | 10 | A single minute is billed once. |
| A 10 ACCEPTED, A 12 CANCELLED | 30 | A cancellation ends billing, and minutes 10, 11 and 12 count. |
| A 1 ACCEPTED, A 2 DELIVERED, B 0 ACCEPTED | 20 | B has no end event, so it is ignored. |
| C 9 DELIVERED | 0 | C has no start event, so it is ignored. |

## Constraints

- The source gives no limits on the number of events or windows.
- A record is a mapping with the four field names, or a tuple or list in the order `order_id, dasher_id, timestamp, status`.
- A timestamp is a string such as `2026-11-04 17:00:00`, a `datetime`, or a whole number of seconds. The string may use `T` in place of the space, and it may leave out the seconds. Hours run from 00 to 23.
- An order may be accepted and never fulfilled.
- `day_end` closes the day. An order that is still open is paid until that moment.
- `pay_canceled=False` means that a canceled order earns nothing for its open time.
- The peak windows are sorted and do not overlap.
- Variant 5 has its own limits from the source: $1 \le n \le 10^5$ events, $0 \le$ minute $\le 1440$, and an integer rate with $1 \le$ rate $\le 10^4$.

## Variants

All five variants come from the source.

1. **Active time only:** The actions are `pickup` and `dropoff`, with clock times and no order ids. Return the minutes with at least one delivery on board, and no money. Two deliveries at once still count each minute once. The function is `active_minutes(actions)`, and each action is a pair such as `("8:30am", "pickup")`. In this bank, a log runs in time order inside one calendar day, each dropoff needs an open pickup, and each pickup needs a dropoff. The function raises `ValueError` for a log that breaks these rules, for any other action name, and for a clock time in another format, such as `09:00am`.
2. **Three parts with store waits:** Part 1 is the per-minute pay. Part 2 adds the statuses `ARRIVED` and `PICKED_UP`. While the dasher waits in the store for one order, the other open orders must not earn pay for that wait. Part 3 adds double pay at peak. The function is `dasher_pay_with_waits(records, *, base_rate_cents=30, peak_windows=(), peak_multiplier=2, pay_canceled=True, day_end=None)`.
3. **No starter code:** This version from Q3 2026 has no peak window and no scaffold. A Java candidate writes the entry point, the domain classes and a small harness that prints results. One interview supplied a few simple inputs, and a later one supplied none. The saved time goes to production questions, above all to failures of other services.
4. **Peak windows in their own list:** Both the events and the windows arrive sorted. The interviewer does not allow joining the two lists and sorting the result. `dasher_pay` must already respect this rule. As my addition, also write `peak_overlaps(peak_windows, intervals)`. It returns one `timedelta` for each `(start, end)` interval, which is the peak duration inside it. The intervals may come in any order, and there may be many. An interval that ends before it starts raises `ValueError`.

5. **Courier daily settlement:** The events of one courier for one day come from an upstream service. Each event has a `delivery_id`, an integer `minute` and a `status`, which is `ACCEPTED`, `DELIVERED` or `CANCELLED` (two letters L). Events are paired by `delivery_id`. `ACCEPTED` starts billing, and `DELIVERED` or `CANCELLED` ends it. Both the start minute and the end minute are billed, so minute 1 to minute 4 is 4 minutes. Each active delivery earns the integer base rate for each minute, so a minute with two active deliveries earns twice the rate. The source words this as stretches of the timeline. The active count goes up by one at an acceptance and down by one after the end minute is billed. Each stretch pays its minutes times the active deliveries times the rate, and the total is the sum. There is no peak window. Events may arrive in any order. A delivery without a start event or without an end event is ignored.
   - The function is `courier_settlement(events, rate)`. Each event is a tuple or list `(delivery_id, minute, status)`, and the result is an integer.
   - The source also gives a text format. The first line is `n rate`, and each of the next `n` lines is `delivery_id minute status`. The output is one integer. The function is `settle_from_text(text)`.
   - The source asks for your own tests too.

The version that fetches intervals from another service is d007.

## Follow-ups

The first question is asked almost every time. The rest come from the headings on the page.

1. How do you turn this batch script into a service that another system calls?
2. What do you do when the upstream API fails, or when the payment service is down?
3. How do you keep a latency SLA when the upstream is slow?
4. How do you handle repeated events from the upstream?
5. How do you make sure that payment is safe?
6. What do you do with malformed or out-of-order input?
7. How do you keep memory bounded when a full day of data is large?
8. How do you read and pay every dasher? The function is `pay_all_dashers(records, **options)`. It takes events of many dashers, passes the options on to `dasher_pay`, and returns a dictionary from `dasher_id` to cents.
9. Which tests do you write? For variant 5 the source names overlap, no overlap, a single-minute order, a cancellation and a missing end status.

## Assumptions

1. **Overlap:** The basic rule is the default and pays each minute once. `per_order=True` selects the per-order rule. The source reports both, so ask first.
2. **Cancellation:** Time before a cancellation is paid by default, because `CANCELED` closes an order in the same way as `FULFILLED`. The source says to ask, so `pay_canceled=False` gives the other reading. In that mode the canceled order is ignored completely, including its store wait.
3. **Order that never closes:** With `day_end`, the order is paid until `day_end`. Without it, the function raises `ValueError`, because any amount would be a guess. An event after `day_end` also raises `ValueError`.
4. **Partial minutes:** Time is not rounded to minutes. The total for the day is rounded once to a whole cent, and exactly half a cent goes up. `active_minutes` receives whole minutes, so it needs no rounding.
5. **Edges:** This applies to the base problem and variants 1 to 4. Variant 5 is different (see assumption 17). Open periods and peak windows include their start and exclude their end. An order that closes at 17:00 gets no peak pay from a window that starts at 17:00.
6. **Ties and zero length:** Events at the same moment are applied in list order. No time passes between them, so they earn nothing. An order that opens and closes at the same moment pays 0.
7. **Order of input:** `dasher_pay` raises `ValueError` when time goes backwards. Call `clean_events` first when the log may be messy. For equal timestamps, it puts statuses in lifecycle order.
8. **Repeats:** Two records are exact repeats when all four fields match. `clean_events` keeps one of them. Two closings of one order at different times are a conflict, so they stay and `dasher_pay` raises `ValueError`.
9. **Lifecycle:** An order must be accepted before it closes. It closes once and cannot open again. With store waits, `ARRIVED` and `PICKED_UP` may be skipped, but an order that has `ARRIVED` must be picked up or canceled next. A picked-up order may still be canceled.
10. **Store waits:** The source does not spell out the formula. I use the per-order rule. During a wait, only the orders that are waiting earn pay. If two orders wait at once, both earn. All open orders earn again after the last pickup.
11. **Clock:** All timestamps use one local clock without a UTC offset. A timestamp with an offset raises `ValueError`. Whole seconds count from 1970-01-01 00:00 on that same clock and must not be negative.
12. **Windows:** Each window is a pair of full timestamps. A window with no length, an unsorted list or an overlap raises `ValueError`. Two windows may touch.
13. **One dasher:** `dasher_pay` raises `ValueError` when the events name two dashers. A day may run past midnight.
14. **Labels:** Ids are non-empty strings, and statuses must match exactly, including upper case.
15. **Money:** The rate is a whole number of cents and at least 0. The multiplier is a whole number and at least 1.
16. **Mention count:** The Oct 2026 report is assumed to be inside the 38 mentions. The settlement page shows no count, so the number stays at 38.
17. **Two end conventions:** Variant 5 bills both end minutes, as its source states. A delivery that starts and ends in minute 7 earns one minute, and two deliveries that touch at minute 4 both earn minute 4. The base problem excludes the end. Ask which convention applies before you code.
18. **Incomplete deliveries:** Variant 5 ignores them, as its source states. The base problem raises an error or uses `day_end`. Ask which rule applies.
19. **Repeats and conflicts in variant 5:** The source says nothing here. An exact repeat counts once. Two start events with different minutes raise `ValueError`, and so do two end events that differ in minute or status. This holds even when the delivery is incomplete.
20. **Bad input in variant 5:** A delivery that ends before it starts raises `ValueError`. So do an unknown status, an empty id, and a minute or rate that is not a whole number inside the limits. The text form takes ASCII digits only, and `n` must match the number of event lines.
21. **Empty input in variant 5:** The source starts at one event. `courier_settlement([], rate)` returns 0, and the text form rejects `n = 0`.
