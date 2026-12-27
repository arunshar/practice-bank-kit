# s109: Lab machine monitoring and work dispatch

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Microsoft interview (Sep 2026).

## Problem

A lab owns a group of machines that run compute jobs. Design the system that hands work to these machines and lets people watch them from one place.

**How work reaches a machine:** Each machine asks for work at regular intervals. A work item points to a payload. The machine downloads that payload, checks that it is genuine, starts it and watches it.

**What the dashboard shows about a payload:** It shows one of five conditions, which are downloading, running, completed, crashed and apparently hung. When a payload crashes or hangs, operators must be able to read logs that help them find the cause.

**What the dashboard shows about a machine:** It shows the operating system, the CPU and the current state. This view updates every 2 minutes, and a user can ask for a fresh reading at any time.

**What operators can do:** An operator with permission can ask for a reboot or a power cycle of a machine.

**What happens after an interruption:** When a machine recovers, the payload that was cut off runs again from its beginning.

**Results:** Users can get the output of a payload from the portal.

**What to present:** Draw the main components and the data flow while you talk. You do not need production code, and you do not need to name cloud products.

## Examples

The report gives no example inputs or outputs.

## Constraints

- Machines pull work. The central service does not push work to them.
- Machine information refreshes every 2 minutes and also on demand.
- Only authorized operators can reboot or power cycle a machine.
- An interrupted payload restarts from the beginning, so checkpoints are not part of the task.
- The report does not state the number of machines, the payload size, the log volume or the run time.
- The round began with behavioral questions, so the design part gets less than the full slot.

## Variants

The report describes one version only.

## Follow-ups

The report lists no follow-up questions from the interviewer. It does suggest these points to prepare, and answer.md covers each one.

1. How do you detect a hang, and how does "appears hung" differ from "crashed"?
2. How does a reboot or a refresh command reach a machine that only pulls?
3. How does a power cycle work when the operating system no longer responds?
4. Who may reboot or power cycle, and how is each action audited?
5. How does work item state survive a machine restart without producing duplicate results?
6. What are the payload states, and which component owns each transition?
7. How do the 2-minute refresh and the forced refresh share one agent channel?
8. How do heartbeats and leases work together for a work item?
9. Can you sketch the whole system in five minutes? The sketch needs six boxes: the dashboard, the coordinator, the machine agent, and one store each for state, logs and results.

## Assumptions

- **Fleet size:** I design for 10,000 machines in about 10 labs. The report gives no number.
- **Slots:** Each machine runs one payload at a time.
- **Workload:** An average payload runs for 1 hour. It is a 2 GB download, writes 10 MB of logs and produces 50 MB of results. About 5 percent of attempts fail.
- **Agent:** We can install a small agent on every machine, and it starts at boot. It can open outbound connections, and nothing connects inward to it.
- **Power control:** Each machine has a management controller or a switched power outlet on a separate network. A machine without either one needs a person for a power cycle.
- **Interrupted work:** The item stays with its machine and restarts there, because the prompt says that it restarts after the machine recovers. An item can opt in to moving after 30 minutes of silence.
- **Crashed work:** A crash is the payload's own failure. It stays crashed until a user retries it, unless the item asks for automatic retries.
- **Hung work:** "Appears hung" is a suspicion that can clear. The system alerts a person and does not kill the payload by default.
- **Failures before start:** A failed download or a failed verification shows as "failed to start" with a reason. This is an extra label beyond the five in the prompt.
- **Delivery promise:** A payload may execute more than once after an interruption. Exactly one result is accepted for each work item.
- **CPU field:** I show both the CPU model and the current CPU use, because the prompt says only "CPU".
- **Work creation:** Users submit work items through the same portal. The prompt does not say where items come from.
