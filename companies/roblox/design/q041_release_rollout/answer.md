# q041: Release rollout workflow, answer

**Short answer:** Treat each release as an immutable pair of build and configuration. A global controller decides which region may move to which stage, and a controller in each region does the work. Moving forward needs global permission and a passing health gate. Stopping and going back can be decided locally at any time.

**Plan for 60 minutes:** Spend 6 minutes on questions, 5 on scale, 8 on the API and data model, 12 on the diagram and one full rollout, 20 on deep dives and 9 on failures and follow-ups. The best two deep dives are coordination across regions and the health gate.

The source gives only a one-sentence prompt. Every number below is an assumption, so say so in the room.

**Clarify:**

| Question to ask | Choice used here |
|---|---|
| What is being released? | Stateless backend services come first. Game server builds come second, and the player app is a follow-up. |
| How many regions are there, and which back each other up? | There are 8 regions in four failover pairs. |
| How large are the services? | The average is 10 instances per region, and the largest is 200. |
| How often do teams release? | They start 100 releases per weekday. |
| How fast must a rollback finish? | It finishes within 10 minutes in every reachable region. |
| May regions run different versions? | Yes, but only during a rollout, which lasts a few hours. |
| Is rollback automatic? | It is automatic when a gate fails, and any on-call engineer can order it. |

**Functional needs:** Engineers start, watch, pause, resume and roll back a release.

**Rules that never break:**

1. A stage opens only after a health gate passes. Missing data is not a pass.
2. Two regions that back each other up are never moved forward in the same wave. A rollback may touch both, because leaving a bad release in place is the larger risk.
3. A late or repeated order never moves a region back onto a bad release.
4. A failure of the control plane never stops a running service.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Service instances | 300 services x 8 regions x 10 | 24,000 |
| Hosts for services | 24,000 / 10 per host | 2,400 |
| Game hosts | 8 regions x 1,000 | 8,000 |
| Agent polling | (2,400 + 8,000) hosts / 10 s | 1,040 per second, or 130 per region |
| Instance updates | 100 releases x 80 instances | 8,000 per day |
| State events | 8,000 x 6 events | 48,000 per day |
| Largest service image | 1,600 instances x 500 MB | 800 GB |
| Game build in one region | 1,000 hosts x 2 GB | 2 TB, or 4.4 Gbit/s over one hour |

**Time for the largest service:** It has 200 instances per region. A forward batch updates up to 20 instances, which is 10%, and takes 3 minutes.

| Step | New instances per region | Batches | Install | Watch |
|---|---|---|---|---|
| Wave 1, region A, 1% | 2 | 1 | 3 min | 15 min |
| Wave 1, region A, 25% | 48 | 3 | 9 min | 10 min |
| Wave 1, region A, 100% | 150 | 8 | 24 min | 10 min |
| Watch region A | 0 | 0 | 0 min | 30 min |
| Wave 2, regions C, E, G, 10% | 20 | 1 | 3 min | 10 min |
| Wave 2, regions C, E, G, 100% | 180 | 9 | 27 min | 10 min |
| Watch wave 2 | 0 | 0 | 0 min | 20 min |
| Wave 3, regions B, D, F, H, 10% | 20 | 1 | 3 min | 10 min |
| Wave 3, regions B, D, F, H, 100% | 180 | 9 | 27 min | 10 min |

The total is 96 minutes of installs and 125 minutes of watching, which is 221 minutes, or about 3.7 hours.

**Active rollouts:** Teams start 100 / 8 = 12.5 rollouts per hour. If each one lasted 3.7 hours, about 46 would be active at once.

**Reach of a bad release:** The first canary touches 2 of 1,600 instances, or 0.125%. Region A is 12.5% of traffic, and waves 1 and 2 together are 50%.

**Rollback time:** The old image is still on each host, so a rollback batch takes about 2 minutes. A rollback batch may cover 25% of a region, so four batches take 8 minutes. At 40% peak use, the remaining 75% of instances run at 0.40 / 0.75 = 53% load. All regions roll back in parallel, so the 10-minute target holds.

**Failover room:** A region that takes its partner's traffic runs at 2 x 40% = 80% load. A peak use of 60% would need 120% after a failover, so the pairs could not protect each other.

**What the numbers say:** The control data is tiny. The design effort belongs in safe decisions, and image bytes must come from a mirror inside each region.

**API:**

```text
POST /v1/releases                    Idempotency-Key: <key>
  { service, artifact_digest, config_version, min_compatible_version,
    rollback_safe }
  -> 201 { release_id }

POST /v1/rollouts                    Idempotency-Key: <key>
  { release_id, policy_id }
  -> 202 { rollout_id, state: "PENDING", revision: 1 }
  -> 409 if the service already has an active rollout

GET  /v1/rollouts/{id}               state, wave, status of each region, hold reason
POST /v1/rollouts/{id}/pause
POST /v1/rollouts/{id}/resume        If-Match: <revision>
POST /v1/rollouts/{id}/rollback      { regions: "all" | [...], reason }
GET  /v1/services/{name}/versions    desired and running version in each region
```

Calls between the global controller and one region:

```text
POST /v1/region/advance
  { rollout_id, release_id, stage, expected_region_revision }
  -> OK { region_revision } | CONFLICT { region_revision, state }

POST /v1/region/rollback   { rollout_id, to_release_id }
GET  /v1/region/status?rollout_id=...
```

- **Resume needs a revision:** An old browser tab cannot restart a rollout that a colleague just paused.
- **Pause and rollback need none:** An engineer in an incident must not lose a race.
- **Local entry point:** Each region also exposes `rollback` directly to on-call staff. It works when the global controller is unreachable.

**Data model:**

Global database, replicated by consensus across three regions:

| Table | Key | Main fields |
|---|---|---|
| `releases` | release_id | service, artifact_digest, config_version, min_compatible_version, rollback_safe, signature, author |
| `policies` | policy_id | waves, stage percents, watch times, gate limits, batch limits |
| `rollouts` | rollout_id | service, release_id, previous_release_id, state, wave, revision, hold_reason |
| `rollout_regions` | (rollout_id, region) | stage, state, region_revision, last_report_at |
| `service_locks` | service | active_rollout_id |
| `events` | event_id | rollout_id, region, actor, old state, new state, reason, time |
| `outbox` | message_id | region, order, sent_at |

Database in each region:

| Table | Key | Main fields |
|---|---|---|
| `region_services` | service | stable_release_id, target_release_id, target_percent, region_revision, rollout_id |
| `instances` | instance_id | service, desired_release_id, generation, running_release_id, state |
| `rejected` | rollout_id | reason, time |

- **Release rows never change:** The same digest runs in the canary and in the last region. A rebuild would be a different artifact, so tests on the first would prove nothing about the second.
- **One transaction for each decision:** The state change, the event and the outbox row are saved together. A worker sends the orders, so a crash cannot lose one.
- **Desired and running are separate:** The version page shows both, and a gap between them is visible.

Rollout states:

```text
PENDING -> RUNNING(wave 1) -> RUNNING(wave 2) -> RUNNING(wave 3) -> SUCCEEDED
              |  ^
              v  |
             PAUSED

RUNNING or PAUSED -> ROLLING_BACK -> ROLLED_BACK
                          |
                          +--> NEEDS_HUMAN   (a region cannot confirm)
```

**Architecture:**

```text
 CI: build, test, sign ---> artifact store ---------------+
        |                                                 |
        v                                                 |
 +--------------+    +-----------------------------+      |
 | Release API  |--->| Global database (consensus) |      |
 +--------------+    +-----------------------------+      |
                          ^               |               |
                          |               v outbox        |
                     +-----------------------------+      |
                     | Global rollout controller   |      |
                     | waves, locks, global stop   |      |
                     +-----------------------------+      |
                        | advance          ^              |
                        | rollback         | status       |
 =======================|==================|==============|==== each region
                        v                  |              v
                     +-----------------------------+  +----------+
                     | Regional controller + DB    |  | Artifact |
                     | batches, limits, local stop |  | mirror   |
                     +-----------------------------+  +----------+
                        ^ agents pull      ^              |
                        |                  | verdict      |
                     +-----------+   +-------------+      |
                     | Host      |   | Health gate |      |
                     | agents    |   | service     |      |
                     +-----------+   +-------------+      |
                        |      ^           ^              |
                        v      +-----------|--------------+
                     instances ----> regional metrics
```

**One full rollout:**

1. CI stores the signed image and registers a release. An engineer starts a rollout, and one transaction takes the service lock.
2. Each regional mirror copies the image once. A region cannot begin until its mirror has checked the digest.
3. The global controller sends `advance` to region A for the 1% stage.
4. The regional controller picks 2 instances in different zones. Their agents drain traffic, start the new version, pass local checks and rejoin the load balancer.
5. The regional gate compares the new instances with the old ones for 15 minutes and returns a verdict.
6. The region reports PASS. The global controller saves it and opens the next stage.
7. Region A finishes and is watched for 30 minutes. Wave 2 then starts in C, E and G.
8. After wave 3 passes, the release becomes the stable version and the lock is freed.

**Deep dives:**

**Deep dive 1: Coordination across regions**

The rule is simple. **Going forward is a global decision, and stopping is a local one.**

- **Why forward is global:** Only the global controller knows whether the other regions are healthy and whether a failover partner is weak.
- **Why stopping is local:** The region with the problem sees it first. It must not wait for a call across an ocean.

**Late orders:** Each region keeps a `region_revision` that rises on every change. An `advance` order carries the revision that the global controller last saw.

```sql
UPDATE region_services
   SET target_release_id = :release, target_percent = :percent,
       rollout_id = :rollout, region_revision = region_revision + 1
 WHERE service = :service
   AND region_revision = :expected_region_revision
   AND NOT EXISTS (SELECT 1 FROM rejected WHERE rollout_id = :rollout)
-- No row changed means CONFLICT. The caller reads the status and decides again.
```

In Example 3, the local rollback raised the revision and added the rollout to `rejected`. Either check is enough to refuse the delayed order. A rollback order skips the revision check, but it names its rollout. A region ignores it when a newer rollout is active there.

**Lost contact:** A region that cannot reach the global controller finishes the batch in progress and then holds. It may still roll back by itself. The global controller marks the region `UNKNOWN` after 60 seconds and opens no further wave.

**Order of waves:** Each wave holds at most one region from each failover pair. A goes first, then C, E and G, and then B, D, F and H. If the new version breaks C, region D still runs the old version and can take its traffic at 80% load. The controller also delays a region during its local evening peak.

**Region already in trouble:** The controller checks for open incidents and traffic failovers before every stage. If D is carrying the traffic of C, both regions are frozen.

**Deep dive 2: The health gate**

Three layers answer three different questions.

| Layer | Question | Example signals |
|---|---|---|
| Instance | Did this copy start correctly? | The process is up, the version matches and the readiness check passes. |
| Service | Is the new version worse than the old one? | The gate compares error rate, 99th percentile latency, memory and crash count. |
| Player | Are players affected? | The gate checks join success rate, disconnect rate and purchase success rate. |

**Compare in the same place and time:** The gate compares new and old instances in the same region over the same minutes. A weekend surge then affects both groups. After 100% of a region is updated, no old instances remain there. The gate then uses regions that still run the old version, together with the same hour last week.

**Is there enough data?** Suppose each instance serves 50 requests per second. The 2 canary instances see 2 x 50 x 900 s = 90,000 requests in 15 minutes. A normal error rate of 0.1% gives about 90 errors, with random variation of about 9. A rate of 0.2% gives about 180 errors, so the gate sees the change clearly. A service with 1 request per minute would give no useful answer, so its policy uses test traffic and a longer watch.

| Verdict | Rule | Action |
|---|---|---|
| PASS | Every limit held for the whole watch, with enough data. | Open the next stage. |
| FAIL | A hard limit was crossed, or new instances keep crashing. | Roll back. |
| UNKNOWN | Data is missing, old or too small. | Hold, and page the owner after 30 minutes. |

**False alarms:** A gate that checks 20 signals will sometimes fail by chance. A few signals can force a rollback, and each must stay bad for several minutes. The other signals only pause the rollout for a person.

**Slow problems:** A memory leak may take hours to appear. The watch time after region A catches some of these. Alerts for the next 24 hours name the recent release, so the on-call engineer can link the two quickly.

**Deep dive 3: Rollback**

There are three tools, and the fastest suitable one goes first.

| Tool | Time | When it fits |
|---|---|---|
| Turn off a feature flag | seconds | The fault is in new code behind a flag. |
| Move traffic to the partner region | about a minute | One region is badly broken, and its partner has room. |
| Return to the previous release | up to 10 minutes | This is the default for everything else. |

- **Who goes back:** All regions that received the release go back. In Example 2, the regions are A, C, E and G. The new version passed only a short watch elsewhere, and one version is easier to run during an incident.
- **Same path:** A rollback uses the normal agents, batches and instance checks. A path that is used only in emergencies tends to be broken when it is needed.
- **Room for repair:** The batch limit counts instances that are out of service. An instance that is already broken may always be replaced, because this removes no capacity. Without this rule, a bad release could fill the limit and block its own rollback.
- **Finished means confirmed:** The state becomes `ROLLED_BACK` only when every region reports the old version. A silent region leaves the rollout in `NEEDS_HUMAN`.
- **After success:** The service lock is already free, so undoing a finished release is a new rollout of the previous one. Any on-call engineer may start it without a second approver. It uses rollback batches in all regions at once, and it still needs `rollback_safe` to be true.
- **Data changes:** Rollback restores code and configuration, but it cannot restore data. Teams first add the new column or field, then release code that uses it, and remove the old one in a later release. A release that breaks this rule sets `rollback_safe = false`. It needs a second approver and a written plan to fix forward.

**Deep dive 4: Mixed versions**

Two versions of a service run together for about 3.7 hours. This is normal, so every release must work beside the one before it.

- **Requests:** New code accepts old requests, and it does not send new fields that old code would reject.
- **Replicated data:** Region A may write a record that region B reads with old code. Old code must therefore ignore unknown fields and keep them when it writes the record back.
- **Automatic check:** CI runs the tests of the new version against the stable version. The release API refuses a release whose `min_compatible_version` is newer than the version now running anywhere.
- **Behavior changes:** Code ships with the feature off. After all regions run it, a flag turns the feature on in its own staged rollout.

**Deep dive 5: Game server builds**

A game server process holds one live session, so replacing it interrupts players. The control plane stays the same, and the regional executor changes.

1. The agent downloads the new build next to the old one on each game host.
2. The stage percent now means the share of **new sessions** that start on the new build.
3. Old sessions stay on the old build until they end. No capacity is lost, because each host runs both builds.
4. The health gate compares crash rate, frame time on the server and early exits of the two groups of sessions.

**Time to finish:** Assume that session endings are memoryless with a mean of 60 minutes. The share of old sessions left after t hours is e^(-t). After 3 hours it is 5.0%, or about 2,490 of the 50,000 sessions in a region. After 4 hours it is 1.8%, or about 916. The system then warns the remaining players and moves them to a new session.

**Rollback:** The placement service stops choosing the bad build within seconds. Sessions already on it may finish if the fault is mild. A serious fault, such as lost player data, justifies ending them early.

**Placement must know versions:** Friends who join a session must have a player app that is compatible with that server build. Each build lists the app versions that it accepts, and the placement service checks the list. Servers are released before the app, so a new app always finds a server that understands it.

**Trade-offs:**

| Decision | Choice | What it costs | When I would change it |
|---|---|---|---|
| One controller or two levels | Global decisions with regional execution | There are two state machines to keep in step. | One controller is enough for a single region. |
| Order of regions | Three waves | A release takes about 3.7 hours. | Low-risk services can use shorter watch times. |
| Update in batches or run two full copies | Batches | Rollback takes minutes. | A small critical service can keep a full second copy and switch traffic at once. |
| Failure in one region | All regions go back | Healthy regions pay for one more restart. | The owner may hold them when the cause is clearly local. |
| Pull or push to hosts | Agents pull | Each step waits up to 10 seconds. | I would add a push hint when speed matters. |
| Missing metrics | Hold | A metrics outage blocks releases. | Only an audited emergency policy may skip this. |
| Build or buy | Build the wave logic and reuse the rest | We own a small service. | A cluster scheduler with a rollout add-on may already cover one region. |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| The global controller crashes. | A standby takes the lease, reads the saved state and continues. An old leader cannot write, because each write checks the lease number. |
| The global database loses a region. | Two of three copies remain, so writes continue. |
| The global control plane is fully down. | Services keep running, and each region can still roll back locally. |
| A region is cut off. | It holds, and no new wave opens. |
| An order arrives twice or late. | The revision check refuses a repeated or late advance order. A repeated rollback order names the same old release, so it changes nothing. A region ignores a late rollback order when a newer rollout is active. |
| An agent dies in the middle of an install. | It restarts, compares the desired and running versions and repeats the step safely. |
| The image is damaged. | The digest check fails before any traffic moves. |
| The metrics system fails. | The gate returns UNKNOWN and the rollout holds. |
| Two teams break each other at the same time. | Each rollout is visible on one shared timeline, and the on-call engineer can freeze a region. |

**Signals for each rollout:** The page shows the version share by region, the current stage, the verdict with its numbers, the hold reason and the time since the last progress.

**Signals for the platform:**

- Change failure rate is the share of rollouts that end in a rollback.
- Rollback time runs from the order to the last confirmed region.
- Convergence lag is the gap between a desired version and the running version.
- UNKNOWN rate shows how often gates lack data.
- Version skew counts services that run two versions for more than 24 hours.

**Alerts:** The on-call engineer is paged when a rollback passes 10 minutes, when a region is silent for 5 minutes during a rollout, or when too many instances are out of service. The last alert uses a separate monitoring path, so a controller bug cannot hide it.

**Security:** CI signs each image, and agents check the signature and digest. The controller has no signing key. Each region accepts orders only from the global controller or from on-call staff with a strong login. Every action records a person and a reason.

**Follow-ups:**

1. **One region fails after three passed:** All of them go back by default. The owner may hold the healthy regions if the cause is clearly local, such as a missing secret in one region. The hold needs a reason and an end time.
2. **A region loses contact:** It finishes the current batch and holds. It may roll back alone, but it may not open a stage. When contact returns, the global controller reads its state before it sends any order.
3. **Metrics go down:** The verdict is UNKNOWN, so the rollout holds and the owner is paged after 30 minutes. A person can still roll back, because rollback needs no gate.
4. **Schema changes:** Rollback is safe only when the old code can read the new data. The change is split into an add step, a use step and a later remove step. The remove step waits until rollback to the older code is no longer needed.
5. **Live sessions:** New sessions start on the new build, and old sessions end naturally. After 4 hours the few that remain are moved with a warning.
6. **The player app:** App stores offer staged release, but an installed app cannot be pulled back. Risky features therefore sit behind server flags that can be turned off. Servers must support older app versions for a stated period, and a minimum version forces an update only for serious problems.
7. **Two services that change together:** First, release the provider so that it accepts both old and new requests. Then release the caller. The provider drops the old form later. This removes the need for one atomic release across services.
8. **An urgent security fix:** An emergency policy keeps the 1% canary and shortens each watch. For example, it uses 5 minutes and two waves. It needs two approvers. The pair rule and the signature check still apply.
9. **A region goes down during a rollout:** Freeze all rollouts first, because the remaining regions now carry more load. If the partner region is in the middle of an update, finish or undo its current batch so that all of its instances can serve. Resume only after traffic returns to normal.
10. **Releasing the rollout system:** Regional controllers update one region at a time, with a simpler tool that does not depend on this system. Agents move the slowest of all. A small starter process restores the last good agent when a new one fails to check in.

**What a strong answer shows at each level:**

The source does not give a level, so these descriptions are a guide written for this bank.

- **Mid-level:** The candidate gives a working flow with a canary, health checks, batches and rollback. They keep the build unchanged between stages. They handle a failed instance and a repeated request.
- **Senior:** The candidate separates global and regional control and explains what a region may do alone. They compare the canary with old instances at the same time, and they treat missing data as a hold. They raise mixed versions and schema changes without being asked.
- **Staff:** The candidate also finds the hard interactions. These include failover pairs in the same wave, a rollback blocked by its own limit and late orders after a local rollback. They notice that live game sessions change the meaning of a percentage. They discuss how teams adopt the process and which risks deserve a slower path.

**Common mistakes:**

- The candidate updates all regions at once after one canary.
- The candidate checks only whether the process is running.
- The candidate says "roll back" and does not mention data.
- The candidate lets the global controller become a single point of failure for rollback.
- The candidate assumes that every region is always reachable.
- The candidate forgets that players are inside the game servers.
