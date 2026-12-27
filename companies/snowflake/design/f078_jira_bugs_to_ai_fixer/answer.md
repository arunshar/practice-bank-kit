# f078: Service that sends Jira bug tickets to an AI fixer, model answer

The AI service is a slow, scarce resource, so the design protects its slots and never holds a process open for 30 minutes. The database is the source of truth, and the queue only says that some work is ready. Every step may run twice, so each state change is a conditional update. The PR itself is protected by a fixed branch name for each job, because our database and the Git host cannot share one transaction.

**Suggested use of 60 minutes:** Spend 7 minutes on questions, 5 on scale, 10 on the schema and states, 13 on the main flow, 18 on deep dives and 7 on trade-offs and monitoring. Settle the schema and the duplicate story before you talk about sharding.

**Clarify:**

I would ask these questions and state a default when the interviewer returns the choice to me.

- How many tickets arrive per day, and do they arrive in bursts? I assume 2,000 per day, with 40 percent in the two hours after a nightly run.
- How many AI runs may be active at once? I assume 60. This number decides the throughput of the whole service.
- Is the AI service asynchronous, and does it accept an idempotency key? I assume yes to both.
- Who opens the PR? I assume that the AI service returns a patch and that we open the PR.
- Does a person review every PR? I assume yes.
- Can several tickets describe one failing test? I assume yes, so they share one job.
- What does "duplicate" mean? I assume at most one open PR per ticket, and a retry updates that PR.

Training or improving the AI model is out of scope.

**Scale:**

All inputs are assumptions, and I would replace them with real numbers.

| Quantity | Arithmetic | Result |
|---|---|---|
| Unique fix jobs per day | 2,000 tickets x 60 percent left after grouping | 1,200 |
| AI runs per day | 1,200 x 1.3 attempts | 1,560 |
| AI run-hours per day | 1,560 x 0.5 h | 780 |
| Average active runs | 780 / 24 | 32.5 |
| Use of the 60 slots | 32.5 / 60 | about 54 percent |
| Throughput at the limit | 60 / 0.5 h | 120 runs per hour |
| Runs arriving in the 2-hour burst | 1,560 x 40 percent | 624, or 312 per hour |
| Backlog after the burst | 624 - (120 x 2) | 384 runs |
| Longest wait in arrival order | 384 / 120 | 3.2 hours |
| Arrival rate for the other 22 hours | 936 / 22 | about 43 per hour |
| Time to drain the backlog | 384 / (120 - 42.5) | about 5 hours |
| Slots needed to have no backlog | 312 x 0.5 h | 156 |

The average load fits, but the burst does not. The queue is therefore required, and the order of work matters. The backlog is gone by the next morning, so 60 slots are enough if a wait of about 3 hours is acceptable.

The storage is small.

| Data | Arithmetic | Per year |
|---|---|---|
| Tickets | 2,000 x 365 x 2 KB | about 1.5 GB |
| Attempts | 1,560 x 365 x 1 KB | about 0.6 GB |
| State events | 2,000 x 10 x 365 x 0.3 KB | about 2.2 GB |
| Logs and patches in object storage | 1,560 x 1 MB x 90 days kept | about 140 GB at any time |

One relational primary with a standby handles this easily. At 100 times the volume, the burst is 80,000 tickets in 2 hours, or about 11 per second. One primary can still take those writes. AI slots run out long before the database does, and I would say this before I discuss sharding.

**API:**

```
POST /webhooks/jira                 verify the signature, store the event, return 200 quickly
POST /webhooks/git                  PR review, merge and close events
POST /webhooks/ai                   optional completion callback

GET  /tickets/{jira_issue_id}       current state, attempts, PR link, reason for a failure
GET  /jobs?repo=&state=&cursor=     list for the dashboard
POST /jobs/{job_id}/retry           operator action, needs If-Match: <version>
POST /jobs/{job_id}/cancel          operator action
PUT  /repos/{repo_id}/policy        enable, slot cap, reviewers, daily budget
```

We need this contract from the AI service:

```
POST /fix-runs      Idempotency-Key: <job_id>:<attempt_no>   -> 202 {"run_id": "r-77"}
GET  /fix-runs/{run_id}   -> {"state": "running | succeeded | failed", "patch_uri": "...", "error": "..."}
POST /fix-runs/{run_id}/cancel
```

**Data model:**

```sql
CREATE TABLE tickets (
  jira_issue_id   TEXT PRIMARY KEY,      -- immutable ID, because a key such as ENG-101 can change
  jira_key        TEXT NOT NULL,
  repo_id         TEXT NOT NULL,
  fingerprint     TEXT NOT NULL,         -- hash of test name and normalized error
  source_updated  TIMESTAMPTZ NOT NULL,  -- time of the Jira version that we hold
  job_id          UUID,
  created_at      TIMESTAMPTZ NOT NULL
);

CREATE TABLE fix_jobs (
  job_id        UUID PRIMARY KEY,
  repo_id       TEXT NOT NULL,
  fingerprint   TEXT NOT NULL,
  state         TEXT NOT NULL,
  state_reason  TEXT,
  attempt_no    INT  NOT NULL DEFAULT 0,
  version       BIGINT NOT NULL DEFAULT 0,   -- grows on every change and acts as the fencing token
  priority      SMALLINT NOT NULL,
  next_check_at TIMESTAMPTZ,                 -- when a poller or sweeper must look again
  updated_at    TIMESTAMPTZ NOT NULL
);
CREATE UNIQUE INDEX one_open_job ON fix_jobs (repo_id, fingerprint)
  WHERE state NOT IN ('MERGED', 'FAILED', 'CANCELLED');
CREATE INDEX due_jobs ON fix_jobs (next_check_at) WHERE next_check_at IS NOT NULL;

CREATE TABLE attempts (
  job_id UUID, attempt_no INT, ai_run_id TEXT, outcome TEXT, error_class TEXT,
  base_commit TEXT, patch_uri TEXT, cost_usd NUMERIC,
  started_at TIMESTAMPTZ, deadline_at TIMESTAMPTZ, ended_at TIMESTAMPTZ,
  PRIMARY KEY (job_id, attempt_no)
);

CREATE TABLE pull_requests (
  job_id UUID PRIMARY KEY,               -- at most one PR row per job
  branch TEXT UNIQUE NOT NULL,           -- autofix/<job_id>
  pr_number INT, head_commit TEXT, status TEXT
);

CREATE TABLE job_events (                -- append-only history with timestamps
  job_id UUID, version BIGINT, from_state TEXT, to_state TEXT,
  actor TEXT, external_id TEXT, at TIMESTAMPTZ,
  PRIMARY KEY (job_id, version)
);

CREATE TABLE inbox  (source TEXT, delivery_id TEXT, payload JSONB, received_at TIMESTAMPTZ,
                     PRIMARY KEY (source, delivery_id));
CREATE TABLE outbox (id BIGSERIAL PRIMARY KEY, topic TEXT, payload JSONB, sent_at TIMESTAMPTZ);
CREATE TABLE ai_slots (slot_no INT PRIMARY KEY, job_id UUID, attempt_no INT);   -- 60 rows
```

The state machine is small.

```
NEW -> QUEUED -> GENERATING -> VALIDATING -> PUBLISHING -> PR_CREATED -> NEEDS_REVIEW -> MERGED
         ^            |             |                                         |
         |            v             v                                         v
         +---- retry while attempts remain ----> FAILED <---- closed without a merge
Any state before MERGED -> CANCELLED (the ticket was closed or an operator stopped the job)
```

`PUBLISHING` is the most important extra state. It says that we intend to open a PR, so recovery code knows that one may already exist. A change request from a reviewer can move `NEEDS_REVIEW` back to `QUEUED` with the next attempt number, and the PR row stays the same.

A job never enters a final state while its PR is open, because the unique index would then allow a second job. If a later attempt fails, the job returns to `NEEDS_REVIEW` with the old PR. If the job is cancelled, the service closes the PR first. If a cancel arrives during `PUBLISHING`, the PR service sees it at its next conditional update and closes the PR that it just opened.

Each change uses a conditional update. The state change, its event row and any outbox row commit in one transaction.

```sql
UPDATE fix_jobs SET state = 'VALIDATING', version = version + 1, updated_at = now()
WHERE job_id = :job AND state = 'GENERATING' AND attempt_no = :n AND version = :v;
-- Zero rows changed means that somebody else moved the job, so this caller stops.
```

**Architecture:**

```
 Jira --webhook--> [Ingest API] --+
   ^                              +--> [ State DB: tickets, jobs, inbox, outbox ]
   |  <--poll-- [Reconciler] -----+         |                     ^
   |                                        | outbox relay        | conditional updates
   |                                        v                     |
   |                                [ Message queue ] ---> [ Dispatchers ] --submit--> [ AI service ]
   |                                  high | normal              |                         |
   |                                     |  dead letter     takes an AI slot               |
   |                                                                                       |
   |                 [ Run poller ] <-------------- status or callback --------------------+
   |                        |
   |                        v
   |                 [ Validator sandbox ] ---> [ PR service ] ---> Git host ---> CI and reviewers
   |                                                                   |
   +------ comment and status ------ [ Status updater ] <---webhook----+
```

1. The ingest API checks the signature, stores the raw event in `inbox` and returns. A processor then reads the current issue from Jira and upserts the ticket.
2. The processor computes the fingerprint and inserts a job. The unique index makes a second ticket for the same failure join the open job.
3. The same transaction moves the job to `QUEUED` and writes an outbox row. A relay publishes the row to the queue and marks it sent.
4. A dispatcher receives the message. In one transaction it takes a free slot, moves the job to `GENERATING` and creates the attempt row.
5. The dispatcher submits the run with the key `job_id:attempt_no`, saves `ai_run_id` and acknowledges the message. This takes seconds, so nothing waits for 30 minutes.
6. The run poller reads jobs whose `next_check_at` has passed, about once per minute for each run. With 60 runs this is only 1 call per second.
7. The validator applies the patch in a sandbox and runs the failing test and its neighbors.
8. The PR service opens the PR. The status updater writes the link back to every ticket of the job.

**Deep dives:**

**1. One ticket gets one PR:**

The attempt key `job_id:attempt_no` stops a repeated submit from starting two AI runs. It cannot stop two attempts from opening two PRs, because each attempt has a different key. The PR therefore needs its own key that stays the same across attempts, and that key is the job.

The PR service follows these steps:

1. It moves the job to `PUBLISHING` and inserts the PR row with the branch `autofix/<job_id>`. A later attempt reuses the row that is already there.
2. It pushes the commit to that branch, unless the branch already holds that commit. The push names the old head commit that it expects, so a stale worker cannot overwrite newer work.
3. It lists PRs with that head branch in every state, including closed ones.
4. If it finds an open PR, it saves the number. If it finds a merged PR, it records the merge. If it finds a PR that was closed without a merge, it stops, because a person rejected the fix.
5. If it finds none, it creates the PR. If the host answers that one already exists, it reads that PR and saves the number.
6. It moves the job to `PR_CREATED`.

A check before the create is not enough alone, because two workers can both see nothing. The final guard is the Git host, which refuses a second open PR from the same branch into the same target. I would confirm this rule for the actual host. If the host lacks it, one worker must hold a lock for the job while it publishes.

An operator may want another try after a person closed the PR. The retry call then creates a new job for the same tickets, because the old branch would always lead back to the closed PR. The new job has its own branch, and the ticket still has at most one open PR.

**2. A crash after the PR was created:**

The job is still in `PUBLISHING`, and `next_check_at` is a few minutes away. The sweeper wakes it and runs the same steps again. Step 3 finds the PR by its branch, so the worker saves the number and continues. No second PR appears.

A search by PR title is weaker, because a search index can lag behind the write. A direct lookup by branch avoids that problem.

**3. AI timeouts and late results:**

A timeout on our side does not prove that the run stopped. I separate three cases:

- **The submit call timed out:** The dispatcher sends the same key again. The AI service returns the same run.
- **The run is slow:** The poller keeps waiting after 45 minutes and raises a soft alert. The hard deadline is 2 hours.
- **The hard deadline passed:** The poller cancels the run, records the attempt as `TIMEOUT` and queues attempt `n + 1` after a delay.

An old run may still finish. Its result carries attempt `n`, but the job now expects `n + 1`, so the conditional update changes zero rows. We keep the old patch in object storage for study and never publish it.

The slot is released only when the AI service confirms that the run ended. Otherwise we could have 61 active runs while the table shows 60. If the service cannot confirm this, the slot is released after a further grace period and an alert fires.

If the AI service has no idempotency key, a crash between submit and save can waste one run. The attempt check and the fixed branch still prevent a second PR.

**4. Webhook replays and ticket updates:**

- **Replay:** The delivery ID is the key of `inbox`, so the second insert does nothing.
- **Same change with a new delivery ID:** The ticket upsert applies only if `source_updated` is newer. A ticket that already has a `job_id` gets a new job only when it is reopened after a merge, or when an operator asks for one. The open-job index stops a second job in every other case.
- **Out-of-order updates:** The event is only a hint. The processor always reads the current issue from Jira, so an old event cannot restore old text.
- **Missed events:** The reconciler asks Jira every 5 minutes for issues that changed since its last cursor. It overlaps the window by 10 minutes, and repeated rows do no harm.
- **Our own comments:** They also fire webhooks. The processor drops events that our bot account caused, because they could otherwise form a loop.
- **Useful edits:** A comment does not start a new run. A changed stack trace updates the input while the job is `NEW` or `QUEUED`. A closed ticket cancels the job if no other open ticket shares it.

**5. Retries:**

| Error | Action |
|---|---|
| Network error, 429 or 5xx on submit | Retry the same attempt with exponential backoff and jitter |
| Run crashed or timed out | Start a new attempt, up to 3 |
| Patch does not apply because the base moved | Start a new attempt from the latest commit |
| Patch fails validation | Start a new attempt and include the test output |
| Ticket lacks a test name or a repository | Move to `FAILED` with a reason and ask a person |
| AI service is down | Open the circuit breaker, stop dispatching and leave the messages in the queue |

An outage must not use up attempts. A message that crashes a dispatcher 5 times goes to the dead-letter queue, and an alert fires.

**6. Which work runs first:**

One bad commit can break 5,000 tests. Without grouping, that means 5,000 x 0.5 h / 60 slots, or about 42 hours of AI work for one cause. The service uses three defenses:

- The fingerprint groups the same failure of the same test.
- A storm rule pauses a repository when one commit causes more than 50 new failures. It opens one job for that commit and notifies the owner, who will often revert it.
- A repository may use at most 20 of the 60 slots while others wait.

Before the AI starts, a cheap rerun checks that the failure still happens. If the test passes on three reruns, the job stops with the reason "flaky", and an AI slot is saved. The high queue holds failures that block a release, and the normal queue holds the rest. Dispatchers take one normal job for every three high jobs, so the normal queue cannot starve.

A message for a repository at its cap is published again with a delay. It is not counted as a failed delivery, so it cannot reach the dead-letter queue by mistake.

**7. Sharding:**

I would start with one primary and record the trigger for a change. The triggers are sustained write load above half of the tested limit, or a need to isolate teams from each other.

| Shard key | Good | Bad |
|---|---|---|
| Ticket ID | Even load and simple ticket lookup | Tickets for one failure land on different shards, so the open-job index stops working |
| Repository | Owner queries and repository caps stay on one shard | A single large repository becomes a hot shard |
| Jira project or team | Clear ownership, separate budgets and small outages | Uneven load, and a ticket can move between projects |
| Hash of repository and fingerprint | Even load, and grouping stays correct | A list for one repository must ask every shard |

I choose `hash(repo_id, fingerprint)` into 256 logical shards for jobs. Attempts, events, the PR row and the outbox live on the shard of their job, so one local transaction still covers each step. The job ID contains the shard number, so any worker can find the shard from the ID.

Tickets are sharded separately by `jira_issue_id`. A ticket and its job may then be on different shards. The ticket shard writes an outbox message, the job shard applies it once, and the job ID is sent back. The dashboard list reads a copy that is indexed by repository, and it may lag by a few seconds. If the company cares more about team isolation than even load, I would shard by team and store the team on the ticket at creation.

The slot table remains in one small global store. It handles far fewer than 100 writes per second, even at 100 times the load. Taking a slot and starting a job can then no longer share one transaction. The dispatcher first takes the slot under the key `job_id:attempt_no`, and then it updates the job on its shard. A sweeper frees a slot when its job never reached `GENERATING` for that attempt.

**8. Growth:**

- **AI slots:** They are the bottleneck. More slots, fewer useless runs and better grouping all raise throughput. More dispatchers do not.
- **Dispatchers, pollers and webhooks:** They hold no state, so we run at least three of each and add more as needed.
- **Validators:** They use real compute. We scale them by the age of the oldest job in `VALIDATING`.
- **Jira and Git limits:** Each client shares one rate limiter, and it respects the wait time that the server returns.

**9. Safety and quality of AI patches:**

- **Untrusted text:** Anyone who can file a ticket can write instructions in it. The AI run gets a short-lived token that can read one repository. It cannot push, merge or read secrets.
- **Sandbox:** The validator runs unknown code, so it has no production network access and no credentials.
- **Cheating patches:** A patch can pass by deleting or skipping the test. The validator rejects edits to the failing test unless a person allows them. It also flags edits to CI settings, access rules and dependencies.
- **Offline test set:** I would collect past failures with known human fixes and replay them before each change of the AI version. The baseline is the current version. The measures are the share of patches that pass hidden tests and the cost per passing patch.
- **Rollout:** A new AI version starts on 5 percent of jobs. Its acceptance and revert rates must hold before the share grows.
- **Feedback:** Merged, edited and rejected PRs become labels. They are biased, because reviewers saw only the patches that passed our checks.

**Trade-offs:**

| Choice | Alternative | Why I choose this |
|---|---|---|
| Submit, then poll by due time | One worker waits 30 minutes for each run | Deploys and crashes do not lose runs. The cost is a run table and a poller. |
| Database is the truth and the queue is a hint | Queue holds the state | The queue cannot answer "where is my ticket". The cost is an outbox and a relay. |
| Message queue | Only `SELECT ... FOR UPDATE SKIP LOCKED` on the job table | At this volume the table alone would work with fewer parts. The question asks for a queue, and it gives backpressure and a dead-letter path. |
| Hand-built state machine | A workflow engine | A workflow engine removes much of the retry and timer code, and I would choose it if the company already runs one. The fixed branch is still needed. |
| Our PR service opens the PR | The AI service opens it | One place controls credentials, checks and duplicates. The cost is one more service. |
| Webhook and poll | Poll only | A poll alone is simpler and can meet a 5-minute target. The webhook gives the 1-minute target. |
| Group tickets by failure | One job per ticket | Grouping saves slots. A wrong group hides a second bug, so a person can split a job. |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| Database primary fails | The standby takes over. Ingest returns errors, Jira may retry, and the reconciler finds the rest. |
| Queue loses a message | The sweeper finds jobs that stayed in `QUEUED` too long with no recent message, and it publishes them again. |
| Relay publishes twice | The second dispatcher finds that the job is no longer `QUEUED`. It resubmits only if the attempt has no `ai_run_id`, and it uses the same key. |
| Git host is down | Jobs wait in `PUBLISHING`. The patch is saved, so no AI work is lost. |
| Jira is down | Fix work continues, and status comments wait in the outbox. |
| Status updater crashes after a comment | Each comment carries the job ID. The updater looks for it before it posts again. |

I would watch these metrics:

- **Flow:** age of the oldest waiting job, slots in use, time from ticket to PR, and jobs per state.
- **AI runs:** generation time at the 50th and 95th percentiles, failure rate by error class, and cost per merged PR.
- **Correctness:** suppressed duplicates by source, and a daily audit that counts jobs with more than one open PR. The audit must return zero.
- **Usefulness:** share of PRs merged, share merged without edits, review time, and share reverted within 14 days.

The first pages go to the on-call engineer when the oldest waiting job passes 6 hours, when the failure rate doubles, or when the audit is not zero. The 6-hour limit sits above the expected 3.2-hour burst wait. A sharp rise in suppressed duplicates is a warning, because it often means that a sender is replaying events.

**Follow-ups:**

1. **Does a person review every PR?** If yes, the job moves to `NEEDS_REVIEW`, and we notify the code owner once. We send one reminder after a day and limit the open AI PRs per team, because review time becomes the next bottleneck. If no, automatic merge needs a narrow policy. It allows small patches in listed paths with all checks green, and it watches the main branch and reverts on a new failure. The approval rule and its version go into the event history.
2. **What happens on a webhook replay?** The inbox key drops it. If it arrives with a new delivery ID, the version check and the open-job index stop it.
3. **What happens on an AI timeout?** We ask for the run status first, cancel at the hard deadline and start the next attempt. A late result fails the attempt check.
4. **What happens when a worker crashes after it created the PR?** The sweeper reruns the `PUBLISHING` steps and finds the PR by branch.
5. **What happens with duplicate or out-of-order updates?** We read the current issue from Jira and apply only newer versions. An update does not start a second job.
6. **What is the idempotency key?** A common first answer is the ticket ID plus the generation attempt, with a check for an existing PR. I use the job in place of the ticket, because several tickets can share one job. There are three keys. The delivery ID protects ingestion, `job_id:attempt_no` protects the AI submit, and `job_id` protects the PR through its branch.
7. **How do you shard?** We hash repository and fingerprint for even load and correct grouping. We shard by team when isolation matters more.
8. **How do you measure health?** Queue age and failure rate show whether the service works. The merge rate and the revert rate show whether it helps.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are the coach's judgment.

- **Mid-level:** The candidate puts a queue before the slow service, draws a clear state machine and writes a sensible schema. The candidate retries safely and explains the attempt key.
- **Senior:** The candidate computes that AI slots are the limit. The candidate also sees that a key with the attempt number does not stop duplicate PRs, and walks through a crash in the publish step without help. Late results are rejected by attempt and version.
- **Staff:** The candidate questions the need to shard and gives a trigger for it. The candidate groups failures, handles a broken main branch, limits what an AI patch may touch and treats reviewer time as a limited resource. The candidate also defines how the company would decide that the service is worth its cost.

**Common mistakes:** Weak answers hold a queue message or a thread open for the whole run with no lease renewal. They claim exactly-once delivery from the queue, or they check for an existing PR and ignore the race. They also spend the hour on sharding a table that grows by about 1.5 GB per year.
