# a146: Fleet deployment and orchestration system

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer (SDE II) | **Level:** SDE II | **Round:** onsite round 2, about 30 minutes of design plus behavioral questions | **Reported month:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Oct 2026). The loop was for an AWS team. The candidate guessed that this round was the Bar Raiser round.

## Problem

**Confirmed prompt:** The candidate reported a single line. The interviewer asked for the design of a system that deploys software across a fleet of machines and orchestrates that work.

**Working version for practice:** An operator names a software version and a set of machines. Your system installs that version on those machines and shows how far the work has gone.

The source added the scope below as a study aid. It says that the interviewer did not confirm these points.

1. An operator creates a deployment from a target fleet, a version and a rollout policy.
2. The rollout moves in batches. An operator can pause it, resume it, cancel it or roll it back.
3. The system caps how many machines may be out of service, and health checks decide whether the rollout goes on.
4. The system copes with offline machines, retries, repeated messages and the loss of a control node.
5. Operators can see progress, the reason for each failure and an audit trail.

Your answer should cover these areas:

- State the requirements and the scale that you assume.
- Define the main APIs and the data model.
- Divide the work between the control plane, which decides, and the execution plane, which acts on each machine.
- Walk through the states of a task and the moves between them.
- Cover security, fault tolerance and observability.
- Explain why a repeated or outdated task cannot damage the state of the current deployment.

## Examples

The report shows no examples. The three cases below were made up for practice.

**Example 1 (healthy rollout):**

```text
fleet:   web, 10 machines, all on version 1.4
request: deploy version 1.5, canary 1 machine, then the rest, at most 2 unavailable

canary:  machine 1 moves to 1.5 and stays healthy for the watch period
then:    machines 2 to 10 move to 1.5, never more than 2 out of service
result:  SUCCEEDED, 10 of 10 on version 1.5
```

**Example 2 (bad version):**

```text
request: deploy version 1.6 to the same fleet
canary:  machine 1 installs 1.6 and its error rate rises
result:  no other machine is touched, and machine 1 returns to 1.5
```

**Example 3 (late message):**

```text
10:00  machine 4 is told to run 1.5 under generation 7
10:05  a rollback tells machine 4 to run 1.4 under generation 8
10:06  a delayed copy of the generation 7 order arrives
result: machine 4 ignores it and stays on 1.4
```

## Constraints

- The report gives no numbers for machines, deployments, artifact size or rollout time. Ask about them.
- The design part lasts about 30 minutes, so plan for one clear diagram and two deep dives.
- Message delivery may repeat, reorder or delay an order. Do not assume exactly-once delivery.
- A machine can be offline at any point, including halfway through an install.
- Any single control node can fail during a rollout.

## Variants

The report lists no variants.

## Follow-ups

The report lists no follow-ups. The probes below were added for practice.

1. An operator presses cancel at the moment a machine starts its install. Which one wins?
2. The new version breaks so many machines that the unavailable limit is full. How can the rollback proceed?
3. A machine returns after two weeks offline. What does it run, and when does it take traffic?
4. The health metrics stop arriving in the middle of a rollout. What does the system do?
5. The new version changed the database schema. Is a rollback still safe?
6. How do you grow from 100,000 machines to 5 million machines in many regions?
7. How do you deploy the host agent itself, or the control plane itself?
8. How do you push an urgent security fix faster than the normal policy allows?
9. Why would you not use a queue that pushes work to the machines?
10. The fleet is a set of containers on a cluster scheduler. What changes?

## Assumptions

The answer resolves each open point with the choices below.

- **Meaning of fleet:** A fleet is a named set of long-lived servers that run one service. A server belongs to one fleet.
- **Out of scope:** Building the software, creating servers and placing containers belong to other systems.
- **Scale:** The plan uses 100,000 machines in one region, 500 deployments a day with 200 machines on average, and 10,000 machines in the largest deployment. The artifact is 500 MB.
- **Concurrency:** One deployment at a time may be active in a fleet. A paused deployment still counts as active.
- **Target set:** The target list is frozen when the deployment is created. Machines that join later start on the last version that finished successfully, and the system updates them after the deployment ends.
- **Default policy:** The stages reach 1%, 10%, 50% and 100% of the fleet. At most 5% of the fleet may be unavailable, and the limit is never below one machine.
- **Offline machines:** They count as unavailable, are skipped for now and are updated when they return. A deployment can finish when at least 98% of its targets are healthy on the new version.
- **Missing health data:** The rollout holds. It never treats silence as good health.
- **Pause:** No new machine starts. A machine that already started finishes its install.
- **Cancel:** No new machine starts, and finished machines keep the new version. An operator who wants the old version back asks for a rollback.
- **Rollback:** It is a new deployment of the previous version with its own progress. It starts automatically when the canary fails.
- **Delivery:** Orders and reports may arrive more than once. Each step is safe to repeat.
- **Control plane outage:** Running services continue. No new machine leaves service until the control plane is back.
- **Freshness:** The progress page may lag by about 10 seconds.
