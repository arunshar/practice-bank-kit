# x038: Rate limiter for an ads service

**Metadata:** kind system-design | topic ML system design | roles Software Engineer, Ads | level not stated | round not stated | reported Apr 2026 (trend guide) | mentions 1 | difficulty untagged

**Source:** a reported Netflix interview (Apr 2026). The guide gives a count of 3 to one joint row, which covers audience targeting (x037), a limiter (this entry) and click aggregation (x031). No full report describes the limiter. The answer is adapted from the limiter entries in the Apple bank (p065) and the Microsoft bank (s103).

## Problem

**Summary only:** The guide names a "limiter" for ads and gives no requirements. The statement below is the standard form of the problem, and this bank placed it in an ads setting.

An ads service runs on many servers. Advertiser tools, playback devices and internal services all call it, and some of them send far more traffic than they should. Design the component that decides, for every request, whether the caller is still within its limit for a time window.

The design must do the following:

1. **Client key:** Choose what identifies a caller, and explain why.
2. **Rules:** Let operators set the limits by caller type, endpoint or tier.
3. **Method:** Compare fixed window, sliding window and token bucket, and pick one.
4. **Correct counts:** Keep each counter right when many servers update it at the same moment.
5. **Low latency:** Add very little time to each request.
6. **Rejection:** Refuse the requests above the limit, and tell the caller what to do next.
7. **Outage:** Say what happens to traffic when the counter store is down.

## Examples

The source gives no example. Everything in this section was constructed for this bank.

**Token bucket trace:** An advertiser API key has a capacity of 3 tokens and a refill of 2 tokens per second. Each request costs 1 token, and the bucket starts full.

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

**Window edge problem:** A fixed window allows 100 requests per minute. A caller sends 100 at 0:59 and 100 more at 1:00. Both batches pass, so 200 requests arrive within about one second.

## Constraints

- The limiter must work across many servers. A counter inside one process is not enough.
- The check runs on the request path, so it must be fast.
- The guide's keywords for the joint row include Redis and Kafka. They cover three questions together, so they are a hint and not a requirement for this one.
- The source gives no traffic numbers, latency target or limit values. Ask for them, or state your own.

## Variants

- **Frequency cap reading:** The word "limiter" in the guide may refer to x029 (ads_frequency_cap). That question limits how often one member sees an ad, and it counts impressions. Ask the interviewer which one is meant.
- **Outbound limiter (practice):** The ads service calls outside bidders, and each bidder accepts only an agreed number of requests per second. Limit the calls that you send.
- **Live event break (practice):** Millions of viewers reach the same ad break in the same second. No single device breaks its limit, but the total is far above capacity.

## Follow-ups

The source lists no follow-up. This bank added all of these for practice.

1. Compare fixed window, sliding log, sliding counter and token bucket in under two minutes.
2. How does this limiter differ from an ads frequency cap?
3. What does a playback device receive when its ad request is refused?
4. Do you ever reject an impression or click event?
5. How do you make the read, the decision and the write one atomic step across servers?
6. What happens when Redis is down?
7. What do you do when one key carries most of the traffic?
8. What is Kafka for in this design, and could it do the counting?
9. How do you protect the service during a live event ad break?
10. How do you limit the calls that you send to an outside bidder?
11. How do you roll out a limit change, and how do you undo a bad one?
12. How do limits work across regions?
13. How do you stop callers from getting around the limit?
14. What do you monitor and test?

## Assumptions

- **Meaning:** The limiter controls request traffic. It is not the frequency cap, and I confirm that in the first minute.
- **Traffic:** The largest region peaks at 300,000 ad decision requests per second and 5,000 advertiser API requests per second, over 100 gateway instances. These are practice figures, and they are not Netflix numbers.
- **Keys:** 10 million devices are active at once in that region. Ad requests are limited by device and by calling service. Advertiser requests are limited by IP address, API key, account and endpoint.
- **Latency:** The check should add about 1 ms at the median and less than 5 ms at p99 within a region. The gateway gives up after 10 ms.
- **Algorithm:** The trace above uses a token bucket only to make one example concrete. You still have to compare the methods and defend your own choice.
- **Reject or delay:** The limiter rejects and does not queue. An API caller receives status 429. A playback device receives an empty ad break, so the show continues.
- **Event tracking:** Impression and click events are never dropped by this limiter, because billing depends on them.
- **Precision:** A small and bounded overshoot is acceptable. Campaign budgets and billing belong to a separate durable ledger.
- **Outage policy:** Each rule names its own policy. Ad decisions fail open with a local limit. Login and bulk upload endpoints fail closed.
- **Regions:** Limits are regional by default, and a rule can ask for a strict global limit.
