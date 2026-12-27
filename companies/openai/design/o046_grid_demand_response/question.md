# o046: Grid demand response: monitor and control device power use

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged, with one report from a staff-target candidate | **Round:** phone screen system design | **Reported month:** Oct 2026 (also reported in Aug and Sep 2026) | **Mentions:** 12 linked discussions, with 10 reports in the Aug to Oct 2026 trend count | **Frequency label:** high | **Difficulty:** untagged

**Source:** a reported OpenAI interview (Oct 2026)

## Problem

Many electrical devices are connected to a central system. Examples are EV chargers, refrigerators, air conditioners and hospital equipment. Design the service that watches their electricity use and asks groups of them to use less for a while.

The most detailed report describes a central service with two jobs.

**Job 1, control:** Internal teams send requests to the service. A request names a region, a device type, a start time, an end time and the size of the reduction. The service must get the resulting policy to every matching device and track what each device did with it.

**Job 2, monitoring:** Devices send usage data all the time. A user picks a region, a device type and a time range, and the system draws usage against time.

**The main difficulty:** The network between the devices and the service is fragile. Devices drop off and come back later. The design must answer these questions:

1. What does an offline device do with a control task that it already received? What happens to a task that is created while the device is offline?
2. How does a returning device catch up on current policies without running one that has expired?
3. How does the device upload the usage that it recorded while offline, given retries, duplicates and events out of order?
4. How does the system tell apart three facts: the device received the command, the device applied it, and nobody knows?

**What to produce:**

- Draw the architecture, with the control path and the telemetry path shown separately.
- Define the main APIs, the data models and the storage choices.
- Explain scheduling, conflicts between policies, device safety limits and recovery.
- Explain how usage is aggregated and queried, and how the system itself is observed.
- State the trade-offs in consistency, reliability and scale.

## Examples

**Reported control request, as data:**

| Field | Value |
|---|---|
| Action | reduce usage |
| Region | Seattle |
| Device type | refrigerator |
| Window | from a start time until an end time |

**Reported chart:** The x-axis is time. The y-axis is electricity usage for one region and one device type.

**Added by this bank:** The next cases fix behavior that the reports leave open.

| Case | Events | Expected result |
|---|---|---|
| Expired while away | A policy runs 17:00 to 19:00. The device is offline from 16:00 to 19:30 and never received it. | The device never runs the policy, and its status is EXPIRED. |
| Received, then offline | The device receives the same policy at 15:00 and goes offline at 16:00. | It starts the policy at 17:00 by its own clock, within a limit on time without contact. |
| Lost acknowledgment | The device applies the policy, but its report is lost. | The status is UNKNOWN until the device reports again. It is not FAILED. |
| Duplicate upload | A batch of 60 readings is sent twice. | The chart does not change after the second copy. |
| Critical device | A request selects hospital equipment. | The API rejects it. |

## Constraints

- The network is unreliable, and this is the key non-functional requirement in the report.
- The reports give no device count, reporting rate or latency target. State your own before you design.
- The reports do not say whether usage means power (watts) or energy (watt-hours). Say which one you mean.
- The reports do not define the size of a reduction. Define it in your example.
- Critical loads must keep their power.
- The prompt text is long. Read all of it before you start to draw.

## Variants

The reports describe one family of question, but they stress different parts. Ask which form the interviewer wants.

**Form A, requested curtailment:** Internal teams send requests by region, device type and time. This is the form in the Problem section.

**Form B, automatic load shedding:** The system watches total demand. When demand gets close to the capacity of the grid, the system sheds or defers flexible loads by itself. Critical loads stay on.

**Form C, usage strategy per device:** The system monitors the power use of many kinds of devices in real time, and it changes the usage strategy of each one according to what it consumes. The Sep 2026 report gives only this summary. In a reply, its author thought that telemetry means real-time usage and not command results.

**Form D, grid monitoring and control for operators:** The staff-target report gives only this topic name. The scope below was written for practice, so it is not a confirmed prompt.

- Devices in several regions send telemetry, and the system shows both current state and history.
- The system detects anomalies and raises alerts.
- Authorized operators send control commands.
- The design covers ingestion, messaging, stream processing, storage and live updates to the screen.
- It has data models and APIs for devices, measurements, alerts and commands.
- It handles repeated, late and shuffled events, old data, offline devices and a split network.
- Commands have authorization, an audit trail, idempotency and execution tracking.
- It covers high availability and disaster recovery, and it separates cloud monitoring from fast local protection.

## Follow-ups

**Reported:** The Oct 2026 interviewer asked follow-up questions after the high-level design, but the report does not list them.

**Likely follow-ups, written by this bank:**

1. A policy is cancelled while some devices are offline. What do those devices do?
2. Two teams send overlapping policies for the same refrigerators. Which one wins?
3. A whole region loses its network for six hours and then returns at once. What breaks first?
4. The policy asked for 5 MW, but the system sees only 4 MW. How do you know, and what do you do?
5. All the devices finish the policy at the same moment. What happens to the grid?
6. A sample arrives three days late. How does the chart become correct?
7. A device clock is wrong by 20 minutes. What happens?
8. An attacker steals an internal team's credentials. How much damage is possible?
9. The control database fails over and loses its last few writes. Can a device be given an old policy as a new one?
10. The fleet grows ten times. What changes?

## Assumptions

| Open point | Choice |
|---|---|
| Which form? | Form A first, then Form B as a client of the same policy API. Form D is covered in the deep dives. |
| Device count | 10 million devices, 20 regions and 50 device types. |
| Reporting rate | One reading per device per minute, at about 100 bytes. |
| Power or energy? | Both. Each reading carries average watts for its minute and a cumulative watt-hour counter. |
| Size of a reduction | A percentage below the device's baseline for that hour, or a total in megawatts that the service turns into a percentage. |
| Is a reduction guaranteed? | No. It is a request, and the device's own safety limits always win. |
| Control latency | An online device gets a new policy within 60 seconds at the 99th percentile. |
| Chart freshness | Recent points appear within 2 minutes and are marked provisional. |
| How long can a device be offline? | Its local buffer holds 7 days of readings. |
| Running without contact | A device runs a received policy for at most 60 minutes after the policy start or its last contact, whichever is later. |
| Protection in milliseconds | Local relays and controllers do this work. It is outside the cloud service. |
| Critical loads | The registry marks them, and no policy can select them. |
