# s109: Lab machine monitoring and work dispatch, model answer

**The idea in three sentences:** An agent on each machine makes one repeating outbound call that serves as heartbeat, status report, work request and command channel. The coordinator stores every attempt to run a work item as a numbered row, and only the current attempt may publish a result. A power cycle travels on a separate path, because the agent cannot help when the operating system is frozen.

**Suggested use of 40 minutes:** Behavioral questions open this round, so plan for about 40 minutes of design. Spend 5 on questions and scale, 5 on the diagram, 8 on the API and data model, 7 on the state machine, 12 on deep dives and 3 on the wrap-up.

**Clarify:**

| Question for the interviewer | My default if they leave it open |
|---|---|
| How many machines are there, and how many payloads run on each? | 10,000 machines, one payload each |
| Does interrupted work return to the same machine? | Yes, and an item can opt in to moving |
| Does the system act on a hang by itself? | No, it alerts an operator |
| Can every machine be power cycled remotely? | Yes, through a management controller or a switched outlet |
| Are payloads trusted? | They come from known publishers, but they still run with low privilege |
| How fast must a forced refresh be? | Under 5 seconds for a healthy machine |

**Functional scope:** The system covers dispatch, payload state, logs, results, machine status, forced refresh, reboot, power cycle and audit. I leave out checkpoints, multi-machine jobs and fair sharing between teams.

**Quality goals:** The dispatch path should be available 99.9 percent of the time. Running payloads must survive a coordinator outage, except that a movable item survives only until its lease is about to end. No accepted result may be lost or replaced by a stale attempt.

**Scale:** All inputs here are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Check-ins | 10,000 machines / 30 s | about 333 per second |
| Full status reports | 10,000 / 120 s | about 83 per second, carried inside check-ins |
| Attempts started | 10,000 / 3,600 s | about 2.8 per second, or 240,000 per day |
| State changes | 2.8 x 6 states, from `ASSIGNED` to `COMPLETED` | about 17 writes per second |
| Payload traffic without a cache | 2.8 x 2 GB | about 5.6 GB/s, or 44 Gbit/s |
| Payload traffic at a 95 percent cache hit rate | 44 x 0.05 | about 2.2 Gbit/s |
| Results | 240,000 x 50 MB | 12 TB per day, or about 139 MB/s |
| All logs, if we kept everything | 240,000 x 10 MB | 2.4 TB per day |
| Full logs for failed attempts only | 12,000 x 10 MB | 120 GB per day, or 3.6 TB for 30 days |
| Live log tails | 10,000 x 16 KB / 30 s | about 5.3 MB/s, with 160 MB stored |
| Attempt rows | 240,000 x 1 KB x 90 days | about 22 GB |

The control data is small, and one relational primary with a standby can hold it. The large flows are payloads, results and logs. They go straight between the agent and object storage, so they never pass through the coordinator.

**API:**

The agent uses three calls, and each machine proves its identity with its own certificate.

```
POST /agent/checkin            held open for up to 30 s
  { boot_id, agent_version, slot: IDLE | BUSY,
    attempt: { id, state, progress_seq, last_output_at, cpu_seconds },
    status:  { os, cpu_model, cpu_pct, sampled_at },     every 120 s or on REFRESH
    command_results: [ { command_id, outcome } ] }
  -> { lease_until_seconds: 1800,
       work:     { item_id, attempt_id, payload_url, sha256, signature, args } | null,
       commands: [ { command_id, type: REFRESH | REBOOT | STOP | SEND_LOGS, expected_boot_id } ] }

POST /agent/attempts/{id}/events      { seq, new_state, reason, exit_code }
POST /agent/attempts/{id}/complete    { result_manifest: [ { name, size, sha256 } ] }
  -> 200 accepted, or 409 stale attempt
```

The agent sends an event as soon as the payload changes state, so the dashboard does not wait for the next check-in. The event reply also carries short-lived upload URLs for logs and results.

The portal uses these calls.

```
POST /work-items                      { payload_id, args, needs, may_move, idempotency_key }
GET  /machines?lab=&state=&cursor=    list with status and its age
GET  /work-items/{id}                 state, attempts and reasons
POST /work-items/{id}/retry
GET  /attempts/{id}/logs              signed download link
GET  /work-items/{id}/result          signed download link
POST /machines/{id}/commands          { type: REFRESH | REBOOT | POWER_CYCLE, reason, idempotency_key }
GET  /commands/{id}                   PENDING, SENT, DONE, FAILED or EXPIRED
```

**Data model:**

```
machines(machine_id PK, lab_id, os, cpu_model, cpu_pct, sampled_at,
         last_seen_at, boot_id, power_controller_ref, labels)
payloads(payload_id PK, blob_key, sha256, signature, size, hang_after_s, max_runtime_s)
work_items(item_id PK, payload_id, args, needs, priority, may_move,
           state, current_attempt_no, home_machine_id, accepted_attempt_id,
           interruptions, created_by, created_at)
attempts(attempt_id PK, item_id, attempt_no, machine_id, boot_id, state, reason,
         exit_code, lease_until, last_event_seq, progress_at, started_at, ended_at,
         log_key, result_manifest,
         UNIQUE(item_id, attempt_no))
commands(command_id PK, machine_id, type, expected_boot_id, requested_by, reason,
         state, created_at, expires_at, idempotency_key UNIQUE)
audit_log(event_id, actor, action, machine_id, decision, reason, at)     append only
```

- One partial unique index allows only one open attempt for each machine. A second one allows only one open attempt for each work item.
- An index on `(state, priority, created_at)` serves the claim query for queued items.
- The `machines` row holds the latest status only. A time-series store keeps 14 days of history, which is about 7.2 million small rows per day.
- Logs and results live in object storage under keys that include the attempt id. Two attempts can never overwrite each other's files.

**Architecture:**

```
   users and operators
          |
   +------v-------+        +------------------+
   | portal and   +------->| auth and audit   |
   | dashboard    |        +------------------+
   +------+-------+
          | read, submit, command
   +------v-------------------------+       +-------------------+
   | coordinator (stateless, N >= 3)+------>| state store       |
   | check-in, claim, commands      |       | items, attempts,  |
   +--^-------------------------+---+       | commands, machines|
      |                         |           +---------^---------+
      | outbound check-in       | power job           |
      |                         |           +---------+---------+
      |                         |           | watcher (leader)  |
      |                         |           | silence, hangs,   |
      |                         |           | expiry, alerts    |
      |                         |           +-------------------+
 = = =|= = = = = = = = = = = = =|= = = = = = = = = = lab boundary
      |                  +------v--------+
 +----+-----------+      | power gateway |
 | lab machine    |      | in each lab   |
 |  agent         |      +------+--------+
 |  local journal |<------------+  management network:
 |  payload       |                controller or switched outlet
 +--+----------^--+
    | logs,    | payload
    | results  |
 +--v---------+  +--------------+
 | object     +->| payload cache|
 | storage    |  | in each lab  |
 +------------+  +--------------+
```

**Main flow:**

1. An idle machine checks in. The coordinator claims one queued item in a transaction, with skip-locked row reads so that parallel claims do not block each other. It creates attempt 1 and returns it.
2. The agent writes the attempt to its local journal and forces that write to disk. It then reports `DOWNLOADING`.
3. The agent fetches the payload from the lab cache. It checks the SHA-256 hash and the publisher's signature against the item.
4. The agent starts the payload as a child process with low privilege and resource limits. It reports `RUNNING`.
5. The agent sends progress on every check-in and uploads a small log tail.
6. The process exits with code 0. The agent uploads the results and then calls `complete`.
7. The coordinator accepts the result only if this attempt is still current. The portal can now serve it.

If the claim reply is lost, the machine checks in again with an idle slot. The coordinator sees an open attempt for that machine and the same boot, so it returns the same work again.

**States of an attempt and who owns each change:**

```
ASSIGNED -> DOWNLOADING -> VERIFYING -> RUNNING -> UPLOADING -> COMPLETED
                 |             |        ^     |
                 +------+------+        |     +--> CRASHED
                        v               v
                FAILED_TO_START      HUNG  (suspected, can go back to RUNNING)

any open state -> INTERRUPTED -> a new attempt starts at ASSIGNED
```

| Change | Owner | Evidence |
|---|---|---|
| Item to `ASSIGNED` | coordinator | claim transaction |
| `DOWNLOADING`, `VERIFYING`, `RUNNING`, `UPLOADING` | agent | the step has begun |
| `FAILED_TO_START` | agent | download retries ran out, or the hash or signature is wrong |
| `CRASHED` | agent | the process ended with a signal or a nonzero exit code |
| `HUNG` and back to the earlier state | watcher | no progress or no check-in past the limit, then a new sign of life |
| `COMPLETED` | coordinator | accepted `complete` call from the current attempt |
| `INTERRUPTED` | coordinator | the machine returned with a new `boot_id`, or the lease of a movable item ended |

The dashboard shows `VERIFYING` as downloading and `UPLOADING` as running. It shows `INTERRUPTED` as waiting to restart. These extra states matter for debugging, and users see the simple labels.

The diagram draws `HUNG` next to `RUNNING`, which is the common case. A machine can also go silent during a download, a verification or an upload. The watcher then raises the same suspicion, and the attempt returns to its earlier state when the machine checks in. If a suspected process ends, the agent's report moves the attempt from `HUNG` straight to `UPLOADING` or `CRASHED`.

**Deep dives:**

**1. Hang against crash:** A crash is a fact, because the agent saw the process end. A hang is a guess from missing evidence. I separate three situations.

| What we see | Meaning | Label |
|---|---|---|
| The agent reports that the process ended badly | The payload crashed | Crashed, with the exit code |
| Check-ins arrive but progress has stopped | The payload may be stuck | Appears hung: no progress |
| No check-in for 90 seconds | The machine, its network or the agent is down | Appears hung: machine unreachable |

- The best progress signal is a counter that the payload increases through a small local file. The agent forwards it as `progress_seq`.
- Many payloads will not report progress. For them the agent looks at the time of the last output and the CPU time of the process tree. If both stay flat for `hang_after_s`, the watcher raises the suspicion. My default is 10 minutes, and each payload can set its own value.
- A busy loop uses CPU and never finishes, so this fallback misses it. `max_runtime_s` catches that case.
- The heartbeat comes from the agent and proves only that the agent lives. This is why heartbeats alone cannot detect a hung payload.

**2. Useful logs:** The agent sends standard output and errors to a rotating local file, capped at 200 MB.

- On a crash, the agent uploads the full log, the exit code, the last resource readings and a crash dump if one exists.
- On a suspected hang, the coordinator sends `SEND_LOGS`. The agent uploads the log and a stack snapshot of the live process. This must happen before anyone reboots, because a reboot destroys the stack.
- On a frozen machine, the agent cannot send anything. Operators still have the 16 KB tail from the last check-in. The agent uploads the rest of the local file after the machine returns.
- Successful attempts keep only their last 100 KB. Failed attempts keep the full log for 30 days.
- Logs may contain secrets, so access follows the permissions of the work item.

**3. One channel for heartbeat, status, work and commands:** The coordinator holds each check-in open for up to 30 seconds. It answers early when a command is waiting. The agent then calls again at once, so the held call also acts as a 30-second heartbeat.

- The agent attaches a full status sample every 120 seconds. This satisfies the 2-minute rule.
- A forced refresh writes a `REFRESH` command. The held call returns with it, and the agent replies with a new sample. The user normally sees it within about 2 seconds.
- Several refresh requests for one machine join the same pending command. A limit of one refresh every 5 seconds for each machine stops a user from flooding it.
- The command may be written by one coordinator while another holds the machine's connection. Each coordinator reads new commands from the state store once per second, which avoids a separate message system.
- The dashboard always shows the age of the reading. If a machine does not answer in 10 seconds, the page says "no reply" and keeps the old reading with its time.

**4. Reboot and power cycle:** These two actions need different paths.

- **Reboot:** This is a request to a working agent, so it uses the check-in channel. The agent records the command id in its journal, stops the payload, uploads logs for at most 30 seconds and restarts the system.
- **Power cycle:** This action must work when the operating system is frozen. The coordinator sends it to a power gateway in the lab. The gateway talks to the management controller or the switched outlet on a separate network.
- **No repeated reboots:** Every command carries the `boot_id` that the operator saw. The agent refuses the command if the machine has already restarted. After the restart, a new `boot_id` proves that the command worked.
- **Unclear power replies:** If the gateway times out, the cycle may or may not have happened. The coordinator waits 5 minutes for a new `boot_id` and never repeats the action blindly. An operator decides on the second try.
- **Expiry:** A command expires after 10 minutes. A machine that returns the next day must not obey an old reboot request.

**5. Authorization and audit:** Viewers can read and refresh. Operators can also reboot and power cycle, but only in the labs assigned to them.

- The server checks the role on every command, and a hidden button is not a control.
- The portal shows the payload that will be lost and asks for a reason.
- The command row and its audit row are written in one transaction, so no accepted action lacks a record. Denied requests are recorded too.
- Power gateways accept calls only from the coordinator. Their credentials never reach a lab machine or a browser.
- A bulk action has a limit, for example 20 machines at once, so one mistake cannot stop a whole lab.

**6. Restart from the beginning without duplicate results:** The state store is the source of truth, and the agent's journal is a helper.

1. The machine starts again, and the agent checks in with a new `boot_id`.
2. The coordinator finds the open attempt from the old boot. In one transaction it marks that attempt `INTERRUPTED`, raises `current_attempt_no` and creates the next attempt for the same machine.
3. The agent clears the old working folder and starts the payload from the beginning. The cached payload file can stay, but the agent verifies it again.
4. The new attempt uploads to its own folder. `complete` runs a conditional update that succeeds only if this attempt number is current and open.
5. A late call from an old attempt gets a 409 reply, and its files are deleted later. A repeated call from the accepted attempt gets the same success reply.

Two special cases deserve a sentence each. If only the agent restarted, the `boot_id` is unchanged, so the agent finds the process from its journal and keeps watching it. If the payload had finished and only the upload was cut off, the journal says so, and the agent resumes the upload without a new run.

This design gives one accepted result for each item. It cannot undo outside effects, such as an email that the payload sent twice. Such payloads need the item id as an idempotency key in the system that they call.

**7. Leases and moving work:** Every check-in renews a 30-minute lease.

- **Default items stay on their machine:** If the lease ends, the watcher alerts an operator. A machine that lost only its network keeps computing and reports when it reconnects.
- **Movable items:** The agent measures the lease on its local monotonic clock, starting when it sent the check-in. It stops the payload 1 minute before the lease ends. The coordinator reassigns the item only after the full lease has ended.
- **Why the attempt number is still needed:** A machine can freeze and wake up after its lease. The attempt check rejects its late result.
- **Poison payloads:** A payload that crashes the whole machine would restart forever. After 3 interruptions the item moves to `NEEDS_ATTENTION`, and the machine takes other work.

**8. Payload safety:** The hash proves that the file is intact, and the signature proves who published it. The expected values come from the coordinator and never from the download server. The payload runs in a sandbox without the agent's certificate, so it cannot report false states.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Held check-in call | Outbound only, fast commands, one channel | 10,000 open connections | Plain polling is enough for 50 machines |
| Pull for work | Machines take work only when free | Up to 30 s before an idle machine starts | Wake held calls on submit if runs are short |
| Relational store as the queue | Claim and state change share one transaction | One primary limits write rate | Shard by lab beyond roughly 100,000 machines |
| Work stays on its machine | Matches the prompt, no double execution | Work waits for a dead machine | Set `may_move` when any machine will do |
| Alert on a hang | No healthy slow job is killed | A stuck machine waits for a person | Allow automatic stop for payloads with real progress counters |
| Full logs for failures only | 120 GB per day in place of 2.4 TB | Successful runs have only a tail | Keep all logs for a payload under investigation |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| Coordinator instance dies | Held calls drop, and agents reconnect to another instance after a random wait |
| All coordinators are down | Payloads keep running, and agents store events in the journal and send them later. A movable item is the exception, because its agent stops it after 29 minutes without a renewed lease |
| Coordinators return after an outage | Every machine looks silent, so the watcher waits 90 seconds before it judges any of them |
| State store primary fails | A synchronous standby takes over, so accepted results stay recorded |
| Watcher dies | Another instance takes the leader lease, and a double check is harmless because updates are conditional |
| A whole lab loses its network | More than 20 percent silent machines in one lab raise one lab alert |
| Power returns to a whole lab | Agents wait a random 0 to 60 seconds, and the cache limits parallel downloads |
| Result upload fails | The agent retries with growing waits, and the item stays in uploading |
| Machine disk is full | The agent cleans old folders and stops asking for work below a free-space limit |
| Events arrive out of order | `last_event_seq` drops an old event, and a closed attempt never opens again |
| A bad agent release | Release goes to 1 percent, then 10 percent, then all, with automatic rollback |

**Metrics to alert on:**

- the share of machines with no check-in for 90 seconds, for each lab
- the age of the oldest queued item and the number of idle machines at the same time
- crash, hang and interruption rates by payload version and by machine
- command time from request to proof, and the share that expired
- the share of status readings older than 150 seconds, which measures the 2-minute promise
- failed signature checks, where even one deserves a page
- 409 replies on `complete`, which show how often stale attempts return

Crash rates by payload and by machine answer a common question. If one payload fails on many machines, the payload is at fault. If many payloads fail on one machine, the machine should stop receiving work.

**Follow-ups:** The report lists no follow-up questions. These are the preparation points from question.md and three likely extensions.

- **How does "appears hung" differ from "crashed"?** A crash is final and comes from the agent. A hang is a reversible suspicion that the watcher derives from missing progress or missing check-ins.
- **How do commands reach a machine that only pulls?** They ride on the reply to the held check-in. Only a power cycle uses the separate power gateway.
- **How do the two refresh paths share a channel?** Both fill the same status field in the check-in. The timer triggers one, and a `REFRESH` command triggers the other.
- **How do you avoid duplicate results?** The payload may run twice, but only the current attempt number can publish.
- **How do heartbeats and leases work together?** Each check-in is the heartbeat, and it also renews the 30-minute lease. Ninety seconds of silence changes only the label. The end of the lease alerts an operator, and it allows a move only for a movable item.
- **How would you draw this in five minutes?** Draw agent, coordinator and state store first. Add the log store, result store and dashboard next, and finish with the power path as a separate line.
- **What if the fleet grows to 100,000 machines?** Check-ins rise to about 3,333 per second. I would keep `last_seen_at` in memory with a periodic write, add coordinators and shard the state by lab.
- **What would you build first?** I would start with plain 30-second polling, one database, crash logs and reboot. Hang detection and power control come next, because both need payload or hardware support.
- **What if payloads need checkpoints?** The payload would save its checkpoint under the item id. The next attempt would receive the last complete checkpoint as an input. Attempt numbers and result rules stay the same.

**What a strong answer shows at each level:** The report does not state a level, so these bars are my judgment.

- **SDE:** The candidate draws the six main components and a correct state machine. The candidate explains pull-based work, timeouts, log upload and direct result upload.
- **SDE II:** The candidate separates machine silence from payload hangs. Attempts have numbers, `complete` is idempotent, and a power cycle has its own path.
- **Senior:** The candidate raises lost replies, repeated reboots, stale commands, reconnect storms and poison payloads without a prompt. Each choice comes with a cost and a number.
- **Principal:** The candidate also covers safe agent releases, limits on operator mistakes, lab-level failures and a staged delivery plan. The candidate says which guarantees the system does not give.

**Common mistakes:**

- The design marks a payload as healthy because heartbeats arrive.
- A reboot command stays in the queue and runs again after the restart.
- The power cycle goes through the agent that is frozen.
- Results are stored under the item id alone, so an old attempt overwrites a new one.
- The dashboard shows an old reading without its age.
