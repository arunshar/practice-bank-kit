# o053: Multi-tenant CI/CD workflow system

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Eng | level untagged | round phone screen and onsite system design, length not shown | last asked Jun 2026 (also reported in Feb 2026) | mentions 3 | difficulty untagged | frequency low | tags: CI/CD, distributed systems, idempotency, scheduling, Docker, WebSocket, scaling, concurrency

**Source:** a reported OpenAI interview (Jun 2026).

**Evidence note:** The rules below follow the full source page. The page asks for a straight line of jobs, so the line is now the main problem. The graph stays in this entry only as the bank's own practice variant.

## Problem

Design a continuous integration and delivery (CI/CD) service that many customers share. A customer is called a tenant. Each tenant connects its git repositories and writes its own workflows. The service must run those workflows when code is pushed, and it must survive crashes.

**What the service does:**

1. **Trigger:** A git push leads to an API call to our service. The call carries the repository ID and the commit hash. The service then reads a YAML file from the repository to learn what to run.
2. **Workflow shape:** A workflow is a straight line of jobs. Job 2 starts only after job 1 has finished.
3. **Execution:** Each job runs inside a Docker container on Kubernetes. Many workflows run at the same time. Docker images are cached so that a job starts faster.
4. **Monitoring:** Users see logs and status as they happen, and a page shows the progress of each workflow.

**How well it does it:**

1. **Exactly once:** This is the critical requirement. Each job runs once, with no repeat and no loss.
2. **Fault tolerance:** The service recovers when a worker crashes.
3. **Scale:** The service takes more load when you add more servers.
4. **Many tenants:** The data of each customer stays separate from the data of every other customer.

The page warns about one trap. When the interviewer asks for simple, linear workflows, do not design a general graph of jobs.

Your answer should give the API, the tables with their indexes, the main components and the job states. It should also explain what "exactly once" can honestly mean when a machine can die at any moment.

## Examples

The page gives no worked examples. These cases were written for this bank to make the rules concrete.

A workflow file with three jobs in a line:

```yaml
on: push
jobs:
  - { name: build,  image: "gcc:13",      run: "make build" }
  - { name: test,   image: "gcc:13",      run: "make test" }
  - { name: deploy, image: "deploy:2",    run: "make deploy", on_worker_loss: verify }
```

| Case | Event | Required result |
|---|---|---|
| Order | `build` is still running. | `test` has not started. |
| Repeated push call | The same push call arrives twice. | One run exists. |
| Two workers, one job | Two workers receive `test` at the same moment. | One of them runs it. |
| Crash before the start | A worker takes `test` and dies before any user code runs. | Another worker runs `test`, and the user code runs once. |
| Crash during a test | A worker dies in the middle of `test`. | A new attempt runs, and only one attempt can record a result. |
| Late result | The old worker returns and reports success for `test`. | The service refuses the old result. |
| Lost signal | `build` finishes, and the message about it is lost. | `test` still starts after a short delay. |
| Crash during a deployment | A worker dies in the middle of `deploy`. | The service checks the target before it does anything again. |
| Noisy tenant | Tenant A queues 5,000 jobs, and then tenant B queues 10. | Tenant B does not wait for all of tenant A's jobs. |

## Constraints

- Execution is exactly once for each job, and this holds across crashes.
- Jobs of one workflow run strictly in order.
- Status and logs are shown in real time.
- Tenants are isolated from each other.
- Jobs run in Docker containers on Kubernetes.

The page gives no numbers for scale, delay or availability. The chosen numbers are listed under Assumptions.

## Variants

1. **Add a build cache (reported):** The round starts from a simple pipeline that already exists. Its workflows are YAML files, and its jobs run one after another. You must extend it with a build cache. The prompt is vague on purpose, and the interviewer gives no goal, no scale and no problem statement. You define what the cache stores, where it lives and how its keys are computed.
2. **Custom image layers (reported, part of the same round):** Jobs need different compilers and different sets of dependencies. Explain how the images are built, cached and combined.
3. **Passing artifacts between jobs (reported, part of the same round):** A job uploads its output, and a later job uses it. Cover uploads that fail partway, the leftover pieces and the dependency between the two jobs.
4. **Graph of jobs (the bank's own practice variant):** A job can need several earlier jobs, and two jobs can run side by side. Nobody reported this form, and the page warns against offering it unasked.

Variants 1 to 3 come from one round that does not follow the usual order of requirements, API, data model and failures. It is one long deep dive, and it tests whether you can lead a vague conversation about infrastructure.

The LinkedIn bank holds a related question, l056, which covers a job scheduler with a CI/CD form. That question accepts at-least-once execution with idempotency and serves one company.

## Follow-ups

**Reported probes:**

1. A worker crashes in the middle of a job. How do you stop the job from running twice?
2. A worker dies. How do you make sure that its job is not lost?
3. Two workers take the same task from the queue. What happens?
4. Write the SQL statement that lets a worker take a job.
5. Job 1 has finished. What starts job 2?
6. What do you do when the database is down, when a job runs too long, and when a container fails?
7. How often do you retry, and where does a job go after its last try?
8. How do you keep tenants apart in compute, in secrets and in their share of the workers?
9. How do you make containers start faster?
10. How do live logs reach the user's page?
11. How does at-least-once execution differ from exactly-once?

**Probes written for this bank:**

12. The scheduler crashes just after it hands out a job. What happens?
13. A worker loses its network but keeps running. What happens?
14. A push call is lost or arrives twice. What happens?
15. How does the design change at ten times the load?

## Assumptions

1. **Exactly once:** Each job has one accepted result, and the next job is released once. User code may start again after a crash in the middle of a job, unless the job forbids it.
2. **Jobs that must not repeat:** A job can declare `on_worker_loss: verify`. The service then never repeats it blindly after user code has started. This field is this bank's addition.
3. **Scale:** There are 1,000,000 runs per day, 10 jobs per run and a mean job time of 4 minutes. The peak hour holds 10% of the day.
4. **Dispatch delay:** A ready job starts within 5 seconds when the tenant is under its limit, a warm slot is free and the image is already on the node.
5. **Status delay:** A change reaches an open page within 2 seconds.
6. **Trigger:** The push call is the main trigger. A manual start and a rerun use the same path. Timers are out of scope.
7. **Git hosting:** An outside git host stores the code and makes the push call. The call also carries an event ID, which the page does not mention.
8. **Untrusted code:** Every job may be hostile, so a plain container is not the only border between two tenants.
9. **Limits:** A run has at most 100 jobs, and a job runs for at most 6 hours.
10. **Region:** Each tenant has one home region, with synchronous database replicas in three zones.
11. **Failed tests:** A failed test is a real result, and the run stops there. The service retries only failures of its own machines, unless the user asks for more.
