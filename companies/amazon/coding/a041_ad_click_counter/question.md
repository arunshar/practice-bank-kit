# a041: Recent ad-click counter

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** RS and MLE | **Level:** untagged | **Round:** phone screen, one hour in total | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Sep 2026). The full question page was available. The page itself is short, and it shows no examples and no size limits.

**Round context:** The hour opened with about 30 minutes of Leadership Principles. A deep dive on a project of the candidate's choice came next, and this task came last. The recruiter had described the format as half ML and half coding with no behavioral questions, so prepare for all three parts.

## Problem

An ad system sends you a stream of clicks that does not end. Each click is a pair `(ad_id, time)`. Build a counter that takes in the clicks one at a time. At any moment it must also tell the caller how many clicks one chosen ad received during the last `k` minutes, measured back from the current time.

The reported prompt leaves several points open. It does not name the operations, the unit of the timestamps, or the rule for a click that falls exactly on the edge of the window. It also does not say whether clicks arrive in time order, or what to do with a late one. Raise these points before you code.

After clarification, the base task has one window length that never changes. Write this class:

- `RecentClickCounter(window)` fixes the window length, in the same unit as the timestamps. With timestamps in seconds, the last 5 minutes is `window = 300`.
- `record(ad_id, time)` takes in one click.
- `count(ad_id, now)` returns the number of clicks on `ad_id` whose time `t` satisfies `now - window < t <= now`.
- `stored_clicks()` returns how many clicks, over all ads, the object still keeps. After every `record` or `count` at time `T`, only clicks with a time later than `T - window` may still be kept.

The time values passed to `record` and `count` never decrease over the life of the object. The Variants section gives two more classes that remove the fixed window and the time order.

## Examples

The source shows no examples. All of these examples are mine.

```text
c = RecentClickCounter(300)          timestamps in seconds, window of 5 minutes
c.record("A", 0)
c.record("A", 60)
c.record("B", 60)
c.record("A", 60)
c.count("A", 60)    -> 3             two clicks at the same time both count
c.count("A", 299)   -> 3
c.count("A", 300)   -> 2             the click at 0 is exactly 300 old, so it is out
c.count("C", 300)   -> 0             an ad with no clicks
c.count("B", 359)   -> 1
c.count("A", 360)   -> 0             both clicks at 60 are now out
c.stored_clicks()   -> 0

c = RecentClickCounter(10)
c.record("A", 5)
c.record("A", 5)
c.count("A", 1000000)  -> 0          a query after a long quiet period
c.record("A", 1000000)
c.count("A", 1000000)  -> 1
```

## Constraints

- The source gives no size limits, so every item in this list is my assumption.
- The stream is too long to keep forever.
- The clicks inside one window fit in memory on one machine.
- Many different ads can be active, and most ads may never be queried.
- A query must not read through every click in the window.

## Variants

1. **Fixed window (source, suggested as practice):** This is the base task above. The source page suggests 20 minutes for it. It says that the time order and the edge rule are assumptions for practice and were not confirmed as interview requirements.
2. **A different k for each query (source, suggested 15 minutes):** Write `FlexibleClickCounter(max_lookback=None)` with `record(ad_id, time)`, `count(ad_id, now, k)` and `stored_clicks()`. Times still never decrease. If `max_lookback` is given, `k` may not be larger than it, and only clicks later than the latest time minus `max_lookback` may be kept. If it is `None`, any `k` is allowed and every click is kept.
3. **Clicks that arrive late (source question, my contract):** Write `LateClickCounter(max_lookback)` with the same `count` and `stored_clicks`. Clicks may be recorded in any time order, but the `now` values of queries never decrease. `record` returns `True` when the click is kept. It returns `False` when `time <= latest_now - max_lookback`, because no later query can count such a click. Nothing is refused before the first query.

These examples for the variants are mine:

```text
c = FlexibleClickCounter()
record A at 0, 50, 90, 100
c.count("A", 100, 10)   -> 1         the click at 90 is on the edge, so it is out
c.count("A", 100, 60)   -> 3         a long query after a short one
c.count("A", 100, 101)  -> 4
c.count("A", 100, 0)    -> 0

c = LateClickCounter(60)
c.record("A", 100)      -> True
c.count("A", 100, 60)   -> 1
c.record("A", 70)       -> True      late, but still useful
c.count("A", 100, 60)   -> 2
c.count("A", 100, 30)   -> 1         the click at 70 is on the edge
c.record("A", 40)       -> False     100 - 60 = 40, so it is too old
c.record("A", 130)      -> True      dated after the latest query
c.count("A", 100, 60)   -> 2         the click at 130 has not happened yet
c.count("A", 130, 60)   -> 2         clicks at 100 and 130
```

## Follow-ups

From the source:

1. What must change when `k` differs between queries?
2. What must change when clicks arrive late?

My additions, which fit the same discussion:

3. One query after a quiet period may have a lot of old data to clear. How do you keep the slowest call short?
4. One ad gets millions of clicks inside the window. How do you cut the memory, and what accuracy do you give up?
5. How do you run this on many machines, and what happens when the same click is delivered twice?

## Assumptions

- **Names:** The source gives no operation names. The class and method names here are mine.
- **Units:** Timestamps and window lengths are whole numbers of at least 0 in one shared unit. The caller converts minutes, for example 5 minutes to 300 seconds.
- **Left edge:** The window is `(now - k, now]`. A click exactly `k` old does not count.
- **Right edge:** A click at exactly `now` counts if it was recorded before the query.
- **Zero length:** A window of 0 is legal and holds no clicks, so the answer is 0.
- **Repeated timestamps:** Every recorded click counts once, even when the ad and the time are the same as an earlier click.
- **Time order:** In the first two classes, `record` and `count` share one clock. A time earlier than the latest accepted one raises `ValueError`. An equal time is fine.
- **Late class:** Only `count` moves the clock. A `now` earlier than the latest one raises `ValueError`. Answers include only the clicks that arrived before the query, and earlier answers are not corrected.
- **Unknown ad:** The answer is 0, and asking does not create a stored entry.
- **Bad input:** `ad_id` must be a nonempty string. A negative number, a boolean, a value that is not an integer, or a `k` above `max_lookback` raises `ValueError`. A rejected call changes nothing.
- **Threads:** One thread calls the object.
