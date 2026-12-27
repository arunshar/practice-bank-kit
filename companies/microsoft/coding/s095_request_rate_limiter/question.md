# s095: Rate limiter over a moving time window

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** Software Engineer or untagged | **Level:** not stated | **Round:** not stated | **Reported month:** not stated | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (month not shown). Only a title was available. The statement, signatures, examples, constraints, variants and follow-ups below follow the standard form of this problem and are not reported Microsoft wording. The answer is reused from the Amazon bank (a011). A related Microsoft listing for the design question s103 says that some loops ask for a 30-minute code version, and this title is probably that version.

## Problem

A server receives requests from many users. Build the component that decides, for each request, whether the server should accept it now or turn it away.

Each user (or client) may have at most `limit` accepted requests in any time window of length `window`. The window moves with time, so it does not restart at fixed moments. Requests arrive in timestamp order, and every request needs an immediate yes or no.

Write these parts:

- `RateLimiter(window, limit)` has the method `allow(user_id, timestamp)`, which returns `True` when the request is accepted and `False` when it is denied.
- `RateLimiter.check(user_id, timestamp)` makes the same decision and returns a `RateLimitResult` with three fields. `allowed` is the decision. `remaining` is the number of further requests that this user could still get accepted at the same timestamp. `retry_after` is 0 for an accepted request. For a denied request it is the smallest wait after which a request would be accepted if the user sends nothing in between, and it is `None` when no wait helps.
- `decide_requests(window, limit, requests)` takes a list of `[timestamp, user_id]` pairs and returns the list of decisions.
- `solve_json(text)` takes a JSON object with the keys `window`, `limit` and `requests`, and returns the decisions as a JSON array of booleans.

One call to `check` or `allow` counts as one request. Be ready to discuss how memory grows and how old state goes away.

## Examples

The source shows no example. The first example is reused from the Amazon bank, where it came from a reported Amazon question. None was reported by Microsoft candidates.

```text
input:  {"window":10,"limit":2,"requests":[[0,"u"],[1,"u"],[9,"u"],[10,"u"]]}
output: [true,true,false,true]
```

At time 9 the user already has accepted requests at 0 and 1. At time 10 the request from time 0 no longer counts.

These examples are mine:

```text
window 10, limit 1, requests [[0,"a"],[0,"b"],[0,"a"],[10,"a"]]
output: [true,true,false,true]        each user has a separate quota

window 10, limit 1, requests [[0,"u"],[5,"u"],[10,"u"]]
output: [true,false,true]             the denied request at 5 uses no quota

window 10, limit 0, requests [[0,"u"]]
output: [false]

window 10, limit 2, check("u",0), check("u",1), check("u",9)
output: (True, 1, 0), (True, 0, 0), (False, 0, 1)
```

## Constraints

The source gives no sizes. These are assumed, and they match the ones in the Amazon bank:

- $1 \le$ `window` $\le 10^9$
- $0 \le$ `limit` $\le 100000$
- $0 \le$ number of requests $\le 200000$
- $0 \le$ `timestamp` $\le 10^{18}$, and timestamps are integers that never decrease across the whole input
- User ids are nonempty strings.
- A call must not read through a user's whole history.

## Variants

The source lists no variants. These are the usual next questions for this problem. Each class below has the same `check` and `allow` methods as `RateLimiter`, unless the text says otherwise.

1. **Aligned windows:** `CalendarRateLimiter(window, limit)` splits time into the blocks `[0, window)`, `[window, 2*window)` and so on. A user gets at most `limit` accepted requests in each block.
2. **Weighted estimate:** `EstimatingRateLimiter(window, limit)` uses the same blocks and keeps only two counts per user. With $e$ time units elapsed in the current block, the estimate is `previous * (window - e) / window + current`. It accepts a request when the estimate plus one is at most `limit`.
3. **Set burst with steady refill:** `BurstRateLimiter(capacity, interval)` gives each user `capacity` credits at the start. Credit returns continuously at one unit per `interval`, and never exceeds `capacity`. An accepted request spends one full unit.
4. **The same rule with less state:** `CompactBurstRateLimiter(capacity, interval)` makes exactly the decisions of variant 3 and stores one integer per user.
5. **Smooth output:** `PacedScheduler(interval, max_wait)` protects a sensitive service downstream. Its method `schedule(user_id, timestamp)` returns the time at which the request should start. Two starts for one user are at least `interval` apart. It returns `None` when the request would wait longer than `max_wait`.
6. **Single-node class design:** `RequestGate(make_limiter, clock)` serves many threads and accepts any of the limiters above. `make_limiter` builds one new limiter, and `clock` returns the current integer time. Its `check(user_id)` and `allow(user_id)` methods take no timestamp.
7. **Several gateways:** The same user can reach different machines. This variant is a discussion with no required Python.

## Follow-ups

The source lists no follow-ups for this title. The first nine are likely ones, and the tenth uses the load that the s103 listing reports.

1. What could replace the container that you chose for the timestamps? Settle the missing requirements first. `ReplacementRateLimiter(window, limit)` holds one answer, and it needs only `allow`.
2. How does memory grow, and how does the state of idle users expire? Add `forget_idle(now)` and `tracked_users()` to `RateLimiter`. The first removes every user with no accepted request in the window that ends at `now` and returns how many it removed. The second returns how many users have stored state. Then write `SelfCleaningRateLimiter(window, limit)`, which needs no separate cleanup call.
3. How do you make the limiting rule pluggable?
4. How do you make the component safe for many threads?
5. What happens when a node crashes, and would you keep the state in memory or in a shared store such as Redis?
6. How do you share the state across many gateways, and what goes wrong with separate read and write calls?
7. The gateways' clocks disagree. What do you do?
8. The shared store is down. Do you accept or deny requests?
9. Compare the limiting rules by accuracy, memory, latency and burst behavior. Which is your default, and when would you switch?
10. The service must now decide 100,000 requests per second. What changes?

## Assumptions

The source leaves every rule open, so all of these are my choices.

- **Boundary:** At time $t$ the accepted requests in $(t - window, t]$ count. A request accepted at time $s$ stops counting at exactly $s + window$.
- **Meaning of any window:** Windows are half-open intervals. A closed interval such as $[0, 10]$ can hold three accepted requests in the first example, and that is correct under this rule.
- **Denied requests:** A denied request uses no quota.
- **Equal timestamps:** They are handled in input order, and each accepted one counts.
- **Order of time:** Timestamps never decrease across all users of one limiter. An earlier timestamp raises `ValueError`.
- **Client identity:** The caller passes a string `user_id`. It can stand for an account, an API key or an address, and ids are compared exactly.
- **Scope of the first version:** It runs in one process and one thread. `RequestGate` handles threads.
- **Invalid input:** A `window`, `capacity` or `interval` below 1 raises `ValueError`. So does a negative `limit`, `max_wait` or timestamp, a number that is not an integer (booleans included), and a user id that is empty or not a string. An invalid call changes no state.
- **Zero limit:** Every request is denied, and `retry_after` is `None`.
- **Upper size limits:** The code does not enforce them.
- **Retry time:** `retry_after` uses the same unit as the timestamps.
- **Refill boundary:** In variant 3, credit that reaches exactly one unit is enough for a request.
- **Pacing boundary:** In variant 5, a wait of exactly `max_wait` is accepted.
