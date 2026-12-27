# f072: Job scheduler with cron, pause and resume

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design and phone screen, 60 minutes | **Reported:** Aug 2026 | **Mentions:** 4

**Source:** a reported Snowflake interview (Aug 2026). Two trend guides, from May and November 2026, also count this question.

## Problem

Users have jobs that must run again and again on a cron schedule. Design the distributed service that stores these jobs and launches each run at the right time.

The service offers four calls:

| Call | Meaning |
|---|---|
| `submit(job, cron_expression)` | Register a recurring job |
| `pause(job_id)` | Launch nothing new for this job. Runs that have already started continue to their natural end. |
| `resume(job_id)` | Turn future scheduled launches back on |
| `cancel(job_id)` | End the schedule for good |

**What the service must guarantee:**

- **Durability:** The job definition, its schedule and its state (running, paused or canceled) are still there after the scheduler restarts.
- **No double launch:** When one scheduler fails and another takes over, no scheduled run is launched a second time.
- **Visibility:** A user can see the last run, the next run and the status of every job.

**What you may take for granted:** Assume that a worker is always free, so worker autoscaling is outside the question. The interview is about launching the right runs at the right time.

## Examples

The report gives no example inputs or outputs.

## Constraints

- Every schedule is a cron expression. The report does not ask for one-time jobs.
- The number of workers is effectively unlimited.
- Several scheduler instances may be deployed, and any of them can fail.
- Parsing cron is treated as a solved problem, so spend no time on a parser.
- The report gives no traffic, storage or latency numbers. You must propose them.
- The round lasts 60 minutes.

## Variants

The report describes no variants.

## Follow-ups

The interviewer raises these four failures one at a time:

1. The dispatcher crashes between updating the schedule and putting the launch on the queue. What happens?
2. A worker crashes in the middle of a run. Do you launch it again?
3. The scheduler restarts. What does it need to recover?
4. The clocks of the scheduler machines disagree. What goes wrong, and by how much?

You must also defend these choices:

5. Why did you elect one leader when you could have sharded the dispatch work? How long does recovery take, and what happens if two nodes both believe they lead?
6. Why is there a work queue between the dispatcher and the workers?
7. How does pause work, and do workers need to hear about it?
8. What is one credible alternative to each main component?
9. Can you write pseudocode for acquiring and releasing the lock? The May 2026 guide says that Snowflake design interviewers ask for this, and it does not tie the remark to this question alone.

The report warns that a standard template design was not enough to stand out. Link each component to a requirement, compare it with an alternative, and offer one insight about correctness or operations that is not obvious.

## Assumptions

The report leaves these points open. The model answer uses the choices below.

| Open point | Choice |
|---|---|
| Number of jobs | 200,000 active jobs, each running once per hour on average |
| Worst minute | Half of the jobs, 100,000, fire at the top of the same hour |
| Timing | A due run reaches the queue within 2 seconds in normal minutes and within 30 seconds in the worst minute. No run starts early by the database clock. |
| Finest schedule | One minute, as in standard cron |
| Mean run time | 60 seconds, and some runs last hours |
| Launches missed during a pause | They are skipped. Resume starts from the next cron time after now. |
| Launches missed during a scheduler outage | The job runs once, for the latest missed time. Older missed times are counted and not run. |
| A run still active at the next fire time | Both runs are allowed by default. A job can choose to skip the new one. |
| A run that is queued but not started when pause arrives | It is skipped, because pause promises that nothing new starts |
| Effect of cancel on a started run | The run finishes, as with pause |
| Job that exits with an error | The run is marked failed, and the next cron time is the natural retry |
| Worker lost during a run | The run is launched again only if the owner declared the job idempotent. Otherwise an operator decides. |
| Time zones | Each job names a time zone, and stored times are in UTC |
| Edits to a schedule | There is no edit call. A user cancels the job and submits a new one. |
| Run history | 30 days |
| Regions | One region across three zones |
