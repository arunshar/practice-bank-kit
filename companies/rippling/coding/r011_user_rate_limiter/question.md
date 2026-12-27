# r011: Rate limiter with a separate limit for each user

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer (Senior Full Stack) | **Level:** senior | **Round:** onsite AI coding round | **Reported:** Jun 2026 (the source dates the interview itself to Jan to Mar 2026) | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Rippling interview (Jun 2026). The candidate reported only the topic, which was rate limiting. The detailed rules, the input format, the sizes and the example come from a question card in the same source, and nobody confirmed that the interviewer used them. The trend guide adds only the keywords "rate limiting" and "time window".

**Round notes:** The candidate set up an editor and tools before the round. The interviewer allowed AI tools and did not say what the round would grade. The candidate finished very quickly, the remaining time became loose questions, and a rejection came the next day. The candidate's advice is to slow down and to discuss why the code looks the way it does and what it trades away. The source names two related practice problems, Logger Rate Limiter and Design Hit Counter.

## Problem

A service receives a stream of requests, and each request has a timestamp in seconds and the id of the user who sent it. Decide for each request whether the service lets it through. Every user has a separate quota.

Two settings apply to all users. `limit` is the largest number of requests that one user may get through in one window. `window` is the length of that window in seconds.

Use these rules for a request from user `u` at time `t`:

- Count the earlier requests of `u` that were allowed and that have a timestamp in `[t - window + 1, t]`.
- If the count is below `limit`, allow the request and remember its timestamp.
- Otherwise reject the request and do not remember it.
- Requests of other users have no effect on `u`.

The requests arrive with timestamps that never decrease.

The input text starts with the line `limit window q`. Each of the next `q` lines is `timestamp user_id`. The output has one line per request, which is `true` for an allowed request and `false` for a rejected one.

Write these parts. The names are mine, because the source gives only the input and output text.

- `solve_text(text)` takes the whole input text and returns the output text.
- `decide_requests(limit, window, requests)` takes a list of `[timestamp, user_id]` pairs and returns a list of booleans.
- `RateLimiter(limit, window)` handles one request at a time. Its method `allow(user_id, timestamp)` returns `True` or `False`.
- `RateLimiter.check(user_id, timestamp)` makes the same decision and returns a `RateLimitResult` with three fields. `allowed` is the decision. `remaining` is the number of further requests that this user could still get allowed at the same timestamp. `retry_after` is 0 for an allowed request. For a rejected request it is the smallest wait after which a request would be allowed if the user sends nothing in between, and it is `None` when no wait helps.

One call to `allow` or `check` counts as one request.

## Examples

This example comes from the source:

```text
input:
2 10 5
1 u1
2 u1
3 u1
11 u1
12 u1

output:
true
true
false
true
true
```

At time 3 the user already has two allowed requests, so the request is rejected. At time 11 the counted range is 2 to 11, so the request from time 1 no longer counts. At time 12 the range is 3 to 12, and only the request from time 11 is in it.

These examples are mine:

```text
limit 1, window 10, requests [[0,"a"],[0,"b"],[0,"a"],[10,"a"]]
output: [true,true,false,true]        each user has a separate quota

limit 1, window 10, requests [[0,"u"],[5,"u"],[10,"u"]]
output: [true,false,true]             the rejected request at 5 uses no quota

limit 2, window 10, check("u",0), check("u",1), check("u",9)
output: (True, 1, 0), (True, 0, 0), (False, 0, 1)
```

## Constraints

The sizes come from the source's question card:

- $1 \le$ `limit` $\le 10^5$
- $1 \le$ `window` $\le 10^9$
- $1 \le q \le 2 \cdot 10^5$
- $0 \le$ `timestamp` $\le 10^{18}$, and the timestamps never decrease across the whole input.
- `user_id` is a nonempty string of at most 64 characters.

## Variants

The source lists no variants. I added these because Rippling rounds are reported to reward extensible code. Each class has the same `allow` and `check` methods as `RateLimiter`, unless the text says otherwise.

1. **A different limit for some users:** `CustomLimitRateLimiter(default_limit, window, limits)` takes a map from user id to limit. A user who is not in the map gets `default_limit`.
2. **Aligned windows:** `CalendarRateLimiter(limit, window)` splits time into the blocks `[0, window)`, `[window, 2*window)` and so on. A user gets at most `limit` allowed requests in each block.
3. **Weighted estimate:** `EstimatingRateLimiter(limit, window)` uses the same blocks and keeps only two counts per user. With $e$ seconds elapsed in the current block, the estimate is `previous * (window - e) / window + current`. It allows a request when the estimate plus one is at most `limit`.
4. **Set burst with steady refill:** `BurstRateLimiter(capacity, interval)` gives each user `capacity` credits at the start. Credit returns continuously at one unit per `interval` seconds, and it never exceeds `capacity`. An allowed request spends one full unit.
5. **The same rule with less state:** `CompactBurstRateLimiter(capacity, interval)` makes exactly the decisions of variant 4 and stores one integer per user.
6. **Many threads in one process:** `RequestGate(make_limiter, clock)` accepts any of the limiters above. `make_limiter` builds one new limiter, and `clock` returns the current integer time. Its `check(user_id)` and `allow(user_id)` methods take no timestamp.

## Follow-ups

The candidate said that follow-up questions came but did not list them. These are the ones that I would prepare:

1. How does memory grow, and what happens to users who never come back? Add `forget_idle(now)` and `tracked_users()` to `RateLimiter`. The first removes every user with no allowed request in the window that ends at `now` and returns how many it removed. The second returns how many users have stored state. Then write `SelfCleaningRateLimiter(limit, window)`, which needs no separate cleanup call.
2. Could you replace the container that holds the timestamps? `ReplacementRateLimiter(limit, window)` holds one answer, and it needs only `allow`.
3. Your AI tool wrote this code. Why did it write it this way, and what does the algorithm trade away?
4. What changes if timestamps can arrive out of order?
5. How would you add a new limiting rule without changing the callers?
6. How do you make the component safe for many threads?
7. The service runs on many machines. Where does the state live, and what goes wrong with separate read and write calls?
8. The shared store is down. Do you allow or reject requests?
9. Which limiting rule is your default, and when would you switch?

## Assumptions

The rules above fix the boundary and the treatment of rejected requests. These points stay open, and the choices are mine:

- **Boundary in other words:** Times are integers, so `[t - window + 1, t]` equals $(t - window, t]$. A request allowed at time $s$ still counts at $s + window - 1$ and stops counting at $s + window$.
- **Equal timestamps:** They are handled in input order, and each allowed one counts.
- **Order of time:** A timestamp earlier than any previous one raises `ValueError`, even when the previous one belongs to another user.
- **Zero limit:** The source starts at 1. The code also accepts 0, rejects every request, and returns `None` for `retry_after`.
- **Invalid settings and calls:** A `window`, `capacity` or `interval` below 1 raises `ValueError`. So does a negative limit or timestamp, a number that is not an integer (booleans included), and a user id that is empty or not a string. An invalid call changes no state.
- **Input text:** Numbers use only the ten ASCII digits. The user id is the rest of the line after the first gap, without whitespace at its ends, so it may hold inner spaces. Blank lines at the end are ignored. Any other malformed line, or a wrong `q`, raises `ValueError`. A `q` of 0 gives an empty string.
- **Output text:** The returned text has no newline at its end.
- **User ids:** They are compared exactly, so upper case and lower case differ.
- **Upper size limits:** The code does not enforce them.
- **Custom limits:** The limiter copies the map when it is built. A limit of 0 in the map blocks that user.
- **Refill boundary:** In variant 4, credit that reaches exactly one unit is enough for a request.
- **Threads:** Only `RequestGate` is safe for many threads.
