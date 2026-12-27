# c040: Route applications to exchanges and alert on overload

**Metadata:** kind coding | topic two pointers and sliding window | roles SWE | level intern | round onsite round 3, 60 minutes | reported month not stated | mentions 1

**Source:** a reported Citadel interview (month not stated). Only a short summary was available. It names the routing system, the alert on too many subscriptions in a time window, and the distributed follow-up. It gives no interface, no examples and no limits, so those parts were written for this bank.

## Problem

Build a small model of a routing system. Applications sign up for exchanges, and the router remembers who is subscribed to what. The router must also warn the operators when a single exchange gains too many subscriptions within a time window.

Write a class `ExchangeRouter(limit, window)` with these methods:

- `subscribe(app, exchange, time)` adds a subscription. It returns an `Alert(exchange, time, count)` when this call raises one, and `None` otherwise.
- `unsubscribe(app, exchange, time)` ends a subscription. It returns `True` when the pair was subscribed, and `False` otherwise.
- `apps_of(exchange)` returns the subscribed applications in sorted order.
- `exchanges_of(app)` returns the exchanges of one application in sorted order.
- `recent_count(exchange, time)` returns how many new subscriptions the exchange gained in the window that ends at `time`.

The window at time `t` covers every time `s` with `t - window < s <= t`. An alert is raised when a new subscription moves the count from at most `limit` to above `limit`. Further subscriptions stay quiet until the count has come back down to `limit` or less.

The reported task leaves the alert rule open. In a real round, propose a rule and defend it before you write code.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:** Here `limit = 2` and `window = 10`.

| Call | Count after the call | Result |
|---|---|---|
| `subscribe("A", "NYSE", 1)` | 1 | `None` |
| `subscribe("B", "NYSE", 3)` | 2 | `None` |
| `subscribe("C", "NYSE", 5)` | 3 | `Alert("NYSE", 5, 3)` |
| `subscribe("D", "NYSE", 6)` | 4 | `None`, because the count was already above the limit |
| `subscribe("A", "NASDAQ", 6)` | 1 on NASDAQ | `None` |
| `subscribe("E", "NYSE", 15)` | 2 | `None`, because the entry from time 5 has just left |
| `subscribe("F", "NYSE", 16)` | 2 | `None` |
| `subscribe("G", "NYSE", 17)` | 3 | `Alert("NYSE", 17, 3)` |

At the end, `apps_of("NYSE")` is `["A", "B", "C", "D", "E", "F", "G"]`, and `exchanges_of("A")` is `["NASDAQ", "NYSE"]`.

**Example 2:** Here `limit = 1` and `window = 10`.

| Call | Result |
|---|---|
| `subscribe("A", "X", 1)` | `None` |
| `subscribe("A", "X", 2)` | `None`, because the pair is already subscribed and nothing is counted |
| `unsubscribe("A", "X", 3)` | `True` |
| `subscribe("A", "X", 4)` | `Alert("X", 4, 2)`, because the sign-up at time 1 still counts |

## Constraints

The source states no limits. These limits were chosen for this bank:

- There are up to 200,000 calls, and any number of applications and exchanges.
- Times are integers of at least 0, and they never decrease from one timed call to the next.
- `limit >= 1` and `window >= 1`.
- Rescanning the full history on every call should be your baseline, and you should beat it.

## Variants

The source shows no variants. All of these were added for this bank.

1. **Only live subscriptions count:** With `live_only=True`, an unsubscribe also removes that subscription from the window count. In example 2, the last call then returns `None`, and the count is 1.
2. **Alerts with a cooldown:** With an integer `cooldown`, any new subscription that leaves the count above `limit` raises an alert, unless the same exchange had one less than `cooldown` ago. With `limit = 1`, `window = 100` and `cooldown = 10`, sign-ups by five applications at times 0, 1, 5, 10 and 11 raise alerts at times 1 and 11. The counts in those alerts are 2 and 5.
3. **Alerts with little memory:** Write a class `BurstDetector(limit, window)` for one exchange. Its method `record(time)` returns `True` exactly when the base rule would raise an alert. Its memory must depend on `limit` only, even when millions of arrivals fall inside the window. With `limit = 2` and `window = 10`, the times 1, 3, 5, 6, 15, 16 and 17 give `False, False, True, False, False, False, True`.

## Follow-ups

The first one comes from the source. The others were added for this bank.

1. How would you turn this into a distributed control plane?
2. One exchange is so popular that a single machine cannot take its subscriptions. How do you still raise a correct alert?
3. How would you make the class safe for many threads?
4. What changes when events arrive late or out of order?
5. Should the router reject subscriptions when an exchange is overloaded?
6. How would you choose `limit` and `window`, and how would you stop repeated alerts from annoying the operators?

## Assumptions

- **What is counted:** The source does not say whether an unsubscribe lowers the count. The base problem measures the rate of new sign-ups, so an unsubscribe does not lower it. Variant 1 holds the other reading.
- **Meaning of too many:** The count must be strictly greater than `limit`. A count equal to `limit` is fine.
- **Window edges:** An entry from time `s` counts up to time `s + window - 1` and is gone at `s + window`. Several events at the same time all count.
- **Repeated alerts:** The source gives no rule. The base problem raises one alert per crossing. Old entries are removed before the new one is added. If an entry expires at the moment a new one arrives, the count can therefore dip to `limit` and cross again.
- **Falling count:** Only `subscribe` raises alerts. Expiry and unsubscribe can end an overload, but they do not report anything.
- **Duplicates:** Subscribing a pair that is already subscribed does nothing and returns `None`. A new sign-up after an unsubscribe counts as a new subscription.
- **Lifetime:** A subscription stays active until it is ended, even after it has left the window.
- **Cooldown edges:** An alert may repeat when exactly `cooldown` has passed. With `cooldown = 0`, every subscription that leaves the count above `limit` raises an alert.
- **Clock:** All exchanges share one clock. `subscribe`, `unsubscribe` and `recent_count` all move it, including calls that change nothing else.
- **Unknown names:** An exchange exists from its first subscription. Queries for an unknown name return an empty list, 0 or `False`.
- **Bad arguments:** Names must be non-empty strings. Numbers must be integers in their range, and `True` and `False` do not count as integers. Other input raises `ValueError` and changes nothing, and so does a time that goes backwards.
