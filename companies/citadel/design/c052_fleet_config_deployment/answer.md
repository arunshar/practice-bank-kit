# c052 answer: Safe configuration changes and deployments for 200 services

**Core idea:** Every change becomes an immutable release that binds one build to one configuration. A control plane moves a pointer to that release one stage at a time. Agents pull the pointer and converge on it. Rollback moves the pointer back through the same path.

**Pacing:** This design shares an hour with five Python tasks, so plan for about 20 to 25 minutes. That figure is an estimate and was not reported. Spend 3 minutes on clarifying, 2 on scale, 8 on the main path, 7 on rollout failure and 4 on migration.

## **Clarify:**

I would ask these questions first. The stated default lets me continue if the interviewer has no preference.

| Question | Default |
|---|---|
| How many sites and instances are there? | Six production sites, 240 services and 8 instances per service per site. |
| How often do services change? | Three code releases and five configuration releases per service per week. |
| How fast must a rollback finish? | Five minutes after the order, for every reachable instance. |
| May a change land during market hours? | Market-facing services have blackout windows. Other services do not. |
| Do all services run on one scheduler? | No. A host agent hides the difference between processes and containers. |
| Which old channel wins when values conflict? | It is unknown, so we measure it for each service. |
| Can services reload configuration without a restart? | Some can. A restart is the default. |

**Functional scope:** The system covers proposal, validation, approval, staged rollout, rollback, audit, drift detection and migration.

**Out of scope:** The system does not build artifacts, store secrets or run database migrations. It connects to the tools that do.

**Invariants:** These four rules guide every later choice.

1. Each service has exactly one desired release at each site.
2. An artifact and its configuration always move together.
3. A failure of the control plane never stops a running service.
4. Each forward stage needs a passing health gate. Missing data does not count as a pass.

## **Scale:**

**Instances:** 240 services x 6 sites x 8 instances = 11,520 production instances. One service has 48 of them. Test environments add half, so the total is 17,280.

**Agents:** 17,280 instances / 10 per host = 1,728 agents.

**Agent traffic:** Each agent calls its site relay every 10 seconds, which gives 1,728 / 10 = about 173 requests per second. At 2 KB each, that is about 346 KB per second, or 30 GB per day. The relay forwards only changes and a summary, so the central database never sees most of it.

**Change rate:** 240 x 8 = 1,920 releases per week. That is 384 per weekday, or 48 per hour over an 8-hour day. A burst of five times that rate is 240 per hour.

**Release storage:** 300 keys x 100 bytes = 30 KB per site, so six sites need 180 KB. A 20 KB manifest brings it to 200 KB. One year holds 1,920 x 52 = 99,840 releases, or about 20 GB.

**Artifact storage:** 720 builds per week x 500 MB = 360 GB per week. Keeping 13 weeks takes about 4.7 TB per site mirror. The mirror fetches each build over the wide-area link once, and all local hosts copy from it.

**Rollout time:** The restart limit is 25% of a site, or 2 of 8 instances, and one batch takes about 60 seconds.

| Stage | Instances | Restart time | Soak time |
|---|---|---|---|
| 1. Canary in region r1 | 1 | 1 min | 10 min |
| 2. Rest of r1 | 7 | 4 min | 15 min |
| 3. Region r2 and data center dc1 | 16 | 4 min | 10 min |
| 4. Region r3, dc2 and dc3 | 24 | 4 min | 10 min |
| Total | 48 | 13 min | 45 min |

One rollout takes about 58 minutes. At 48 per hour, about 46 are active at once. A burst of 240 per hour would need about 232 at once, so I cap the fleet at 100 and queue the rest. The cap also makes it easier to tell which change caused a problem.

**Rollback time:** All sites roll back in parallel. A poll takes up to 10 seconds and four batches take 240 seconds, so the total is about 250 seconds. This meets the 5-minute target only because the previous artifact stays on each host.

**Conclusion:** The data volume and request rate are small. The hard parts are correctness, the number of machines one mistake can reach, and migration.

## **API:**

Engineers use a CLI or web page over this API. CI uses the same endpoints.

```text
POST /v1/releases
  {service, artifact_digest, config_commit, idempotency_key}
  -> {release_id, validation: PENDING}

GET  /v1/releases/{id}/diff?against={release_id}
  -> rendered key changes for each site, plus the artifact change

POST /v1/releases/{id}/approve      {comment}

POST /v1/rollouts
  {release_id, policy_id, expected_generations, idempotency_key}
  -> {rollout_id}

POST /v1/rollouts/{id}/pause | resume
POST /v1/rollouts/{id}/rollback     {reason, sites: "all" | [...]}

GET  /v1/services/{name}/state
  -> for each site: desired release, observed releases, known-good release

# Agent side, over mutual TLS, always started by the agent
GET  /v1/agent/desired?host={id}&since={cursor}
POST /v1/agent/status
  {service, instance, generation, release_id, config_hash, phase, error}
```

- `idempotency_key` makes a CI retry safe.
- `expected_generations` is a compare-and-set guard. A rollout fails to start if someone else changed the target after the engineer read it.
- No endpoint accepts a shell command. The agent supports a short list of typed actions.

## **Data model:**

```text
release            (immutable)
  release_id PK, service, artifact_digest, config_commit,
  config_schema_version, manifest_hash, signature,
  rollback_safe, author, created_at

release_config     (immutable)
  release_id, site, rendered_blob_uri, config_hash
  PK (release_id, site)

assignment         (the only mutable desired state)
  service, site, stable_release_id, target_release_id,
  target_count, generation, known_good_release_id, rollout_id, signature
  PK (service, site)

rollout
  rollout_id PK, service, release_id, policy_id, state, stage,
  lease_owner, lease_epoch, started_at

rollout_target     (snapshot taken at the start)
  rollout_id, site, previous_good_release_id, state
  PK (rollout_id, site)

instance_status    (latest observation)
  service, site, instance, observed_generation, release_id,
  config_hash, phase, last_seen

config_authority   (migration)
  service, site, authority: LEGACY | SHADOW | MANAGED, changed_by

audit_event        (append only)
  event_id, actor, action, object, before, after, reason, at
```

**System of record:** The release registry is a relational database, and its `assignment` table says what should run. Git stores authored configuration and review history. A merge creates a candidate release, and only a rollout changes `assignment`. `instance_status` records what does run, so desired and observed state never share a field.

**Canary representation:** `target_count` instances run the target release and the others run the stable release. The site controller picks the instances in a fixed order, so a retry selects the same ones. When a site finishes, the target becomes the stable release.

**Generation:** Each write to an assignment raises `generation` by one. An agent ignores any instruction with a lower generation than the last one it accepted. A rollback is a new, higher generation that points at an older release. A delayed message therefore cannot bring the bad release back.

**Transactions:** One transaction updates the assignment, the rollout state and the audit event. It also writes an outbox row, which a worker uses to notify the site relays. Polling still delivers the change if that notice is lost.

## **Architecture:**

```text
 engineer --> Git review --> CI build --> artifact registry
                 |               |               |
                 v               v               |
          +-----------------------------+        |
          | Release service             |        |
          | render, validate, sign      |        |
          +-------------+---------------+        |
                        v                        |
          +-----------------------------+        |
          | Release registry (SQL)      |        |
          | SYSTEM OF RECORD + audit    |        |
          +-------------+---------------+        |
                        ^                        |
                        v                        |
          +-----------------------------+        |
          | Rollout controller          |<-- health gate service
          | stages, locks, rollback     |        ^
          +-------------+---------------+        |  metrics
                        | desired state          |
        ================|========================|====== each site
                        v                        v
              +-------------------+    +------------------+
              | Site relay and    |    | Artifact mirror  |
              | site controller   |    +--------+---------+
              +---------+---------+             |
                        ^ agents pull           |
              +---------+-----------------------v---+
              | Host agent: reconcile, last good    |
              | copy on disk, local health check    |
              +---------+---------------------------+
                        v
                  service instances --> metrics
```

**Path of a configuration change:**

1. An engineer edits typed configuration in Git and opens a review.
2. The release service merges the layers in a fixed order: base, environment, site, then service override. It stores the final values, so no lookup order remains at runtime.
3. Validation runs, and the reviewer sees the final difference for each site.
4. After approval, the release service signs an immutable release. It holds the current artifact digest and the new configuration.
5. The rollout controller takes the lock for that service and records the known-good release at each site.
6. It updates the assignment for the canary. The agent pulls the change, applies it and reports back.
7. The gate passes, and the next stage begins. After the last stage, the release becomes known good everywhere.

**Path of a deployment:** The steps are the same. The new release holds a new artifact digest and keeps the configuration, or changes both.

## **Deep dives:**

### 1. Validation before rollout

Checks run from cheap to expensive, and any failure stops the release.

1. **Schema:** Each key has a type, a range and an owner. Unknown keys fail, because a misspelled key is a common mistake.
2. **Compatibility:** Each artifact declares the configuration schema versions it accepts. The release must fall inside that range.
3. **References:** Every secret reference, hostname and artifact digest must exist at every target site.
4. **Policy:** Sensitive keys, such as risk limits, need a second approver from the owning team.
5. **Trial start:** CI starts the real artifact in check mode with the rendered configuration of each site.

Validation catches malformed values. It cannot catch a well-formed value that is wrong, so the canary is still needed.

### 2. The reconcile loop on a host

```text
every 10 seconds, or when notified:
    want = desired state from the site relay
    if the relay is unreachable:
        want = last accepted state on local disk
    if a signature is invalid or want.generation < accepted.generation:
        report the error, keep the current state and return
    save want durably, then set accepted = want
    if running (artifact, config_hash) == want:
        report HEALTHY or UNHEALTHY and return
    download into a new directory and verify the digest
    ask the site controller for a restart slot
    drain -> stop -> switch the "current" link atomically -> start
    wait for readiness, then report the result
```

- **Idempotent:** The loop compares states and does not replay commands. A crash at any line is safe, because the next pass starts from the comparison.
- **Last good copy:** The agent keeps the current and previous releases on disk. A host can reboot during a control plane outage and still start its services.
- **Bounded retries:** After three failed starts, the agent reports `FAILED` and stops trying. The site controller then leaves the other instances alone. A new generation resets the count, so a rollback order is always tried.
- **Restart slots:** The site controller gives out at most 2 of 8 slots for a service. It counts instances that are already unhealthy against this limit, so a rollout cannot take down more healthy ones. An instance that is itself unhealthy may restart without a free slot, because it serves nothing. Without this exception, a release that broke three instances would block its own rollback.

### 3. Stages and health gates

The controller is a stored state machine: `PENDING -> CANARY -> SITE -> WAVE_n -> DONE`. It can also enter `PAUSED`, `ROLLING_BACK`, `ROLLED_BACK` and `NEEDS_HUMAN`. A controller worker holds a lease with an epoch number, and the database rejects writes from an older epoch. A new worker resumes from the stored stage after a crash.

A gate returns one of three answers:

| Answer | Rule | Action |
|---|---|---|
| PASS | All instances converged, and errors, latency and business checks are inside limits for the whole soak. | Start the next stage. |
| FAIL | A hard limit is crossed or instances crash repeatedly. | Roll back automatically. |
| UNKNOWN | Metrics are missing or there are too few requests. | Pause and tell the owner. |

**Comparison group:** The canary is compared with old-release instances at the same site over the same minutes. A market-wide jump in load then affects both groups equally.

**Is the canary large enough?** Take a service with 100 requests per second over 48 instances. One canary sees about 2.1 per second, or 1,250 in 10 minutes. A normal 0.1% error rate gives about 1 error, and a 1% rate gives about 12. That gap is visible. A service with 1 request per second gives the canary only about 12 requests, so its gate needs synthetic probes or a longer soak.

### 4. Partial failure across sites

This is the case to rehearse. Release R41 is known good everywhere, and R42 is rolling out.

Every site starts at generation 7. Site r1 has had three writes: the canary, the full count, and the promotion of R42 to stable. Sites r2 and dc1 have had one write each.

| Site | Before failure | Generation | After the rollback order |
|---|---|---|---|
| r1 | R42, healthy | 10 | R41, generation 11 |
| r2 | R42, healthy | 8 | R41, generation 9 |
| dc1 | R42, failing | 8 | R41, generation 9 |
| r3, dc2, dc3 | R41, not started | 7 | R41, still generation 7 |

1. The gate for dc1 returns FAIL. The controller freezes the rollout, so stage 4 never starts.
2. One transaction points r1, r2 and dc1 at R41, and each site's generation rises by one. The value comes from `rollout_target`, which was saved before the rollout began.
3. Agents see a higher generation and converge. R41 holds both the old artifact and the old configuration, so no mixture such as new code with old settings can be desired.
4. The state becomes `ROLLED_BACK` only when every instance reports its site's new generation and the R41 hash.

**Why healthy sites go back too:** R42 passed only a short soak there, and one version is easier to operate during an incident. An owner can choose to hold the healthy sites, but must give a reason and an expiry time.

**A site is unreachable during rollback:** Suppose dc1 loses its link after it received R42. The controller records generation 9 for dc1 and shows the site as `UNKNOWN`. It never claims success. Traffic moves away from dc1 if the service allows it. The site controller may also restore R41 by itself when its local checks fail, because its stage grant names R41 as the fallback. It cannot advance to a new stage without the central controller. When the link returns, dc1 accepts generation 9.

**Mixed versions during any rollout:** R41 and R42 run together for up to an hour, so messages and database schemas must work with both. Teams add new fields first, move the code next, and remove old fields in a later release. A release that breaks this rule sets `rollback_safe = false`. It needs extra approval, and its recovery plan is to roll forward.

### 5. Migration from the legacy channels

Authority is set for each service and site. At any moment exactly one side may write, and `config_authority` names it.

| Legacy channel | Adapter during migration | End state |
|---|---|---|
| Property files in Git | An importer parses them into typed keys. | They become typed source files behind the same review. |
| Hand-set environment variables | The agent reads the environment of the running process and hides secrets. | The agent sets the environment from the release. |
| NFS files | A watcher takes snapshots with hashes. | The mount is read-only, and later it is removed. |
| SSH scripts | The agent runs the approved local steps as typed actions. | Deployment keys for SSH are revoked. |

1. **Inventory:** Agents run in read-only mode and record each effective value with its origin. This step shows the real precedence for each service.
2. **Shadow:** Legacy stays in charge. The new system renders its version and compares the two. The scale is 240 services x 300 keys x 6 sites = 432,000 comparisons. If 0.5% differ, that is 2,160 differences, and grouping them by key gives a much shorter list of causes.
3. **Cut over:** A service moves after 7 days without an unexplained difference. The agent writes the same file and variables the process already reads, so application code does not change. The first managed release copies the current values exactly, so a failure points to the mechanism and not to a new value.
4. **Lock:** Direct writes to the old channel are blocked for that service at once. If they stay open, two authorities return.
5. **Retire:** The adapter goes away after 30 stable days.

**Shared NFS files:** One file may serve both migrated and unmigrated services. The new system then becomes the only writer of that file and exports it for the services still on the old path. A file moves as a unit, so nobody splits its ownership.

**Undoing a cutover:** The snapshot from the cutover is kept. An audited switch back to `LEGACY` first exports the current managed values, so later changes are not lost.

**Schedule:** Move 5 low-risk services first, then 20 per week. The other 235 take 12 weeks. Market-facing services go last.

### 6. A shared value that many services use

Suppose 40 services inherit one base value, and an engineer edits it. The release service creates 40 releases in one group. The rollout controller stages the group by service as well as by site. It starts with 2 low-risk services, continues with 10, and then does the other 28. This matters because a shared value can otherwise bypass the canary, exactly as a direct NFS edit does today.

### 7. Emergency changes

An emergency release uses the same registry, signature and agents. It needs two approvers, uses a shorter soak and may enter a blackout window. A rollback needs only one authorized person, and it is always allowed during a blackout. SSH access for diagnosis can remain as a time-limited, recorded session. If someone changes a file by hand, the agent reports the drift and restores the managed state.

### 8. Upgrading the control plane itself

The agent can break every host, so it has the slowest rollout and its own canary group. It keeps two installed copies, and a small supervisor returns to the old copy if the new one fails to check in. The control plane runs in two independent installations, and each one deploys the other. A documented bootstrap can also rebuild it from signed releases in object storage.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Delivery | Agents pull. | The center pushes. | Pull repairs missed updates and needs no inbound host access. It adds up to 10 seconds. |
| Authority | Registry, with Git as the source. | Git alone. | Stages, locks and generations need transactions. The cost is a second store, so each release records its Git commit. |
| Release unit | Build and configuration together. | Two separate versions. | One pointer restores a tested pair. A small setting change creates a full release record, which costs only about 200 KB. |
| Rendering | Before the rollout. | When the service starts. | The reviewer sees the exact values. A shared edit creates many releases. |
| Partial failure | Return all sites. | Fix only the failed site. | The fleet ends on one version. Healthy sites pay for one extra restart. |
| Availability | Stop new changes in an outage. | Let sites continue alone. | Correct order matters more than release speed. Running services are not affected. |
| Tooling | Build the thin release and rollout layer. | Adopt Argo CD, Argo Rollouts or Spinnaker. | Existing tools fit well if all services run on Kubernetes. Mixed hosts and four old channels need custom adapters. I would reuse Git, CI, the registry and the metrics system. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Control plane is down. | No new rollout can start. | Agents keep the last accepted state, and a standby takes over. |
| Primary database is lost. | Desired state cannot be written. | A synchronous standby in another site takes over without losing committed writes. |
| Controller worker dies in the middle of a stage. | The stage waits. | The lease expires, and a new worker reads the stored state. |
| Old message arrives late. | The bad release could return. | The agent rejects the lower generation. |
| Metrics system fails. | Health is unknown. | Gates pause. Manual rollback still works. |
| Artifact mirror fails. | New hosts cannot fetch a build. | Rollback uses the local copy, and downloads use another site's mirror. |
| Bad value passes validation. | The canary fails. | The damage stays at 1 of 48 instances, or about 2% of traffic. |
| Fault appears hours later. | The release is already marked known good. | An operator selects any earlier compatible release and starts the same rollback. |
| Old secret was revoked. | A rollback could restore a dead credential. | Releases refer to a secret by name, so the current valid version is used. |
| Attacker reaches the relay. | False instructions could be sent. | The controller signs each assignment, which covers the service, site, release and generation. Agents check that signature and the release signature. A signed release alone is not enough, because the attacker could replay an old one. A relay holds no signing key. |

**Main signals:**

- Convergence lag is the time from an assignment write to 99% of instances reporting that generation. The alert limit is 5 minutes.
- Drift count is the number of instances whose hash differs from the desired one outside a rollout.
- Rollback time is measured from the order to full convergence.
- Change failure rate is the share of rollouts that end in a rollback, split by service and change type.
- Silent agents are hosts that have not reported for 60 seconds.
- Gate outcomes show how often PASS, FAIL and UNKNOWN occur. A high UNKNOWN rate means the gates lack data.
- Migration progress counts services in each authority state, open differences and blocked writes to old channels.

**Practice:** The team rolls back a harmless release every week and disconnects one test site every month. An unused rollback path cannot be trusted.

## **Follow-ups:**

The first two come from the source as rehearsal prompts. The others are likely questions that I added.

1. **Trace a change and show where each old channel enters:** Use the two paths in the architecture section and the channel table in deep dive 5. A rollback starts in one of two ways. A gate returns FAIL, or an authorized person calls the rollback endpoint. Both write a new generation that points at the previous good release.
2. **Some regions succeed and others fail:** Freeze the rollout, take the saved good release for each site, and write it with a higher generation. Agents restore the build and the configuration together. An unreachable site stays `UNKNOWN` until it reports. Deep dive 4 gives the full trace.
3. **Why not run Ansible from CI?** That removes manual SSH, but it is still a push. A host that is offline during the run stays wrong. No component keeps comparing desired and actual state.
4. **Two engineers change one service at the same time:** The service lock allows one active rollout. The second release waits, and its `expected_generations` check fails if the base moved. The engineer then rebases and reviews a new difference.
5. **A new host starts during a rollout:** The site controller gives it the stable release unless the target count is not yet met. The new host therefore cannot enlarge the canary by accident.
6. **Can a setting change without a restart?** Yes, if its schema marks the key as safe to reload. The agent writes the new file, signals the process and waits until the process reports the new hash. Stages and gates still apply.
7. **A service has one active leader:** Update the standby first and check it. Then move leadership and update the old leader. The restart limit for this service is one instance.
8. **What would you build first?** Build the registry, the read-only agents and the inventory first. Next, add staged rollout with manual gates for five services. Automatic gates come after the metrics have earned trust.

## **What a strong answer shows at each level:**

The report gives no level, so these are coaching guides and not a published rubric.

- **Mid-level:** The candidate draws one source of truth, versioned releases, a canary and a rollback. The path from a Git change to a host is complete, and SSH is gone.
- **Senior:** The candidate also binds build and configuration, separates desired from observed state, and explains idempotent agents. They trace a partial failure and handle missing metrics as a pause. They give clear precedence for each stage of migration.
- **Staff:** The candidate also limits the damage from shared values, agents and the control plane itself. They cover generations, site partitions and changes that cannot be reversed. They sequence the migration so that each step has value and can be undone. They say when an existing tool is the better choice.

**Common mistakes:**

- The candidate calls both Git and the database the source of truth and gives no rule for conflicts.
- Rollback restores the build but leaves the new configuration in place.
- The gate treats missing metrics as healthy.
- The old NFS mount stays writable after cutover.
- The candidate spends most of the time on tool names and never traces a failure.
