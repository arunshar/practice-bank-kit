# s113: Job scheduler for long-running ETL pipelines

**Metadata:** kind: system-design | topic: ML system design | roles: SWE | level: not stated | round: Hiring Event system design slot, 45 minutes | reported month: not stated | mentions: 1 | frequency: single report | difficulty: untagged

**Source:** a reported Microsoft interview. Only a listing summary was available. The answer adapts the scheduler core of the DoorDash bank (d034) and the dependency release of the LinkedIn bank (l056).

## Problem

Design a service that runs extract, transform and load (ETL) jobs. Data teams define the jobs, and the service decides when each one may start. It then runs the job to the end, even when a job takes hours and machines fail along the way.

The report names three things that the design must cover:

- **Reliable execution:** The service starts long jobs, tracks them and finishes them despite failures.
- **Retries:** The service has clear rules for what happens after a failed attempt.
- **Dependencies:** The service has clear rules for when a job may start, based on the jobs before it.

The listing also carries topic labels for distributed systems, scheduling, ETL and messaging. Expect to explain where a message queue fits and where it does not.

## Examples

The source shows no examples.

This small pipeline was written for practice, and the answer uses it:

```text
extract_orders ----+
                   +--> join_and_clean --> build_daily_sales --> load_warehouse
extract_customers -+
```

The pipeline runs once per day, and each run handles the data of one calendar day.

## Constraints

- Jobs are long-running.
- The slot lasts 45 minutes, so the answer needs a tight scope.
- The source gives no numbers for volume, job length or lateness, and it gives no timing rules. You must propose them.

## Variants

The source shows no variants. Three related prompts in this private collection share the same core:

- A general job scheduler has independent jobs that last seconds, so the burst of start times decides the design.
- A CI/CD scheduler has a dependency graph for each code change, so worker matching and live logs matter most.
- This ETL form has long jobs and data outputs, so recovery without lost work and safe publishing matter most.

## Follow-ups

The source lists no follow-ups. These are practice questions that fit the prompt:

1. A worker dies five hours into a six-hour job. What happens?
2. A task is retried after it already wrote half of its output. How do you avoid duplicate rows?
3. One upstream task fails. What happens to the tasks after it, and how does an operator recover?
4. One pipeline needs data that another team's pipeline produces. How does it wait?
5. A bug is fixed, and a team must rebuild one year of data. How do you protect today's runs?
6. A job is alive but makes no progress. How do you notice?
7. Why not keep a queue message locked until the job ends?
8. Would you build this or adopt an existing tool?

## Assumptions

| Open point | Choice |
|---|---|
| Scope | The service orchestrates jobs. Heavy data work runs on a separate compute engine, such as a Spark cluster or a warehouse. |
| Volume | 10,000 pipelines, 2 runs per pipeline per day on average, 15 tasks per run |
| Task length | 20 minutes on average, with a tail of up to 12 hours |
| Peak | 40 percent of the daily tasks fall in the two hours after midnight UTC |
| Midnight burst | 3,000 pipelines are due at exactly midnight UTC, with 2 root tasks each |
| Timing | 99 percent of due runs are created within 60 seconds. A ready task starts within 60 seconds when capacity is free. |
| Triggers | A run starts from a cron schedule, new data, a manual request or a backfill |
| Dependencies | A pipeline is a directed acyclic graph (DAG) of tasks. A task may also wait for a data partition from another pipeline. |
| Default dependency rule | A task starts only when every parent has succeeded |
| Execution promise | A task may run more than once. Each data partition is published once for each successful task run. |
| Default retry rule | Five attempts for temporary errors, and none for permanent errors |
| Overlapping runs | One pipeline runs at most one scheduled run at a time by default, and the owner can raise this limit |
| Missed runs | Each missed data interval runs in order after an outage, because each one covers different data |
| Time zones | Cron rules carry a named time zone, and all stored times are in UTC |
| Regions | One active region across three zones |
| Users | Internal teams with trusted code. Isolation of hostile code is out of scope. |
