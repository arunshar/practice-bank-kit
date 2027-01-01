# u010: Per-user rate limiter with a thread-safe variant

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, Senior Software Engineer | **Level:** Senior in one report, untagged in the other | **Round:** phone screen and onsite coding (one onsite round on concurrency), 60 minutes | **Reported:** Jun 2026 (last asked 26 Jun 2026) | **Mentions:** 2, from the trend guide for May to Oct 2026 | **Difficulty:** medium

**Source:** a reported Uber interview (Jun 2026). Two question pages were available. The second page gave no hint and no test cases, and neither page gives an example.

## Problem

Write a component that decides, for each request, whether to accept it now or deny it.

The base version limits each user separately. A user may have at most `limit` accepted requests in a sliding window of `window` seconds. Implement `RateLimiter(limit, window)` with one method:

- `allow(user_id, timestamp) -> bool` returns `True` when the user is still under the limit at that time, and `False` otherwise.

Interviewers also ask for a discussion of the trade-offs between limiting rules, so expect to defend your choice. The round may ask for the base version, for the thread-safe variant below, or for both.

## Examples

The source shows no examples, so all of these are mine.

```text
limit 2, window 10
allow("u", 0)   -> true
allow("u", 1)   -> true
allow("u", 9)   -> false      requests at 0 and 1 still count
allow("u", 10)  -> true       the request at 0 no longer counts

limit 1, window 10
allow("a", 0)   -> true
allow("b", 0)   -> true       each user has a separate quota
allow("a", 5)   -> false
allow("a", 10)  -> true       the denied request at 5 used no quota
```

Variant 1, in the text format of the source, with my own data. The first line holds the capacity and the refill rate, and the second line holds the number of commands:

```text
input:          output:
2 1
6
ALLOW 0 2       true
ALLOW 0 1       false
ALLOW 0.5 1     false
ALLOW 1 1       true
ALLOW 10 3      false
ALLOW 10 2      true
```

## Constraints

The source gives no sizes for the base version. It gives these for variant 1:

- $1 \le$ `capacity` $\le 10^9$
- $0 <$ `refill_rate` $\le 10^9$, in tokens per second
- $1 \le m \le 200000$ commands
- `now` never decreases in the judge input.

## Variants

Variants 1 and 3 are reported onsite versions. The source's notes name the ideas behind variants 2, 4 and 5, and the class shapes are mine.

1. **Shared token bucket:** `TokenBucket(capacity, refill_rate)` has the method `allow(now, cost=1) -> bool`. Tokens return at `refill_rate` per second and never exceed `capacity`. A call takes `cost` tokens and returns `True` only when enough tokens exist. Many threads call the same object, so refill and use must be one atomic step. `run_commands(text)` reads the text format above and returns the output lines.
2. **One bucket per user:** `UserTokenBuckets(capacity, refill_rate)` has the method `allow(user_id, now, cost=1)`. It is safe for many threads, and calls for different users should rarely wait for each other.
3. **Token bucket or leaky bucket:** Compare the two rules, choose one and implement it cleanly. `LeakyBucketQueue(interval, max_wait)` is the second option. Its method `schedule(user_id, timestamp)` returns the time at which the request starts. Starts of one user are at least `interval` apart. It returns `None` when the request would wait longer than `max_wait`.
4. **Aligned windows:** `CalendarRateLimiter(limit, window)` splits time into the blocks `[0, window)`, `[window, 2*window)` and so on. A user gets at most `limit` accepted requests in each block. Its method is the same `allow(user_id, timestamp)`.
5. **Weighted estimate:** `EstimatingRateLimiter(limit, window)` uses the same blocks and keeps only two counts per user. With $e$ seconds elapsed in the current block, the estimate is `previous * (window - e) / window + current`. It accepts a request when the estimate plus one is at most `limit`.

The source also names the logger rate limiter (LeetCode 359) as a warm-up. It is the base version with a limit of 1 and a window of 10 seconds.

## Follow-ups

1. Different users have different limits. How does the design change?
2. Rules can differ per endpoint and can change at run time. `RuleBasedLimiter(default_rule)` holds one answer, with a `Rule(limit, window)` value. `set_rule(rule, user_id=None, endpoint=None)` adds or replaces a rule, `rule_for(user_id, endpoint)` returns the one that applies, and `allow(user_id, endpoint, timestamp)` decides.
3. Several instances run behind a load balancer. How do they share one limit?
4. One user sends 10,000 requests per second. What do you do?
5. How do you reduce lock contention when many threads use the limiter? Compare one global lock, one lock per bucket, and atomic updates. `LeasedTokens(shared, batch)` holds one more idea. One worker owns it, and `allow(now)` spends one token. It takes `batch` tokens at a time from the shared bucket. When a full batch is not available, it asks for one token.

## Assumptions

The reports leave these points open, and every choice here is mine unless the line says otherwise.

- **Window edge:** At time $t$ the accepted requests in $(t - window, t]$ count. A request accepted at time $s$ stops counting at exactly $s + window$.
- **Denied requests:** A denied request uses no quota and takes no tokens.
- **Equal timestamps:** Requests are handled in call order, and each accepted one counts.
- **Time in the window rules:** Timestamps are integers of at least 0 and never decrease across all users of one limiter. An earlier timestamp raises `ValueError`. Use milliseconds for both the window and the timestamps when seconds are too coarse.
- **Time in the token bucket:** `now` is any finite number of at least 0. A thread can arrive late with an older `now`. That call earns no refill, and it may still spend tokens that exist. The source's own code does the same.
- **Bucket start:** A bucket is full at time 0, as in the source's own code. A new user's bucket is also full.
- **Token edge:** Exactly `cost` tokens are enough. A `cost` above `capacity` is denied on every call.
- **Number types:** The bucket is exact for `int` and `Fraction` inputs, and floats follow normal float rounding. `run_commands` reads decimals exactly, so 0.1 means one tenth. It also accepts the short forms `.5` and `5.`.
- **Zero limit:** A limit of 0 denies every request.
- **Leaky bucket edge:** A wait of exactly `max_wait` is accepted.
- **Rule choice:** The order is the rule for this user and endpoint, then the user's rule, then the endpoint's rule, then the default. Each (user, endpoint) pair has its own quota.
- **Rule change:** A new rule applies from the next request. An accepted request holds its slot for the window that was in force when it was accepted.
- **Threads:** `TokenBucket` and `UserTokenBuckets` are safe for many threads. The other classes serve one thread.
- **Invalid input:** A wrong type (booleans included), an empty id, a negative limit, a window or interval below 1, a capacity below 1, a refill rate of 0 or less, or a cost below 1 raises `ValueError`. `LeasedTokens.allow` need not check `now` while it holds tokens. A call that raises `ValueError` changes no state. A malformed command text raises `ValueError` too, and an empty text returns an empty string.
- **Upper size limits:** The code does not enforce them.
