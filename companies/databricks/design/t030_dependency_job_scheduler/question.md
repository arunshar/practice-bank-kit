# t030: Job scheduler with task dependencies

**Metadata:** kind system-design (low-level design) | topic ML system design | roles SWE, Infra Eng | level untagged | round low-level design, 60 minutes | reported month not shown | difficulty medium | mentions 1 | frequency single report

**Tags shown:** scheduling, topological sort, queueing

**Source:** a reported Databricks interview (month not shown). Only a title, a two-sentence summary and tags were visible. The text marked "chosen for this bank" fills the gaps with the standard form of the problem.

## Problem

Do a low-level design of a scheduler. A user submits a job, and a job is a set of tasks. Some tasks must wait for other tasks in the same job.

The report says that the interviewer looks for four things:

1. **Task states:** Model the states of a task and the legal moves between them.
2. **Dependency order:** Run the tasks in an order that respects every dependency.
3. **Retries:** Run a failed task again under a clear policy.
4. **Worker scheduling:** Hand the runnable tasks to a pool of workers.

Present the classes or tables, the interface, and the code path from "a task finished" to "the next task started". Then explain what happens when a task fails or a worker disappears.

## Examples

The source gives no examples. These cases were chosen for this bank, and they only fix the expected behavior. The first four use this job:

```text
extract --> clean -----> report
   |                       ^
   +------> features ------+
```

| Case | Event | Expected result |
|---|---|---|
| Diamond | `extract` succeeds. | `clean` and `features` become ready and may run at the same time. `report` waits for both. |
| Retry | `clean` allows 2 retries, fails once and then succeeds. | `clean` runs twice, `report` runs once, and the job succeeds. |
| Final failure | `clean` uses all of its attempts and fails. | `report` is skipped, `features` still finishes, and the job is marked failed. |
| Lost worker | The worker that runs `features` dies. | The task runs again on another worker. A late result from the first worker is refused. |
| Cycle | A job says that `a` needs `b` and `b` needs `a`. | The submission is rejected with the cycle named, and nothing runs. |

## Constraints

**From the source:**

- Each job contains tasks, and the tasks have dependencies.
- The design covers states, order, retries and workers.
- The round lasts 60 minutes.

**Chosen for this bank:**

- A job holds up to 10,000 tasks and up to 100,000 dependency edges.
- The service takes 100,000 jobs per day, with a mean of 50 tasks per job and 60 seconds per task.
- A ready task starts within one second when a worker slot is free.
- An accepted job survives the loss of any one process.

## Variants

The report shows no variants. These three are likely forms, chosen for this bank.

1. **One process:** The workers are threads, and the interviewer wants running code. The Meta bank entry m059 drills this form.
2. **Durable service:** The workers are machines, and the state must survive a crash. The answer uses this form and starts from the in-memory core.
3. **Recurring jobs:** The same graph of tasks runs on a cron schedule, and each run is separate.

## Follow-ups

The report shows no follow-ups. These are likely ones, chosen for this bank.

1. Two parents finish at the same moment. How do you start the child exactly once?
2. A worker is slow, the scheduler thinks it is dead, and both attempts finish. What happens?
3. Can you promise that each task executes exactly once?
4. One team submits a job with 10,000 tasks. How do other teams still get workers?
5. Which ready task should run first if the goal is to finish the job early?
6. How does a cleanup task run even when an earlier task failed?
7. How do you cancel a job that is half done?
8. How do you resume a failed job without repeating the finished tasks?
9. How would you test the scheduler?
10. What changes at ten times the load?

## Assumptions

The record leaves four points open: the amount of code, the retry and failure rules, the kind of worker, and cycles. Items 1 to 5 settle them.

1. **Code:** The interviewer wants interfaces, the state machine and the core transitions in near-real code. A full service is not expected in 60 minutes.
2. **Retry limit:** Each task sets `max_retries`, with a default of 3. A task that fails can therefore run up to 4 times. The delay doubles each time and has random jitter.
3. **Effect of a final failure:** All direct and indirect dependents are skipped. Branches that do not depend on the failed task continue, and the job ends as failed.
4. **Workers:** They are processes on separate machines, and they pull tasks. Threads in one process use the same state machine.
5. **Cycles:** The scheduler rejects a cycle, a self dependency, an unknown task name or an empty task list at submission. A repeated edge counts once.
6. **Graph:** It is fixed at submission, and dependencies stay inside one job.
7. **Lost workers:** A lost worker counts against a separate limit of 5, because the task itself may be fine.
8. **Execution promise:** A task runs at least once, and only one attempt can record a result. External effects need an idempotency key.
9. **Data between tasks:** Tasks pass addresses of stored output. The scheduler does not carry large data.
10. **Start time:** A job is eligible to run as soon as it is accepted. Cron is a variant.
