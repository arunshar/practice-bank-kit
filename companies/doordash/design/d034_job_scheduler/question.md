# d034: Job scheduler

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design | **Reported:** Jul 2026 | **Mentions:** 1

**Source:** a reported DoorDash interview (Jul 2026).

## Problem

Other teams need work to happen at a chosen time. Design the shared service that stores those jobs and starts each one when its time comes.

**Job types:** A one-time job runs once after a delay. A recurring job repeats on a cron expression or at a fixed interval.

**What callers can do:** They can create a job, change it, cancel it and look it up.

**What the system must do:**

- It runs many scheduler and worker processes at once, so it survives the loss of any one of them and can grow by adding machines.
- It keeps working when a worker dies, a network call times out, or the same message is delivered twice.
- It handles a job that has entered a queue before its due time, and it still starts that job reliably when the time arrives.
- It retries failed work with a growing delay, moves hopeless work to a dead-letter state, and records what happened on each execution.
- It executes each job at least once. It also gives business code a way to make the final effect happen only once.

**What to present:** Cover the API, the tables and their fields, the states a job moves through, and the path from schedule to execution. Then explain how schedulers divide or claim the work, and show a capacity estimate. Finish with how you prevent lost jobs, repeated execution and hot partitions.

## Examples

The report gives no example inputs or outputs.

## Constraints

- Jobs are one-time, cron or fixed-interval.
- There are several schedulers and several workers.
- Execution is at least once. An exactly-once effect needs help from the business code.
- The report gives no traffic, storage or timing targets. You must propose them.
- System design rounds for engineers are reported to last 75 minutes.

## Variants

The report describes no variants.

## Follow-ups

1. A job is already in the queue, but its scheduled time has not arrived. What happens?
2. Why does each database field exist? The interviewers challenged the candidate's fields hard.
3. The candidate proposed Temporal. The interviewers then asked what it is and how it works.

In this loop, interviewers often handed a choice back and asked the candidate to decide. Expect to commit to an option and defend it.

## Assumptions

The report leaves these points open. The model answer uses the choices below.

| Open point | Choice |
|---|---|
| Volume | 100 million runs per day, half one-time and half recurring |
| Peak | 12,000 runs per second sustained, plus 150,000 recurring runs due in the same second at the top of an hour |
| Timing | 99 percent of runs reach the ready queue within 5 seconds of their due time, and no run starts early |
| Mean run time | 5 seconds, with a separate worker pool for long jobs |
| Meaning of cancel | It stops every run that no worker has claimed. A running job gets a best-effort stop signal. |
| Meaning of edit | It affects runs that are not yet due. Runs already due keep the old settings. |
| Overlapping runs of one job | They are allowed by default, and the caller can choose to skip instead |
| Runs missed in an outage | One-time jobs run late. Recurring jobs run once for the latest missed time by default. |
| Time zones | Cron jobs carry a named time zone, and all stored times are in UTC |
| History | 30 days online, then an archive |
| Dependencies between jobs | Out of scope |
| Regions | One active region across three zones |
| Database fields seen in the interview | They were not recorded, so the answer proposes and defends its own |
