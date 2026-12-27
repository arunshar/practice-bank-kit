# v004: Device health monitoring

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite system design | **Reported:** Oct 2026 (last asked 2026-10-20) | **Mentions:** 1 | **Frequency label:** High

**Source:** a reported Verkada interview (Oct 2026).

## Problem

A company runs a very large fleet of devices. Each device regularly sends a short message that says it is alive, called a heartbeat. Design the system that receives these messages and shows the health of the fleet in near real time.

1. There are 10 million devices, and each one normally sends a heartbeat once a minute.
2. A dashboard shows how many devices are healthy and how many are unhealthy. The counts must stay close to current.
3. A user can find which devices are unhealthy, by device ID.
4. Explain how you handle repeated heartbeats.
5. Explain how you check that a heartbeat comes from a registered device.
6. Keep the design simple and cheap.
7. Justify your storage choices, and say whether any two components hold the same state.
8. The data should be fresh at the level of minutes.

## Examples

The report gives no example inputs or outputs. These are the numbers it gives for the main form and the two sized variants.

| Form | Devices | Heartbeat interval | What the dashboard shows |
|---|---|---|---|
| Main | 10,000,000 | 60 s | healthy and unhealthy counts, unhealthy device IDs |
| Camera variant | 1,000,000 | 20 s | healthy camera count, with a 60 s window |
| Status variant | 1,000,000 | 60 s | count per status, for 10 statuses, over the last minute |

## Constraints

- The main form has 10 million devices. Two variants have 1 million.
- Freshness at the level of minutes is enough.
- Simplicity and low cost are stated goals.
- The report gives no peak load, payload size, retention period, history requirement or authentication method.
- The report gives no health timeout for the main form.

## Variants

1. **Cameras:** One million cameras each send a signal every 20 seconds. A camera is healthy when a signal arrived in the last 60 seconds. The dashboard shows the number of healthy cameras.
2. **Status distribution:** One million devices each send a heartbeat every minute, and each heartbeat carries one of ten statuses. The dashboard shows how many devices had each status over the previous minute. The design should be as simple as you can make it.
3. **Metrics system:** Some phone screens ask for a broader metrics system. You give a high-level design first. Short, fast questions follow about how each part scales and which database products you would use.

## Follow-ups

1. How does each component scale?
2. Which specific database product would you use for each component? A storage category alone is not enough.

The question write-up also suggests these practice tasks. They are suggestions and not reported interviewer questions.

1. In 15 minutes, compute the three average ingestion rates. Then draw the state machine of one device, with a named timeout and a rule for the exact boundary.
2. In 25 minutes, walk through a repeated heartbeat, a late heartbeat and an expiry task that is out of date. Show that each count changes only once. Explain how to rebuild the counts after a shard restarts.
3. In 10 minutes, name one datastore or queue product for each component. Give one sentence on why it fits the write rate and the queries.

The source warns that the interviewer may move to quick questions right after the high-level diagram.

## Assumptions

The report leaves these points open. Each choice below is mine and is not confirmed.

- **Timeout, main form:** A device is healthy when `now - last_seen <= 180 s`, which tolerates two lost heartbeats. A device at exactly 180 s is still healthy.
- **Timeout, camera variant:** The window is 60 s, and a signal that is exactly 60 s old still counts.
- **Clock:** `last_seen` is the time the server received the heartbeat. Device clocks are not trusted.
- **Never seen:** A registered device that has not reported yet counts as unhealthy, and the list marks it "never seen".
- **Removed devices:** A decommissioned device leaves both counts.
- **Peak load:** I size for 3 times the average rate.
- **Payload:** One heartbeat is about 200 bytes before network and TLS overhead.
- **History:** The base design keeps only the latest time per device. State changes are an optional add-on for alerts and audit.
- **Raw heartbeats:** The base design does not store them.
- **Authentication:** Each device gets its own certificate when it is provisioned.
- **Status variant window:** A device counts once, under its newest status, if that heartbeat arrived in the last 60 s.
- **Region:** The design runs in one region across several availability zones.
