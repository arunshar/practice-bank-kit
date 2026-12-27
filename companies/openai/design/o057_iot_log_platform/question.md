# o057: IoT log collection and reporting platform

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** phone screen system design | **Reported month:** Sep 2026 | **Mentions:** 1, which is also its Aug to Oct 2026 trend count | **Frequency label:** single report | **Difficulty:** untagged

**Source:** a reported OpenAI interview (Sep 2026)

## Problem

A very large fleet of devices records logs all the time. A device keeps recording when it has no network, and it sends what it saved once the network returns. Design the platform that collects these logs and reports on them.

The platform has four jobs:

1. **Receive logs:** Devices upload in batches. The platform must accept each upload reliably and keep the logs.
2. **Ask for logs:** The platform can tell chosen devices to start recording certain types of log.
3. **Report metrics:** For each log type, the platform shows the number of successes, the number of failures, the success rate and the failure rate.
4. **Correct old reports:** Some logs arrive long after the event. A report that was already produced must change when they arrive.

Your design should answer these questions:

- How does a device buffer, batch and upload its logs so that a retry never counts twice?
- How does the backend handle many uploads at once, absorb a burst and keep the raw logs durably?
- How does a collection request reach a device, even one that is offline when the request is made?
- How are live and historical metrics computed for each log type?
- What happens with events that are repeated, out of order or late?
- What do you trade between reliability, query latency, storage cost and metrics that settle only after a delay?

## Examples

The report gives no worked example. It gives only the minimum fields of a log:

| Field | Meaning |
|---|---|
| `device_id` | the device that recorded the log |
| `log_type` | the category used to group the metrics |
| `event_time` | when the event happened on the device |
| `status` | the outcome, such as success or failure |
| payload | the body of the log |

The small case below was written for this bank, and it is useful for checking a design aloud.

| Step | What happens | Correct report for `door_open`, 10:00 to 11:00 |
|---|---|---|
| 1 | Device A uploads 3 successes and 1 failure | 3 successes, 1 failure, 75% success |
| 2 | The reply to A is lost, so A sends the same batch again | unchanged |
| 3 | Device B returns at 16:00 with 4 failures from 10:30 | 3 successes, 5 failures, 37.5% success |

## Constraints

- Devices move between online and offline, and many can return at the same moment.
- Logs can be very late, repeated or out of order.
- The prompt gives no numbers. You may choose the device count, log volume, retention, query latency and accepted lateness.
- The candidate said there was no written prompt, so expect to collect the requirements by asking.

## Variants

No variant of this question was reported. A reader asked whether it was the same as the device power control question (o046). The candidate had not seen that one, and said that power control hardly came up. The interviewer cared about sending requests to devices and receiving their logs.

## Follow-ups

The candidate remembered three follow-ups:

1. A huge number of devices loses power for a while. The power returns and they all come online and send signals together. How does the platform cope?
2. Walk through a request to some devices, from the moment it is sent until the matching logs arrive. How does each retry work?
3. How are late logs handled?

**Round context:** The same phone screen had a two-part key-value store coding round (see o012). The candidate was rejected and thought that this unfamiliar design round went badly.

## Assumptions

- **Fleet size:** The fleet has 10 million devices, and about 80% are online at any moment.
- **Log volume:** Each device writes 1,000 logs a day, and a log is about 500 bytes before compression.
- **Upload rhythm:** An online device uploads every 5 minutes, or sooner when a batch reaches 100 KB.
- **Freshness:** A log shows up in the metrics within 1 minute of its arrival at the platform.
- **Query latency:** A dashboard query returns within 500 ms at p95.
- **Retention:** Raw logs stay for 1 year, minute metrics for 30 days and hourly metrics for 2 years.
- **Lateness:** Logs up to 7 days late update metrics as they arrive. Logs from 7 to 90 days late are added by an hourly job. Older logs are stored and counted as too late.
- **Delivery promise:** Upload is at least once. Each stored log counts once in the metrics.
- **Accepted loss:** A device can lose logs when its disk fills or when power fails before a write reaches the disk. It must report the disk-full losses.
- **Status values:** Only success and failure enter the rates. Any other status is counted separately.
- **Meaning of a collection request:** The device starts recording after it receives the request. Fetching logs that are already in the buffer is an extension.
- **Tenants:** The platform serves several tenants, and a tenant sees only its own devices.
- **Out of scope:** Power control, firmware updates and full-text search over payloads are left out.
