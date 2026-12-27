# a164: ML platform for training, online inference and batch inference, design answer

**Short version:** I split the platform into a control plane that stores intent and a data plane that does the work. Training, online serving and batch scoring run in separate compute pools, and they meet at one model registry with immutable versions. A deployment is only a pointer to a version, so rollback moves traffic and rebuilds nothing. Online serving keeps models warm and scales on load. Batch scoring splits data into partitions, retries them freely and publishes one manifest at the end.

**Plan for 30 minutes:** I would spend 4 minutes on questions, 3 on scale, 6 on the overall picture and 14 on the two inference paths and the rollout. I would keep the last 3 for failures and trade-offs. The reported follow-up was about inference, so I would keep training short unless the interviewer asks for more.

**Clarify:**

I would ask these questions first, and I would state a default for each one.

1. Who uses the platform, and do the teams trust each other? I assume 100 internal teams, and I treat their training code as untrusted.
2. How many training jobs run per day, and how large is the largest? I assume 5,000 per day and up to 64 GPUs.
3. What is the online latency target, and does it include feature lookups? I assume a server-side p99 under 100 ms without the lookup.
4. How many models are online, and how is traffic spread? I assume 2,000 models, with 80% of traffic on 20 of them.
5. How fresh must batch results be? I assume that 1 billion records must finish in 2 hours.
6. How soon do true labels arrive? I assume weeks. This answer decides what a canary can check.
7. Are large language models in scope? I assume that they are a later extension.

**Scale:**

The source gives no volumes, so every input here is my assumption.

*Training*

| Quantity | Arithmetic | Result |
|---|---|---|
| Small jobs | 4,000 x 1 GPU x 2 h | 8,000 GPU-hours per day |
| Medium jobs | 900 x 8 GPUs x 4 h | 28,800 GPU-hours per day |
| Large jobs | 100 x 64 GPUs x 8 h | 51,200 GPU-hours per day |
| Total | 8,000 + 28,800 + 51,200 | 88,000 GPU-hours per day |
| GPUs busy on average | 88,000 / 24 | about 3,670 |
| GPUs needed at 70% use | 3,670 / 0.7 | about 5,240, or 655 nodes of 8 |
| Job submissions | 5,000 / 86,400 s | about 0.06 per second |

The 100 largest jobs are 2% of the jobs and use 58% of the GPU time (51,200 / 88,000). The scheduler is hard because of these jobs. The submission rate is tiny, so one relational database can hold all job state.

*Online inference*

| Quantity | Arithmetic | Result |
|---|---|---|
| Capacity of one 4-core replica | 4 cores / 0.012 s mean compute | about 333 requests per second |
| Planned load at 60% use | 333 x 0.6 | 200 requests per second |
| Replicas for the top 20 models | 40,000 / 200 | 200 |
| Same, able to lose one zone of three | 200 x 1.5 | 300 |
| Traffic per middle model | 10,000 / 180 | about 56 requests per second |
| Replicas for 180 middle models | 180 x 3, one per zone | 540 |
| Tail models with 2 copies each | 1,800 x 0.5 GB x 2 | 1.8 TB of memory |
| Shared hosts for the tail | 1,800 GB / 32 GB | about 57 hosts |

The minimum replica count costs more than the traffic does. The middle models need 540 replicas for 20% of the traffic, and the top models need 300 for 80%. If each tail model also had 2 private replicas, that would add 3,600. Hosting many small models on shared machines is therefore the main way to save money.

*Batch inference*

| Quantity | Arithmetic | Result |
|---|---|---|
| Input size | 1,000,000,000 x 1 KB | 1 TB |
| Partitions of 256 MB | 1 TB / 256 MB | about 3,900 |
| Records per partition | 256 MB / 1 KB | about 256,000 |
| Time per partition at 5,000 records per second | 256,000 / 5,000 | about 51 s |
| Total work | 1,000,000,000 / 5,000 | 200,000 worker-seconds |
| Workers for 2 hours | 200,000 / 7,200 | 28 |
| Workers with 20% spare | 28 x 1.2 | 34 |

A partition takes about a minute, so a lost spot machine wastes at most a minute of its work. Loading a 500 MB model at 250 MB per second takes 2 seconds, which is small next to 51 seconds.

*Prediction logs:* The average day has 20,000 x 86,400 = 1.73 billion predictions. A compact 200-byte record for each one is about 346 GB per day. A 1% sample of redacted 2 KB inputs adds about 35 GB per day.

**API:**

```
POST /v1/training-jobs
  headers: Idempotency-Key
  body: {image | source_bundle, command, hyperparameters,
         data: {uri, version}, resources: {gpu_type, gpus_per_node, nodes, memory},
         checkpoint_uri, output_uri, max_retries, priority}
  201 {job_id, state: QUEUED}
  200 same key and same body returns the same job
  409 same key and a different body

GET  /v1/training-jobs/{id}            state, attempt, reason, metrics
GET  /v1/training-jobs/{id}/logs?cursor=
POST /v1/training-jobs/{id}/cancel

POST /v1/models/{name}/versions        {training_job_id, artifact_uri, checksum,
                                        input_schema, metrics}
POST /v1/models/{name}/versions/{v}/approve

PUT  /v1/endpoints/{name}              {model, version, expected_generation,
                                        canary_steps, guardrails, min_replicas, max_replicas}
POST /v1/endpoints/{name}/rollback
POST /v1/endpoints/{name}/predict      {request_id, inputs}
                                       returns {prediction, model_version, fallback_used}

POST /v1/batch-jobs                    {model, version, input_uri, input_snapshot,
                                        output_uri, partition_size, max_bad_record_rate}
GET  /v1/batch-jobs/{id}               {state, done, total, failed, records_per_s, eta}
```

The batch call requires an exact version number. It rejects a label such as "latest", because a retry could then mix two models in one output.

**Data model:**

I keep control state in a relational database, and I keep large immutable files in object storage.

| Record | Key | Main fields |
|---|---|---|
| training_job | job_id | tenant, spec, spec hash, state, current attempt, lease expiry |
| job_attempt | (job_id, attempt) | nodes, start, end, exit reason, last checkpoint |
| model_version | (model, version) | artifact URI, checksum, schema version, data version, code hash, metrics, training job, state |
| endpoint | endpoint name | tenant, desired traffic weights, generation, guardrails, replica limits |
| revision | revision_id | endpoint, model version, runtime image, health |
| batch_job | batch_job_id | pinned version, input snapshot, state, published manifest |
| batch_partition | (batch_job_id, partition_id) | state, attempt, lease expiry, output checksum |
| audit_event | append only | actor, action, target, time |

- **Consistency:** Job state, registry state and endpoint state need transactions. Logs and metrics can arrive a few seconds late.
- **Immutable versions:** Nobody can change the artifact or the metadata of a version after registration. Only its approval state moves, through CANDIDATE, APPROVED and RETIRED.
- **One version per training output:** A unique constraint on (training_job_id, output_name) makes registration safe to repeat. A retry gets the existing version back.
- **Lineage:** Each version stores its code hash, data version, hyperparameters and image digest. Someone can then answer which models used a bad dataset.

**Architecture:**

```
 scientists                                              client services
     |                                                          |
     v                                                          v
+---------------- CONTROL PLANE ----------------+     +-------------------+
| API gateway: login, roles, quotas             |     | inference gateway |
| job service + workflow engine + queue         |     | auth, rate limit  |
| scheduler + quota manager                     |     +---------+---------+
| model registry                                |               |
| deployment controller ---- traffic weights ---+----> +--------v--------+
| batch planner                                 |      | inference router|
| relational DB + audit log                     |      | cached weights  |
+-------+-----------------------+---------------+      +---+---------+---+
        |                       |                      99% |      1% |
        v                       v                          v         v
+---------------+      +----------------+          +---------+  +---------+
| TRAINING POOL |      | BATCH POOL     |          | rev v41 |  | rev v42 |
| GPU/CPU gangs |      | spot workers   |          | replicas|  | canary  |
+---+-------+---+      +---+--------+---+          +--+---+--+  +--+---+--+
    |       |              |        |                 |   |        |   |
    |       |  checkpoints |        | partitions      |   +---+----+   |
    v       v              v        v                 |       v        |
 logs   +----------------------------------+          |  online feature|
 and    | OBJECT STORE: data snapshots,    |<-- load -+  store         |
 metrics| images, checkpoints, artifacts,  |                           |
        | batch output + manifests         |<---- prediction log ------+
        +----------------------------------+
                         |
                         v
          label join, drift checks, retraining trigger
```

- **Control flow:** The API writes the desired state. Controllers read it, compare it with what is running and act on the difference. A controller can crash and start again because the desired state is in the database.
- **Data flow:** Training data and model files move directly between object storage and the workers. They never pass through the control plane.
- **Separation:** Serving continues when the control plane is down. Routers keep the last good weights in memory and on disk, and replicas already hold their models. Only new jobs and deployments wait.

**The path of one model:**

1. A scientist submits a job. The job service checks permission, quota and the spec, and it writes the job and an outbox row in one transaction.
2. The scheduler reserves all needed nodes and starts the workers with short-lived credentials.
3. Workers read a fixed data snapshot, send heartbeats, stream logs and write checkpoints.
4. An evaluation step scores the model on held-out data and compares it with the baseline and the current production version.
5. The workflow registers a CANDIDATE version with its checksum and lineage.
6. An owner or a policy approves the version, and the audit log records it.
7. An endpoint update starts a canary, or a batch job pins the version and scores a dataset.
8. Predictions are logged with the version, joined with labels later and used in the next training run.

**Deep dives:**

**Online inference:**

*Request path.* The gateway checks identity, request size and rate. The router picks a revision by weight, using a hash of a stable key such as the account ID. The same account then stays on one version during a canary. The replica checks the input against the schema, reads online features if needed, predicts and responds.

*Latency budget.* I plan the server time like this:

| Step | Budget |
|---|---|
| Gateway and router | 8 ms |
| Queue and micro-batching | 10 ms |
| Input checks and transforms | 5 ms |
| Model compute | 40 ms |
| Response | 2 ms |
| Reserve | 35 ms |
| Total | 100 ms |

The step percentiles do not add exactly, so the budget is a planning tool. The alert uses the measured end-to-end p99. The feature lookup has its own 25 ms timeout and its own graph. I would tell the interviewer that the caller still feels that time, so I report the total as well.

*Loading and readiness.* A replica is ready only after it has verified the checksum, loaded the model and answered a test request. A running process is not enough. The replica also runs warm-up requests, because the first predictions are often slow.

*Autoscaling.* A new replica on a new node can take about two minutes, which is too slow for a sudden spike. I therefore scale on in-flight requests per replica, which rises before latency does. I also keep spare capacity. With a third of the replicas as zone spare, normal peak load is about 133 requests per second per replica, or 40% of capacity. CPU use alone is a poor signal for models that wait on a GPU or a feature store.

*Overload.* Each model and each tenant has a concurrency limit. The replica queue is short, and a request that cannot meet its deadline is rejected at once. The client then uses its fallback, such as a rule or the last cached score. Retries have a budget so that they do not double the load.

*The long tail.* The 1,800 quiet models share about 57 hosts. A host loads a model on demand and evicts the least recently used one. Requests for one model go to the same few hosts, so the model usually stays in memory. An owner who cannot accept a cold start pays for dedicated replicas.

**Rollout and rollback:**

1. The controller checks the approval state, the input schema and the runtime image.
2. It starts a new revision and waits for readiness in every zone.
3. The new revision can first receive a copy of live traffic in shadow mode. Its answers are logged and never returned.
4. Traffic then moves to 1%, 10% and 100%. The old revision stays warm until the bake period ends.
5. The controller rolls back when a guardrail fails. It sets the weight of the last good revision to 100%.

*Concurrent changes.* An endpoint update carries the generation that the caller read. The database accepts it only if the generation has not changed. Two people therefore cannot overwrite each other, and a delayed controller cannot restore old weights.

*Move by sample size as well as time.* Suppose errors rise from 0.1% to 0.5%. A standard two-sided test at 5% significance and 80% power needs about 2,900 requests per arm. A top model receives 40,000 / 20 = 2,000 requests per second, so a 1% canary collects that in about 2.5 minutes. A middle model sends only 0.56 requests per second to a 1% canary, so it needs about 87 minutes. A fixed 10-minute step would prove nothing there. Small models should start at 10%, which takes about 9 minutes. The controller looks many times, so it should use a sequential test.

*Quality needs a different gate.* Suppose fraud precision falls from 0.82 to 0.78. The same test needs about 1,560 labeled flagged cases per arm. If 1% of requests are flagged, that is about 156,000 canary requests, or 2.2 hours at 20 requests per second. The labels then arrive weeks later. The canary can therefore check errors, latency, score distribution and flag rate. It cannot check precision in time. Offline evaluation and shadow comparison must cover quality before the rollout, and a delayed label report covers it afterwards.

*Data compatibility.* Rollback is safe only if the old version can still read its features. New features are added next to old ones, and an old feature stays until no live or rollback version uses it.

**Batch inference:**

1. The planner fixes the input snapshot and the model version, and it writes one row per partition.
2. A worker claims a partition with a lease and an attempt number. It keeps the model loaded across partitions.
3. The worker scores records in vectorized batches and writes to a path that includes its attempt number.
4. The worker creates a completion marker for (batch_job_id, partition_id, model_version) with a create-if-absent write. The marker holds the output path, the row count and the checksum.
5. When all markers exist, a commit step checks row counts and writes an immutable manifest file. One conditional database update then points the job record at that file. Readers use only the published manifest.

*Reason for the attempt number.* A worker can lose its lease during a long pause and then wake up. Two workers would then write the same partition. Separate attempt paths keep their files apart, and only one marker can exist. The loser's files are never listed in the manifest, and a cleanup job deletes them later.

*Other target stores.* Some users want results in a key-value table. The loader reads the published manifest and writes each row by record key together with a job sequence number. A conditional write rejects an older sequence, so repeated and late writes do no harm. Readers can see a half-loaded table, so a user who needs one clean switch should load a new table and then change an alias.

*Bad records.* A record that fails to parse goes to an error file with its reason. The job fails if the bad share is over a limit such as 0.1%. A partition that fails three times stops the job, because the cause is probably the data or the model.

*Progress.* Progress equals finished partitions divided by all partitions. The estimate of time left uses recent throughput. Near the end, the planner starts a second copy of the slowest partitions, and the marker rule makes that safe.

*Resources.* Workers scale on waiting partitions, the deadline and the tenant quota. They run on spot machines. Some on-demand machines join when the deadline is at risk.

**Online and batch side by side:**

| Area | Online | Batch |
|---|---|---|
| Call | The caller waits for an answer | The caller submits a job and checks it |
| Goal | p99 latency and availability | Cost per million records and the deadline |
| Model | Warm in memory in every zone | Loaded once per worker |
| Version | Traffic weights can split versions | One pinned version per job |
| Scaling signal | In-flight requests and latency | Waiting partitions and the deadline |
| Failure | Reject fast or use a fallback | Retry the partition |
| Machines | On-demand with spare capacity | Mostly spot |
| Features | Online store | Point-in-time snapshot |

Both paths use the same model package, which includes the input transforms. This prevents a common defect in which two copies of the transform code disagree.

**Training and scheduling:**

- **Gang scheduling:** A 64-GPU job needs all 8 nodes at once. If two such jobs each held half of their nodes, both would wait forever. The scheduler therefore reserves all nodes or none.
- **Large jobs and small jobs:** The scheduler keeps a start reservation for the large job at the head of the queue. It lets a small job run ahead only if that job will end before the reservation.
- **Placement:** A job runs only on nodes with the GPU type that it asks for. The scheduler packs small jobs tightly, so whole nodes stay free for large ones.
- **Quota:** Each tenant has a guaranteed share and may borrow idle capacity. When the owner needs its share again, borrowed jobs with checkpoints are stopped first. Waiting time slowly raises priority, so no job starves.
- **Checkpoint interval:** A model with 7 billion parameters stores about 12 bytes per parameter with its optimizer state, so a checkpoint is 84 GB. Eight nodes writing 1 GB per second each need 10.5 seconds. If the group is interrupted about once per day, the usual square-root rule gives sqrt(2 x 10.5 x 86,400), or about 22 minutes. I would save every 20 minutes, which costs under 1% of the time.
- **Safe checkpoints:** Each worker writes its part, and a final marker is written last. A restart uses only a checkpoint that has the marker.
- **Retry policy:** The platform retries lost nodes and spot interruptions. It does not retry a code error or a repeated out-of-memory error, because each try wastes GPU hours. A new attempt gets a higher number, and the job service rejects updates from older attempts.

**ML view:**

- **Framing:** The platform does not choose the model, but it must hold each team to a sound process. I use the fraud model as the example. It predicts whether an order is fraudulent, and the business then allows, reviews or blocks the order.
- **Labels:** Confirmed fraud reports give positive labels, and they arrive weeks late. An order without a report is negative only after the waiting window closes. The platform stores the event time and the label time for each row.
- **Features:** Examples are order amount, account age and the number of recent orders. Training uses point-in-time joins, so each row sees only values known at that moment. A shared feature definition feeds both the offline and the online store.
- **Data split and checks:** The split follows time, and the test period comes last. Before training, the workflow checks the schema, value ranges, missing values and overlap between training and test accounts.
- **Baseline and model:** The first baseline is the existing rule set. The second is a gradient-boosted tree model, which is a strong and cheap choice for tables. A neural network must beat it by enough to pay for its serving cost. Each new version must also beat the current production version on the same data.
- **Offline metrics:** Fraud is rare, so I use precision-recall AUC, recall at a fixed precision, calibration and results per segment. The sample record shows AUC 0.94 and precision 0.82. Those two numbers are incomplete without the threshold and the recall.
- **Online metrics:** The main metric is money lost to fraud. Guardrails are the rate of good orders blocked, the size of the review queue and latency. An A/B test measures these after the canary has shown that the release is safe.
- **Serving:** The model package holds the transforms, the model, the schema and the default threshold. The response names the model version.
- **Feedback loop:** A blocked order never shows its true label, so the model shapes its own training data. A small random share of low-value risky orders is allowed or sent to review. The logs keep the probability of that choice, so training can correct for it.
- **Safety:** The model abstains and a rule decides when key features are missing. Sensitive decisions have a human review path, and segment reports look for groups with more false blocks.

**Tenant isolation and cost:**

- **Access:** Each tenant has its own roles, namespace and storage prefix. A job gets short-lived credentials for its declared inputs and outputs only. Training a model and approving it for production are separate permissions. Passwords and keys stay in a secrets manager, and they never appear in a job spec or an image.
- **Untrusted code:** Training containers run without extra privileges, and network egress is denied by default. Some model file formats can run code when loaded, so the registry prefers weight-only formats and scans the rest. Sensitive tenants get dedicated nodes.
- **Protection of data:** Data is encrypted in transit and at rest. Payload samples are redacted, expire after a set period and can be turned off.
- **Cost:** Every pod and storage object carries tenant, model and job tags. Each team sees its cost per training job and per thousand predictions. Budgets warn first and then block new low-priority jobs. They never stop a live production endpoint.
- **Idle resources:** An endpoint without traffic for 14 days moves to shared hosting after its owner is told.

**Growth:**

- **More traffic:** I add replicas and then split serving into independent cells, so one bad change affects one cell. The tail of the traffic mix decides whether micro-batching or a GPU is worthwhile.
- **More models:** Memory and metadata grow with the model count. Shared hosting handles memory. Routers fetch only the endpoints of their cell.
- **More jobs:** The queue, the job database and the scheduler grow by cluster cell. A placement layer assigns each job to one cell, and a gang never spans two cells.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Separate pools for training, online and batch | A training burst cannot hurt live traffic | Some idle capacity | Batch may borrow spare online nodes at night if it can be stopped quickly |
| Relational registry | Transactions and simple queries | A write limit | The rate is far too low to matter here |
| Shared hosts for quiet models | About 57 hosts replace 3,600 replicas | Cold starts and noisy neighbors | A strict latency target or sensitive data |
| One common serving runtime | One set of tools to operate | It is slower for special models | Large language models and heavy GPU models |
| Partition retry with a manifest | Simple recovery and clean output | Results appear only at the end | Users who need early partial results |
| Canary by account hash | A user sees one consistent version | Slightly uneven split | Stateless uses can split per request |
| Managed service or our own platform | A managed service starts faster | Less control and a higher unit price | I would buy first with fewer than about ten teams |

**Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| A training node dies | Heartbeat is missing for 60 s | Stop the gang, get new nodes and resume from the last full checkpoint |
| A spot machine is reclaimed | Interruption notice | Save if time allows, then requeue |
| Registration is sent twice | Unique constraint | Return the existing version |
| A model file is damaged | Checksum mismatch | The replica never becomes ready, and the canary stops |
| A bad version reaches the canary | Guardrail on errors, latency or score shift | Return all traffic to the old revision |
| One zone fails | Health checks | The other two zones carry the load at the planned 60% use |
| The feature store is slow | Lookup timeout rate | Use defaults or the rule, and mark the response as a fallback |
| Old features are served | Age of the newest value | Alert the feature owner and use the fallback after a limit |
| A batch worker wakes up after losing its lease | Marker already exists | Its output is ignored |
| The control plane is down | API availability alarm | Live endpoints continue on cached weights |
| One tenant floods the platform | Per-tenant limits | Throttle that tenant only |

**What I would watch:**

- **Training:** I track queue time by tenant and size, GPU use, retry rate by reason and hours lost to interruption.
- **Online:** I track requests, errors, timeouts, p50, p95 and p99 per version, along with in-flight requests and model load time.
- **Batch:** I track partitions done, records per second, bad-record rate, deadline risk and cost per million records.
- **Model quality:** I track input drift, score distribution, flag rate and feature age daily. I track precision and recall when labels mature. Drift starts an investigation and does not prove a quality loss by itself.
- **Service goal:** A 99.95% goal allows 21.6 minutes of failure in 30 days. Pages fire on how fast that budget is being used.

**Follow-ups:**

The first item was reported. The others are practice questions that I added.

1. **How would you design online inference and batch inference?** The two deep dives above answer this. In two sentences, online keeps warm replicas and protects p99 with limits and spare capacity. Batch keeps durable partition state and protects correctness with a pinned version, one marker per partition and one manifest.
2. **How would you serve a large language model?** Requests vary in length, so I would schedule by tokens and add requests to a running batch at each step. I would limit memory for the attention cache, stream the output and track time to first token and time per token. The model needs GPUs, so scaling from zero is slow and warm capacity matters more.
3. **Could near-real-time inference sit between the two?** Yes. A stream consumer or an asynchronous queue can call the same model package. It suits large inputs and callers that can wait for seconds or minutes.
4. **When should the platform retrain?** I would start with a schedule and add a trigger on measured quality loss. Every retrained model goes through the same evaluation, approval and canary.
5. **How do you delete one person's data?** Lineage finds the datasets and versions that used it. The platform deletes the rows, builds a new snapshot and marks the affected models for retraining under the retention policy.
6. **How do you go multi-region?** Artifacts and approved versions are copied to each region. Each region serves with its own endpoint state, and a rollout moves one region at a time. Registry writes stay in one home region.
7. **What would you build first?** I would ship the job API on a managed cluster, the registry and one serving runtime with canary. Batch scoring follows with the same package. Quota borrowing and shared tail hosting come when usage data supports them.

**What a strong answer shows at each level:**

- **L4:** The candidate draws training, a registry, an online service and a batch job. They know that versions are immutable, that jobs need retries and that online and batch have different goals.
- **L5:** The candidate also separates control from data, sizes the replicas and partitions, and explains the full canary and rollback path. They make batch output idempotent and handle a worker that wakes up late. They reach this without ML experience, because most of the problem is distributed systems.
- **L6:** The candidate finds the parts that drive cost, such as the tail of quiet models and the few large jobs. They show that slow labels limit what a canary can prove. They cover quota borrowing, failure isolation, a delivery order and the choice to buy or build.
