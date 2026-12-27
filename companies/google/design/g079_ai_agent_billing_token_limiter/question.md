# g079: AI agent billing-token rate limiter (distributed token bucket)

**Metadata:** kind system-design, topic ML system design, roles SWE, level L5, round Onsite 2 system design, reported Aug 2026 (interview window Jul to Sep 2026), mentions 1

**Source:** a reported Google interview (Aug 2026). The candidate passed the L5 loop.

## Problem

AI agents call large language models on behalf of customers, and every call burns billable LLM tokens. You must design a distributed rate limiter that controls token spend. Counting requests is not enough, because one request can cost 200 tokens and the next can cost 50,000.

The core idea is a token bucket where each request has its own cost. A simple request takes a few tokens from the bucket and a complex request takes many. The bucket refills at a fixed rate. When the bucket cannot cover a request, the system either rejects it or delays it until enough tokens return.

The system must meet these requirements:

1. Rules apply along four dimensions: the tenant (customer org), the user or API key, the AI agent, and the model.
2. Each rule holds a `capacity` (the largest burst), a `refillRate` in tokens per second, and an optional daily token quota. Each rule also has a priority, and the system needs a policy for combining several matching rules.
3. Before the model call, the system can estimate the input tokens and knows the caller's maximum output tokens. The true output count is known only after the call finishes.
4. Tokens are reserved before the call and settled against actual usage afterward.
5. The quota must not be oversold, even with many limiter instances running at once.

The interviewer asks you to cover:

- The APIs, the core data model and the decision flow.
- How the token bucket supports token-based charging and bursts.
- How reservation and settlement work.
- How to keep counts correct across instances.
- What Redis, the database, caches and message queues each do.
- How to handle a Redis outage, a model-call timeout, a duplicate completion callback, and a reservation that never settles.
- High throughput, low latency, dynamic configuration, monitoring, alerting and auditing.

## Examples (data)

The report gave no numbers, so these examples are illustrative practice data.

Example 1, a single bucket. A user rule has capacity 10,000 tokens and refillRate 100 tokens per second. The bucket starts full.

| Time (s) | Event | Estimate (in + max out) | Bucket before | Decision | Bucket after |
|---|---|---|---|---|---|
| 0 | Request A | 1,500 + 4,000 = 5,500 | 10,000 | allow, reserve 5,500 | 4,500 |
| 1 | Request B | 3,000 + 4,000 = 7,000 | 4,600 | reject or queue | 4,600 |
| 2 | A finishes, actual 1,500 + 900 = 2,400 | refund 3,100 | 4,700 | settle | 7,800 |
| 3 | Request B retried | 7,000 | 7,900 | allow, reserve 7,000 | 900 |

Example 2, rule combination. A request from key K, agent "support-bot", tenant T, model "large" matches four rules.

| Dimension | Available now | Daily remaining |
|---|---|---|
| tenant T | 2,000,000 | 40,000,000 |
| key K | 8,000 | none set |
| agent support-bot | 50,000 | 1,000,000 |
| model large (for T) | 300,000 | none set |

A request estimated at 9,000 tokens fails on key K, so it is rejected even though the other three buckets have room. No bucket is debited.

## Variants

- **Basic variant:** a single-node token bucket where each request has a variable cost. Requests are rejected or delayed when tokens run short.
- **Practice variant:** the full distributed design with four dimensions, daily quotas, reservation and settlement, and failure handling.
- **Related entries:** g078 focuses on limiting streaming output tokens as they are produced. g080 covers a distributed request limiter plus quota limiter at staff level.

## Follow-ups

1. How does the token bucket express both token-based charging and bursts?
2. How do you reserve before execution and settle afterward with actual usage?
3. How do you prevent overselling across many limiter instances?
4. What are the roles of Redis, the database, local caches and message queues?
5. What happens when Redis is down?
6. What happens when the model call times out?
7. How do you handle duplicate completion callbacks?
8. How do you clean up reservations that never settle?
9. How do you reach high throughput and low latency?
10. How do you change rules at runtime without a deploy?
11. What do you monitor, alert on and audit?
12. How do you combine rules across dimensions, and what does rule priority mean?

## Assumptions

**Assumptions:**

- The limiter sits in an API gateway in front of the model-serving fleet. Agents never call models directly.
- Peak load is 100,000 model calls per second across all tenants, with about 50,000 tenants and 5 million API keys.
- The limiter decision budget is 5 ms at p99, because a model call itself takes 1 to 30 seconds.
- The combination policy is "all matching rules must pass" (strictest wins). Priority decides which rule applies when two rules match the same dimension, such as a key-specific rule and a tenant-wide default for keys.
- The reservation amount is the estimated input tokens plus the requested max output tokens. If the caller gives no max, the model's default max is used.
- Output can never exceed the reserved max output tokens, because the provider enforces that cap. Overshoot past a daily quota can therefore come only from input-estimate error. Each in-flight request adds at most its own input-estimate error, so the bound is the sum of those errors over all in-flight requests. Counting input tokens with the model's tokenizer at the gateway makes that error close to zero.
- Rejection returns HTTP 429 with a retry-after hint. Delay is optional and offered only to batch-priority traffic through a bounded wait queue.
- Daily quotas reset at midnight in the tenant's billing time zone.
- Billing itself happens in a separate system that consumes settled usage events. The limiter is not the invoice of record, but its ledger must reconcile with billing.
- A short window of fail-open during a Redis outage is acceptable for paid tenants, bounded by local per-instance limits. Free-tier traffic fails closed.
