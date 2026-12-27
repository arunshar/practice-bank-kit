# g080: L6 staff system design loop (prompt set and round structure)

**Metadata:** kind system-design, topic ML system design, roles SWE / Infra Eng / EM, level L6, round onsite system design plus onsite deep dive (60 minutes each), reported Oct 2026, mentions 1

Source: a reported Google interview (Oct 2026).

## The problem

A staff-level onsite includes two system design rounds of 60 minutes each. One round leans toward infrastructure, and the other leans toward a product. The interviewer picks one open prompt from a known pool and expects the candidate to drive the whole session. The candidate should clarify, sketch the architecture, go deep on the hardest parts, cover failures, and describe how the system evolves.

The signal is staff-level judgment. The interviewer compares the answer against an L5 bar. An L6 answer does not need a novel architecture. It needs deeper decisions, a defense for every component, and attention to rollout and cross-team impact.

## Prompt pool

1. **Distributed rate limiter:** Build an internal rate-limiting service that handles at least 10^6 checks per second. It serves many tenants and runs in several regions.
2. **Quota limiter:** Build a quota system in the spirit of a cloud drive's usage quota. The candidate must first pin down which of three meanings applies. These are request throttling, a per-user resource quota, or enforcement of storage used. Then the candidate picks counters, windows, and reconciliation rules.
3. **Global notification system:** Deliver push, email, and SMS messages to at least 10^8 users in real time. The design must handle fan-out, retries, and deduplication.
4. **Anomaly detection system:** The domain is left open on purpose. The candidate must ask whether the system watches a metric stream, user behavior, or infrastructure alerts.
5. **Find-My-Device:** Locate a user's lost devices while meeting privacy, security, and efficiency requirements.
6. **Menu update system:** Push menu changes to every location of a global restaurant chain. Edge devices in stores may go offline, data syncs across regions, and menus change by time of day.
7. **Dictionary range query:** Store a set of words and answer range(a, b), which returns every word between a and b in lexicographic order. The discussion should compare a trie, a sorted index, and sharding.

## Examples as data

- Rate limiter scale target: at least 1,000,000 checks per second, several regions, many tenants.
- Notification scale target: at least 100,000,000 users across three channels (push, email, SMS).
- Range query example: words {"apple", "apply", "banana", "band", "cat"}. The call range("ap", "bane") returns ["apple", "apply", "banana", "band"]. The call range("c", "d") returns ["cat"].

## Round structure the interviewer expects

1. Requirements, about 10 minutes. Cover internal or external users, peak QPS, the latency SLO, precision and recall trade-offs, the region layout, consistency, and the security model.
2. High-level architecture, about 10 minutes. Sketch the gateway, service tier, storage, and async pipeline. Do not dive into one box too early.
3. Deep dive, about 25 minutes. Typical topics are hot keys, cache invalidation, sliding window versus token bucket, hierarchical limits, sharding, leader election, and write quorums.
4. Failures and trade-offs, about 10 minutes. Cover a region disconnect, a storage failure, an abusive tenant, and fail-open versus fail-closed.
5. Evolution, about 5 minutes. Describe the path from MVP to 10x to 100x, where the design must change, and how to roll it out.

## Variants

- **ML-focused L6 loop:** The loop has four virtual rounds. Two are ML system design rounds, and the hiring manager runs one of them. One round is coding and one is behavioral.
- **Compressed ML design round:** The first ML design round spent about 40 minutes on a deep dive into a past project. Only about 20 minutes remained for the design prompt, so the candidate needed a fast script of clarify, architecture, and one deep dive.
- **From-scratch coding round:** The coding round in the ML loop used a problem built during the interview, not a known LeetCode problem.
- **Infra versus product lean:** One design round leans toward infrastructure and the other toward a product. The record does not say which prompts go to which round.

## Follow-ups

1. Why is each box in the diagram needed, and what breaks if you remove it?
2. How would you choose between a sharded in-house cache and a managed Redis Cluster, given your consistency needs? How would you roll the change out?
3. Should the rate limiter fail open or fail closed when its storage or a region is unreachable?
4. How do you handle a hot key, such as one tenant sending most of the traffic?
5. Should you use a sliding window or a token bucket, and how do hierarchical limits work (global, tenant, user, endpoint)?
6. What changes when traffic grows 10x, and what changes at 100x?
7. How do you stop one abusive tenant from hurting everyone else?
8. For the open prompts (anomaly detection, Find-My-Device), what are your first three to five clarifying questions?
9. For the range query, when does a trie beat a sorted index, and how do you shard so that a range touches few shards?
10. Walk through a past project. Name one design decision, what was wrong with it, and what you would do today.
11. In the behavioral round of the same loop, describe a cross-team decision you influenced, an outage you owned, and a time you disagreed with a senior peer.

## Hints from the record

- The most common mistake is jumping into architecture before clarifying requirements.
- The candidate must defend why each box in the diagram is needed.
- An L5-style answer such as "use a sharded cache" hurts at L6. The L6 answer explains how to choose between a sharded cache and Redis Cluster for the stated consistency needs, and how to roll the change out.
- The open prompts (anomaly detection and Find-My-Device) put heavy weight on the first 10 minutes of clarification.
- The behavioral round in the same loop is the second-largest signal. It covers cross-team influence, the reasons behind technical decisions, owning outages, and disagreeing with senior peers.
- When a round opens with a long project deep dive, only about 20 minutes remain, so keep a fast script for clarify, architecture, and one deep dive.

## Preparation advice from the record

- Drill 6 to 8 prompts cold: rate limiter, notification, search, chat, payment, ride-sharing, file storage, and real-time analytics. Give each one 2 explicit trade-offs, 1 named failure case with its mitigation, and 1 evolution path.
- Build a capacity cheat sheet with budgets for 1M QPS, p99 latency for Redis, SQL, and Spanner, replication lag, and cost per TB.
- Practice an opener of 3 to 5 requirement questions.
- Read chapters 1 to 9 of "Designing Data-Intensive Applications".
- Write a one-page deep dive on a past project that names a design decision, what was wrong with it, and what you would do today.
- Rehearse a compressed 20-minute ML design that covers framing, data, model, serving, and metrics.

## Assumptions

- **Primary prompt for the worked answer:** The answer works prompt 1 (distributed rate limiter) in full, because it covers the most deep-dive topics. It gives a compressed script for each other prompt in the follow-ups.
- **Round length:** The real round is 60 minutes, but the worked answer is paced for 45 minutes of design plus 15 minutes of questions. That pacing also fits the compressed 20-minute case when cut down.
- **Rate limiter clients:** The callers are internal services at the API gateway layer. End users never call the limiter directly.
- **Rate limiter accuracy:** Limits may be exceeded by up to about 5 percent for a few hundred milliseconds across regions. Billing-grade quotas are out of scope for the limiter and belong to prompt 2.
- **Latency budget:** A limit check adds at most 1 ms at p50 and 5 ms at p99 to the request path.
- **Regions:** The system runs in three regions to start. Each region must keep working when cut off from the others.
- **Tenants:** There are about 10,000 tenants and about 10,000,000 distinct limit keys (tenant, user, endpoint combinations).
- **Quota prompt meaning:** When the interviewer does not choose, the candidate assumes storage-usage enforcement with strong consistency at the commit point, because it differs most from the rate limiter.
- **Anomaly prompt domain:** When the interviewer does not choose, the candidate assumes infrastructure metric streams (latency, error rate, saturation) across many services.
- **Find-My-Device:** Location reports are end-to-end encrypted, so the server stores only ciphertext it cannot read.
- **Range query size:** The dictionary holds up to about 10^9 words, with reads far more common than writes.
