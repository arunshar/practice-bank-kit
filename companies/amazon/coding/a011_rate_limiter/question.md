# a011: Per-user rate limiter

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SDE, SDE II and new grad | **Level:** SDE II in one report, untagged in the others | **Round:** onsite coding or object-oriented design, 30 to 45 minutes | **Reported:** Aug, Sep and Oct 2026 | **Mentions:** 4 | **Difficulty:** medium

**Source:** a reported Amazon interview (Aug 2026, Sep 2026 and Oct 2026). A full question page and one full report were available. A second report and the trend guide gave only a one-line summary.

## Problem

A server receives requests from many users. Build the component that decides, for each request, whether the server should accept it now or turn it away.

The prompt is short on purpose. The interviewer does not state the length of the time window or the number of requests allowed, and expects you to raise both within the first minute. The question page says that clarification is about half of the round.

After clarification, the task is this one. Each user may have at most `limit` accepted requests in any time window of length `window`. Requests arrive in timestamp order, and every request needs an immediate yes or no.

Write these parts:

- `RateLimiter(window, limit)` has the method `allow(user_id, timestamp)`, which returns `True` when the request is accepted and `False` when it is denied.
- `RateLimiter.check(user_id, timestamp)` makes the same decision and returns a `RateLimitResult` with three fields. `allowed` is the decision. `remaining` is the number of further requests that this user could still get accepted at the same timestamp. `retry_after` is 0 for an accepted request. For a denied request it is the smallest wait after which a request would be accepted if the user sends nothing in between, and it is `None` when no wait helps.
- `decide_requests(window, limit, requests)` takes a list of `[timestamp, user_id]` pairs and returns the list of decisions.
- `solve_json(text)` takes a JSON object with the keys `window`, `limit` and `requests`, and returns the decisions as a JSON array of booleans.

One call to `check` or `allow` counts as one request. Be ready to discuss how memory grows and how old state goes away.

## Examples

This example comes from the source:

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

The source page added these sizes itself, because the reported prompt gave none:

- $1 \le$ `window` $\le 10^9$
- $0 \le$ `limit` $\le 100000$
- $0 \le$ number of requests $\le 200000$
- $0 \le$ `timestamp` $\le 10^{18}$, and timestamps are integers that never decrease across the whole input
- User ids are nonempty strings.
- A call must not read through a user's whole history.

## Variants

The question page lists several other limiting rules and asks you to compare them. Each class below has the same `check` and `allow` methods as `RateLimiter`, unless the text says otherwise.

1. **Aligned windows:** `CalendarRateLimiter(window, limit)` splits time into the blocks `[0, window)`, `[window, 2*window)` and so on. A user gets at most `limit` accepted requests in each block.
2. **Weighted estimate:** `EstimatingRateLimiter(window, limit)` uses the same blocks and keeps only two counts per user. With $e$ time units elapsed in the current block, the estimate is `previous * (window - e) / window + current`. It accepts a request when the estimate plus one is at most `limit`.
3. **Set burst with steady refill:** `BurstRateLimiter(capacity, interval)` gives each user `capacity` credits at the start. Credit returns continuously at one unit per `interval`, and never exceeds `capacity`. An accepted request spends one full unit.
4. **The same rule with less state:** `CompactBurstRateLimiter(capacity, interval)` makes exactly the decisions of variant 3 and stores one integer per user.
5. **Smooth output:** `PacedScheduler(interval, max_wait)` protects a sensitive service downstream. Its method `schedule(user_id, timestamp)` returns the time at which the request should start. Two starts for one user are at least `interval` apart. It returns `None` when the request would wait longer than `max_wait`.
6. **Single-node class design:** `RequestGate(make_limiter, clock)` serves many threads and accepts any of the limiters above. `make_limiter` builds one new limiter, and `clock` returns the current integer time. Its `check(user_id)` and `allow(user_id)` methods take no timestamp.
7. **Several gateways:** The same user can reach different machines. This variant is a discussion with no required Python.

## Follow-ups

1. The new-grad hiring manager round asks what could replace the container that you chose for the timestamps. You are expected to settle the missing requirements first. `ReplacementRateLimiter(window, limit)` holds one answer, and it needs only `allow`.
2. How does memory grow, and how does the state of idle users expire? Add `forget_idle(now)` and `tracked_users()` to `RateLimiter`. The first removes every user with no accepted request in the window that ends at `now` and returns how many it removed. The second returns how many users have stored state. Then write `SelfCleaningRateLimiter(window, limit)`, which needs no separate cleanup call.
3. How do you make the limiting rule pluggable?
4. How do you make the component safe for many threads?
5. What happens when a node crashes, and would you keep the state in memory or in a shared store such as Redis?
6. How do you share the state across many gateways, and what goes wrong with separate read and write calls?
7. The gateways' clocks disagree. What do you do?
8. The shared store is down. Do you accept or deny requests?
9. Compare the limiting rules by accuracy, memory, latency and burst behavior. Which is your default, and when would you switch?

## Assumptions

The reports leave these points open. The first five follow the source page's own assumptions, and the rest are my choices.

- **Boundary:** At time $t$ the accepted requests in $(t - window, t]$ count. A request accepted at time $s$ stops counting at exactly $s + window$.
- **Meaning of any window:** Windows are half-open intervals. A closed interval such as $[0, 10]$ can hold three accepted requests in the source example, and that is correct under this rule.
- **Denied requests:** A denied request uses no quota.
- **Equal timestamps:** They are handled in input order, and each accepted one counts.
- **Order of time:** Timestamps never decrease across all users of one limiter. An earlier timestamp raises `ValueError`.
- **Scope of the first version:** It runs in one process and one thread. `RequestGate` handles threads.
- **Invalid input:** A `window`, `capacity` or `interval` below 1 raises `ValueError`. So does a negative `limit`, `max_wait` or timestamp, a number that is not an integer (booleans included), and a user id that is empty or not a string. An invalid call changes no state.
- **Zero limit:** Every request is denied, and `retry_after` is `None`.
- **Upper size limits:** The code does not enforce them.
- **Retry time:** `retry_after` uses the same unit as the timestamps.
- **Refill boundary:** In variant 3, credit that reaches exactly one unit is enough for a request.
- **Pacing boundary:** In variant 5, a wait of exactly `max_wait` is accepted.
- **Request-admission report:** One report only says that a server decides whether to allow the current request. I read it as this problem, and the report does not confirm that.
