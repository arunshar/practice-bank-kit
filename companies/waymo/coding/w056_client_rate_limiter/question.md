# w056: Rate limiter per client

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes, about 10 of them behavioral | **Reported:** Jan 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (Jan 2026).

## Problem

Write an object that limits how often each client may make requests. It has a call like `allow(client_id)`, which returns `True` when the request may proceed and `False` when it must be turned away.

In the interview, you choose the limiting rule and defend your choice. You also discuss thread safety and how the design would work across many servers. About 30 minutes remain for this after the behavioral opening, whose questions were not reported.

The source states no exact rule, so the tests of this entry need one. The rule below is my choice.

- `RateLimiter(capacity, refill_rate, clock=time.monotonic)` creates the limiter, and `allow(client_id) -> bool` decides one request.
- Every client has its own allowance. It starts with `capacity` credits.
- Credit returns continuously at `refill_rate` credits per time unit, and never exceeds `capacity`.
- A request is accepted when at least one full credit exists, and it spends one.
- `clock` takes no argument and returns the current time.
- Many threads may call the same object.

## Examples

The source shows no examples, so these are mine.

```text
capacity 2, refill_rate 1
time 0    allow("a")   -> True
time 0    allow("a")   -> True
time 0    allow("a")   -> False     no credit is left
time 0    allow("b")   -> True      each client has its own allowance
time 1    allow("a")   -> True      one credit has returned
time 1    allow("a")   -> False

capacity 1, refill_rate 0.5
time 0    allow("a")   -> True
time 1    allow("a")   -> False     only half a credit has returned
time 2    allow("a")   -> True      the denied request cost nothing
```

## Constraints

The source gives no limits, rates, time unit or clock. These are my choices.

- `capacity` is at least 1, and `refill_rate` is above 0.
- `client_id` is a nonempty string.
- Each call of the base class should take constant time.

## Variants

The source names the three rules and asks for a distributed version. The exact class shapes are mine.

1. **Fixed window counter:** `AlignedWindowLimiter(limit, window, clock)` accepts at most `limit` requests per client in each block `[k * window, (k + 1) * window)`.
2. **Sliding window log:** `AnyWindowLimiter(limit, window, clock)` accepts at most `limit` requests per client in every span `(t - window, t]`.
3. **Token bucket:** Write the single-process version from scratch in under 15 minutes. Check the refill arithmetic against the expected steady rate.
4. **Distributed version:** `RedisRateLimiter(capacity, refill_rate, store, prefix="rate:", fail_open=False, unreachable_errors=(ConnectionError, TimeoutError))` applies the base rule with state in a shared store. The last three arguments are keyword only. `store.eval(script, 1, key, capacity, refill_rate)` runs a Lua script as one step, takes the time from the store's own clock in seconds, and returns 1 or 0. The key is `prefix + client_id`.

## Follow-ups

1. How do you make the limiter safe for many threads?
2. How does the design extend to many servers?
3. Why is the script version atomic?
4. Compare fixed window, sliding window log and token bucket aloud.
5. What happens when the shared store is unreachable? Do you accept or reject?
6. How would you give different tiers of client different limits?

## Assumptions

The source leaves these points open. Each choice here is mine.

- **Start:** A client is new until its first request, and it then has full credit.
- **Edge of one credit:** Exactly one credit is enough.
- **Denied requests:** A denied request spends no credit and uses no window quota.
- **Capacity:** It may be a fraction such as 1.5. It must be at least 1.
- **Time:** `clock` returns any finite number. A reading older than the latest one seen for that client counts as the latest one, so no time is credited twice.
- **Number types:** The results are exact with `int` and `Fraction`. Floats follow normal float rounding.
- **Sliding edge:** A request accepted at time `s` stops counting at exactly `s + window`.
- **Window settings:** `limit` is an integer of at least 0, and `window` is above 0. A limit of 0 rejects every request.
- **Memory:** Idle clients are not removed in this code. The solution discusses how to remove them.
- **Store settings:** The shared version takes `int` or `float` settings only.
- **Outage:** The shared version rejects when the store is unreachable, unless `fail_open` is true. Errors outside `unreachable_errors` reach the caller.
- **Invalid input:** A wrong type (booleans included), an empty id, a setting outside its range or a clock reading that is not finite raises `ValueError`. An invalid call spends nothing.
