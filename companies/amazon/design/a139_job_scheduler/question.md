# a139: Distributed job scheduler with execution logs

**Metadata:** kind: system-design | topic: ML system design | roles: Software Engineer (full time) | level: not stated | round: system design | reported month: Sep 2026 | mentions: 1

**Source:** a reported Amazon interview (Sep 2026). The trend guide also lists a distributed cron scheduler, with a sample report from the same month.

## Problem

Design a service that runs jobs at a chosen time. A user submits a job with a start time, and the service hands the job to a worker when it is due. The service also keeps the logs that every execution writes.

The candidate reported three things: a job scheduler, stored job logs, and an interviewer who insisted on exactly-once execution. The detailed requirements below come from the fuller write-up that accompanied the report.

**What the service must do:**

1. A user can create, cancel and look up a job that runs once at a later time. The design must leave room for recurring jobs.
2. Each job carries at least a `job_id`, a scheduled time, a payload, a retry policy and an idempotency key.
3. Due jobs reach a worker fleet that can grow by adding machines.
4. The stdout, stderr or structured logs of each execution are stored durably. Object storage is an acceptable place for the files.
5. A job moves through the states SCHEDULED, DISPATCHED, RUNNING, SUCCEEDED, FAILED and CANCELLED.
6. The service recovers and retries after a failed job, a crashed worker, a network timeout or a message that arrives twice.
7. Each logical run should take effect exactly once, as far as that is possible. A crash, a timeout, a scheduler failover or a duplicate message must not commit the same business effect twice.

**What the candidate must explain:** Define what "exactly once" means here and how the design reaches it. If the promise cannot hold for every outside system, say where it stops and what those systems must provide.

**What to present:** Cover the data model, the main components, the state machine, the way a worker claims a job, the retry policy, the log storage and the behavior under failure.

## Examples

The source shows no examples.

## Constraints

- Schedulers, queues and workers can all fail or restart.
- Several scheduler instances run together, and failover must not depend on one special instance.
- A job may start late, but the delay must have a bound.
- The service must never lose a job that it has accepted.
- The source gives no traffic, size or latency numbers.

## Variants

- **Distributed cron:** The trend guide lists the question under this name, with the keywords distributed scheduling, cron and fault tolerance. It gives no other detail. Recurring schedules are then a core requirement.

## Follow-ups

- **Reported pressure on the guarantee:** The interviewer kept asking for exactly-once execution after the candidate offered at-least-once delivery with idempotent jobs. The candidate then proposed deduplication, and the interviewer neither agreed nor disagreed.
- **Other follow-ups:** The source lists none. The answer file adds likely ones and marks them as practice questions.

## Assumptions

1. **Load:** The service handles 100 million runs per day. The busiest minute is about five times the average.
2. **Run length:** A run lasts 30 seconds on average. Long runs of several hours are allowed.
3. **Lateness:** At the 99th percentile, a due run reaches the queue within 5 seconds and starts within 60 seconds.
4. **Payload:** A payload is at most 64 KB and about 1 KB on average. Larger inputs are passed by reference.
5. **Logs:** A run writes about 100 KB of raw logs, and logs are kept for 30 days.
6. **Guarantee:** "Exactly once" means one committed business effect per logical run. Code may physically run more than once.
7. **Logical run:** One job and one scheduled time make one logical run. Retries belong to that same run.
8. **Cancellation:** Cancel is certain before the first attempt starts. After that it is a request, and the run may still finish.
9. **Failed runs:** FAILED on a run is final. A failed attempt with retries left puts the run back to SCHEDULED.
10. **Region:** The service runs in one region across three availability zones. Multi-region is a follow-up.
11. **Job code:** Workers run job code that belongs to internal teams. Isolation of hostile code is out of scope.
