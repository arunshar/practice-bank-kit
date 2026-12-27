# a146: Fleet deployment and orchestration system, answer

**Short answer:** Store the desired version of every machine in a database, and let a reconciler move the fleet toward it in stages. An agent on each machine pulls its desired state and must win a start permit before it touches the service. A generation number on each machine makes repeated and outdated orders harmless.

**Plan for 30 minutes:** Spend 4 minutes on questions, 3 on scale, 5 on the API and data model, 8 on the diagram and one full rollout, 8 on two deep dives, and 2 on monitoring. The best two deep dives are stale orders and the unavailable limit.

The report gives only the topic. Every number below is an assumption, so say so in the room.

**Clarify:**

| Question to ask | Choice used here |
|---|---|
| Are these servers or containers? | They are long-lived servers, and each one runs an agent. |
| How large is the fleet? | The region has 100,000 machines, and the largest deployment has 10,000. |
| Who may be out of service? | At most 5% of a fleet may be unavailable at once. |
| What decides that a version is good? | Machine checks and service metrics both decide. |
| Can two deployments overlap? | One active deployment is allowed in each fleet. |
| What does cancel do? | It stops new starts and leaves finished machines alone. |
| Is rollback automatic? | It is automatic on a canary failure and manual otherwise. |

**Functional needs:** Operators create, pause, resume, cancel, roll back and inspect a deployment. **Main quality need:** The system must never take down more of a fleet than its policy allows, even when parts of the system fail. Safety matters more than speed here.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Heartbeats | 100,000 machines / 30 s | about 3,333 per second |
| Faster polling in the largest rollout | 10,000 machines / 5 s | 2,000 per second |
| Machine attempts | 500 deployments x 200 machines | 100,000 per day |
| State events | 100,000 attempts x 8 events | 800,000 per day, about 9 per second |
| Attempt rows for 90 days | 100,000 x 1 KB x 90 | 9 GB |
| Event rows for one year | 800,000 x 0.3 KB x 365 | about 88 GB |
| Artifact traffic, largest rollout | 10,000 x 500 MB | 5 TB |
| Bandwidth if fetched over 30 minutes | 5 TB / 1,800 s | about 2.8 GB/s, or 22 Gbit/s |

**Peak writes:** The largest rollout runs 500 machines at once. One machine takes about 4 minutes: 30 s to drain, 60 s to install, 30 s to start and 120 s of checks. That gives 500 / 240 s, or about 2.1 starts per second. With 8 events each, one rollout writes about 17 events per second. Ten such rollouts would cover the whole region and write about 167 per second, which one relational primary can handle.

**Rollout time for 10,000 machines:**

| Stage | New machines | Waves of up to 500 | Install time | Watch time |
|---|---|---|---|---|
| 1% | 100 | 1 | 4 min | 30 min |
| 10% | 900 | 2 | 8 min | 10 min |
| 50% | 4,000 | 8 | 32 min | 10 min |
| 100% | 5,000 | 10 | 40 min | 10 min |

The total is 84 minutes of installs plus 60 minutes of watching, or 144 minutes. Polling and scheduling add some delay to each wave.

**What the numbers say:** The state is small, so one strongly consistent database per region is enough. Heartbeats are the busiest path, so they go to a separate store. The artifact bytes are the heavy part, so the control plane must never carry them.

**API:**

Operator calls:

```text
POST /v1/deployments                 Idempotency-Key: <key>
  { fleet_id, version, policy: {
      stages: [1, 10, 50, 100], watch_minutes: [30, 10, 10, 10],
      max_unavailable_pct: 5, max_failed_pct: 5, min_success_pct: 98,
      auto_rollback: true } }
  -> 202 { deployment_id, state: "PENDING", revision: 1 }
  -> 409 if the fleet already has an active deployment

GET  /v1/deployments/{id}            state, stage, counts by machine state, hold reason
GET  /v1/deployments/{id}/hosts?state=FAILED&cursor=...
GET  /v1/deployments/{id}/events?cursor=...

POST /v1/deployments/{id}/pause
POST /v1/deployments/{id}/resume     If-Match: <revision>
POST /v1/deployments/{id}/cancel
POST /v1/deployments/{id}/rollback   -> 202 { deployment_id of the rollback }
```

- **Idempotent create:** The key is unique for each caller and is saved in the same transaction as the deployment. A repeat with the same body returns the first result. A repeat with a different body returns an error.
- **Revision check:** Resume needs the revision that the operator saw. This stops an old browser tab from resuming a rollout that a colleague just paused.
- **Pause, cancel and rollback:** They skip the revision check because an operator in an incident must not lose a race. Repeating any of these calls returns the current result.

Agent calls:

```text
POST /v1/agent/heartbeat
  { running_version, generation, local_health }
  -> { generation, version, manifest_ref, poll_after_s }

POST /v1/agent/claim    { generation }          -> GRANTED | DENIED
POST /v1/agent/report   { generation, step, status, reason }
  -> ACCEPTED | DUPLICATE | STALE
```

The server takes the machine identity from the client certificate. A machine therefore cannot report for another machine.

**Data model:**

| Table | Key | Main fields |
|---|---|---|
| `fleets` | fleet_id | baseline_version, active_deployment_id, owner_epoch |
| `deployments` | deployment_id | fleet_id, version, previous_version, policy, state, stage, revision, hold_reason, rollback_of |
| `deployment_targets` | (deployment_id, host_id) | stage, state, attempts, last_reason |
| `hosts` | host_id | fleet_id, zone, desired_version, generation, holds_slot |
| `attempts` | (host_id, generation) | deployment_id, version, state, deadline, reason |
| `events` | event_id | deployment_id, host_id, actor, old state, new state, reason, time |
| `idempotency_keys` | (caller, key) | request_hash, deployment_id |

- **Database:** I use a relational database with a synchronous standby in another zone. The claim, the slot and the event must change together, so transactions matter.
- **One active deployment:** The `active_deployment_id` field on the fleet row is the lock. A create call sets it only when it is empty.
- **Frozen targets:** The `deployment_targets` rows are written once at creation, so progress has a fixed total.
- **Generation:** Every assignment to a machine adds one to its `generation`. One generation therefore names one attempt, and a retry gets a new one.
- **Heartbeats:** The latest heartbeat for each machine lives in a fast key-value store. Losing it is safe because missing data holds the rollout.
- **Progress counts:** The page groups `deployment_targets` by state. That is at most 10,000 indexed rows and the result is cached for 2 seconds. Separate counters could drift from the truth.

Deployment states:

```text
PENDING -> RUNNING -> SUCCEEDED
             |  ^
       pause |  | resume
             v  |
           PAUSED

RUNNING or PAUSED -> CANCELLING   -> CANCELLED
RUNNING or PAUSED -> ROLLING_BACK -> ROLLED_BACK
RUNNING or PAUSED -> FAILED         (rollback is off, or it also failed)
```

Machine states inside one deployment:

```text
PENDING -> ASSIGNED -> DRAINING -> INSTALLING -> VERIFYING -> HEALTHY
   ^          |            |            |             |
   | expired  |            +------------+-------------+--> FAILED or LOST
   +----------+                                              |
   ^                       retry with a new generation       |
   +---------------------------------------------------------+

PENDING or ASSIGNED -> SKIPPED    (cancel or rollback)
PENDING             -> DEFERRED   (the machine is offline)
DEFERRED            -> PENDING    (the machine is back)
```

`ASSIGNED` means that the machine may ask to start. The machine leaves service only after the claim moves it to `DRAINING`.

**Architecture:**

```text
 operator / CI
      |
      v
 +----------+      +-------------------------+      +----------------+
 | API      |----->| Deployment database     |<-----| Reconciler     |
 | service  |      | (source of truth)       |      | (one owner per |
 +----------+      +-------------------------+      |  fleet)        |
                        ^                           +----------------+
                        | claim, report               ^          ^
                   +----------+   heartbeats   +-----------+  +-----------+
                   | Agent    |--------------->| Heartbeat |  | Metrics   |
                   | gateway  |                | store     |  | service   |
                   +----------+                +-----------+  +-----------+
                        ^                                          ^
 ===== control plane ===|==========================================|=====
 ===== execution plane =|==========================================|=====
                        | agent calls out over mutual TLS          |
                   +-----------------------------+                 |
                   | Machine: agent + service    |-----------------+
                   +-----------------------------+
                        ^
                        | signed artifact, by digest
                   +-----------------------------+
                   | Regional artifact cache     |<---- artifact store
                   +-----------------------------+
```

- **Control plane:** It decides which machine changes, when it changes and whether the rollout goes on.
- **Execution plane:** The agent carries out one order on one machine and reports what it sees. It never picks a version by itself.
- **Reconciler:** It wakes every 5 seconds for each active fleet and also after each report. It reads the state, takes the next safe step and saves it. It keeps nothing important in memory.

**One full rollout:**

1. The API checks the caller, the artifact signature and the fleet. One transaction saves the deployment, its targets, the first event and the fleet lock.
2. Agents in the target set download the artifact early at random times. This step does not touch the running service.
3. The reconciler picks online canary machines from several zones. It raises each generation, reserves a slot and writes `ASSIGNED`.
4. The agent sees the new generation in its next heartbeat reply and calls `claim`. The grant moves it to `DRAINING`.
5. The agent leaves the load balancer, waits for open requests, switches the version, restarts the service and runs its checks.
6. The agent rejoins the load balancer and reports success. The reconciler marks the machine `HEALTHY` and frees the slot.
7. When the stage is done, the reconciler watches the service metrics for the set time. It then opens the next stage, holds or rolls back.
8. At the end, the reconciler sets the fleet `baseline_version` and clears the lock.

**Deep dives:**

**Deep dive 1: Outdated and repeated orders cannot do harm**

Three checks work together, and each one covers a different gap.

1. **The agent compares generations:** It saves the highest generation that it accepted to local disk before it acts. It ignores any lower number.
2. **The claim is the single starting point:** The server grants a start only through a conditional update. A copy of an old order can arrive at any time, but its claim fails.
3. **Reports are conditional too:** A report changes state only when its generation is current and the move is legal. An old report gets `STALE` and goes to the log without changing the state.

```sql
BEGIN;
SELECT active_deployment_id FROM fleets
 WHERE fleet_id = :fleet FOR UPDATE;

UPDATE attempts a SET state = 'DRAINING', deadline = now() + interval '10 minutes'
  FROM hosts h, deployments d
 WHERE a.host_id = :host AND a.generation = :generation
   AND a.state = 'ASSIGNED' AND a.deadline > now()
   AND h.host_id = a.host_id AND h.generation = a.generation
   AND d.deployment_id = a.deployment_id AND d.state = 'RUNNING';
-- One row changed: update the target row, add an event and return GRANTED.
-- No row changed: return DENIED, unless this same attempt was already granted.
COMMIT;
```

The last comment covers a lost reply. The agent asks again with the same generation, and the server returns `GRANTED` again for an attempt that is already in progress.

Pause, cancel and rollback lock the same fleet row. The database therefore puts a cancel and a claim in one order, and exactly one of them goes first. If the cancel wins, the machine never leaves service. If the claim wins, the machine finishes its install.

**Local steps are repeatable:** The agent unpacks each version into its own folder, named by the artifact digest. It then changes one link to point at the new folder. After a crash, it reads its local journal, compares the running version with the order and continues. Running a step twice gives the same result.

**Deep dive 2: The unavailable limit**

Let D be the machines that hold a slot, and let U be the machines that are unhealthy or silent. A machine is silent when its last heartbeat is more than 90 seconds old. The number out of service is the size of the union of D and U. Adding the two counts would count a broken machine twice when it is also being updated.

The reconciler may assign machine h only when this holds:

```text
size(D union U union {h}) <= max_unavailable
or h is already in U          (starting it takes away no extra capacity)
```

- **The check is global:** It runs in a transaction that locks the fleet row. Two workers can never each spend the last slot.
- **Broken machines can be repaired:** The second line prevents a deadlock. If a bad version broke 500 machines and filled the limit, the rollback can still start on those 500.
- **Repairs have their own cap:** At most 500 machines may be in progress at once, and a normal deployment still begins with its canary.
- **Slots are released with care:** An `ASSIGNED` slot returns after 2 minutes if the machine never claims it. A machine that goes silent after its claim keeps its slot, because it is probably out of service.
- **Zones have a limit too:** Slots are spread across zones. If a whole zone fails, U grows and new starts stop.

**Small fleets:** Five percent of 10 machines is less than one machine, so a plain percentage would block every rollout. The limit rounds down but is never below one machine. Stage sizes round up, so the canary always has at least one machine.

**What the limit cannot promise:** A healthy machine can crash just after a slot was granted. The system then stops new starts, but it cannot prevent the crash itself.

**Deep dive 3: Health gates**

- **Machine gate:** The process is up, the version matches, and the health check passes for 120 seconds without a break.
- **Service gate:** The error rate and the 99th percentile latency of updated machines are compared with machines that are not yet updated. Both groups see the same traffic at the same time, so daily patterns cancel out.
- **Enough data:** Suppose each machine serves 50 requests per second. A canary of 100 machines sees 100 x 50 x 1,800, or 9 million requests, in 30 minutes. A small fleet may see far fewer, so the policy sets a minimum request count and extends the watch time.

| Result of the gate | Action |
|---|---|
| All checks pass and there is enough data | Open the next stage. |
| Data is missing, old or too small | Hold. After 30 more minutes, pause and page the owner. |
| Two or more canary machines fail their checks, or the only one fails | Roll back if the policy allows it, or stop. |
| More than 5% of attempted machines fail in a later stage | Pause and page the owner. |
| Service metrics are clearly worse | Roll back if the policy allows it, or stop. |

**Deep dive 4: Rollback**

A rollback is a new deployment of `previous_version`. One transaction creates it, moves the parent to `ROLLING_BACK`, skips every machine that has not started and hands over the fleet lock. No other deployment can slip in between.

- **After the end:** An operator can also roll back a deployment that has succeeded, failed or been cancelled. The fleet lock is free by then, so the rollback takes it like any new deployment.
- **Order of work:** Broken machines go first, then the other machines on the new version. Untouched machines need no work.
- **Machines in the middle of an install:** They get a higher generation and keep their slot. The agent stops at the next safe step and applies the old version.
- **Speed:** The old artifact is still on the local disk, so no download is needed. The rollback skips the canary but still obeys the unavailable limit. Each machine must also pass its own health checks before its slot is freed.
- **Data changes:** A rollback restores the program and its settings. It cannot undo a database change. Teams must first add the new schema in a form that both versions can use. They remove the old form in a later release.

**Deep dive 5: Loss of a control node**

- **API and gateway nodes:** They hold no state, so another node takes over.
- **Reconciler:** Each fleet has one owner with a lease. A new owner raises `owner_epoch` on the fleet row, and every write checks that number. A paused old owner that wakes up cannot write.
- **Work in progress:** A state change is saved before anyone acts on it. The new owner reads the same rows and continues.
- **Database failover:** The standby is synchronous. With an asynchronous copy, a failover could lose a granted slot or issue the same generation twice.
- **Full outage:** Services keep running on their current version. A machine that already holds a grant finishes from local files and repeats its report until the server answers. No other machine can start.

**Security:**

- **Artifacts:** The build system signs each artifact, and the agent checks the signature and digest before use. The control plane does not hold the signing key, so a break-in there cannot create new trusted software.
- **Old versions:** A signed version can later be found unsafe, so the service keeps a blocked list. Rollback to a blocked version is refused.
- **Agents:** Each agent has a short-lived certificate that is limited to its own machine and its own artifacts.
- **Operators:** Roles are set for each fleet. A production policy that skips the canary needs a second person.
- **Audit:** Each event names the actor and the reason, and it is written in the same transaction as the change. A copy goes to write-once storage.

**Trade-offs:**

| Decision | Choice | What it costs | When I would change it |
|---|---|---|---|
| Pull or push | Agents pull | Each step waits for the next poll | I would add a push hint if seconds matter |
| Database or queue as the truth | Database | The database must be highly available | I would add a queue for hints, never for the truth |
| One or many deployments per fleet | One | Teams wait for each other | I would split the fleet by service |
| In-place update or new machines | In place | A machine can keep old leftovers | New machines suit fleets that are easy to recreate |
| Relational or key-value store | Relational | One primary limits writes | I would split by fleet above several thousand writes per second |
| Hold or continue without data | Hold | A metrics outage blocks releases | Only an audited emergency policy may override it |

**Why pull wins here:** Machines connect outward, so no inbound port is needed. A machine that returns after an outage simply reads the latest desired state, and no backlog of old orders exists. The main drawback is delay, and polling every 5 seconds during a rollout keeps that small.

**A push design with a queue:** Workers can also read tasks from a durable queue and call the agents. That design is valid, and the interviewer may prefer it. It needs the same generation check, claim and reconciler, because the queue can repeat or delay a task.

**Failure modes and monitoring:**

| Failure | What the system does |
|---|---|
| The machine is offline before its turn | It is marked `DEFERRED` and updated when it returns. |
| The machine goes silent after its claim | It becomes `LOST` after 10 minutes and keeps its slot. |
| The install fails for a brief reason | The system retries with growing, random waits, up to 3 attempts. |
| The install always fails on one machine | It is marked `FAILED` with a reason and stays out of the load balancer. |
| The artifact is damaged | The digest check fails before the service is touched. |
| The artifact cache is down | Early downloads fail, and the affected machines are not assigned. |
| The metrics service is down | The gate holds and then pauses the rollout. |
| The agent crashes in the middle | It restarts, reads its journal and continues. |
| A machine is rebuilt with an empty disk | It asks for its desired state, and old claims are refused by the server. |

**Metrics to show for each deployment:** The page shows machines by state, the current stage, the hold reason, the top failure reasons and the time since the last progress.

**Metrics for the platform:**

- Success rate and rollback rate of deployments.
- Time for a fleet to reach the desired version.
- Machines out of service compared with the limit.
- Age of the oldest `ASSIGNED` attempt, and the retry rate.
- Number of `STALE` reports and denied claims.
- Reconciler delay, database delay and heartbeat age.

**Alerts:** The on-call engineer is paged when the unavailable limit is exceeded, or when a rollout makes no progress for 30 minutes without a planned watch. Another page fires when an active fleet has had no reconciler pass for 1 minute. The first alert must come from a separate monitoring path, so that a reconciler bug cannot hide it.

**Tests that I would run:** I would stop a reconciler between two writes, repeat and reorder agent messages, and cut the network during an install. After each test, I would check that the limit held and that no machine moved to an older generation.

**Follow-ups:**

1. **Cancel races with a start:** Both lock the fleet row, so one goes first. If the cancel is first, the claim is denied. If the claim is first, the machine finishes its install and the page shows it on the new version. The fleet then holds two versions, and the page says so until someone deploys or rolls back.
2. **A full limit during rollback:** Broken machines are already in the unavailable set. Starting them adds nothing to the union, so they go first.
3. **A machine returns after two weeks:** It stays out of the load balancer until it matches the desired version. The reconciler assigns it a new generation toward the fleet baseline, or toward the active deployment if its stage is open.
4. **Metrics stop arriving:** The gate holds, waits for a limited time, pauses and pages the owner. The reason appears on the deployment page.
5. **A schema change:** Rollback is safe only when the old program can read the new schema. The release is split into an add step, a use step and a later remove step. The deployment request can carry a flag that marks a version as unsafe to roll back past.
6. **Growth to 5 million machines:** At 30 seconds per heartbeat, that is about 167,000 heartbeats per second. I would split the system into independent cells of about 100,000 machines, which gives 50 cells. A thin global layer releases to one region at a time and only tracks a summary from each cell.
7. **Deploying the agent and the control plane:** The agent uses its own slow rollout. A small separate starter process restores the last good agent if the new one cannot send a heartbeat. The control plane is updated one cell at a time by a simpler tool, so it never depends on itself.
8. **An urgent security fix:** An emergency policy uses a short canary, shorter watch times and a higher limit. It needs two people and an audit reason. It never skips the signature check or the canary.
9. **Why not only a queue:** A queue answers what was sent, and operators need to know what is true now. After a cancel, old tasks remain in the queue and must be filtered. The desired state in the database avoids that cleanup.
10. **Containers on a cluster scheduler:** The scheduler already replaces instances and limits how many are down. I would keep the stages, service gates, approvals and audit trail, and let the scheduler do the work on each machine.

**What a strong answer shows at each level:**

- **SDE I (L4):** The candidate gives a working flow with an API, a database, agents and batches. They know that a retry can repeat an install, and they make the step safe to repeat with some prompting.
- **SDE II (L5), the reported level:** The candidate asks about scale and safety first, and separates the control plane from the machines. They define machine states, use health gates, and explain stale orders with a generation and a conditional write. They handle offline machines and a reconciler crash without prompting.
- **Senior (L6):** The candidate also finds the hard cases alone. These include the race between cancel and start, the rollback that is blocked by a full limit, and data changes that cannot be undone. They limit the damage of the platform itself through cells and explain what each choice costs.

**Common mistakes:**

- The candidate treats a queue as the record of truth.
- The candidate assumes exactly-once delivery.
- The candidate counts a missing health signal as a pass.
- The candidate lets each worker check the limit from its own local view.
- The candidate says that cancel restores the old version.
- The candidate spends most of the 30 minutes on the artifact store.

**If you have not run a system like this:** Say so plainly. Then name the closest system that you have built, and explain which of its ideas apply here.
