# j042: Rate limiter per client key

**Kind:** coding | **Topic:** two pointers and sliding window | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, length not shown | **Reported:** Dec 2025 (last asked 6 Dec 2025) | **Mentions:** 1

**Source:** a reported Stripe interview (Dec 2025). It is marked as a single report. It gives the class interface, four parts, two blocks of examples and a list of follow-up questions. The source also names the method `check_and_hit`, and it describes the idea behind `remove_idle`. I added `tracked_keys`, so that tests can see the cleanup. The variants are this bank's own practice versions, and each one says so.

## Problem

An API knows each caller by a key, such as a user ID. Build a component that records the requests of each key and tells whether a key may send another one. A key is under its limit when it has fewer than `max_requests` requests in the last `window_seconds` seconds. Every key is counted on its own, and the window slides with time.

The round has four parts. Finish and test each part before you start the next one.

**Part 1, the basic class:**

- `RateLimiter(max_requests, window_seconds)` creates the limiter.
- `hit(key, timestamp) -> None` records one request of a key. It records the request even when the key is already at its limit.
- `allowed(key, timestamp) -> bool` returns `True` when the key has fewer than `max_requests` recorded requests in the current window, and `False` otherwise. It records nothing.

**Part 2, memory:** A user can stop sending requests and never return. Old timestamps must be removed, and the memory must depend on the active requests and not on the whole past. The cleanup must not make calls slow. This bank adds two methods that make the cleanup visible:

- `remove_idle(now) -> int` removes every key whose newest hit no longer counts at `now`, and returns how many keys it removed.
- `tracked_keys() -> int` returns the number of keys with stored hits.

**Part 3, tricky cases:** The same class must handle these cases:

- **Burst:** Many hits carry the same timestamp, and each one counts.
- **New key:** A key that was never seen is allowed.
- **Late timestamp:** A hit arrives with a timestamp that is older than an earlier one. It still counts.
- **Long gap:** A key is silent for a long time and then returns.

**Part 4, many threads:** Several threads call the limiter at the same time. With separate calls, this can happen when the limit is 3 and the key has 2 hits:

1. Thread A calls `allowed` and gets `True`.
2. Thread B calls `allowed` and gets `True` too.
3. Both threads call `hit`, and the key now has 4 hits.

Write `ThreadSafeRateLimiter(max_requests, window_seconds)` with the same methods. Add `check_and_hit(key, timestamp) -> bool` to both classes. It returns `True` and records the request when the key is under its limit. Otherwise it returns `False` and records nothing. Calls from many threads must never accept more than the limit, lose a hit or raise an error. Keep the time that threads wait for each other short.

## Examples

Examples 1 and 2 come from the source. The others are mine.

**Example 1:** `limiter = RateLimiter(max_requests=3, window_seconds=10)`

| Call | Result | Reason |
|---|---|---|
| `hit("user_1", 1)`, `hit("user_1", 2)` | | |
| `allowed("user_1", 3)` | `True` | Two hits are in the window. |
| `hit("user_1", 3)` | | |
| `allowed("user_1", 4)` | `False` | Three hits reach the limit. |
| `allowed("user_1", 12)` | `True` | The hits at 1 and 2 are old, and one is left. |
| `allowed("user_2", 5)` | `True` | The key is new. |

**Example 2:** A new limiter with the same settings.

| Calls | Result |
|---|---|
| `hit("user_1", 5)` twice, then `allowed("user_1", 5)` | `True` |
| `hit("user_1", 5)` again, then `allowed("user_1", 5)` | `False` |
| `hit("user_2", 10)`, `hit("user_2", 8)`, then `allowed("user_2", 10)` | Both hits must count. Two is below the limit of 3, so the rule gives `True`. |
| `hit("user_3", 1)`, `hit("user_3", 2)`, then `allowed("user_3", 1000)` | `True` |

**Example 3:** A late hit with `RateLimiter(2, 10)`. The hits come at 10 and then at 8.

| Call | Result | Reason |
|---|---|---|
| `allowed("k", 10)` | `False` | Both hits count. |
| `allowed("k", 17)` | `False` | The hit at 8 is 9 seconds old. |
| `allowed("k", 18)` | `True` | The hit at 8 is exactly 10 seconds old, so only the hit at 10 is left. |

**Example 4:** Memory with `RateLimiter(3, 10)`. Key `key0` has one hit at 0, `key1` has one at 1, and so on up to `key99` at 99.

| Call | Result |
|---|---|
| `tracked_keys()` | `100` |
| `allowed("key0", 10)`, then `tracked_keys()` | `True`, then `99` |
| `remove_idle(60)` | `50` |
| `tracked_keys()` | `49` |

**Example 5:** `check_and_hit` with `RateLimiter(1, 10)`. Calls at 0, 5, 9, 10, 19 and 20 return `True, False, False, True, False, True`. A refused request uses no quota.

## Constraints

The source gives no sizes, so these are mine.

- $0 \le$ `max_requests` $\le 100000$
- $1 \le$ `window_seconds` $\le 10^9$
- $0 \le$ `timestamp` $\le 10^{18}$, and timestamps are integers.
- There are at most 200000 calls.
- Keys are nonempty strings.
- A call must not read through the whole history of a key.

## Variants

The source compares fixed blocks of time with a sliding window, and Variant 5 lets you build the first kind. All seven variants are this bank's own practice versions.

In each variant, one call `allow(client_key, timestamp) -> bool` decides and records at the same time. A denied request is not recorded. Unless a variant says otherwise, timestamps never decrease.

1. **One call:** `OneCallRateLimiter(limit, window)` also has `check(client_key, timestamp)`. It makes the same decision as `allow` and returns a `RateLimitResult` with three fields. `allowed` is the decision. `remaining` is the number of further requests of this key that could still be accepted at the same timestamp. `retry_after` is 0 for an accepted request. For a denied one it is the smallest wait after which a request would be accepted if the key sends nothing in between, and it is `None` when no wait helps. The class has `forget_idle(now)` and `tracked_keys()` too. The helper `decide_requests(limit, window, requests)` takes `[timestamp, client_key]` pairs and returns one decision per pair.
2. **No cleanup call:** `SelfCleaningRateLimiter(limit, window)` makes the same decisions. After each call, `tracked_keys()` counts only keys with an accepted request in the current window.
3. **Two exact rules for late requests:**
   - `ArrivalOrderRateLimiter(limit, window)` treats a late request as if it were made at the latest timestamp seen so far.
   - `LateRateLimiter(limit, window, max_delay)` keeps the true timestamp. It accepts a request only when no window of length `window` would then hold more than `limit` accepted requests of that key. It denies a request that is more than `max_delay` older than the latest timestamp seen. It also has `forget_idle(now)` and `tracked_keys()`, and here cleanup must not change any later decision.
4. **Set burst with a steady refill:** `BurstRateLimiter(capacity, interval)` gives each key `capacity` credits at the start. Credit returns continuously at one unit per `interval` and never exceeds `capacity`. An accepted request spends one full unit.
5. **Fixed blocks:** `CalendarRateLimiter(limit, window)` splits time into the blocks `[0, window)`, `[window, 2*window)` and so on. A key gets at most `limit` accepted requests in each block.
6. **Several rules at once:** `MultiRuleRateLimiter(rules)` takes a list of `(limit, window)` pairs, such as 2 per second and 3 per 10 seconds. A request is accepted only when every rule has room.
7. **The limiter owns the clock:** `RequestGate(make_limiter, clock)` serves many threads and accepts any class that has the `check` method. `make_limiter` builds one new limiter, and `clock` returns the current integer time. Its `check(client_key)` and `allow(client_key)` methods take no timestamp.

Variants 4, 5 and 6 have the `allow` and `check` methods. The examples are mine:

```text
decide_requests(2, 10, requests at 0, 3, 9, 10, 12, 13 for one key)
  -> true, true, false, true, false, true

OneCallRateLimiter(2, 10): check at 0, 3, 9
  -> (True, 1, 0), (True, 0, 0), (False, 0, 1)

OneCallRateLimiter(2, 10): a accepted at 0, b at 0 and 1, c at 5
  forget_idle(9) -> 0, forget_idle(10) -> 1, tracked_keys() -> 2, forget_idle(15) -> 2

LateRateLimiter(2, 10, 20): one key at 20, 29, 19, 25, 9, 8
  -> true, true, true, false, true, false
  19 and 29 are a full window apart, 19, 20 and 25 would share one window,
  9 is exactly 20 behind the latest timestamp, and 8 is 21 behind it

BurstRateLimiter(2, 5): check at 0, 0, 4, 5
  -> (True, 1, 0), (True, 0, 0), (False, 0, 1), (True, 0, 0)

CalendarRateLimiter(2, 10): three requests at 9, three at 10
  -> true, true, false, true, true, false

MultiRuleRateLimiter([(2, 1), (3, 10)]): check at 0, 0, 0, 1, 2, 10
  -> (True, 1, 0), (True, 0, 0), (False, 0, 1), (True, 0, 0), (False, 0, 8), (True, 1, 0)
```

The two late rules of Variant 3 differ. Here the limit is 1, the window is 10, and `max_delay` is 30.

| Request | `ArrivalOrderRateLimiter` | `LateRateLimiter` |
|---|---|---|
| `a` at 0 | `True` | `True` |
| `b` at 30 | `True` | `True` |
| `a` at 5 | `True`, counted at 30 | `False`, because 0 and 5 share a window |
| `a` at 39 | `False` | `True` |
| `a` at 40 | `True` | `False` |

## Follow-ups

The source asks the first nine. Questions 1 to 3 belong to Part 2, questions 4 to 7 belong to Part 4, and questions 8 and 9 are extra discussion.

1. What are the time and space costs of your code?
2. When and how do old hits leave the memory?
3. A user is silent for a month and then returns. What does your code do on that call?
4. Which race conditions can happen in the code of Part 3?
5. How do you make the limiter safe for threads?
6. Compare one global lock, one lock per key, a read-write lock and a design without locks. What does each one cost?
7. Locks make threads wait. How do you keep that wait short?
8. What is the difference between a fixed window and a sliding window?
9. Which other data structures could hold the hits?

I added the rest:

10. A key at its limit keeps calling `hit` a million times inside one window. How much memory does that take, and can you store less without changing an answer?
11. The caller is allowed or blocked on several processes or machines. What changes?
12. The shared store is down. Do you accept or deny requests?
13. A single request carries a timestamp far in the future by mistake. What breaks?
14. Should a denied request count toward the limit?
15. How do you give each key its own limit, and change it while the service runs?
16. How do you test this component?

## Assumptions

The source suggests asking whether `hit` blocks, whether timestamps are always positive, whether the unit is seconds or milliseconds, and whether `allowed` counts the current request. These are the answers that this bank uses, with my other choices.

- **Hit:** `hit` only records. It never blocks and never raises for a key over its limit.
- **Current request:** `allowed` counts past hits only. The request that is about to be made is not in the count.
- **Boundary:** At time $t$ a hit at time $s$ counts when $s > t - window$. A hit that is exactly `window_seconds` old is gone. Example 1 needs this rule at time 12.
- **Units:** All times share one unit. The code works the same way with milliseconds.
- **Removal is final:** A call for a key at time $t$ removes the hits of that key at $t - window$ or earlier for good. A later call with an older timestamp does not see them again.
- **Late calls:** A late hit takes its place in time order. A late call to `allowed` or `check_and_hit` counts every hit that is still stored, and this includes newer ones. Variant 3 holds stricter rules for late requests.
- **Keys are independent:** A timestamp of one key never affects another key. Only `remove_idle` looks at all keys.
- **After `remove_idle(now)`:** A key that still has a counting hit at `now` keeps all its stored hits. A later call for that key does the rest of the cleanup.
- **Zero limit:** Nothing is allowed, and nothing is stored.
- **Invalid input:** A `max_requests` or `limit` below 0, or a `window_seconds`, `window`, `capacity` or `interval` below 1, raises `ValueError`. So does a negative time or `max_delay`, a number that is not an integer (booleans included), an empty rule list, and a key that is empty or not a string. An invalid call changes no state.
- **Key comparison:** Keys are compared exactly as strings, with no trimming or case change.
- **Upper size limits:** The code does not enforce them.
- **Threads:** Only `ThreadSafeRateLimiter` and `RequestGate` are safe for many threads.

These rules apply to the variants only:

- **Order of time:** Every variant class except the two late-request classes needs timestamps that never decrease across all keys of one limiter. An earlier timestamp raises `ValueError`, and so does an earlier `now` in `OneCallRateLimiter.forget_idle`.
- **Latest timestamp:** In the late-request classes it is the largest valid timestamp seen over all keys, starting at 0. A denied request moves it too. `LateRateLimiter.forget_idle(now)` also moves it forward, and an older `now` does not move it back.
- **Delay edge:** A request that is exactly `max_delay` late is still judged. One unit more is denied.
- **Late decisions are final:** A late request never cancels a request that was already accepted.
- **Zero limit in a result:** `retry_after` is `None`.
- **Refill boundary:** In Variant 4, credit that reaches exactly one unit is enough for a request.
- **Several rules:** A denied request is charged to no rule. `remaining` is the smallest value over all rules, and `retry_after` is the largest wait.
