# x032: Global configuration rollout, design answer

The source gives requirements but no numbers. Every number here is a practice assumption, so say yours aloud and confirm it with the interviewer.

**Main idea:** A small, strongly consistent control plane decides which version each cluster should run. It writes that decision down as desired state. Each region receives the desired state over a message bus, and an agent on each host makes its services match it. The rollout moves to the next stage only when the current stage has applied the change and stayed healthy.

**Clarify:**

I would ask these questions first, and I would restate the answers before drawing anything.

| Question | Choice here |
|---|---|
| What is in a config? | It is a small text file or flag, about 4 KB. Secrets stay in a secret manager. |
| What moves as one unit? | All files of one service move together. |
| How fast must a change arrive? | Each stage takes at most 30 seconds. Waiting between stages is deliberate. |
| How fast must a rollback be? | It reaches every affected cluster within 60 seconds. |
| Can regions disagree for a while? | Yes. A gradual rollout requires it. |
| What happens if this system is down? | Services keep running on their last good config. |
| When do reviewers approve? | They approve before the merge. A direct push waits for approval in the system. |

I would also state what makes this different from CI/CD for code. A config change has no build step and can reach every process in seconds. That speed is useful, and it is also the main danger. The design therefore spends most of its effort on limiting how far a bad change can go.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Changes | 20,000 per day / 86,400 s | 0.23 per second on average, with bursts of 10 |
| New config content | 20,000 x 4 KB x 365 days | 29.2 GB per year |
| Active rollouts | 20,000 per day x 45 min / 1,440 min | about 625 at any time |
| Status rows | 20,000 changes x 10 clusters x 200 B x 365 days | 14.6 GB per year |
| Acknowledgments | 20,000 changes x 50 instances x 2 reports / 86,400 s | about 23 per second on average |
| Bus messages in a burst | 10 changes x 81 messages | 810 per second at worst |
| Safety poll by agents | 20,000 hosts / 30 s | 667 per second, or 133 per region |
| Worst push, one shared 100 KB bundle | 100 KB x 4,000 hosts x 8 bits / 10 s | 320 Mbit/s in each region |

- **Active rollouts:** This row uses Little's law and assumes that one change affects one service. A normal rollout waits about 45 minutes in total.
- **Status rows:** An average service has 50 instances. I assume that it runs in about 10 clusters.
- **Bus messages:** A service in all 40 clusters needs one canary message, 40 candidate messages and 40 final messages, which makes 81.

The numbers lead to three choices:

- **Control plane:** One replicated SQL database is enough. The write rate is small, and correct ordering matters more than throughput.
- **Fan-out:** This is the hard part. A shared config must reach 20,000 hosts, so each region needs its own relay layer and its own copy of the content.
- **Rollout time:** Waiting takes most of it. Faster messaging does not shorten a 45-minute rollout. Better health signals do.

**API:**

```text
Repository side
POST /v1/webhooks/git            signed body {repo, delivery_id, branch, head_sha}     -> 202

People and tools (login, role check, Idempotency-Key on every write)
GET  /v1/changes/{config_id}               state, author, approvers, readable diff, checks
POST /v1/changes/{config_id}/approvals     {diff_hash, decision, comment}
GET  /v1/changes/{config_id}/status        per region: targeted, acked, applied, failed
GET  /v1/rollouts/{rollout_id}
POST /v1/rollouts/{rollout_id}/pause       {reason}
POST /v1/rollouts/{rollout_id}/resume      {reason}
POST /v1/rollouts/{rollout_id}/rollback    {reason}
GET  /v1/services/{service}/history        every version, with who, when and why

Agents (mutual TLS, regional endpoint only)
WATCH /v1/desired                {host_id, [(service, generation)]}  -> stream of desired state
GET   /v1/blobs/{sha256}         immutable content
POST  /v1/reports                [{service, instance_id, generation, phase, error}]
```

- **Approval names the diff:** The approver sends the `diff_hash` that was shown on the screen. The approval cannot be reused for different content.
- **Reports have a phase:** The phase is `ACKED`, `APPLIED` or `FAILED`. An agent can hold the right file while the service rejects it, so operators need to see both facts.
- **Agents have narrow rights:** An agent can read only the services that run on its host.

**Data model:**

```text
change(config_id PK, repo, head_sha, merge_sha, author, state, diff_hash, created_at,
       UNIQUE(repo, head_sha), UNIQUE(repo, merge_sha))
config_version(config_key, version, content_sha256, schema_version, config_id,
       PK(config_key, version))                                   -- rows never change
manifest(manifest_sha256 PK, service, entries)                    -- list of (config_key, version, content_sha256)
approval(config_id, approver, diff_hash, decision, at)
rollout(rollout_id PK, config_id, service, from_manifest, to_manifest, policy,
       step, state, row_version, deadline)
rollout_cluster(rollout_id, cluster, step, targeted, acked, applied, failed, state)
desired_state(cluster, service, generation, stable_manifest, candidate_manifest,
       canary_instances, rollout_id, PK(cluster, service))
instance_status(cluster, service, instance_id, generation, phase, error, at)
rejected_content(config_key, content_sha256, reason)
audit_event(seq PK, actor, action, config_id, before, after, reason, at)     -- insert only
outbox(seq PK, region, message)
```

- **Content is stored by hash:** Files and manifests live in object storage under their SHA-256 hash. They are copied to every region before the rollout starts. A copy can be missing, but it cannot be wrong without failing the hash check.
- **Two kinds of version:** `version` counts edits to one file. `generation` counts decisions about one service in one cluster, and it only goes up.
- **A rollback raises the generation:** It points at the old manifest under a new, higher generation. Agents therefore need one rule, which is to follow the highest generation.
- **One transaction:** A stage change updates `rollout`, `desired_state`, `audit_event` and `outbox` together. The system cannot send a decision that it did not record.
- **Retention:** Per-instance status is kept for 30 days. Versions, approvals and audit events are kept for as long as the auditors require.

*Messaging model*

| Topic, one copy per region | Key | Partitions | Retention | Reader |
|---|---|---|---|---|
| `config.desired` | `cluster/service` | 64 | Compacted, so the newest value per key stays | Every relay reads all partitions |
| `config.reports` | `cluster/service` | 64 | 7 days | One consumer group of status aggregators |
| `config.dead_letter` | original key | 8 | 30 days | Operators |

- **Why this key:** All decisions about one service in one cluster land on one partition, so they stay in order. A hot service shares a partition with others, but each message is only about 1 KB.
- **Why compaction:** A new relay reads the topic from the start and rebuilds the full regional state. The worst case is 2,000 services x 8 clusters x 1 KB = 16 MB, which fits in memory.
- **Why content is not on the bus:** Messages carry hashes. The files come from the regional blob cache.

**Architecture:**

```text
 Git host --webhook--> [API gateway] --> [Config service] <--> [Validation engine]
     ^                                       |       ^
     | checks, diff, revert PR               |       | approvals (UI, CLI)
     +---------------------------------------+       |
                                             v
                      [Control DB: versions, rollouts, desired state, audit, outbox]
                           ^           ^                      |
              step changes |           | counts               | outbox, one publisher per region
                    [Rollout scheduler] |                     |
                           ^            |                     |
                health     |            |                     |
              [Metrics system]          |                     |
 ---------------------------------------|---------------------|--------------- one of these per region
                             [Status aggregator]      [Bus: config.desired]
                                        ^                     |
                           [Bus: config.reports]              v
                                        ^             [Relays, many, stateless]
                                        |                     |  stream        [Blob cache]
                                        +------ reports ------+                     |
                                                              v                     |
                                                     [Agent on each host] <--files--+
                                                              |
                                              atomic swap on disk, then notify
                                                              v
                                                       [Service instances]
```

One change follows this path:

1. An engineer opens a pull request. The webhook arrives, and the gateway checks its signature. The config service creates a `config_id` for that commit.
2. The validation engine checks the change and posts a readable diff. An owner approves it.
3. The merge arrives. The config service confirms that the merged diff has the approved `diff_hash`, and then it writes the new versions and manifests.
4. The config service creates one rollout for each affected service. The scheduler starts it when no other rollout for that service is active.
5. The scheduler writes desired state for the canary, and the outbox publisher sends it to that region.
6. A relay streams the decision to the agents that need it. Each agent fetches the files, checks the hashes, swaps them in and reports back.
7. The scheduler waits until the stage is applied and healthy. It then writes desired state for the next stage.
8. After the last stage, the candidate becomes the stable version, and the change is marked complete.

The default stages for a service that runs everywhere are below.

| Step | Where | Share of instances | Wait after applying |
|---|---|---|---|
| 1 | 1% of instances in one cluster of region A | 0.025% | 10 min |
| 2 | All of that cluster | 2.5% | 10 min |
| 3 | The rest of region A | 20% | 10 min |
| 4 | Regions B and C in parallel | 60% | 10 min |
| 5 | Regions D and E in parallel | 100% | 5 min |

The scheduler picks the instances for step 1 from the live instance list, with at least one instance. A small service skips step 1 when one instance is already most of a cluster.

**Deep dives:**

*1. Getting a commit in safely*

- **Duplicate webhooks:** The unique key on `(repo, head_sha)` turns a repeat into a lookup of the existing `config_id`. A merge can create a new commit hash, so the service links the merge to its pull request and stores it in `merge_sha`. That column is also unique, so a repeated merge event starts nothing new.
- **Lost webhooks:** A job compares the branch head with the last processed commit every minute. The webhook is a hint, and Git is the record.
- **Out-of-order webhooks:** The service does not trust the order of delivery. It reads the main branch from the last processed commit to the current head, and it processes those commits in Git order.
- **Validation layers:** The engine checks the syntax, the schema and the allowed ranges. It then checks rules that span files, such as "the timeout must be larger than the retry delay".
- **Live schema check:** Different builds of a service can run at once. The engine tests the new file against the schema of every build that is running now, because an old build may not know a new field.
- **Readable diff:** The diff compares parsed values, so a reordered YAML file shows no change. It also lists the affected services, regions and instance counts.
- **Approval rule:** The approval covers the old hash and the new hash of each file. If another merge changes the same file first, the approval no longer matches, and the owner must approve again.

*2. The scheduler*

Each rollout is a small state machine in the database:

```text
QUEUED -> APPLYING(step n) -> BAKING(step n) -> APPLYING(step n+1) ... -> COMPLETE
              |                    |
              +--> PAUSED <--------+
              +--> ROLLING_BACK -> ROLLED_BACK
```

```sql
UPDATE rollout
   SET step = step + 1, state = 'APPLYING', row_version = row_version + 1
 WHERE rollout_id = :id AND state = 'BAKING' AND row_version = :seen;
-- zero rows changed means that another worker already acted, so stop
```

- **Crash safety:** All progress lives in the database. If a worker dies, another one reads the row and continues.
- **Duplicate workers:** Two workers may both think that they own a rollout. The `row_version` check lets only one of them make the step.
- **One rollout per service:** Overlapping rollouts would make it impossible to say which change caused an error. Different services roll out in parallel.
- **Frequent updates:** A 45-minute rollout allows at most 1,440 / 45 = 32 rollouts per service per day. Commits that wait in the queue are therefore combined. The next rollout takes the newest merged state, which already includes the earlier commits. Each combined change keeps its own `config_id` and points to the rollout that carried it.
- **Cost of combining:** A failure no longer points at one commit. The system can roll back the group and then try the changes one at a time.

*3. The agent*

```text
on desired(service, manifests, generation):
    if generation <  current: ignore                       # an old or replayed message
    if generation == current: send the last report again   # a duplicate message
    fetch missing files by hash, from the regional cache
    verify each hash and the manifest signature            -> report ACKED
    write a new directory, sync it, then switch one link   # never a half-written config
    notify the service and wait for "loaded" or "rejected"
    report APPLIED, or keep the old files and report FAILED
```

- **Idempotency:** The generation makes every message safe to repeat. The bus can then deliver at least once, which is simpler than trying to deliver exactly once.
- **Consistency in one process:** The service swaps one reference to an immutable object. A request reads one version from start to finish.
- **Retries:** The agent retries a failed download with growing, randomized delays. It does not retry a file that the service rejected, because the same bytes will fail again.
- **Crash guard:** If a service crashes repeatedly just after a new config, the agent restores the last good files by itself. It reports `FAILED` and does not try that generation again.
- **Missed messages:** The agent also compares its generations with the relay every 30 seconds. The stream gives speed, and this poll repairs anything that was lost.

*4. Deciding that a stage is healthy*

A stage passes only when all of these conditions hold:

1. At least 99% of live targeted instances report `APPLIED` within 5 minutes. An instance that has left the live list no longer counts.
2. No crash loops appear, and rejected loads stay below the limit.
3. Error rate and latency on the canary stay close to a control group. The control group is similar instances in the same cluster that still run the old config.
4. Enough traffic has arrived to judge. Missing metrics pause the rollout, because no data is not the same as good data.

The limits of a small canary are worth showing with numbers. Suppose a cluster serves 1,000 requests per second. The 1% canary sees 10 per second, or 6,000 requests in 10 minutes. With a normal error rate of 0.1%, I expect 6 errors.

| True error rate | Expected errors | Chance of at least 15 errors |
|---|---|---|
| 0.1% (normal) | 6 | 0.14% |
| 0.2% | 12 | 23% |
| 0.3% | 18 | 79% |

These chances use a Poisson model. A limit of 15 rarely stops a good change, and it usually catches a tripled error rate. It misses most doublings. The later stages see far more traffic, so they catch the smaller problems. Some configs also cause harm slowly, such as a cache size that fills memory over hours. Those services need a policy with longer waits.

*5. Rollback*

- **Scope:** The scheduler writes the old manifest under a new generation for every cluster that received the candidate. It does this in parallel, without waiting between stages, because the old version was running well before.
- **Speed:** I would budget 1 s for the outbox, 1 s for the bus, 1 s for the relay and 7 s to fetch and apply. The total of 10 s leaves room for retries inside the 60 s target. Agents keep the previous files on disk, so most rollbacks download nothing.
- **Git still has the bad value:** The rejected content hash goes into `rejected_content`. The service is frozen, and the system opens a revert pull request. A later commit that still contains the rejected content cannot start a rollout.
- **Limits:** A rollback restores the config, but it cannot undo what the service did with it. Deleted data or a changed storage format needs its own recovery plan.

*6. Consistency across regions*

- **Strong where decisions are made:** Versions, approvals, generations and stage changes need one agreed order. The control database replicates synchronously across three regions and survives the loss of one.
- **Eventual where decisions are used:** Each cluster catches up on its own. For one service in one cluster, versions never go backward in generation.
- **Two services in one commit:** The rollout is not atomic across services. Authors should make the change in compatible steps. First the reader accepts both forms, then the writer changes, and then the old form is removed. The system can enforce the order with a "wait for that rollout" rule.

*7. A region that is cut off*

- **Before its stage:** The outbox keeps the messages for that region, and its stage does not start.
- **During its stage:** Reports stop, so the rollout pauses. Agents keep the config that they have.
- **The dangerous case:** A cut-off region may be running a bad candidate that nobody can reach. For high-risk services, desired state can carry a confirmation deadline. If the region receives no confirmation in time, its agents return to the stable version by themselves. An outage of the control plane then also cancels unfinished rollouts, which is a safe result.
- **After it returns:** The outbox sends the waiting messages in order, and compaction keeps the newest one. Agents move directly to the current state.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Desired state, not commands | Retries, restarts and late hosts all work the same way. | It needs a reconcile loop. | I would keep it in every version. |
| Kafka between the control plane and the regions | It gives ordered replay, buffering and separate progress per region. | It is one more system to run. | With one or two regions, relays could poll the outbox table directly. |
| Relays between the bus and the agents | Agents need no bus client, and the bus sees few readers. | It adds a hop and a service. | A few hundred hosts could poll the config service. |
| Host agent, not a library | It works for every language and keeps files on disk. | It must be upgraded on 20,000 hosts. | A library suits flags that are evaluated per request. |
| One rollout per service | A failure has a clear cause. | Changes wait or get combined. | Independent namespaces inside a large service could roll out separately. |
| Pause on missing data | A blind rollout cannot spread. | A metrics outage stops all changes. | The emergency path can continue without it. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Control database or scheduler is down | No change starts or advances. | Services keep running. Another worker resumes from the stored step. |
| Bus is down in one region | That region stops receiving changes. | The outbox holds messages. The agents' poll shows a growing age, and an alert fires. |
| Relay crashes | Its agents lose their stream. | They reconnect to another relay with random delays and send their current generations. |
| Blob cache is down | New files cannot be fetched. | Agents keep the old files and retry. A second region's cache is the backup. |
| Host starts during an outage | It may have no config. | It uses the files on disk, or the defaults that shipped with the service image. |
| Bad change passes every check | The canary or one region is harmed. | The gate rolls it back. The 45-minute schedule limits how far it went. |
| Message cannot be parsed | One service in one cluster could get stuck. | The relay moves it to the dead letter topic and alerts, and the other keys continue. |
| Agent bug | Every host is at risk. | Agents ship by the same staged process, and each one keeps its last good files. |

I would watch these signals:

- **Convergence:** Track the share of instances on the desired generation, for each region and service. Page the team when a region stays below 99% for 10 minutes outside a pause.
- **Delay:** Measure the time from the stage decision to `APPLIED`, at the 50th and 99th percentiles.
- **Backlog:** Watch the age of the oldest outbox row, the consumer lag for each region and the queue length for each service.
- **Safety:** Count rollbacks, paused rollouts and emergency overrides. A rising override count means that the normal path is too slow.
- **End-to-end probe:** A harmless test config changes every few minutes in every region. An alert fires when it does not arrive.
- **Incident view:** Mark every config change on service dashboards, because responders ask first what changed.

**Follow-ups:**

1. **Lost, repeated or unordered webhooks:** The unique commit key handles repeats. A one-minute comparison with the branch head handles losses. Reading commits in Git order handles the rest.
2. **Two changes to one service:** The second waits. The next rollout takes the newest merged state, and the audit trail lists every change that it carried.
3. **Canary health:** Compare the canary with a control group over the same period. Require enough traffic and pause on missing data. Then rely on later stages for small effects.
4. **Region cut off in the middle:** Pause the rollout and keep the running config. Use the confirmation deadline for high-risk services.
5. **Bad value still in Git:** Block that content hash, freeze the service and open a revert pull request.
6. **Emergency change:** Offer a separate policy with a short canary of 1 minute and then all regions together. It needs a second approver and a written reason, and a review follows. The best emergency change is a switch to a value that was already tested.
7. **One commit, two services:** It is not atomic. Use compatible steps and an explicit order.
8. **Agents reading Kafka directly:** Each of 20,000 hosts would need its own full read of the topic, since every host needs its own state. That means many connections, many offsets and bus access on every host. Relays reduce this to a few readers per region.
9. **Difference from CI/CD:** Code has a build artifact and replaces processes, which slows it down naturally. Config changes running processes in seconds and depends on the build that reads it. Both should share the same stages and health checks.
10. **The system's own config:** It uses static files that ship with its binary, so it never depends on itself to start. Changes to it go to one region at a time.

*Variant: flags only.* I would replace the host agent with a library that keeps the rules in memory. The percentage of users then becomes part of the flag rule, and the staged rollout still controls how many servers hold that rule. A separate fast path turns a flag off in seconds.

*Variant: no message bus.* Relays poll the outbox table in the control database with their last sequence number. A few relays per region polling every second is a small load. A sequence number is taken before its transaction commits, so a lower number can appear after a higher one and be skipped. Each relay therefore also rereads the current `desired_state` rows for its region every 10 seconds, and the generation rule makes repeats harmless. The design loses the regional buffer, so a new relay loads the current desired state from the database or from a regional snapshot in object storage.

**What a strong answer shows at each level:**

- **Mid level:** The candidate draws the path from the webhook to the agents, stores versions, and explains a canary and a rollback. Retries are safe because messages carry a version.
- **Senior level:** The candidate uses desired state with increasing generations and an outbox. The answer separates acked from applied, says how a stage passes, and explains what happens when each part fails. The numbers drive the relay layer.
- **Staff level:** The candidate raises the hard cases without being asked. These include the limits of a small canary, a cut-off region that runs a bad candidate, Git disagreeing with production after a rollback, and old builds that cannot read a new field. The answer also says which parts to leave out of the first version.

A first version could have one approval rule, fixed stages, polling relays and manual rollback. I would then add the bus, automatic health checks and policies for each service.

**How to use the hour:** Spend about 8 minutes on questions, 5 on numbers, 7 on the API and tables, and 15 on the diagram and one change from start to finish. Use 20 minutes for rollout safety and failures, and leave 5 for trade-offs. Check with the interviewer after each part, because the reports say that communication weighs heavily and that some interviewers do not mention a missing part.
