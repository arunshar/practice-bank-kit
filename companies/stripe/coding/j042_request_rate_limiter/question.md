# j042: Rate limiter per client key

**Kind:** coding | **Topic:** two pointers and sliding window | **Difficulty:** untagged | **Roles:** SWE | **Level:** untagged | **Round:** coding, round and length not shown | **Reported:** month not shown | **Mentions:** 1

**Source:** a reported Stripe interview (month not shown). Only a two-line listing summary was available, and its last part is cut off. It gives a limit per client key over a sliding time window, then memory cleanup, then edge cases that include bursts, late timestamps and long gaps. Every signature, rule, number, example and variant below is mine.

## Problem

An API identifies each caller by a client key. Write the component that decides, for each request, whether to accept it now or deny it. Each key may have at most `limit` accepted requests in any sliding window of length `window`. Every key has its own quota.

The round grows in steps, so finish each step before you start the next one.

**Step 1:** Write the exact rule for requests that arrive in time order.

- `RateLimiter(window, limit)` creates the limiter.
- `allow(client_key, timestamp) -> bool` returns `True` when the request is accepted, and `False` when it is denied.
- `decide_requests(window, limit, requests) -> list[bool]` takes a list of `[timestamp, client_key]` pairs and returns one decision per pair.

**Step 2:** Clean up memory. Many keys send a few requests and never come back.

- Add `tracked_keys() -> int` to `RateLimiter`. It returns the number of keys with stored state.
- Add `forget_idle(now) -> int` to `RateLimiter`. It removes every key that has no accepted request in the window that ends at `now`, and returns how many keys it removed.
- Then write `SelfCleaningRateLimiter(window, limit)`. It makes the same decisions with no separate cleanup call. After each call, `tracked_keys()` counts only keys with an accepted request in the current window.

**Step 3:** Handle the edge cases.

- **Burst:** Many requests of one key can carry the same timestamp.
- **Long gap:** A key can return after a very long silence, and it then has its full quota and no more.
- **Late timestamps:** A request can arrive with a timestamp that is older than one already seen. Write two answers and compare them.
  - `ArrivalOrderRateLimiter(window, limit)` treats a late request as if it were made at the latest timestamp seen so far.
  - `LateRateLimiter(window, limit, max_delay)` keeps the true timestamp. It accepts a request only when no window of length `window` would then hold more than `limit` accepted requests of that key. It denies a request that is more than `max_delay` older than the latest timestamp seen. It also has `forget_idle(now)` and `tracked_keys()`, and here cleanup must not change any later decision.

The listing names at least one more stage, but its text is cut off. The Variants section holds my guesses for it.

## Examples

The source shows no examples, so all of these are mine.

**Example 1:** Step 1 with window 10 and limit 2, for one key.

| Timestamp | Decision | Reason |
|---|---|---|
| 0 | `True` | The window holds 1 request. |
| 3 | `True` | The window holds 2 requests. |
| 9 | `False` | The requests at 0 and 3 still count. |
| 10 | `True` | The request at 0 no longer counts. |
| 12 | `False` | The requests at 3 and 10 count. |
| 13 | `True` | The request at 3 no longer counts. |

**Example 2:** Step 1 with separate keys, a burst and a long gap.

```text
window 10, limit 1, requests [[0,"a"],[0,"b"],[5,"a"],[10,"a"]]
output: [true, true, false, true]      the denied request at 5 uses no quota

window 10, limit 3, five requests at 7, one at 16, four at 17
output: [true, true, true, false, false, false, true, true, true, false]

window 10, limit 2, two requests at 0, three at 1000000
output: [true, true, true, true, false]
```

**Example 3:** Step 2 with window 10 and limit 2. Key `a` is accepted at 0, `b` at 0 and 1, and `c` at 5.

| Call | Result |
|---|---|
| `tracked_keys()` | `3` |
| `forget_idle(9)` | `0` |
| `forget_idle(10)` | `1` |
| `tracked_keys()` | `2` |
| `forget_idle(15)` | `2` |

**Example 4:** Step 3 with `LateRateLimiter(10, 2, 20)`, for one key in arrival order.

| Timestamp | Decision | Reason |
|---|---|---|
| 20 | `True` | It is the first request. |
| 29 | `True` | The window holds 2 requests. |
| 19 | `True` | 19 and 29 are a full window apart, so they never count together. |
| 25 | `False` | 19, 20 and 25 would share one window. |
| 9 | `True` | It is exactly 20 behind the latest timestamp, which is still allowed. |
| 8 | `False` | It is 21 behind the latest timestamp. |

**Example 5:** The two answers to late timestamps differ. The window is 10, the limit is 1, and `max_delay` is 30.

| Request | `ArrivalOrderRateLimiter` | `LateRateLimiter` |
|---|---|---|
| `a` at 0 | `True` | `True` |
| `b` at 30 | `True` | `True` |
| `a` at 5 | `True`, counted at 30 | `False`, because 0 and 5 share a window |
| `a` at 39 | `False` | `True` |
| `a` at 40 | `True` | `False` |

## Constraints

The source gives no sizes, so these are mine.

- $1 \le$ `window` $\le 10^9$
- $0 \le$ `limit` $\le 100000$
- $0 \le$ `max_delay` $\le 10^9$
- $0 \le$ `timestamp` $\le 10^{18}$, and timestamps are integers.
- $0 \le$ number of requests $\le 200000$
- Client keys are nonempty strings.
- In step 1, a call must not read through a key's whole history.

## Variants

These are my guesses for the stage that is cut off. In variants 2, 3 and 4, each class has the same `allow` and `check` methods as `RateLimiter`.

1. **Tell the client when to retry:** `check(client_key, timestamp)` makes the same decision as `allow` and returns a `RateLimitResult` with three fields. `allowed` is the decision. `remaining` is the number of further requests of this key that could still be accepted at the same timestamp. `retry_after` is 0 for an accepted request. For a denied request it is the smallest wait after which a request would be accepted if the key sends nothing in between, and it is `None` when no wait helps.
2. **Set burst with a steady refill:** `BurstRateLimiter(capacity, interval)` gives each key `capacity` credits at the start. Credit returns continuously at one unit per `interval` and never exceeds `capacity`. An accepted request spends one full unit.
3. **Aligned windows:** `CalendarRateLimiter(window, limit)` splits time into the blocks `[0, window)`, `[window, 2*window)` and so on. A key gets at most `limit` accepted requests in each block.
4. **Several rules at once:** `MultiRuleRateLimiter(rules)` takes a list of `(window, limit)` pairs, such as 2 per second and 3 per 10 seconds. A request is accepted only when every rule has room.
5. **Many threads:** `RequestGate(make_limiter, clock)` serves many threads and accepts any class that has the `check` method. `make_limiter` builds one new limiter, and `clock` returns the current integer time. Its `check(client_key)` and `allow(client_key)` methods take no timestamp.
6. **Many servers:** Requests of one key reach different machines. This variant is a discussion with no required Python.

The examples for these variants are mine too:

```text
window 10, limit 2: check at 0, 3, 9
  -> (True, 1, 0), (True, 0, 0), (False, 0, 1)

BurstRateLimiter(2, 5): check at 0, 0, 4, 5
  -> (True, 1, 0), (True, 0, 0), (False, 0, 1), (True, 0, 0)

CalendarRateLimiter(10, 2): three requests at 9, three at 10
  -> true, true, false, true, true, false

MultiRuleRateLimiter([(1, 2), (10, 3)]): check at 0, 0, 0, 1, 2, 10
  -> (True, 1, 0), (True, 0, 0), (False, 0, 1), (True, 0, 0), (False, 0, 8), (True, 1, 0)
```

## Follow-ups

The source shows none, so these are likely questions of my own.

1. How much memory does the limiter need for one million keys with a limit of 100?
2. One key sends a burst of 100,000 requests in the same second. What does that cost, and how can you store less?
3. A single request carries a timestamp far in the future by mistake. What breaks in step 3, and how do you protect the limiter?
4. Should a denied request count toward the limit?
5. How do you share one limit across many servers, and what goes wrong with separate read and write calls?
6. The shared store is down. Do you accept or deny requests?
7. How do you give each key its own limit, and change it while the service runs?
8. How do you test this component?

## Assumptions

The source leaves all of these points open, and every choice is mine.

- **Boundary:** At time $t$ the accepted requests in $(t - window, t]$ count. A request accepted at time $s$ stops counting at exactly $s + window$. Two requests of one key share a window exactly when they are less than `window` apart.
- **Denied requests:** A denied request uses no quota.
- **Equal timestamps:** They are handled in call order, and each accepted one counts.
- **Order of time:** Every class except the two late-request classes needs timestamps that never decrease across all keys of one limiter. An earlier timestamp raises `ValueError`, and so does an earlier `now` in `RateLimiter.forget_idle`.
- **Latest timestamp:** In the late-request classes it is the largest valid timestamp seen over all keys, starting at 0. A denied request moves it too. `LateRateLimiter.forget_idle(now)` also moves it forward, and an older `now` does not move it back.
- **Delay edge:** A request that is exactly `max_delay` late is still judged. One unit more is denied.
- **Late decisions are final:** A late request never cancels a request that was already accepted.
- **Zero limit:** Every request is denied, no state is stored, and `retry_after` is `None`.
- **Refill boundary:** In variant 2, credit that reaches exactly one unit is enough for a request.
- **Several rules:** A denied request is charged to no rule. `remaining` is the smallest value over all rules, and `retry_after` is the largest wait.
- **Key comparison:** Keys are compared exactly as strings, with no trimming or case change.
- **Invalid input:** A `window`, `capacity` or `interval` below 1 raises `ValueError`. So does a negative `limit`, `max_delay` or time, a number that is not an integer (booleans included), an empty rule list, and a key that is empty or not a string. An invalid call changes no state.
- **Units:** `window`, timestamps and `retry_after` share one unit. Use milliseconds when seconds are too coarse.
- **Upper size limits:** The code does not enforce them.
- **Threads:** Only `RequestGate` is safe for many threads.
