# t031: Network throttling for serving infrastructure

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Eng | level untagged | round not shown | reported month not shown | difficulty medium | mentions 1 (a single report, and the listing shows 0 related discussions)

**Tags shown:** rate limiting, throttling, scaling

**Source:** a reported Databricks interview (month not shown). Only a short listing summary was available. Everything beyond that summary is marked as a choice of this bank. The limiter core is reused from the microsoft bank (s103).

## Problem

A company runs a shared serving fleet. Outside customers call it, and so do the company's own teams. Design the system that decides how much traffic each caller may send and what happens when the total is too high.

The report names four areas that the design must cover:

1. **Per-user limits:** Each user has a limit of their own.
2. **Global limits:** The fleet as a whole also has a limit.
3. **Fairness:** One heavy user, or one group of users, must not take the capacity that others need.
4. **Overload protection:** The fleet must keep doing useful work when demand passes its capacity.

Internal and external users share the same system, so the design must also say how the two groups are treated.

Present the API, the data model and the main components. Trace one request through every check, and then go deep on the hard parts.

## Examples

The source gives no examples. The cases below were made for this bank, and they only fix the expected behavior.

| Case | Situation | Expected result |
|---|---|---|
| One user over the limit | A user with a limit of 50 units per second sends 80 per second for a long time. | About 50 per second pass. The rest get status 429 with a wait hint. |
| Everyone under the limit, fleet full | No user breaks a personal limit, but the total demand is above capacity. | The fleet limit applies, and the excess is shed by class and by fair share. |
| Internal batch surge | An internal backfill asks for ten times its usual rate. | External traffic keeps its normal latency. The backfill gets its own share plus idle capacity. |
| External surge | External demand passes its share while internal teams stay under theirs. | Internal calls under their share are not affected. |
| Large responses | A user sends few requests, but each response is 5 MB. | The user's byte limit applies, although the request count is low. |
| Limiter store down | The shared counter store stops answering. | Requests still flow under local limits, and the fleet stays protected. |

**Fair split as data:** The capacity is 100 units, and four users have equal weight.

| User | Demand | Fair share |
|---|---|---|
| A | 10 | 10 |
| B | 30 | 30 |
| C | 80 | 30 |
| D | 200 | 30 |

## Constraints

- The source gives no traffic numbers, no latency target and no round length. Ask for them, or state your own.
- The source does not say whether internal or external users come first. Ask.
- The source does not say how exact the global limit must be. Ask.
- The word "network" is not explained. Ask whether the limit counts requests, bytes or both.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-up questions. The practice questions below were written for this bank from the four reported areas.

1. Why are per-user limits not enough to protect the fleet?
2. Why can the global limit not be one counter in Redis?
3. How exact are your limits, and what is the worst overshoot?
4. Who wins when internal and external demand are both high?
5. How do you share capacity fairly inside one class?
6. A traffic spike is over in 200 ms. Which part of the design reacts in time?
7. How do you find the true capacity of the fleet when it changes?
8. How do retries make an overload worse, and how do you stop that?
9. What happens when the counter store, or the component that assigns shares, is down?
10. How do you charge for a request whose cost is unknown until it ends?
11. How do you stop an internal service from marking all its traffic as critical?
12. What changes if the fleet serves machine learning models on GPUs?
13. How do the limits work across regions?
14. How do you test this and roll out a new limit safely?

## Assumptions

- **Scope:** The system throttles application traffic at the serving gateway. Raw network floods belong to the edge network.
- **Meaning of network:** The design limits request cost, bytes and requests in flight. A request count alone would miss large responses.
- **Traffic:** Normal peak demand in one region is 200,000 requests per second. External users send 120,000 and internal users send 80,000. An overload can reach 600,000.
- **Fleet:** There are 40 gateways and 500 backends. Each backend runs 20 requests at once, and a request takes 40 ms on average.
- **Users:** 500,000 users are active at once. A user is an external account or an internal service.
- **Priority:** Each class has a guaranteed share. External interactive traffic has the largest one. Unused share can be borrowed.
- **Classes:** There are four classes: control, external interactive, internal interactive and batch.
- **Accuracy:** Small overshoot of a user limit is acceptable if its bound is known. The fleet limit may drift for about a second, because backends enforce a hard local limit.
- **Reject or queue:** Requests are rejected quickly. Only very short queues exist at the backends. Large response streams are slowed down.
- **Latency:** The checks add about 1 ms at the median and less than 5 ms at p99.
- **Limiter outage:** User limits fail open to local limits. The fleet limit and the backend limits do not depend on the shared store.
- **Billing:** Paid quotas use a separate durable ledger.
- **Regions:** Capacity limits are regional, because each region has its own backends.
