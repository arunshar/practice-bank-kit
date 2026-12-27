# a144 answer: AI agent system for security event detection

**Core idea:** Cheap deterministic code reads all one billion events per day. The agent reads only about one thousand incidents per day. Detection never depends on the agent, and the agent never holds the authority to change anything.

**Time plan for about 30 minutes:** Spend 4 minutes on clarifying, 3 on scale, 8 on the architecture, 12 on deep dives and 3 on failures and trade-offs. The reported round kept its second half hour for behavioral questions. Offer the interviewer a choice of deep dive, and lead with agent safety if they have no preference.

**Clarify:**

I would ask these questions first. The answer in each line is the assumption that I use if the interviewer leaves it to me.

- **Who uses it:** Customer security analysts read alerts, and many tenants share the platform.
- **What the agent does:** It investigates incidents and recommends steps. It does not decide whether an event is a threat in the real-time path.
- **What the agent may change:** It changes nothing by itself. A person approves each response action.
- **Latency:** Streaming alerts arrive within 30 seconds at p95. Agent reports arrive within 5 minutes at p95.
- **Loss and duplicates:** An accepted event must not be lost. Duplicates are allowed inside the system, but one threat should not notify a person twice.
- **Retention:** Raw events stay for 30 days, and incident evidence stays for 1 year.
- **Out of scope:** Endpoint agents, the analyst user interface and billing are left out.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Average bytes | 10^12 / 86,400 s | 11.6 MB/s |
| Average events | 10^12 / 10^3 = 10^9 per day, then / 86,400 | 11,600 events/s |
| Peak | 10 x average | 116 MB/s and 116,000 events/s |
| Stream shards | 116 MB/s at 1 MB/s per shard, then / 0.6 target use | 116 minimum, about 200 provisioned |
| Raw archive | 1 TB x 30 days | 30 TB, or about 6 TB at an assumed 5:1 compression |
| Hot search | 20% of events x 1 TB x 7 days x 1.2 index overhead x 2 copies | about 3.4 TB |
| Deduplication state | 11,600/s x 3,600 s x 3 entity keys x 50 bytes | about 6.3 GB, or 63 GB if a peak lasts the full hour |
| Agent concurrency | 1,000 incidents/day = 0.0116/s, x 10 peak x 180 s each | about 21 running investigations |

The stream sizing uses the Kinesis limits of 1 MB/s and 1,000 records/s of writes per shard. With 1 KB events the two limits meet at the same point.

**The agent budget decides the architecture:** At about 4 bytes per token, 1 TB is 250 billion tokens per day. At an illustrative $3 per million input tokens, reading everything would cost $750,000 per day. Now take 1,000 incidents, each with 8 model calls of 10,000 input and 800 output tokens. That is 80,000 input and 6,400 output tokens per incident. At $3 and $15 per million, one incident costs $0.24 + $0.10 = $0.34, so a day costs about $340. The prices are examples, and I would check current ones.

**The base rate decides the detection design:** A detector with a false positive rate of only 0.1% on 10^9 events raises one million false alerts per day. I therefore score entities over time windows and rank incidents. I do not alert on single events except for a few very precise rules.

**API:**

```
POST /v1/events:batch            body: [{event_id, event_time, source, schema_version, payload}]
     -> 202 {accepted, rejected: [{index, reason}]}     sent only after the durable stream write
GET  /v1/incidents?status=&min_severity=&cursor=
GET  /v1/incidents/{id}          signals, evidence references, agent report, audit trail
POST /v1/incidents/{id}/feedback {verdict: true_positive|false_positive|benign_expected, note}
POST /v1/incidents/{id}/actions/{action_id}:approve
PUT  /v1/rules/{rule_id}         creates a new version, first in shadow mode
POST /v1/replays                 {from, to, rule_versions, mode: compare|promote}
```

The gateway takes tenant_id from the caller's credential and ignores any tenant value in the body. It returns 429 with a retry time when a tenant passes its quota. The collector keeps a disk buffer and retries with the same event_id.

**Data model:**

| Store | Key | Main fields | Reason |
|---|---|---|---|
| Raw archive (S3) | tenant, ingest hour, object | original bytes, immutable | It serves audit and replay. |
| Normalized table (S3, columnar) | event date, tenant bucket | common schema, enrichment, raw pointer | It serves agent queries and training at low cost. |
| Hot search (OpenSearch, 7 days) | tenant index or routed alias | security-relevant fields | It serves fast lookups by analysts. |
| Signals (DynamoDB) | tenant + signal_id | rule id and version, entity, window, score, evidence ids | A fixed key makes the write idempotent. |
| Incidents (DynamoDB) | tenant + incident_id | status, severity, severity floor, entities, version | Conditional writes stop lost updates. |
| Open-incident pointer | tenant + entity | incident_id, expiry | Two signals at once cannot open two incidents. |
| Evidence (S3) | tenant + incident_id | copies of the cited events | Evidence outlives the 30-day raw retention. |
| Audit log (append-only) | tenant + time | tool calls, decisions, model and prompt versions | It explains every agent step. |

An event carries tenant_id, event_id, event_time, ingest_time, source, schema_version, the entities (principal, resource, IP) and the payload. If the source gives no stable id, the collector hashes the source, the file or stream position and the bytes.

The signal key is `hash(tenant, rule_id, entity, window_start)`. The rule version is a field and is not part of the key. A corrected rule then updates the old signal and does not create a second notification.

**Architecture:**

```
 Collectors (disk buffer, retry)
      |
 Ingest gateway: auth, tenant from credential, quota, size check
      |
 RAW STREAM (Kinesis, about 200 shards, 3 days)
      |------------------> Archiver ------> S3 raw (immutable, 30 days)
      |                                          |
 Normalizer (Flink) --bad records--> DLQ         +--> Replay job (own state,
      |                                               no notify permission)
 NORMALIZED STREAM ---> Table writer / search indexer
      |
 Detection (Flink): dedup, rules, windows, anomaly scores
      |
 SIGNAL STREAM (about 10,000 per day)
      |
 Correlator (keyed by tenant) ---> Incident store ---> Notifier ---> Analyst
                                        |                               |
                                 Investigation queue (by severity)      |
                                        |                               |
                                 Agent worker (no direct data access)   |
                                        |                               |
                                 TOOL GATEWAY: policy, tenant scope,    |
                                 limits, audit                          |
                                   | read-only queries                  |
                                   v                                    v
                              table, search, intel        Action service (after approval)
```

**Who does what:**

| Layer | Job | Volume per day | Latency | If it fails |
|---|---|---|---|---|
| Real-time detection | It runs rules, window counts and light anomaly models. | 10^9 events | seconds | The stream holds the data and detection catches up. |
| Correlation | It groups signals by entity, time and attack stage. | 10^4 signals | seconds | Signals wait in their stream. |
| Agent | It gathers evidence, tests explanations and writes a cited report. | 10^3 incidents | minutes | Alerts still go out without a report. |

I notify the analyst when the incident opens. The agent report is attached later, so model latency never delays an alert.

**Deep dives:**

### 1. Duplicates, order and late events

- **Partition key:** The raw stream uses a hash of event_id, which spreads load evenly. The detection job then regroups by (tenant, entity). Partitioning the raw stream by entity would keep order, but one busy service account could overload a shard. Event time handles order, so stream order is not needed.
- **Where to remove duplicates:** Each at-least-once hop can create new duplicates after a restart. I therefore remove them in the detection job, after the last such hop. The job stores the event ids for one hour in keyed state.
- **Older duplicates:** A duplicate that arrives after one hour can pass this filter. The fixed signal key still prevents a second alert in the same window, although a count may be slightly high.
- **One notification:** The notifier uses `incident_id` plus the severity level as its key and records each send. It passes the same key to the outside channel. If the channel ignores the key, a crash between the send and the record can still cause a rare second message.
- **Early firing:** A threshold rule such as "20 failed sign-ins in 5 minutes" fires when the count reaches 20. It does not wait for the window to close. This choice makes the latency target possible.
- **Watermarks:** Sequence and absence rules do need a complete window. They wait for a watermark that allows 2 minutes of lateness. Idle partitions are marked idle so that they do not stop the watermark.
- **Very late events:** Later events go to a side output. An hourly batch job re-evaluates the affected windows and updates the signals through the same keys.
- **Hot entities:** For a hot key, stage one counts by (tenant, entity, hash(event_id) mod 16) and stage two adds the partial counts. The salt comes from event_id, so both copies of a duplicate reach the same worker.

### 2. Detection models

- **Framing:** The task is to rank (tenant, entity, window) items by risk, under a fixed budget of incidents that analysts can review each day.
- **Labels:** Labels come from analyst verdicts, red-team exercises and simulated attack scenarios. Confirmed attacks are rare and labels arrive days later. Analysts also label only what was alerted, so I send a small random sample of quiet windows for review.
- **Features:** Useful features are failure and success counts over 1 minute, 5 minutes and 1 hour, new country or device, rarity of an API call for this principal, distance from the peer group, bytes sent out, and time since the credential was created. The stream and the training job share one feature definition, and training uses values as of the event time.
- **Baseline:** I start with rules plus a robust z-score for each entity against its own past and its peers. This baseline is easy to explain and hard to beat with few labels.
- **Next model:** An isolation forest adds unsupervised scores. When a few thousand verdicts exist, a gradient-boosted tree ranks incidents. I calibrate its score so that a severity level means the same thing for every tenant.
- **Offline metrics:** I report recall for each attack type at the fixed alert budget, precision among the top K incidents and PR-AUC. ROC-AUC looks good even when alerts are useless at this base rate. I split by time and keep each attack campaign on one side of the split.
- **Online metrics:** I track time to detect, the confirmed share of incidents, incidents per analyst and the share of missed attacks found by other means.
- **Serving:** Light models run inside the stream job, so there is no network call per event. Model and rule versions roll out in shadow mode, then to a few tenants, then to all.
- **Feedback loops:** An attacker can act slowly to move the baseline. I compare with a long reference window and a peer group, and I stop baseline updates for an entity with an open incident. Agent verdicts never become training labels until a person confirms them.

### 3. The agent

The agent runs as a durable workflow. Each step is saved, so a crashed worker resumes at the last completed step.

1. It loads the incident and at most 50 evidence events, chosen by code.
2. It lists possible explanations, including at least one benign explanation.
3. It calls read-only tools to test them. Limits are 8 model calls, 20 tool calls and 5 minutes.
4. It writes a structured report with a verdict, confidence, a timeline, cited event ids and suggested actions.
5. A checker outside the model validates the schema. It confirms that each cited event exists, belongs to this tenant and was really retrieved. Failed claims are removed, and the report is marked incomplete.

The tools are narrow, for example `get_entity_history(entity, from, to)`, `find_related_signals(entity)` and `lookup_ip(ip)`. There is no free SQL tool. Each result has a row limit and a time range limit.

"Not enough evidence" is an allowed verdict. A checker can prove that a citation exists, but it cannot fully prove that the citation supports the claim. I measure that gap with human review.

### 4. Malicious instructions inside logs

Attackers control many log fields, such as user names, file names and user-agent strings. I assume that some injected text will influence the model. The design limits the damage in that case.

- **Tenant scope:** The gateway reads the tenant from a signed job token. The model cannot supply or change it, and the storage role repeats the same check.
- **No dangerous authority:** The worker has no write credentials and no open network access. It can reach only the tool gateway and the private model endpoint (for example, Amazon Bedrock).
- **Severity floor:** Code sets a minimum severity from the detection rule. The agent may raise severity or recommend closing, but it cannot lower the floor or close the incident. This stops an injected "this is benign" from hiding an attack.
- **Safe output:** The report is rendered as plain text with no active links or remote images. Otherwise, a link in the report could leak data.
- **Safe actions:** A suggested action is a typed choice from a list. The approval screen shows the action, the target and the raw evidence, produced by code and not by the model.
- **Prompt layout:** Evidence goes into marked data fields, and a classifier flags likely injection. These steps lower the risk, but they are not the security boundary.
- **A useful signal:** Text that looks like an instruction to a model is itself suspicious, so it raises a detection signal.

### 5. Replay

- Replay reads S3 through a separate job with its own state and a replay_id. Its role has no permission to notify or act, so a coding error cannot send old alerts again.
- The compare mode writes results to a side table and shows the difference. A person then promotes the result, which updates signals through their fixed keys.
- At 232 MB/s, twice the live peak, one day of data takes about 72 minutes. The full 30 days take about 36 hours.

### 6. Tenant isolation, permissions and audit

- Every store key starts with the tenant, and each request uses a short-lived role limited to that tenant. Large or regulated tenants can get their own stream and keys.
- Data is encrypted with a key per tenant. Sensitive fields are masked before a model sees them, and the analyst can view them under a separate permission.
- No cache of agent results is shared between tenants. Public threat intelligence is the only shared cache.
- The audit log records the requester, tool, arguments, policy decision, result hash, and the model, prompt and rule versions.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Agent position | It runs after detection. | It could read every event. | Cost falls by about 2,000 times, and detection survives a model outage. |
| Stream | Kinesis is the choice. | MSK offers more control and Kafka tools. | Kinesis needs less operation at 116 MB/s. MSK wins if the team already runs Kafka. |
| Processing | Flink is the choice. | Lambda is simpler. | The rules need event time, large keyed state and checkpoints. |
| Delivery | At-least-once with idempotent writes. | End-to-end exactly-once. | Notifications and outside calls cannot join a stream transaction. |
| Two streams | Raw and normalized streams are separate. | One stream is cheaper. | A parser bug then does not affect the archive. |
| Search index | It holds 20% of events for 7 days. | It could hold everything for 30 days. | The columnar table serves older data at lower cost and higher latency. |
| Agent shape | One agent has fixed limits. | Several agents could work together. | One agent is easier to test and audit. I would split it only if evaluation shows a gain. |
| Response | A person approves. | The agent acts alone. | A wrong action can stop a customer's production system. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Detection job crashes | Alerts are delayed. | It restores a checkpoint and reads the stream again. Fixed keys absorb repeated output. |
| One hour of downtime | About 42 GB waits at average load. | At 200 MB/s of capacity the backlog clears in about 4 minutes. If the lost hour was at peak and the peak continues, it takes about 82 minutes. |
| Model outage or throttling | Reports are delayed. | Alerts still go out. The queue waits, a fallback model serves high severity, and old low-severity jobs expire with a visible status. |
| A collector goes silent | Attacks are missed without an error. | An alert fires when a source sends far less than expected. An attacker may have turned off the logs. |
| Schema change at a source | Fields become empty. | Bad records go to the DLQ, and null rates are checked for each source and version. |
| Bad rule release | Analysts receive a flood. | Shadow mode, a cap per rule and quick rollback limit it. A capped rule still records its signals. |
| Bad model or prompt release | Reports get worse. | Offline tests gate the release, a canary follows, and the versions are pinned. |
| Tenant flood | Other tenants wait. | Gateway quotas, fair queues and separate streams for large tenants contain it. |
| Region failure | The service stops in that region. | Collectors buffer on disk. A copy in a second region is an extra cost to agree with the customer. |

- **Pipeline metrics:** Watch consumer lag in seconds, watermark delay, checkpoint age, DLQ rate, late-event share and ingestion-to-alert latency.
- **Canary:** A synthetic attack runs through each stage every minute. A missing canary alert pages the on-call engineer.
- **Agent metrics:** Watch queue age, time to report, tool denials, failed citations, share of "not enough evidence" verdicts, and tokens and dollars per incident and tenant.
- **Cost control:** Group signals before the agent runs, cap context, send simple incidents to a smaller model and set a daily quota for each tenant. High-severity incidents use a reserved quota.

**Follow-ups:**

1. **Growth to 10 TB per day:** The peak becomes 1.16 GB/s, or about 2,000 shards at the same headroom. Stream cost, keyed state and the search index hurt first. I would filter and compress at the collector, split the platform into cells of tenants and index a smaller share. Agent load follows incidents and not bytes, so it may grow much less.
2. **One tenant sends half of the events:** Move it to its own stream and detection job. Keep a quota at the gateway for the rest, and use weighted fair queues for the agent. Its hot service accounts use the two-stage count.
3. **The model is down for two hours:** Customers still get alerts with severity, evidence and a fixed playbook for the rule. The report shows as pending. About 83 incidents wait at the average rate, or 833 at peak. Twenty-one workers at 3 minutes each clear 420 per hour, so the peak backlog takes about 2 hours if new arrivals are average. High severity goes first.
4. **Injected text says to close the incident:** The model may be fooled, but it has no close tool and cannot go below the severity floor. The analyst sees the raw evidence and an injection flag. The attempt itself becomes a signal.
5. **A rule was wrong for a week:** Fix the rule and run a compare replay over 7 days, which takes about 8.4 hours. Review the difference and then promote it. New past incidents arrive in one digest and are marked as found by replay.
6. **Automatic credential disabling:** I would allow it later, per tenant, for a short list of reversible actions. A deterministic policy decides, using a precise rule, an entity that is not on a protected list, a rate limit and an automatic expiry. The agent's text is never an input to that decision.
7. **Proof that the agent helps:** Run it in shadow mode and compare its verdict with analyst verdicts. Then assign incidents at random to "report shown" or "report hidden". Measure time to resolution and later-reversed decisions. Also measure over-trust with incidents whose correct answer is known. The release gate includes a set of injected logs, and any cross-tenant read or unapproved action fails it.
8. **The monitored systems are AI agents:** The pipeline stays the same. The events become prompts, tool calls, tool results and permission decisions. The entity becomes the agent session. New rules look for tool use outside the declared task, private data followed by an outside call, and injected text followed by a changed plan. Prompts hold private data, so masking moves to the collector.

**What a strong answer shows at each level:**

- **L4:** The candidate draws the path from ingestion to alert, does the basic arithmetic and names a queue, a stream processor and a store for good reasons.
- **L5 (the reported level):** The candidate asks for the missing numbers and keeps the agent out of the per-event path with a cost argument. They handle duplicates and late events with exact keys, keep alerts running during a model outage and put tool permissions outside the model.
- **L6:** The candidate also starts from the base rate and analyst capacity. They treat alert suppression as an attack, design replay that cannot notify, plan evaluation and rollout, and give numbers for backlog recovery.
- **L7:** The candidate also sets the policy for automatic response across products, plans cells and data residency, and decides what to build or buy. They define how the organization learns from missed attacks.
