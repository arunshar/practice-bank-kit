# f011: Rate limiter that reports dropped requests

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding, 50 minutes | **Reported:** May 2026 trend guide, then Jul 2026 and Aug 2026 (last asked Aug 2026) | **Mentions:** 3 | **Difficulty:** medium

**Source:** a reported Snowflake interview (Aug 2026). A full question page was available, with one example.

## Problem

A server applies two limits to incoming requests:

- It accepts at most 3 requests in any window of 1 second.
- It accepts at most 20 requests in any window of 10 seconds.

You get a list of arrival times in seconds, in non-decreasing order. The times can be real numbers or integer ticks. Go through the requests in that order. Accept a request when both limits still hold with it included, and drop it otherwise. Only accepted requests count toward the limits.

Return the times of the dropped requests, in arrival order.

Write these parts:

- `dropped_requests(requests, rules=DEFAULT_RULES)` returns the list of dropped times. `DEFAULT_RULES` holds `Rule(3, 1)` and `Rule(20, 10)`, and a `Rule(limit, window)` is one limit.
- `RuleLimiter(rules).allow(arrival)` makes the same decision for one request at a time. It returns `True` for an accepted request.

## Examples

This example comes from the source:

```text
requests = [0.1, 0.2, 0.3, 0.4, 5.0]
output   = [0.4]
```

At time 0.4 the window from -0.6 (not included) to 0.4 already holds three accepted requests.

These examples are mine:

```text
[]                              -> []
[7, 7, 7, 7, 7]                 -> [7, 7]
[0, 0, 0, 1, 1, 1, 1]           -> [1]        requests at 0 no longer count at 1
[0, 0.5, 0.6, 0.9, 1.0, 1.1]    -> [0.9, 1.1] the dropped request at 0.9 uses no quota

three requests at each of the seconds 0, 1, 2, 3, 4, 5 and 6
                                -> [6]        only the 10-second limit blocks this one
```

## Constraints

The source gives no sizes. It states only that the times never decrease. Plan for a long list, such as $n = 200000$, and for a stream that does not end.

## Variants

1. **Integer times, and a choice of what counts:** The input is a sorted list of integer `requestTimes`. Drop a request if accepting it would put a fourth request into its second, or a 21st request into some rolling span of 10 seconds. A request that breaks both limits appears once in the output. Ask whether the counts include every arrival or only accepted ones, because some versions count every arrival. `dropped_counting_all(request_times, rules)` is the version that counts every arrival. My example shows the difference. The input has four requests at second 1, three at each of the seconds 2 to 6, and two at second 7. Counting all arrivals gives `[1, 7]`, and counting only accepted ones gives `[1]`.
2. **Online concurrent limiter:** Build a limiter that runs request handlers as they come in. Start with one rule and then support several rules at once.
   - Many threads use it, so no other thread may act between checking the quota and recording its use.
   - A request whose handler raises an exception must use no quota.
   - A throttled request is kept, and it runs when capacity returns.
   - Discuss other hazards, such as requests that are seen out of arrival order.

   The class shape is mine. `OnlineLimiter(rules, clock)` has four methods. `submit(handler)` returns a `Future`. `run_ready()` runs the waiting handlers that may run now and returns how many ran. `next_wakeup()` returns the time at which the first waiting request may start, or `None`. `run_until_idle(sleep)` keeps going until nothing waits.

## Follow-ups

1. The interviewer restates the limit as a smoothed rate. How do a token bucket and a leaky bucket change the answer? `dropped_by_token_bucket(requests, capacity, refill_rate)` holds the first one.
2. How do you handle requests that are seen out of order? `dropped_with_reordering(arrivals, max_delay, rules)` holds one policy. It returns the dropped times and the times that came too late.
3. A trend guide says that streaming input, many threads and constant extra space are common follow-ups for Snowflake coding questions in general. How does your solution answer each one?
4. Several servers share one limit. What changes? (This one is mine.)

## Assumptions

The source leaves these points open, and every choice is mine unless the line says otherwise.

- **What counts:** Only accepted requests count, as the source page states for the main problem. Variant 1 has the other reading.
- **Window edge:** At time $t$ the window is $(t - w, t]$, as in the source's example. A request accepted at time $s$ stops counting at exactly $s + w$. For integer times and $w = 1$ this is the same as "in the same second".
- **Real times in the same second:** The window rolls. It is not a calendar second, so requests at 0.9 and 1.1 share a window.
- **Equal times:** They are handled in list order, and each one counts. The output repeats a time once for each dropped request.
- **Decimal times:** A float means the decimal number that it prints. So 4.1 is exactly 1 second after 3.1. The output holds the original input values. The online limiter uses plain arithmetic on its clock values.
- **Rules:** The number of rules and their values are parameters. A limit of 0 drops every request, and an empty rule list drops none. `OnlineLimiter` needs limits of at least 1, because other work would wait without end.
- **Invalid input:** A time that decreases, a wrong type (booleans and strings included), NaN, infinity, a negative limit, or a window of 0 or less raises `ValueError`. So does an `OnlineLimiter` limit of 0, a token bucket capacity below 1, a refill rate of 0 or less, a negative `max_delay`, or a handler that cannot be called. A negative time is valid.
- **Online time:** The time that counts is the moment when the handler takes its quota. If the clock goes back, the limiter keeps using the latest time that it has seen.
- **Online order:** Requests take quota in submission order, so a new request waits behind older ones. `submit` runs the handler on the calling thread when it can. A call may also run older waiting handlers.
- **Online failure:** A running handler holds its quota. The quota comes back when the handler raises, and waiting work is checked again at once. The `Future` holds the exception.
- **Reordering:** A request is late when its time is more than `max_delay` below the largest time seen so far. A gap of exactly `max_delay` is on time. Late requests use no quota.
- **Token bucket:** The bucket is full at the first request, and a request needs one whole token.
