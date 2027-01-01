# q002: Rate limiter over a moving time window, then limits per user and per experience

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE, MLE and Infra Engineer | **Level:** untagged | **Round:** phone screen, online assessment or onsite coding, 45 minutes | **Reported:** Jul and Oct 2026 (last asked 28 Oct 2026) | **Mentions:** 12 (2 from May to Oct 2026 and 10 in the six months before) | **Difficulty:** medium

**Source:** a reported Roblox interview (Oct 2026). A full question page was available. The listing card and the trend guide gave only short summaries.

## Problem

A service receives requests at known times. For each request, in order, decide whether to accept it or deny it. The decision must be made before you look at later requests. The round has two parts, and you should finish both in 45 minutes.

**Part 1:** Write this function.

```python
def rate_limiter(
    requestTimestamps: List[int], windowLength: int, maxRequests: int
) -> List[bool]
```

- The timestamps are sorted in ascending order.
- The result holds one value per request. It is `True` for an accepted request and `False` for a denied one.
- A request at time `t` is accepted only when fewer than `maxRequests` already accepted requests lie in the window `(t - windowLength, t]`.
- A request that is exactly `windowLength` old is outside the window.
- A denied request never uses capacity.

**Part 2:** Each request now also carries a user ID and the ID of the experience (the game) that it targets.

```python
def per_entity_rate_limiter(
    requestTimestamps: List[int],
    userIds: List[int],
    experienceIds: List[str],
    windowLength: int,
    maxRequests: int,
) -> List[bool]
```

- Position `i` of the three lists describes request `i`.
- Every user has its own window, and every experience has its own window. All of them use the same `windowLength` and `maxRequests`.
- A request is accepted only when its user and its experience both have room.
- An accepted request counts against both. A denied request counts against neither.

## Examples

All five examples in this block come from the source:

```text
rate_limiter([1,2,3,4,5,6], 3, 2)
  -> [True, True, False, True, True, False]

rate_limiter([1,4], 3, 1)       -> [True, True]
rate_limiter([1,2,3,4], 3, 2)   -> [True, True, False, True]

per_entity_rate_limiter([1,2,3,4,5], [1,1,2,1,2], ["A","A","A","A","B"], 3, 1)
  -> [True, False, False, True, True]

per_entity_rate_limiter([10,11], [1,2], ["game-1","game-1"], 10, 1)
  -> [True, False]
```

The first example works out as follows:

| Time | Accepted requests that still count | Decision |
|---|---|---|
| 1 | none | accept |
| 2 | 1 | accept |
| 3 | 1, 2 | deny |
| 4 | 2 | accept |
| 5 | 4 | accept |
| 6 | 4, 5 | deny |

In the fourth example, user 1 and experience A are both full at time 2, so that request is denied. At time 3, user 2 has room but experience A is still full, so that request is denied too. The request from time 1 no longer counts at time 4. At time 5, user 2 has no accepted request yet and experience B is new.

These examples are mine:

```text
rate_limiter([5,5,5], 1, 2)     -> [True, True, False]    equal times are handled in order
rate_limiter([1,2], 3, 0)       -> [False, False]         a cap of zero denies everything

per_entity_rate_limiter([1,2,3], [1,2,2], ["A","A","B"], 10, 1)
  -> [True, False, True]        the denial at time 2 leaves user 2 with full capacity
```

## Constraints

The source gives no size limits. These sizes are mine, for practice:

- $0 \le$ number of requests $\le 200000$
- $1 \le$ `windowLength` $\le 10^9$
- $0 \le$ `maxRequests` $\le 200000$
- Timestamps are integers in nondecreasing order.

## Variants

1. **More request fields (source):** Requests can also carry an IP address, a device ID or any other attribute. Each field is limited separately, and a request passes only when every field has room. Write `multi_field_rate_limiter(requestTimestamps, fieldsByName, windowLength, maxRequests)`. `fieldsByName` maps a field name such as `"user"`, `"experience"` or `"ip"` to a list with one value per request.
2. **A separate limit for each field (source):** Each field has its own pair of window length and cap. The source gives `{"user": (60, 100), "experience": (60, 500), "ip": (60, 50)}` as an example. Write `multi_field_rate_limiter_with_limits(requestTimestamps, fieldsByName, limitsByName)`. The function name is mine.
3. **Live stream (mine):** Requests arrive one at a time, forever. Write the class `StreamingRateLimiter(limitsByName)` with two methods. `allow(timestamp, valuesByName)` returns the decision for one request, with the same rule as variant 2. `tracked_entities()` returns how many (field, value) pairs have stored state. After each `allow` call, that number must include only pairs with an accepted request in the window that ends at the timestamp of that call.

## Follow-ups

The first three come from the source. The others are mine, and they are natural next questions for this problem.

1. Extend the single limit to separate limits per user and per experience.
2. Add more request fields without writing new code for each field.
3. Give each field its own limit.
4. How does memory grow when many users appear once and never return?
5. What should a denied caller be told about when to try again?
6. How do you make the decision safe when many threads call it?
7. How do you enforce the limits across many servers, when one popular experience receives a large share of all requests?
8. How does this differ from a hit counter that reports the number of hits in the last five minutes?

## Assumptions

- **Boundary:** The window is `(t - windowLength, t]`, as the source states. An accepted request at time `s` stops counting at exactly `s + windowLength`.
- **Equal timestamps:** They are handled in input order, and each accepted one counts for the next.
- **Meaning of per user and per experience:** The limits are two separate limits. They are not one limit on each (user, experience) pair. The pair version is a single field whose value is a tuple.
- **Same text in two fields:** User `"7"` and experience `"7"` never share a window.
- **Zero cap:** `maxRequests = 0` denies every request.
- **Zero-length window:** `windowLength` must be at least 1, and a smaller value raises `ValueError`.
- **Invalid numbers:** A negative cap, a timestamp that goes backward, and any number that is not an integer (booleans included) raise `ValueError`. Negative timestamps are allowed, because only differences matter.
- **Invalid shapes:** Lists of different lengths raise `ValueError`.
- **Field names:** In variants 2 and 3 the names in the limits and in the data must match exactly. A missing or extra name raises `ValueError`, so a field cannot go unlimited by accident.
- **No fields:** If there are no fields at all, no limit applies and every request is accepted.
- **Field values:** Any hashable value works. `None` is treated as an ordinary value, so all requests with `None` share one window. A value that is not hashable raises `TypeError`.
- **Failed calls:** In variant 3, a call that raises an error changes no state.
- **Mentions:** The trend guide counts 2 and 10 in two windows that do not overlap, so the total is 12.
