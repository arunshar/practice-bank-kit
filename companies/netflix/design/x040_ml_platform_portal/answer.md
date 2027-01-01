# x040: Web portal for an ML platform, design answer

**Short version:** The portal is a control plane. It stores records and intent, and it asks other platforms to train and serve models. Postgres holds the registry, approvals and deployments, because they need transactions. ClickHouse holds run metrics and monitoring data, because they are append-only time series. SDKs write through REST, and the browser reads through a thin GraphQL layer. A promotion is an approved, audited move of one pointer, so a rollback moves the pointer back.

**Plan for 60 minutes:**

| Minutes | Part |
|---|---|
| 0 to 5 | Questions and scope |
| 5 to 12 | Users, one journey and scale |
| 12 to 22 | REST API |
| 22 to 32 | Schema, keys and queries |
| 32 to 42 | Architecture, pages and GraphQL |
| 42 to 54 | Promotion, rollback, drift and alerts |
| 54 to 60 | Failures and trade-offs |

In the report, the interviewer cared about the front end and also enjoyed the monitoring part. I would protect time for both.

**Clarify:**

I would ask these questions first and state a default for each one.

1. Does the portal run training and serving, or does it control systems that already do? I assume that it controls existing systems.
2. Who approves a production change? I assume one reviewer who is not the requester, and two for high-risk models.
3. How many models are deployed? I assume 5,000, because the prompt does not say.
4. How fresh must metrics be? I assume a few seconds for metrics and immediate visibility for approvals.
5. Do labels come back, and how late? I assume days or weeks. This decides which alerts can measure quality.
6. Can features contain personal data? I assume yes for some projects, so I store statistics and no raw rows.
7. Which tools must the portal work with? I assume an existing training platform, a serving platform, single sign-on and a paging tool.

*Users and their work:*

| Role | Main work |
|---|---|
| ML engineer or data scientist | Compares runs, registers a version, requests promotion, answers alerts |
| Reviewer | Reads the evidence, then approves or rejects with a reason |
| Platform admin | Sets roles, quotas, policies and environments, and reads the audit log |
| Service account | Logs metrics from training jobs and registers versions from CI |

*One journey:*

1. Mia creates an experiment and starts a training job. The SDK opens a run and logs parameters, metrics and artifacts.
2. She sorts runs by validation AUC, compares the best three and registers one as version 12.
3. Automated checks test the checksum, the input schema, the offline metrics and the model card. The version becomes validated.
4. She deploys version 12 to stage. It works there.
5. She requests promotion to production. Omar sees the difference from version 11 and approves it.
6. The rollout sends 1%, then 10%, then 100% of traffic to version 12. Guardrails run at each step.
7. Monitoring starts with the rules of the model. An alert later links to the feature that drifted and to the deployment behind it.

**Scale:**

The runs, points and users come from the prompt. The 5,000 models and the peak factor of 5 are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Runs created | 200,000 / 86,400 | about 2.3 per second |
| Run metric points, low | 200,000 x 50 | 10 million per day |
| Run metric points, high | 200,000 x 500 | 100 million per day, about 1,157 per second |
| Run metric points at peak | 1,157 x 5 | about 5,800 per second |
| Requests with 100 points per batch | 5,800 / 100 | about 58 per second |
| Monitoring points, low | 5,000 x 10 / 60 | about 833 per second |
| Monitoring points, high | 5,000 x 100 / 60 | about 8,333 per second |
| Monitoring points in 30 days | 8,333 x 86,400 x 30 | about 21.6 billion |
| Hot storage at 4 bytes per point | 21.6 billion x 4 | about 86 GB for each copy |
| Page views | 10,000 x 50 / 28,800 s | about 17 per second, 87 at peak |

The 4 bytes assume good column compression, so I would measure it on real data. The 50 page views over an 8-hour day are also a guess.

I draw three conclusions:

- **The write rate is moderate:** About 14,000 points per second at peak is easy for a column store. Batching matters more than the number of servers.
- **The stored volume decides the design:** 21.6 billion rows do not belong in the same Postgres as the approvals.
- **A chart needs few points:** One series at one point per minute has 43,200 points in 30 days. A screen is about 1,000 pixels wide, so hourly rollups with 720 points are enough.

**API:**

All paths start with `/v1/projects/{project}`. Every POST that creates something takes an `Idempotency-Key` header.

```
Experiments and runs
POST  /experiments                {name, description, tags}        -> 201 {experiment_id}
GET   /experiments?q=&cursor=     -> {items, next_cursor}
POST  /experiments/{id}/runs      {name, git_sha, dataset_uri, dataset_version}
                                  -> 201 {run_id, status: RUNNING}
GET   /experiments/{id}/runs?status=&sort=-metrics.val_auc&cursor=
PATCH /runs/{id}                  {status: FINISHED, points_sent}
POST  /runs/{id}/params           {params: {lr: "0.001"}}          same value again is fine
                                                                   a new value returns 409
POST  /runs/{id}/metrics:batch    {points: [{key, step, ts, value}]}
                                  -> 202 {accepted}                at most 1,000 points
GET   /runs/{id}/metrics?key=&from_step=&to_step=&max_points=1000
POST  /runs/{id}/artifacts        {path, size, sha256}             -> {upload_url, expires_at}

Registry
POST  /models                     {name, owner_team, risk_tier}
GET   /models?q=&cursor=          -> {items, next_cursor}
POST  /models/{m}/versions        {run_id, artifact_id, input_schema, model_card}
                                  -> 201 {version, state: REGISTERED}
GET   /models/{m}/versions?state=&cursor=
POST  /models/{m}/versions/{v}:archive   {expected_revision}

Deployment and promotion
POST  /deployments                {model, version, env: dev|stage, resources}
                                  -> 202 {deployment_id, status: PENDING}
POST  /promotions                 {model, version, env: prod, strategy: {steps: [1,10,100]},
                                   guardrails, expected_generation}
                                  -> 201 {promotion_id, state: WAITING_APPROVAL}
POST  /promotions/{id}/decisions  {decision: approve|reject, reason}
POST  /models/{m}/envs/{env}:rollback    {expected_generation, reason}
                                  -> 202 {deployment_id}
GET   /models/{m}/deployments?env=&version=&cursor=

Monitoring
GET   /monitoring/series?deployment_id=&metric=&feature=&from=&to=&max_points=1000
                                  -> {resolution, complete_until, points}
POST  /alert-rules                {deployment_id, metric, feature, comparator, threshold,
                                   window, for, min_samples, no_data, severity, channel}
PATCH /alerts/{id}                {status: ACKNOWLEDGED|RESOLVED, verdict}
```

- **Long work:** Deployments return 202 and an ID. The client follows the status, so no request stays open for ten minutes.
- **Safe repeats:** The server stores the key with a hash of the body. The same key and body return the first result, and a different body returns 409.
- **Safe edits:** `expected_generation` is the number that the caller last saw. A stale number returns 409, so two people cannot overwrite each other.
- **Artifacts:** Files go straight to object storage through a short-lived signed URL. The portal checks the size and checksum before it marks a file as ready.
- **Errors:** The API returns 403 for a denied action, 404 for a project that the caller may not know about, 422 for a failed policy check and 429 for a quota.

**Data model:**

*Postgres (transactions):*

| Table | Primary key | Main fields and foreign keys |
|---|---|---|
| `users`, `teams`, `projects` | id | project: team_id, sensitivity, quotas |
| `role_bindings` | (project_id, principal_id, role) | who granted it and when |
| `experiments` | id | project_id, name, tags, created_by, unique (project_id, name) |
| `runs` | id | project_id, experiment_id, status, git_sha, dataset_version, started_at |
| `run_params` | (run_id, key) | value |
| `run_metric_summary` | (run_id, key) | experiment_id, last_step, last_value, min, max |
| `artifacts` | id | run_id, uri, sha256, size, state |
| `models` | id | project_id, name, risk_tier, unique (project_id, name) |
| `model_versions` | id | model_id, version, run_id, artifact_id, state, revision, unique (model_id, version) |
| `promotion_requests` | id | model_id, version_id, env, artifact_sha256, state, requested_by, expires_at |
| `approvals` | (request_id, reviewer_id) | decision, reason, evidence_hash |
| `deployments` | id | model_id, version_id, env, status, request_id, rolled_back_from, created_at |
| `serving_pointers` | (model_id, env) | current_deployment_id, previous_deployment_id, generation |
| `promotion_events` | id | version_id, env, from_state, to_state, actor, ts |
| `alert_rules` | id | deployment_id or model_id, rule fields |
| `alerts` | id | rule_id, series_key, status, opened_at, verdict |
| `audit_log`, `outbox` | id | append only |

*ClickHouse (time series):*

| Table | Sort key | Partition | Fields |
|---|---|---|---|
| `run_metrics` | (project_id, run_id, key, step) | month of the run start | ts, value, ingest_version |
| `monitoring_timeseries` | (project_id, deployment_id, metric, feature, ts) | day | value, sample_count, ingest_version |
| `monitoring_rollup_5m`, `_1h` | the same columns, with the bucket time | month | count, sum, min, max, quantile sketch |
| `feature_histograms` | (project_id, deployment_id, feature, hour) | day | bin_counts, empty_count, total_count |

*Queries and the index for each one:*

| Query | Index |
|---|---|
| Newest runs in an experiment | `runs (experiment_id, started_at DESC, id)` |
| Best runs by one metric | `run_metric_summary (experiment_id, key, last_value DESC, run_id)` |
| One metric of a run between two steps | the sort key of `run_metrics` |
| Deployment history of a model in prod | `deployments (model_id, env, created_at DESC)` |
| Deployment history of a version | `deployments (version_id, created_at DESC)` |
| Reviews that are waiting | partial index on `promotion_requests (project_id, created_at)` for open rows |
| One monitoring series over 30 days | the sort key of `monitoring_rollup_1h` |

- **Summary table:** A list of runs must not scan 100 million points a day. The consumer updates the summary, and a job recomputes it from `run_metrics` when the run ends.
- **Growth:** With 10 metric names per run, the summary gains 2 million rows per day. I would partition `runs` and the summary by month. Postgres then needs the month in their primary keys, so the run ID carries its start month.
- **Duplicates:** The queue can deliver a point twice. `ReplacingMergeTree` keeps the newest row for a sort key, but it does so later, during merges. Queries must therefore pick the newest row themselves with `argMax`.
- **Project ID everywhere:** Each table carries `project_id`. It drives isolation, quotas and deletion.

**Architecture:**

```
 browser (React)         training jobs, CI, SDK          serving platform
      |                          |                              |
      v                          v                              | feature statistics,
 +-----------+            +-------------+                       | latency, errors
 | GraphQL   |            | REST API    |                       |
 | read layer|            | auth, quota |                       |
 +-----+-----+            +--+-------+--+                       |
       |   same services     |       | metric batches           |
       +---------+-----------+       v                          v
                 v               +------------------------------------+
   +---------------------------+ |        Kafka, by run or by         |
   | experiment, registry,     | |        deployment                  |
   | promotion, alert services | +---------+----------------+---------+
   +------+-------------+------+           v                v
          |             |            +-----------+   +--------------+
          v             v            | writer    |   | drift jobs   |
   +------------+  +---------+       | batches   |   | alert checks |
   | Postgres   |  | object  |       +-----+-----+   +---+------+---+
   | + outbox   |  | storage |             v             |      v
   +------+-----+  +---------+       +------------+ <----+   pager,
          |                          | ClickHouse |          chat
          v                          +-----+------+
   +----------------+                      | after 30 days
   | workflow       |---> serving          v
   | engine         |     platform   cold object storage
   +----------------+
```

- **Metric path:** The API checks the caller and the quota, writes the batch to Kafka and returns 202. A writer groups points into large inserts, because ClickHouse handles many small inserts badly.
- **Why a queue at this rate:** Kafka is not needed for the volume. It holds data while ClickHouse is down, and it feeds both storage and alerts.
- **Control path:** The service changes Postgres and adds an outbox row in one transaction. A relay sends the event to the workflow engine. A crash cannot leave a saved promotion without its event.
- **Independence:** Serving never calls the portal to answer a prediction. A portal outage stops new changes, and live models keep running.

**Deep dives:**

**1. Pages and front-end structure:**

| Page | Address | What it shows |
|---|---|---|
| Home | `/` | My runs, my open reviews, my firing alerts |
| Experiment list | `/p/{project}/experiments` | Search, tags, owner, last activity |
| Experiment | `/p/{project}/experiments/{id}` | Table of runs with filters, sorting and column choice |
| Compare runs | `.../compare?runs=a,b,c` | Parameter differences and overlaid curves |
| Run detail | `.../runs/{id}` | Status, parameters, charts, artifacts, code and data version |
| Model | `/p/{project}/models/{m}` | Versions and what runs in dev, stage and prod |
| Version | `.../versions/{v}` | Lineage, checks, model card, approvals, request button |
| Deployment | `.../deployments/{id}` | Rollout steps, guardrails, event list, rollback button |
| Monitoring | `.../monitoring?env=prod&range=7d` | Health, drift heatmap, feature detail, alerts |
| Admin | `/admin` | Roles, quotas, policies, audit search |

- **State:** Filters, sort order and time range live in the URL, so a link shows a colleague the same view. Server data lives in the GraphQL client cache. Only small things, such as an open menu, live in component state.
- **Large tables:** The page loads 50 rows at a time and draws only the visible rows.
- **Charts:** The server reduces each line to at most 1,000 points and keeps the minimum and maximum of each bucket. A plain average would hide a spike.
- **Live updates:** A run page and a deployment page use server-sent events, because data flows one way. The browser falls back to polling every 10 seconds.
- **Partial failure:** Each panel loads and fails by itself. If ClickHouse is slow, the version page still shows approvals.
- **Late responses:** The page cancels the old request when the user changes a filter. Otherwise an old answer could replace a newer one.
- **Risky buttons:** The page shows a rename at once and undoes it on error. A promotion or rollback waits for the server. Its dialog shows the old version, the new version and the environment.
- **Access for all users:** Tables work with the keyboard, and status uses text as well as color.

**2. GraphQL:**

```graphql
type Query {
  experiment(id: ID!): Experiment
  model(id: ID!): Model
  reviewQueue(first: Int!, after: String): PromotionConnection!
}
type Experiment {
  id: ID!
  name: String!
  runs(filter: RunFilter, sort: RunSort, first: Int!, after: String): RunConnection!
}
type Run { id: ID! status: RunStatus! owner: User! summaryMetrics(keys: [String!]!): [Metric!]! }
type Model { id: ID! name: String! versions(first: Int!, after: String): VersionConnection!
             serving(env: Env!): Deployment }
type Mutation {
  requestPromotion(input: RequestPromotionInput!): PromotionPayload!
  decidePromotion(input: DecidePromotionInput!): PromotionPayload!
  rollback(input: RollbackInput!): DeploymentPayload!
  saveAlertRule(input: AlertRuleInput!): AlertRulePayload!
}
```

- **Boundary:** Queries read and never change anything. A mutation names one user action, and it returns the changed object plus a list of user errors. Metric logging stays in REST, because the SDK sends large, simple batches.
- **N+1:** A list of 50 runs with owner and metrics would make 1 + 50 + 50 = 101 calls. A per-request loader collects the IDs and makes 3 calls.
- **Loader scope:** The loader lives for one request only. A shared loader could give one user data that was loaded for another.
- **Authorization:** The domain services check permission on every object, so REST and GraphQL follow the same rules. A check only at the top query is not enough, because a nested field can reach another project.
- **Paging:** The cursor holds the last sort value and the ID, such as (0.914, run_88). The next page starts after that pair. Offsets get slow and skip rows when new runs arrive. A live run can still move when its metric changes, so the page offers a refresh.
- **Caching:** The browser cache stores objects by type and ID, so one update changes every view. The server caches chart data for closed time ranges. The cache key includes the project, and the permission check runs before the lookup.
- **Limits:** The server limits depth, page size and total query cost. The production site may send only registered queries.

**3. States of a model version (follow-up 1):**

The six words in the prompt mix two facts. Registered, validated, approved and archived describe the version. Deployed and production describe where it runs. One version can run in stage and prod at once, and a rollback changes the place and leaves the version alone. I store them separately.

```
 version:    REGISTERED --checks pass--> VALIDATED --approval--> APPROVED --> ARCHIVED
                  |                          |
                  +--checks fail--> FAILED   +--rejected--> stays VALIDATED, with the reason

 deployment: PENDING -> ROLLING_OUT -> ACTIVE -> SUPERSEDED
                             |            |
                             +-> FAILED   +-> ROLLED_BACK
```

The page still shows one familiar word, and a rule derives it:

| Shown word | Rule |
|---|---|
| production | it has an ACTIVE deployment in prod |
| deployed | it has an ACTIVE deployment in dev or stage only |
| approved, validated, registered, archived | the state of the version itself |

- **Transition table:** Code holds the allowed moves, the role and the check for each one. Any other move returns 422.
- **Concurrent moves:** The update says `WHERE id = ? AND state = ? AND revision = ?`. If no row changes, someone else moved first, and the API returns 409.
- **One transaction:** The state change, the event, the audit row and the outbox row commit together.
- **Lost approval:** When an approval expires or becomes void before the rollout, the version returns to VALIDATED.
- **Archive rule:** Any version that is not in use can be archived. A version that is active or is the rollback target cannot be archived.
- **Immutability:** Nobody can change the artifact, schema or lineage of a version. A fix becomes a new version.

**4. Approval and rollback (follow-up 2):**

*Approval:*

1. The request stores the version, the artifact checksum, the environment and a hash of the evidence that the reviewer sees.
2. The policy depends on risk. A low-risk model needs one reviewer, and a high-risk model needs two.
3. The requester cannot approve. The server enforces this rule, and hiding the button is only a convenience.
4. An approval expires after 14 days. New evidence or a new artifact makes it void.
5. The workflow checks the approval again just before the rollout, because roles and evidence may have changed.
6. A unique partial index allows one open production request per model.

*Rollout:* The workflow starts new replicas, waits for health and moves traffic through 1%, 10% and 100%. Each step has an ID such as (deployment_id, step), so a retry does not repeat its effect. A reconciler compares the recorded state with the serving platform every minute and repairs differences.

*How long a canary step needs:* Suppose errors rise from 0.1% to 0.5%. A two-sided test at 5% significance and 80% power needs about 2,900 requests in each arm. I compare the canary with an equal-sized random sample of the old version's requests from the same period. A model with 100 requests per second sends 1 per second to a 1% canary, so this takes about 49 minutes. Using all of the old version's traffic as the comparison would need fewer canary requests, so the equal-sized plan is the cautious one. A step should therefore wait for enough samples as well as enough time. The controller looks many times, so it should use a sequential test.

*Rollback:*

1. The command creates a deployment row for the previous version, with `rolled_back_from` set. It moves `serving_pointers` to that row and raises the generation. The new row takes over the warm replicas of the old one, and the bad deployment becomes ROLLED_BACK.
2. The old replicas stay warm for 24 hours after a rollout, so traffic can return within a minute or so. That time is a goal to test.
3. A rollback needs no new approval, because that version was approved before. It does need a role, a reason and an audit row.
4. The system checks that the old version can still read the current feature schema. Teams add new features beside old ones until the warm period ends.
5. Automatic rollback uses fast, clear signals, which are errors, latency and invalid outputs. Drift alone pages a person, because the old model would see the same drifted data.

**5. Drift and data quality (follow-up 3):**

*What to compute:* The serving side counts values per feature into fixed bins and sends only the counts, every 5 minutes. A job merges them into hourly rows and skips any window that it has already counted. The bins come from the training data and stay frozen for that version. Hourly counts add up to a daily histogram without raw rows.

- **Percent empty:** This is `empty_count / total_count`. With 1,080 empty values in 12,000 rows, it is 9%. If training had 1%, a source has probably broken.
- **Other quality checks:** I also track values outside the valid range, unseen categories, wrong types, row count and data age.
- **PSI:** For each bin, take the live share `a` and the training share `e`. PSI is the sum of `(a - e) x ln(a / e)`.

| Bin | Training share | Live share | Term |
|---|---|---|---|
| 1 | 0.20 | 0.10 | 0.0693 |
| 2 | 0.20 | 0.15 | 0.0144 |
| 3 | 0.20 | 0.20 | 0.0000 |
| 4 | 0.20 | 0.25 | 0.0112 |
| 5 | 0.20 | 0.30 | 0.0405 |
| Sum | 1.00 | 1.00 | 0.135 |

A common rule reads PSI under 0.1 as stable, 0.1 to 0.25 as a moderate shift and above 0.25 as a large shift. These limits are habits and not laws. Three details matter:

- **Empty bins:** A share of zero breaks the logarithm. I add 0.5 to each count before I compute shares.
- **Missing values:** They get their own bin, or I compute PSI on present values and report percent empty beside it. I choose the second way, so one fault does not raise two alarms.
- **Small samples:** Random noise alone gives a PSI of about (bins - 1) x (1/n + 1/m), for n live rows and m training rows. With 10 bins, 200 live rows and 100,000 training rows, that is 0.045 on average, and 5% of samples pass about 0.085. With 1,000 rows the average is 0.009. I require at least 1,000 rows and otherwise show "not enough data".

*Three kinds of change:* Input drift means that the features moved. Prediction drift means that the scores moved. Concept drift means that the link between features and outcome moved, and only labels can prove it. The page names the kind, so nobody reads input drift as a proven loss of quality.

*How to show it:*

- The top row shows traffic, errors, latency, percent empty and score drift.
- A heatmap has features as rows and days as columns, with the most important features first.
- A click opens both histograms, the percent empty line and the history of the feature.
- Vertical marks show deployments, so a person can see whether a change started with a release.

*How to alert:* Suppose 5,000 models have 50 features each and I test every hour. That is 6 million tests per day. A false rate of only 0.1% gives 6,000 false alarms daily. I therefore take these steps:

1. PSI runs once per day, which cuts the tests to 250,000 and the false alarms to about 250 across 1,000 teams.
2. A drift rule must hold for two windows in a row, and it covers the most important features by default.
3. Alerts for one model and one cause are grouped into one message.
4. Percent empty and row count run every 5 minutes, because a broken source needs fast action.
5. Only user impact pages at night. Drift opens a ticket.

A rule moves from OK to PENDING, then FIRING, then RESOLVED. A unique index on the rule and series for open alerts prevents duplicates. Missing data has its own setting, because silence can mean that the reporter died.

**6. The store for time series (follow-up 4):**

I choose ClickHouse for both run metrics and monitoring.

| Choice | Good for | Reason I pass or pick |
|---|---|---|
| Plain Postgres | One simple system | It would work at first. 21.6 billion rows and their indexes would hurt the approval tables |
| TimescaleDB | SQL, joins, moderate volume | This is my choice if the team knows Postgres and has fewer than about 500 models |
| Prometheus style store | Live service metrics and alerts | It handles many label values badly, and run IDs create endless new series |
| Druid | Fast grouped queries over events | It is a good fit too, and I would use it if the company already runs it |
| ClickHouse (chosen) | Large scans, compression, SQL, many distinct IDs | It needs batching and careful handling of duplicates |

- **Why it is fast:** The sort key puts one series together on disk. A 30-day chart reads 720 hourly rows for one series.
- **Resolution:** The API picks the finest level that stays under 1,000 points. Six hours use 1-minute data with 360 points. One day uses 5-minute data with 288 points. Thirty days use 1-hour data with 720 points.
- **Rollups and duplicates:** An insert-time view would count a repeated point twice. A job reads deduplicated raw data five minutes behind and replaces the whole bucket. Late points mark their bucket for another pass.
- **Percentiles:** Nobody can average p99 values. The rollup keeps a mergeable sketch.
- **Cold data:** Raw monitoring points move to object storage after 30 days. Hourly rollups stay hot for 13 months, so a yearly comparison still works.

In the interview I would ask which stores already exist. Netflix has publicly described its own metrics system, Atlas, and its use of Druid. Reusing one of them could beat a new system. This point comes from public knowledge and not from the report.

**7. Access, isolation and quotas:**

- **Roles:** Viewer, contributor, reviewer and admin are granted per project. The right to approve is separate from the right to deploy.
- **Second barrier:** Postgres row-level security also filters by project, in case a service forgets a check.
- **Sensitive projects:** They get their own encryption key and storage bucket, and downloads need a reason that is logged. Rare category names could identify people, so any category with fewer than 50 rows goes into "other".
- **Secrets:** The API scans parameters for likely keys and rejects them.
- **Audit:** The audit row commits with the change. A copy goes to write-once storage, so an admin cannot quietly edit history.
- **Quotas:** Each project has limits for points per second, metric names per run, storage and live deployments. The API returns 429 with a wait time. A runaway loop in one team then cannot fill the shared queue.

**8. Consistency, retries and events:**

| Data | Guarantee | Way to get it |
|---|---|---|
| Approvals, pointers, roles | Strong, visible at once | Postgres primary and transactions |
| Run lists | Reader sees own writes | Read the primary for a few seconds after a write |
| Metrics and charts | Seconds late | Kafka, with a "complete until" time on each chart |
| Notifications | At least once | Outbox and a dedupe key |

A finished run can still have points in the queue. The SDK sends `points_sent` at the end, and the page shows "still loading" until the stored count matches. Both sides count distinct pairs of metric and step, because a step that is sent twice is stored once. The SDK also keeps a small local buffer and retries with growing, random delays. A portal failure must never stop a training job.

**ML design of the monitoring:**

- **Framing:** The task is to decide whether a deployed model needs attention now. The output is a ranked list of problems per model. This is anomaly detection with very few confirmed examples.
- **Labels:** The label is the verdict that an engineer gives when closing an alert, such as real problem, expected change or false alarm. Incidents that no alert caught are the missing positives, so I also link incident reports. For the served models, their own true outcomes arrive late through a join on the prediction ID.
- **Features:** I use percent empty, PSI per feature, score shift, row count, data age, error rate, latency, hour of the week and time since the last deployment. Feature importance gives the weights.
- **Baseline:** Fixed limits come first, such as percent empty more than 2 points above training. They are easy to explain and need no training data.
- **Better model:** The next step compares each series with the same hour in past weeks and uses a robust spread. After a few thousand verdicts, a small gradient boosted model can rank alerts. It ranks only, and it never hides a rule about safety.
- **Offline metrics:** I replay three months of history and measure precision, recall on known incidents, delay to detection and alerts per team per week. I also inject faults, such as a feature set to empty, because real incidents are rare. The split is by time.
- **Online metrics:** I track the share of alerts that led to action, median time to detect, muted rules and incidents found by users first. For the portal itself, I track time from registration to production, the rollback rate and weekly active teams.
- **Serving:** Fast checks run on the stream. Errors and latency run each minute, and percent empty and row count run every 5 minutes. Drift jobs run daily in batch. Both write results to the same alert table.
- **Feedback loops:** A verdict exists only for alerts that fired, so I send a small random sample of quiet models for review. A served model also shapes its own training data, so a team should keep a small random or logged-probability slice where the product allows it. The drift baseline must not follow live data by itself, because slow decay would then look normal.
- **Safety:** Automatic action is limited to pausing a canary or returning to the last good version. Retraining creates a new version that goes through the same checks and approval. The page also shows results by user segment, so a loss in a small group does not vanish in the average.

**Trade-offs:**

| Decision | I choose | Cost | When I would change |
|---|---|---|---|
| REST or GraphQL | REST for machines, GraphQL for the browser | Two entry points | A small team should ship REST only |
| One store or two | Postgres and ClickHouse | Two systems to run | Below about 500 models, one Postgres with TimescaleDB is enough |
| Build or extend MLflow | Build the portal, keep the SDK calls compatible with MLflow | Work on compatibility | With few users, extend MLflow first |
| 202 for metrics | Fast, safe during storage faults | Charts lag by seconds | A small run could write directly |
| Services | One service with clear modules, plus workers | Shared releases | Split when teams or load need it |
| Automatic rollback | Only on errors, latency and invalid outputs | People must judge drift | Add quality when labels arrive within the canary period |
| Approval | Required for prod only | It slows a release | Low-risk models can use an automated policy |

**Failure modes and monitoring:**

| Failure | How I see it | What happens |
|---|---|---|
| ClickHouse is down | Insert errors, growing Kafka lag | Points wait in Kafka, and charts show their last complete time |
| Kafka is down | Failed writes | The SDK buffers and retries, and training continues |
| Postgres primary fails | Health check | A standby takes over, and changes pause for a short time |
| The workflow worker dies in a rollout | Missing heartbeat | Another worker continues from the last saved step |
| The record and the serving platform disagree | Reconciler | It repairs known cases and alerts on the others |
| Two people promote at once | Unique index, generation check | The second person gets 409 and sees the first change |
| An artifact is damaged | Checksum | The version fails its checks |
| One team floods the API | Quota use per project | Only that team gets 429 |
| The alert checker stops | A test rule that must fire every 5 minutes | A separate system pages the platform team |
| The portal is down | Outside probe | Live models continue, and a command line tool can still roll back |

- **Service goals:** I aim for 99.9% availability for the control API and p95 under 1 second for 30-day charts. A metric point should be visible within 30 seconds for 99% of points.
- **Browser health:** I track page load time, script errors and failed queries for each page.
- **Tests:** I would test the transition table fully, run contract tests between the SDK and the API, and test in every release that one project cannot read another.

**Follow-ups:**

The first four came from the write-up, and 5 to 7 were spoken in the round. The rest are practice questions that I added.

1. **States of a version:** Deep dive 3 answers this. I keep approval on the version and location on the deployment, and I derive the shown word.
2. **Approval and rollback:** Deep dive 4 answers this. An approval is tied to one checksum, and a rollback moves a pointer to a warm, approved version.
3. **Drift, quality and alerts:** Deep dive 5 answers this. I send bin counts every 5 minutes, compute PSI daily and percent empty often, and group alerts.
4. **Time series store:** Deep dive 6 answers this. I choose ClickHouse for volume and many IDs, with rollups for charts.
5. **Promises and async/await:** Async/await is a clearer way to write code that uses promises. A promise chain handles errors with `.catch`, and an async function uses `try` and `catch` around `await`. On the monitoring page, `Promise.allSettled` lets one panel fail without the others.
6. **Closures:** A closure is a function that keeps access to the variables around it. A debounced search box uses one to remember its timer.
7. **Event loop:** The engine finishes the current task, then runs all waiting microtasks, such as promise callbacks. It then takes the next macrotask, such as a timer. A long loop blocks the page, so I would move heavy chart work to a web worker. Entry x044 has more detail.
8. **What would you build first?** I would ship tracking, the registry and a read-only monitoring page. Promotion with approval and rollback follows. Drift ranking comes last, because it needs verdicts.
9. **How do you move teams from MLflow?** I would accept MLflow client calls, import old runs in the background and keep the old IDs as tags.
10. **Someone asks which models used a bad dataset. What do you do?** I follow the dataset version to its runs, then to versions, then to active deployments. An index on `runs (project_id, dataset_version)` makes this quick.
11. **How do you delete a team's data?** I archive the project, stop its deployments, drop its rows by project ID and delete its bucket path. Audit rows stay for the legal period.

**What a strong answer shows at each level:**

The report has no level, so these bands are coaching judgment.

- **Mid-level:** The candidate names the users, gives clean REST calls and a correct schema, and draws the pages. The candidate knows that metrics and approvals need different stores.
- **Senior:** The candidate also shows the arithmetic, handles repeats and concurrent changes, and explains N+1 and cursor paging with an example. The candidate can compute PSI by hand and designs rollback without a prompt.
- **Staff:** The candidate separates approval state from deployment state and explains the reason. The candidate limits alert noise with numbers, says what a canary cannot prove, and argues for reuse of existing systems. The candidate also gives a delivery order and measures of adoption.
- **Weak at any level:** The candidate draws only boxes for services and never shows a page, a table or a request. Another weak sign is a claim that drift proves a worse model.
