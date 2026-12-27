# o053: Multi-tenant CI/CD workflow system

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Eng | level untagged | round untagged | reported month not shown | mentions 3 | frequency low | tags shown: CI/CD, distributed systems, idempotency, scheduling, and 4 hidden tags

**Source:** a reported OpenAI interview (month not shown).

**Evidence note:** Only a short listing card was available, and its last sentence is cut off. The card confirms the facts in the first list below. The rest of this entry follows the standard form of the problem and is marked that way.

## Problem

Design a continuous integration and delivery (CI/CD) service that many customers share. A customer is called a tenant. Each tenant connects its git repositories and writes its own workflows.

**Confirmed by the card:**

1. A git push starts the workflows that the user defined for that repository.
2. The service schedules the jobs of each workflow and executes them.
3. Each job runs exactly once, even when a part of the system crashes.
4. Users see the status of their work in real time.
5. The service scales out and tolerates faults.
6. The card states one more requirement, but only the word "keep" is visible before the text is cut.

**Standard form of the problem (not on the card):**

- A workflow is a directed acyclic graph (DAG) of jobs, and each job is a list of steps.
- A job starts only after every job that it needs has succeeded.
- Jobs run on a shared pool of workers, and the code inside them is not trusted.
- Users can read logs, cancel a run and rerun a run.
- One tenant cannot read another tenant's data or use up all the capacity.

Your answer should give the API, the data model, the main components and the job states. It should also explain what "exactly once" can honestly mean when a machine can die at any moment.

## Examples

The card gives no examples. These cases were written for this bank to make the rules concrete.

A workflow file with a fan-out and a fan-in:

```yaml
on: push
jobs:
  build:   { runs: "make build" }
  unit:    { needs: [build], runs: "make unit" }
  lint:    { needs: [build], runs: "make lint" }
  deploy:  { needs: [unit, lint], runs: "make deploy", on_worker_loss: verify }
```

| Case | Event | Required result |
|---|---|---|
| Repeated push event | The git host delivers event `evt_9` twice. | One run exists. |
| Two parents finish together | `unit` and `lint` succeed at the same moment. | `deploy` becomes ready once. |
| Crash before the start | A worker takes `unit` and dies before any user code runs. | Another worker runs `unit`, and the user code runs once. |
| Crash during a test | A worker dies in the middle of `unit`. | A new attempt runs, and only one attempt can record a result. |
| Late result | The old worker returns and reports success for `unit`. | The service refuses the old result. |
| Crash during a deployment | A worker dies in the middle of `deploy`. | The service checks the target before it does anything again. |
| Noisy tenant | Tenant A queues 5,000 jobs, and then tenant B queues 10. | Tenant B does not wait for all of tenant A's jobs. |

## Constraints

**Confirmed by the card:**

- Execution is exactly once for each job, and this holds across crashes.
- Status is shown in real time.
- The system is multi-tenant, scalable and fault tolerant.

The card gives no numbers for scale, delay or availability. The chosen numbers are listed under Assumptions.

## Variants

No variants were reported. The LinkedIn bank holds a related question, l056, which covers a job scheduler with a CI/CD form. That question accepts at-least-once execution with idempotency and serves one company. This question asks for exactly-once execution and many tenants.

## Follow-ups

No follow-ups were reported. These likely probes were written for this bank:

1. Can you really promise exactly-once execution?
2. The scheduler crashes just after it hands out a job. What happens?
3. A worker loses its network but keeps running. What happens?
4. A git push event is lost or arrives twice. What happens?
5. How do you stop one tenant from starving the others?
6. How do you run untrusted code next to another tenant's secrets?
7. How does the page show live status after the browser reconnects?
8. How does the design change at ten times the load?

## Assumptions

1. **The cut requirement:** The text after "keep" is unknown. I assume it concerns tenants, such as keeping them isolated from each other. The design also keeps a durable history, in case the text was about that. Ask the interviewer for the full list.
2. **Exactly once:** Each job has one accepted result, and its dependents are released once. User code may start again after a crash in the middle of a job, unless the job forbids it.
3. **Jobs that must not repeat:** A job can declare `on_worker_loss: verify`. The service then never repeats it blindly after user code has started.
4. **Scale:** There are 1,000,000 runs per day, 10 jobs per run and a mean job time of 4 minutes. The peak hour holds 10% of the day.
5. **Dispatch delay:** A ready job starts within 5 seconds when the tenant is under its limit and a warm slot is free.
6. **Status delay:** A change reaches an open page within 2 seconds.
7. **Trigger:** Push events are the main trigger. A manual start and a rerun use the same path. Timers are out of scope.
8. **Git hosting:** An outside git host stores the code and sends webhooks. We do not build the git server.
9. **Untrusted code:** Every job may be hostile, so each job gets its own fresh virtual machine.
10. **Limits:** A run has at most 1,000 jobs, and a job runs for at most 6 hours.
11. **Region:** Each tenant has one home region, with synchronous database replicas in three zones.
12. **Failed tests:** A failed test is a real result. The service retries only lost workers, unless the user asks for more.
