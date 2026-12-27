# s103: Rate limiter design at 100K requests per second

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, MLE | **Level:** untagged | **Round:** 60 minutes, and at least one report is a Hiring Event round | **Difficulty:** untagged | **Reported frequency:** medium | **Reported month:** untagged. The trend guide counts 5 reports in the period before May 2026 and none from May to October 2026 | **Mentions:** 5

**Source:** reported Microsoft interviews (month untagged). Only a short listing summary was available, so the details below the summary are marked as choices of this bank.

## Problem

Design a rate limiter. For every incoming request, it decides whether the caller is still within its limit.

The reports describe three shapes of the same question.

1. **Code only:** You write a working limiter in about 30 minutes.
2. **Design only:** You give a full system design of a limiter that serves many servers.
3. **Both in one round:** One Hiring Event asked for the code and the design in the same round.

In all of them, the scale discussion ends at 100,000 requests per second. The listing also tags the question with Redis, distributed systems and throttling.

This bank fills in the usual jobs of the limiter, because the summary does not list them.

1. It identifies the caller by user, API key or IP address.
2. It applies limits that operators can configure per endpoint or per customer tier.
3. It gives consistent decisions across the fleet, so a caller gains nothing by reaching a different server.
4. It returns allow or deny, and a denied caller learns how long to wait.

## Examples

The source gives no example. Both traces below were constructed for this bank.

**Sliding window:** The limit is 3 requests in any 10 seconds, over the window (t - 10, t].

| Time (s) | Allowed requests still in the window | Decision | Wait hint (s) |
|---|---|---|---|
| 0 | none | allow | 0 |
| 4 | 0 | allow | 0 |
| 6 | 0, 4 | allow | 0 |
| 9 | 0, 4, 6 | deny | 1 |
| 10 | 4, 6 | allow | 0 |
| 13 | 4, 6, 10 | deny | 1 |
| 14 | 6, 10 | allow | 0 |

**Token bucket:** The capacity is 3 tokens, the refill is 2 tokens per second, and the bucket starts full.

| Time (ms) | Tokens before | Decision | Tokens after | Wait hint (ms) |
|---|---|---|---|---|
| 0 | 3.0 | allow | 2.0 | 0 |
| 0 | 2.0 | allow | 1.0 | 0 |
| 0 | 1.0 | allow | 0.0 | 0 |
| 0 | 0.0 | deny | 0.0 | 500 |
| 200 | 0.4 | deny | 0.4 | 300 |
| 500 | 1.0 | allow | 0.0 | 0 |
| 1000 | 1.0 | allow | 0.0 | 0 |
| 5000 | 3.0 (capped) | allow | 2.0 | 0 |

**Race to prevent:** One token is left. Servers A and B both read `tokens = 1`, both decide to allow, and both write `tokens = 0`. Two requests pass on one token.

## Constraints

- The system must handle 100,000 requests per second. This is the only number in the reports.
- The code version has about 30 minutes, and the design round has 60 minutes.
- The source states no limit rule, no caller identity, no latency target and no policy for a limiter outage. Ask about each one.

## Variants

- **30-minute implementation:** Write the limiter for one process, make it safe for threads, and test it. The coding pool of this bank has a separate entry, s095, for the moving-window version.
- **Full system design:** Start from the shared state problem and scale to 100,000 requests per second.
- **Combined round:** Write the core first, then explain what breaks when many servers run it.

## Follow-ups

**Reported:**

1. How does the design handle 100,000 requests per second?

**Likely, added by this bank:**

2. Compare fixed window, sliding log, sliding counter and token bucket in under two minutes.
3. Where does the check run: in process, in a sidecar, at the gateway or in its own service?
4. How do you make the read, the decision and the write one atomic step across servers?
5. Can one Redis node carry the load? What limits it first?
6. What happens when Redis is down? Do requests pass (fail open) or stop (fail closed)?
7. What do you do when one key dominates the traffic?
8. What happens when server clocks disagree?
9. How do you roll out a limit change, and how do you undo a bad one?
10. How do limits work across regions?
11. How do you stop clients from getting around the limit?
12. What do you monitor and test?

## Assumptions

- **Traffic:** 100,000 requests per second is the peak for one region, spread over 20 gateway instances.
- **Keys:** 1 million callers are active at once, and each request is checked against 2 buckets.
- **Latency:** The check should add about 1 ms at the median and less than 5 ms at p99.
- **Identity:** The limiter uses the IP address before authentication, and the API key and account after it.
- **Algorithm:** The design uses a token bucket, because it needs two numbers per key and allows a chosen burst. The code answer also gives a sliding window, because the coding pool title names it.
- **Reject or delay:** The limiter rejects with status 429. It does not queue requests.
- **Precision:** A small and bounded overshoot is acceptable for traffic protection. Billing quotas belong to a separate durable ledger.
- **Outage policy:** Each rule names its own policy. The default is to fail open with a conservative local limit. Login and paid endpoints fail closed.
- **Regions:** Limits are regional by default, and a rule can ask for a strict global limit.
- **Form:** The limiter is a library in the gateway with a shared Redis cluster behind it.
