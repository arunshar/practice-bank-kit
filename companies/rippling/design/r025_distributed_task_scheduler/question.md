# r025: Distributed task scheduler

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** SDE-2 loop | **Round:** onsite technical round 2, low-level and system design | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Rippling interview (Jun 2026). The candidate reported passing the loop. Later commenters doubted the report, so treat it as weaker evidence than the other design questions.

## Problem

Callers hand your service a piece of work and the time when it should run. Design a service, spread over many machines, that stores each task and executes it when that time comes.

The discussion centers on three concerns:

1. **Reliability:** Show how the design guarantees that every accepted task runs, so that none is skipped or lost.
2. **Scale:** Show how the design copes with millions of tasks.
3. **Worker crashes:** Explain what the system does when a worker machine dies in the middle of a task.

The design reasoning carries most of the weight. The candidate also wrote a small amount of demonstration code, so be ready to code the core of the scheduler.

## Examples

The report gives no example inputs or outputs.

## Constraints

- Each task has a specified run time.
- The number of tasks is in the millions. The report gives no traffic, storage or timing figure beyond that.
- Several workers execute tasks, and any of them can crash.
- Most Rippling rounds are reported to last 60 minutes, and design is drawn on the HackerRank whiteboard.
- The candidate said that the coding in this loop did not use AI tools. Confirm the current rule with the recruiter.

## Variants

The report describes no variants. The trend guide lists the same question by title only, with one mention.

## Follow-ups

The report names no follow-ups beyond the three concerns in the problem.

These extra questions are practice material. They were not reported for Rippling.

1. How would you add recurring tasks?
2. What happens when a caller cancels or edits a task that is about to run?
3. A task is already in the queue, but its time has not arrived. What happens?
4. What if thousands of tasks share the same second?
5. How would you add priorities, or tasks that depend on other tasks?
6. Would you adopt an existing product, such as Temporal, in place of this design?

## Assumptions

The report is a short summary, so the model answer uses the choices below.

| Open point | Choice |
|---|---|
| Meaning of "millions" | 10 million live tasks and 10 million runs per day |
| Peak | 1,200 runs per second sustained, plus 15,000 runs due in the same second at the top of an hour |
| Timing | 99 percent of runs reach the ready queue within 5 seconds of their due time, and no run starts early |
| Mean run time | 5 seconds, with a separate worker pool for long tasks |
| Guarantee | Every accepted task is executed at least once or ends in a visible failed state. The handler makes the final effect happen once. |
| Recurring tasks | Supported through cron or a fixed interval, although the report mentions only specified times |
| Cancel | It stops a run that no worker has claimed. A running task gets a best-effort stop signal. |
| Edit | It affects runs that are not yet due |
| Tasks missed in an outage | One-time tasks run late. Recurring tasks run once for the latest missed time by default. |
| Time zones | Recurring tasks carry a named zone, and all stored times are in UTC |
| Priorities and dependencies | Out of scope for the core design, and covered as follow-ups |
| History | 30 days online, then an archive |
| Regions | One active region across three zones |
| Demo code | An in-memory Python model of submit, claim, heartbeat, complete and crash recovery |
