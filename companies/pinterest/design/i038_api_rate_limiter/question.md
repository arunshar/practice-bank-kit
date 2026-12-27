# i038: Design a distributed rate limiter per API key

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE and MLE | **Level:** untagged | **Round:** onsite system design, 60 minutes | **Difficulty:** medium | **Reported frequency:** low | **Reported month:** May and Jul 2026 | **Mentions:** 2

**Source:** reported Pinterest interviews (May and Jul 2026).

## Problem

Clients call a public API with an API key. The traffic enters through a gateway that is split across many hosts, and any host may receive any request. Each key has a quota, for example 1000 requests per minute.

Design the component that enforces this quota for the whole fleet. A key must not gain extra requests because its traffic lands on many hosts.

Your design should settle six points.

1. Choose the counting algorithm. A comparison of the token bucket with a sliding window is expected.
2. Decide where the counters live, either in one shared place or spread over the hosts. Be ready to discuss a version built on Redis.
3. Explain what happens when host clocks disagree.
4. Say how large a burst can get through.
5. Say what the limiter does when a part of it fails.
6. Define the reply to a rejected client, which is HTTP 429 with a `Retry-After` header.

## Examples

**Quota (reported):** One API key may make 1000 requests per minute across all gateway hosts.

**Lease budget (reported):** A budget of 1000 tokens is divided among four hosts. Show that the total stays within 1000 even when one host dies.

**Decision trace (constructed for this bank):** The limit is 1000 per clock minute, and each request costs 1. The key has already used 998 requests in this minute.

| Time in the minute | Host | Count before | Decision | Count after | `Retry-After` |
|---|---|---|---|---|---|
| 41.0 s | A | 998 | allow | 999 | none |
| 41.0 s | B | 999 | allow | 1000 | none |
| 41.2 s | C | 1000 | deny with 429 | 1000 | 19 (18.8 rounded up) |
| 60.0 s | C | 0 (new minute) | allow | 1 | none |

## Constraints

- The quota applies to the key across the fleet, so a counter inside one host is not enough.
- The gateway is sharded horizontally, and hosts can join, leave or crash at any time.
- The check sits on the request path, so it must be fast.
- The reports give no traffic, latency or availability figures. Ask for them, or state your own.

## Variants

- **Strict global limit:** The fleet must never admit more than the quota.
- **Approximate limit:** A small excess is acceptable in return for lower latency and better availability. You must state the largest possible excess.
- **Short prompt:** One listing gives only the title and the keywords rate limiting and Redis. You must then ask for the scope yourself.

## Follow-ups

1. Compare the token bucket with the sliding window counter in 90 seconds.
2. Write the atomic check-and-increment script for Redis, and explain its expiry.
3. One key becomes very hot. How do you keep its limit strict?
4. Someone suggests writing to a random one of N subkeys and adding them up later. Show with two concurrent requests why this is not strict.
5. Divide 1000 tokens among four hosts. Prove that the bound holds when a host fails.
6. What happens when Redis is down? Which requests pass, and who finds out?
7. If hosts keep local counters and sync them now and then, how many extra requests can pass?

## Assumptions

The first two items settle points that the reports leave open.

- **Strict or approximate:** The default is a strict limit per key. A policy flag can mark a key as approximate.
- **Outage behavior:** The default is to fail open with a small local share of the quota, so a Redis outage does not take the API down. A policy can mark a key to fail closed with 503. Such a key stays strict during an outage, and the default key does not.
- **Meaning of a minute:** The quota counts requests in each clock minute, measured by the clock of the Redis shard. The answer also gives a version for any 60 seconds in a row.
- **Traffic:** The peak is 500,000 requests per second over 100 gateway hosts, with 1 million active keys per minute. These are practice figures.
- **Latency:** The check should add about 1 ms at the median and stay under 5 ms at p99.
- **Cost:** Each request costs 1 by default, and an expensive endpoint may cost more.
- **Reject or queue:** The limiter rejects at once and never queues.
- **Identity:** The gateway validates the API key before the check, so a made-up key never creates a counter.
- **Region:** The design covers one region. The answer has a short note on several regions.
- **Billing:** A durable ledger handles billing. The limiter is not the source for invoices.
