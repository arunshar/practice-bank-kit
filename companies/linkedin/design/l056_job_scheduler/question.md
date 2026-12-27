# l056: Distributed job scheduler, calendar service or CI/CD scheduler

**Metadata:** kind: system-design | topic: ML system design | roles: SWE, Infra Eng | level: Staff and Senior Staff variants, otherwise untagged | round: onsite system design, 60 minutes | reported: Jul to Nov 2026 (last asked 11 Nov 2026) | difficulty: medium | mentions: 8 | source: a reported LinkedIn interview (Nov 2026)

## Problem

Design a service that accepts work now and runs it later, at the right time, on a shared pool of workers. The interviewer picks one of three forms.

**Base form:** The service offers three calls.

- `schedule(task_id, run_at_ts, payload)` stores a task that must run at a future time.
- `cancel(task_id)` stops a task that has not started yet.
- `query(window_start, window_end)` returns the tasks planned inside a time window. A live dashboard uses this call.

A pool of workers picks up each task when it is due. A task may run more than once after a failure, so the service must give the payload code a way to detect a repeat.

**Calendar form:** The items are events instead of jobs. Each event has a time zone, may repeat by a rule, and may clash with another event.

**CI/CD form:** The items are pipelines that belong to code repositories. A pipeline is a directed acyclic graph (DAG) of tasks. The service notices a source change, creates the build and test tasks, runs each one on a worker that fits it, and shows status and live output in a web page.

The onsite reports of Jul and Aug 2026 both used the CI/CD form. Those reports give only a one-line prompt. The detailed CI/CD list under Constraints comes from the source's own write-up, so treat it as a likely scope and confirm it in the room.

## Examples

A pipeline with three tasks in a chain:

```text
build -> test -> deploy
```

The calls of the base form:

```text
schedule(task_id, run_at_ts, payload)
cancel(task_id)
query(window_start, window_end)
```

## Constraints

**Base form:**

- Millions of planned tasks exist at any moment.
- A worker picks up a due task in less than one second.
- The dashboard may show data that is up to 5 seconds old.
- The schedule path may not act on old data at all.
- Execution is at least once, with an idempotency hook for the payload.

**CI/CD form:**

- A run can start from a commit, a pull request, a timer or a person.
- The service refuses a pipeline definition that contains a cycle.
- A task becomes eligible only when every task it depends on has succeeded.
- A worker must match the task's resources, operating system and runner labels.
- The scheduler honors priorities, a concurrency limit for each repository and a quota for each organization, and it shares capacity fairly.
- Tasks can time out, be retried and be canceled, and the service recovers when a worker is lost.
- Logs, task status, artifacts and audit records survive failures.
- A deployment can wait for a person's approval or for a lock on its environment.
- A control plane restart, a repeated message or a network timeout must not cause an accidental second execution. A clear account of idempotency under at-least-once execution is also accepted.

**Expected coverage for the CI/CD form:** The answer covers the API and data model, the main components, the task states, dependency release, the scheduling algorithm, reliability, consistency, scaling and observability. The components include the scheduler, metadata store, queue, workers, and log and artifact storage.

## Variants

1. **Calendar service:** Store events with time zones and recurrence rules (RRULE), and detect conflicts.
2. **Job scheduler:** Support one-off and recurring jobs. All jobs need about the same resources.
3. **CI/CD system:** Take in source changes, schedule build and test jobs, and show build status and live process output.
4. **CI job scheduler at Staff level (Aug 2026):** The role was on a team for CI/CD and developer experience. The scheduler was the core, and the interviewer then asked questions specific to CI.
5. **CI scheduling at Senior Staff level:** GitHub triggers the builds. Each job goes to a suitable CPU or GPU worker. The deep dive is about a shortage of workers at peak hours.

## Follow-ups

1. What happens when a worker dies in the middle of a task?
2. How do you match each CI job to a CPU or a GPU worker?
3. What happens at peak hours when there are too few workers?
4. How does the web page show the standard output of a build that is still running?
5. Does the source host push changes to the CI service, or does the CI service pull them? One interviewer insisted on pull. The candidate argued that modern systems use push, and that pull suits older or private CI systems that do not expose an endpoint.

**Reported pitfalls:**

- A generic design template without real CI knowledge failed at Senior Staff level. The interviewer stayed silent during that round.
- One candidate thought the interviewer agreed, and the later written feedback was still weak. State each requirement and trade-off out loud.
- Settle the scope first, because "the scheduler" and "the whole pipeline" are different designs.

## Assumptions

1. **Scope:** The main answer covers the CI/CD form from trigger to live output, with the scheduler as the deep part. The base form and the calendar form reuse the same core.
2. **Base scale:** "Millions" means 10 million live tasks, and one day of work is also 10 million tasks.
3. **CI scale:** There are 10,000 engineers, 5 runs per engineer per workday and 20 tasks per run. No report gives CI numbers, so these are chosen.
4. **Pickup time:** The one-second limit holds when a matching worker slot is free. Waiting for capacity is a separate metric.
5. **Execution promise:** Execution is at least once. The state change of a task is recorded exactly once, and external effects use an idempotency key.
6. **Cancel:** The call always succeeds before a worker claims the task. After that, it is a best-effort request to stop.
7. **Task identity:** The caller supplies `task_id`. A repeat with the same content returns the existing task, and a repeat with different content is an error.
8. **Change detection:** The source host pushes a webhook, and a slower poll repairs missed events. Poll-only mode exists for networks that accept no inbound calls.
9. **Retries:** The service retries lost workers automatically. It does not retry a failed test unless the pipeline asks for that.
10. **GPU tasks:** Each task fits on one host. Tasks that span several hosts are out of scope.
11. **Region:** One home region writes the metadata, with synchronous replicas in three zones.
