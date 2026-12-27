# p065: Distributed rate limiter with atomic updates

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng (storage infrastructure) | **Level:** ICT4 in the report, untagged on the question page | **Round:** phone screen and onsite system design, 45 minutes | **Difficulty:** medium | **Reported frequency:** low | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Aug 2026).

## Problem

A public API runs on many servers behind a load balancer. Some callers send far more traffic than they should. Design the component that decides, for every request, whether the caller is still within its limit.

The limiter has four jobs.

1. It identifies the caller by user, IP address, API key or service identity.
2. It applies limits that operators can configure per endpoint or per customer tier.
3. It gives consistent decisions across the fleet, so a caller gains nothing by reaching a different server.
4. It returns allow or deny, plus enough information for the caller to know what to do next.

The reported screen fixed the algorithm as a token bucket. Each key owns a bucket with a maximum `capacity`. Tokens return at a constant `refill_rate` and never exceed the capacity. A request spends one token, and a request that finds too few tokens is rejected.

The interviewer cared about implementation detail. Expect to explain how the bucket is read and updated atomically, down to the contents of a Redis Lua script.

## Examples

The reports give no worked example. The trace below was constructed for this bank. It uses `capacity = 3`, `refill_rate = 2` tokens per second and a cost of 1, and the bucket starts full.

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

**Race to prevent (constructed):** One token is left. Servers A and B both read `tokens = 1`, both decide to allow, and both write `tokens = 0`. Two requests pass on one token.

## Constraints

- The limiter must work across the whole fleet. A counter inside one process is not enough.
- The check runs on the request path, so it must add very little latency.
- The limiter must stay highly available, and its shared store must not become the bottleneck.
- The reports give no traffic numbers. Ask for them, or state your own.

## Variants

- **Question page:** The algorithm is open. You choose among token bucket, fixed window and sliding window, and you defend the choice.
- **Storage team screen (Aug 2026):** The algorithm is a token bucket. The candidate remembered two main points: storing and atomically updating tokens across servers, and keeping latency low and availability high.
- **Preparation tip (Sep 2026):** A candidate for an ASE role told others to prepare this topic for system design. The interviewer in that loop skipped the prepared outline and dug into single points. The tip does not confirm that this question was asked there, so it adds no mention.

## Follow-ups

1. Compare fixed window, sliding log, sliding counter and token bucket in under two minutes.
2. Where does the check run: in process, in a sidecar, at the gateway or in its own service?
3. How do you compute the refill without a background job?
4. How do you make the read, the decision and the write one atomic step across servers?
5. How do you keep the central store from limiting latency or throughput?
6. What happens when Redis is down? Do requests pass (fail open) or stop (fail closed)?
7. How do you shard, and what do you do when one key dominates the traffic?
8. What happens when server clocks disagree?
9. How do you roll out a limit change, and how do you undo a bad one?
10. How do limits work across regions, and what if one region is partly down?
11. What do you monitor?
12. How do you stop clients from getting around the limit?
13. How much precision does the product need?

## Assumptions

- **Traffic:** The peak is 1 million API requests per second across 200 gateway instances. This is a practice figure.
- **Keys:** 10 million callers are active at once, and each request is checked against 2 buckets on average.
- **Latency:** The check should add about 1 ms at the median and less than 5 ms at p99 within a region.
- **Algorithm:** We use a token bucket, because the reported screen named it and it allows short bursts.
- **Reject or delay:** The limiter rejects. It does not queue requests, although the question page allows throttling.
- **Cost:** A request costs one token by default. The interface accepts a larger cost for expensive endpoints.
- **Precision:** A small and bounded overshoot is acceptable for traffic protection. Billing quotas are a separate system with a durable ledger.
- **Outage policy:** Each rule names its own policy. The default is to fail open with a conservative local limit. Security and paid endpoints fail closed.
- **Regions:** There are three regions. Limits are regional by default, and a rule can ask for a strict global limit.
- **Identity:** Authentication happens before the per-user check, so the user and API key are trusted. The IP check runs before authentication.
