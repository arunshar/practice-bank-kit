# a064: Count customers who visit on two or more dates

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, 30-minute time box | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Aug 2026). The full question page was available. The page is short, and it shows no examples, no function signature and no size limits.

## Problem

A store logs every time a customer walks in. Each log record is a pair `(customer_id, entry_time)`. A repeat customer is one who came in on at least two different calendar dates. Coming in several times on the same date does not make someone a repeat customer.

Return how many repeat customers the log contains.

The source leaves some points open, such as the form of the timestamps and the time zone that decides where one date ends. Raise these points before you code. After clarification, write this function:

- `count_repeat_customers(records, zone=timezone.utc)` returns the number of repeat customers. `entry_time` is a whole number of seconds since 1970-01-01 00:00:00 UTC, and `zone` is the `tzinfo` that turns a time into a calendar date.

## Examples

The source shows no examples. All of these examples are mine. One day is 86400 seconds, so in UTC the times 0 to 86399 fall on 1 January 1970.

```text
[("ann", 0), ("ann", 3600), ("bob", 0), ("bob", 90000)]    -> 1
    ann came twice on one date, and bob came on two dates

[("ann", 86399), ("ann", 86400)]                           -> 1
    the two entries are one second apart, but midnight UTC lies between them

[("ann", 86399), ("ann", 86400)] with a zone of UTC-5      -> 0
    the local times are 18:59:59 and 19:00:00 on 1 January, so they share a date

[("ann", 200000), ("ann", 0), ("ann", 100000)]             -> 1
    three dates, out of order, still one customer

[]                                                         -> 0
```

## Constraints

- The source gives no size limits, so every item in this list is my assumption.
- Records can arrive in any order, and exact copies of a record can occur.
- For the base task, one small entry per customer fits in memory. The full log may not fit.

## Variants

1. **Batch version (source):** This is the base task above.
2. **Streaming version (source, contract mine):** Write `RepeatCustomerCounter(zone=timezone.utc)`. `record(customer_id, entry_time)` takes in one entry in any time order. It returns `True` only when this entry turns the customer into a repeat customer. `count()` returns the number of repeat customers so far. The source asks you to keep as little per customer as you can.
3. **Fixed time window (source, contract mine):** Write `count_repeat_customers_between(records, start, end, zone=timezone.utc)`. Only entries with `start <= entry_time < end` count.
4. **Tumbling windows, one number per window (source raises it, contract mine):** Write `repeat_counts_by_period(records, days, anchor, zone=timezone.utc)`. Periods are back-to-back blocks of `days` calendar dates, and one block starts on the date `anchor`. Return a list of `(first_date, count)` pairs in date order. It runs from the block with the earliest entry to the block with the latest entry, and it includes blocks in between that have no entries.
5. **Sliding window (source raises it, contract mine):** Write `SlidingRepeatCounter(days, zone=timezone.utc)`. `record(customer_id, entry_time)` takes in one entry, which may be late. `count(now)` returns how many customers came in on two or more of the last `days` calendar dates, where the date of `now` is the last one. `stored_customers()` returns how many customers the object still remembers.
6. **Log larger than memory (source, contract mine):** Write `count_repeat_customers_large(records, max_files, work_dir=None, zone=timezone.utc)`. `records` can be read only once and may be too large for memory. The function may use up to `max_files` temporary files on disk.

These examples for the variants are mine:

```text
c = RepeatCustomerCounter()
c.record("ann", 90000)  -> False
c.record("ann", 0)      -> True      an earlier date that arrives later
c.record("ann", 200000) -> False     already a repeat customer
c.count()               -> 1

count_repeat_customers_between([("ann", 0), ("ann", 86400)], 0, 86400)  -> 0
count_repeat_customers_between([("ann", 0), ("ann", 86400)], 0, 86401)  -> 1

repeat_counts_by_period with days = 2, anchor = 1970-01-01 and
ann on 1 and 2 January, bob on 2 and 3 January, bob on 7 January
    -> [(1970-01-01, 1), (1970-01-03, 0), (1970-01-05, 0), (1970-01-07, 0)]
    bob has two dates in a row, but a block boundary separates them

c = SlidingRepeatCounter(3)          times below are noon on the given date
record ann on 1 January, record ann on 2 January
c.count(2 January)      -> 1
c.count(3 January)      -> 1         the window is 1 to 3 January
c.count(4 January)      -> 0         1 January is now out
record ann on 3 January              a late entry
c.count(4 January)      -> 1
c.count(6 January)      -> 0
```

## Follow-ups

From the source:

1. How do you count repeat customers inside a given time window? Is the window fixed, tumbling or sliding, and is the output one number or a series?
2. What do you change if the log does not fit in memory?

My additions, which fit the same discussion:

3. What changes if "repeat" means at least $k$ different dates?
4. The log is spread over many machines and is not grouped by customer. How do you combine their results?
5. Is an approximate answer cheaper?

## Assumptions

- **Names:** The source gives no names or signatures. All function, class and method names here are mine.
- **Time format:** `entry_time` is an integer count of seconds since the epoch and is at least 0.
- **Calendar date:** The date is the local date in `zone`. One zone applies to the whole call. The default is UTC. A date starts at 00:00:00 and includes that second.
- **Different dates:** The two dates do not have to be next to each other. Entries one second apart count as two dates when midnight lies between them.
- **Repeated records:** Two identical records add nothing, because they share a date.
- **Order:** The base task and all variants accept records in any time order.
- **Fixed window:** An entry at `start` counts, and an entry at `end` does not. `start == end` is legal and gives 0. `start > end` raises `ValueError`. A bound can cut a date in two, and then only the part inside counts.
- **Tumbling windows:** `anchor` may be later than some entries, so blocks also extend backward from it. An empty log gives an empty list. With `days = 1`, every count is 0.
- **Sliding window:** The window holds whole calendar dates, from `date(now) - days + 1` to `date(now)`. The entries on its first date all count, whatever the hour.
- **Sliding clock:** The clock is the latest time seen in `record` or `count`. A late entry in `record` is fine, and it is ignored if its date has already left the window. A `now` earlier than the clock raises `ValueError`. Earlier answers are not corrected. The window never moves back. If a change of the zone offset makes the local date step back for an hour, the window still ends on the latest local date seen. A customer with no date in the window at the clock is forgotten.
- **Large log:** The answer equals the base answer. No temporary file remains after the call, even after an error.
- **Bad input:** `customer_id` must be a nonempty string, and it is compared exactly, including case. A time that is negative, a boolean, not an integer or too large for a calendar date raises `ValueError`. `days` and `max_files` must be integers of at least 1. A record is checked even when it lies outside the window. A rejected `record` or `count` call changes nothing.
