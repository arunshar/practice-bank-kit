# l065: Error message counter

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** Senior | **Round:** onsite system design, the fourth of five rounds | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). The trends report counts the same question once.

**Coverage:** The report gives one line about this question and no further requirement. The trends report adds three keywords, which are counting, streaming and time window. Everything marked "standard form" below is a study assumption. The candidate reported failing this round and gave no reason.

## Problem

Design a system that counts error messages.

**Standard form (assumed):** Many services run on many hosts, and each host produces error messages all day. Build a system that collects these errors and groups the messages that describe the same error. The system must answer two questions for a recent time window:

1. How many times did a given error happen in the last minute, hour or day?
2. Which errors happened most often in that window, for one service or for the whole company?

Engineers use the answers on dashboards and during incidents, so the counts must stay fresh while errors arrive at a high rate.

## Examples

The report shows no example. The data below is illustrative and was made for this bank.

| Event time | Service | Message |
|---|---|---|
| 10:00:05 | payments | Timeout after 3000 ms for user 17 |
| 10:00:40 | payments | Timeout after 5000 ms for user 94 |
| 10:01:10 | payments | NullPointerException in ChargeHandler |
| 10:01:20 | feed | Timeout after 3000 ms for user 17 |
| 10:02:30 | payments | Timeout after 3000 ms for user 51 |

Every query below runs at 10:03:00. The window includes its start and excludes its end.

| Query | Answer |
|---|---|
| Count of the payments timeout, last 1 minute | 1 |
| Count of the payments timeout, last 5 minutes | 3 |
| Top 2 errors for payments, last 5 minutes | timeout 3, NullPointerException 1 |
| Total errors for all services, last 2 minutes | 3 |

The three payments timeouts count as one error, although their numbers differ. The feed timeout is a separate error because it comes from another service.

## Constraints

**Reported:** The report states no constraint.

**Standard form (assumed):**

- The fleet has 2,000 services on 50,000 hosts.
- Errors arrive at 200,000 per second on average and at 1,000,000 per second during a large incident.
- A new error appears in query results within 30 seconds at the 95th percentile.
- A dashboard query returns within 500 ms at the 95th percentile.
- Fine counts stay for 7 days, and hourly counts stay for 400 days.
- The counting path must never slow down or crash the service that reports the error.

## Variants

The report gives no variant. These are practice variants that keep the same core:

- **One process:** Build an in-memory counter with `record(error, time)` and `count(error, window)`. This version fits a coding round.
- **Approximate version:** Return only the most frequent errors, with bounded memory and a stated error bound.
- **Alerting version:** Notify the owner when an error is new or when its rate rises sharply.
- **General version:** Count any metric with any tags. See l057 (metrics_platform).

## Follow-ups

The report gives no follow-up. These are likely ones to practice:

1. How do you group messages that differ only in an ID or a number?
2. One bad deploy makes a single error dominate the traffic. What happens to that partition?
3. How do you avoid counting the same error twice after a retry or a restart?
4. What happens to an error that arrives ten minutes late?
5. How do you compute the top errors for a window of any length?
6. How does the design work across several data centers?
7. How do you see one full example of an error, with its stack trace?
8. How do you detect that the counter itself is broken?

## Assumptions

- **What counts as one error:** One error group is a service plus a fingerprint. The fingerprint comes from the exception type and the top stack frames, or from the message with its variable parts masked.
- **Who sends errors:** Services write errors through the standard logging library, and an agent on each host reads them.
- **Windows:** The windows slide. Counts use 10-second buckets for recent data, one-minute buckets for a week and one-hour buckets after that.
- **Time:** The event time on the host decides the bucket. Host clocks are synchronized to within one second.
- **Accuracy:** Counts are exact for every event that the agent accepts and that arrives within 5 minutes. Later events are added by an hourly repair job.
- **Dimensions:** Queries may filter by service, region and version. User ID is never a dimension.
- **Scale:** The numbers in the Constraints section are chosen for this entry. Confirm them with the interviewer.
- **Use:** The counts support dashboards and alerts. They are not used for billing.
- **Out of scope:** Full log search belongs to a separate system. This design keeps only a few samples per error.
