# b097: Busiest service in a rolling time window

- **Kind:** coding
- **Topic:** two pointers and sliding window
- **Roles:** untagged
- **Level:** untagged
- **Round:** untagged
- **Reported month:** untagged
- **Difficulty:** untagged
- **Mentions:** 1
- **Source:** a reported ByteDance interview (month not shown)

**Source coverage:** Only the title of the question was available. It asks for a log analyzer that finds the busiest service in a rolling time window. I chose the interface, the rules, the examples, the variants and the follow-ups below, and the report does not confirm any of them.

## Problem

Many services write to one shared log. Each log event has a time and the name of the service that wrote it. Build an analyzer that reads the events as they arrive and can say, at any moment, which service was the busiest recently.

Create the class `BusiestServiceTracker(window)`, where `window` is a length of time $W$. It has two operations:

- `record(timestamp, service)` adds one event.
- `busiest(now)` looks at the events whose time $t$ satisfies $now - W < t \le now$. It returns the pair `(service, count)` for the service with the most events in that range. It returns `None` when the range holds no event.

When several services share the highest count, return the name that comes first in string order.

Time never moves backward across the calls, and equal times are allowed.

## Examples

The source shows no example. All three examples below are mine.

**Example 1:** Old events leave the window. Here `window = 10`.

```text
record(1, "auth")
record(3, "search")
record(4, "auth")
busiest(4)   -> ("auth", 2)
busiest(10)  -> ("auth", 2)    (the window covers times 1 to 10)
busiest(11)  -> ("auth", 1)    (the event at time 1 just left, so both services have 1)
busiest(13)  -> ("auth", 1)    (the event at time 3 just left)
busiest(14)  -> None           (the event at time 4 just left)
```

**Example 2:** A tie goes to the first name in string order. Here `window = 5`.

```text
record(5, "video")
record(5, "feed")
busiest(5)   -> ("feed", 1)
record(6, "video")
busiest(6)   -> ("video", 2)
```

**Example 3:** A call that moves time backward is rejected. Here `window = 5`.

```text
record(8, "auth")
record(7, "auth")  -> ValueError
busiest(7)         -> ValueError
busiest(8)         -> ("auth", 1)
```

## Constraints

- The source gives no limits on the number of events, services or queries.
- Assume a long stream, so memory must depend on the events in the window and must not grow with the whole stream.
- A query should not scan every event or every service.
- Aim for $O(\log n)$ amortized time per call, where $n$ is the largest number of events in the window at one time.

## Variants

The source reports no variant. All five are mine, for practice.

1. **Any tied winner is fine (`AnyTieTracker`):** The interface stays the same, but `busiest` may return any service that has the highest count. Reach $O(1)$ amortized expected time per call.
2. **Top k (`tracker.top_k(now, k)`):** Return up to `k` pairs `(service, count)`, with the highest count first and ties in string order.
3. **Late events (`LateEventTracker`):** An event may arrive with a time that is earlier than the latest time seen. Count it if it is still inside the window, and drop it otherwise. `record` returns `True` when the event was counted and `False` when it was dropped.
4. **Finished log (`busiest_at(events, window, query_times)`):** The whole log is a list of `(timestamp, service)` pairs in any order. Answer every query time, also given in any order. Return the answers in the order of the queries.
5. **Peak load (`peak_window(events, window)`):** Find the service that reached the highest count in any window over the finished log. Return `(service, count, window_end)`, or `None` for an empty log.

## Follow-ups

The source reports no follow-up. These are mine, and they are natural next questions for this design.

1. The event rate is very high. How would you cut the memory used per event?
2. The log is spread over many machines. How would you find the busiest service overall?
3. There are far too many service names to keep one counter for each. What would you do?
4. Busiest now means the most bytes or the most processing time. What changes?
5. How would you make the tracker safe for many threads?
6. How would you support several window lengths at once, such as 1 minute, 5 minutes and 1 hour?

## Assumptions

- **Busiest:** The busiest service has the most events in the window. Each event counts as 1.
- **Window boundary:** The window is $(now - W, now]$. An event exactly at `now` counts. An event exactly $W$ old does not count.
- **Window length:** `window` is an integer of at least 1. A zero or negative window raises `ValueError`, because the range would hold no event.
- **Tie rule:** The smallest name wins, by the default Python string comparison. This comparison is case-sensitive, so `"Zoo"` comes before `"auth"`.
- **Empty window:** `busiest` returns `None`, and `top_k` returns an empty list.
- **Time order:** One clock covers both operations. A call with a time below the latest time seen raises `ValueError` and changes nothing. A query also moves the clock, because it lets the tracker forget old events.
- **Time type:** A time is an integer of any sign. A float, a string, `None` or a bool raises `ValueError`.
- **Service names:** A name is a non-empty string. Any other value raises `ValueError`. Two names are the same service only when the strings are equal.
- **Duplicates:** Two events with the same time and the same service are two events.
- **Top k:** `k` is an integer of at least 1. A `k` above the number of active services returns all of them.
- **Late events:** The clock is the latest time seen in any call. An event is dropped when its time is at or before the clock minus $W$. Queries must still not go below the clock.
- **Finished log:** A query at time $q$ ignores the events after $q$.
- **Peak load:** Ties go to the smallest name, and then to the earliest `window_end` for that name. `window_end` is the last time that the window includes.
- **Threads:** One thread uses the tracker. Follow-up 5 covers several threads.
