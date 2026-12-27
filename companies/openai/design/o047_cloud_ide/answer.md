# o047: Browser-based cloud IDE, design answer

**Short version:** Each open workspace gets its own microVM, taken from a warm pool. The browser holds one WebSocket to a terminal gateway, and the gateway talks directly to a supervisor on the sandbox host. Each byte of output has an offset, so a refresh replays from the last offset with no gap. Files are durable outside the host, and every sandbox has an epoch number, so a host that was declared dead can never overwrite newer work.

**Suggested use of 60 minutes:** Spend 7 on scope, 5 on scale, 8 on the API and data, 10 on the diagram and the Run path, 22 on deep dives and 8 on failures and trade-offs. Draw one complete Run path before you go deep, because broad prompts like this one are often lost on scope.

All numbers marked as assumed are mine. The targets and the per-user sizes come from the question page.

**Clarify:**

1. Is this a browser IDE, or do users reach a host over SSH? I assume a browser IDE.
2. Who are the users? I assume strangers who run untrusted code. Trusted employees would permit weaker isolation.
3. Do jobs run for hours? I assume interactive sessions with a 12 hour limit.
4. What must survive when a session ends? I assume source files survive and installed packages do not.
5. Does sharing mean access control or live co-editing? I assume access control.
6. May I rent machines and managed stores? I assume yes, and I still design the sandbox layer.

**Priorities:** Isolation comes first, then no loss of saved files, then terminal latency, then startup time, then cost. Running sessions must continue when the control plane is down.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Raw compute | 100,000 x 2 vCPU, 100,000 x 4 GB | 200,000 vCPU, 400 TB |
| Small servers, 40 GB each | 400 TB / 40 GB | 10,000 |
| Sandboxes on a 96 vCPU, 384 GB host | (384 - 32 reserved) / 4 | 88 |
| CPU promised on that host | 88 x 2 / 96 | about 1.8 to 1 |
| Average session starts | 100,000 / 7,200 s (assumed 2 hour session) | about 14 per s |
| Peak session starts | 14 x 5 | 70 per s |
| Sandboxes waiting for an idle timeout | 13.9 x 600 s (assumed 10 minute mean) | about 8,300 |
| Warm pool | 70 per s x 30 s to replace one = 2,100, plus a margin | 2,500 |
| Hosts | (100,000 + 8,300 + 2,500) / 88 / 0.8 target fill | about 1,575 |
| Terminal bytes | 50,000 x 1 KB/s | 50 MB/s |
| Terminal frames, worst case | 50,000 x 50 flushes per s (one per 20 ms) | 2,500,000 per s |
| Gateway nodes | 2,500,000 / 25,000 frames per s (assumed) | 100, with 1,000 sockets each |
| Replay buffers | 50,000 x 2 MB | 100 GB, about 64 MB per host |
| Editor saves | 20,000 people typing (assumed) / one save per 2 s | 10,000 per s, 100 MB/s at 10 KB |
| Project files | 5M workspaces x 50 MB (assumed) | 250 TB |
| Downtime allowed at 99.9 percent | 30 days x 0.001 | about 43 minutes per month |

These numbers lead to four conclusions:

- **Compute is the cost:** Ten extra idle minutes for each session cost about 8,300 sandboxes, or about 118 hosts at the 80 percent target fill (8,300 / 88 / 0.8).
- **Memory limits density:** Interactive users leave the CPU idle most of the time, so I promise more CPU than I have. I do not do that with memory, because a shortage kills user processes.
- **Frames matter more than bytes:** 50 MB/s is small. Up to 2.5 million tiny frames per second is the real streaming load, so batching matters.
- **A pool of 500 is too small at this peak:** If a replacement takes 30 seconds, 500 warm sandboxes support about 17 starts per second. That covers the average of 14 and fails at 70.

**API:**

REST handles requests that have one answer. The WebSocket handles everything that flows.

```
POST   /api/workspaces                    {name, template}
GET    /api/workspaces                    the caller's own and shared workspaces
GET    /api/workspaces/{id}
DELETE /api/workspaces/{id}
POST   /api/workspaces/{id}/session       start or attach. 200 {sandbox_id, ticket} or 202 {queued}
PUT    /api/workspaces/{id}/shares        {user, mode: view | edit}

GET    /api/workspaces/{id}/files         tree with an etag for each file
GET    /api/workspaces/{id}/files/{path}
PUT    /api/workspaces/{id}/files/{path}  If-Match: <etag>. 412 when the file has changed
POST   /api/workspaces/{id}/folders       {path}
DELETE /api/workspaces/{id}/files/{path}  a file or a folder
POST   /api/workspaces/{id}/uploads       multipart, for large files
POST   /api/workspaces/{id}/snapshots     {label}

POST   /api/workspaces/{id}/run           Idempotency-Key. {command, saved_seq} -> {process_id}
POST   /api/processes/{id}/cancel
GET    /api/processes/{id}                status and exit code
```

```
WSS /api/stream/{sandbox_id}

browser -> server
  {"type":"hello","ticket":"...","resume":{"proc-123":48213}}
  {"type":"input","process_id":"proc-123","data":"y\n"}
  {"type":"resize","process_id":"proc-123","cols":120,"rows":40}
server -> browser
  {"type":"output","process_id":"proc-123","stream":"stdout","offset":48213,"data":"..."}
  {"type":"skipped","process_id":"proc-123","from":48213,"to":910000}
  {"type":"exit","process_id":"proc-123","exit_code":0}
  {"type":"file_changed","path":"/src/a.py","etag":"..."}
```

- **One socket for each sandbox:** A dev server and a test run share one connection, and `process_id` separates them. Language servers and debuggers can use extra channels on the same socket.
- **Ticket:** It works once and expires after 30 seconds. The browser sends it in the first frame, because a token in the address ends up in access logs. The gateway also checks the `Origin` header. The ticket records the sharing mode, and the gateway drops `input` frames from a user who may only view.
- **Safe retry:** A repeated run with the same key returns the same `process_id`. The supervisor also refuses to start one `process_id` twice.

**Data model:**

PostgreSQL holds metadata, sharded by `workspace_id`. I assume that each user starts a run every 80 seconds and that each run writes its row twice, which gives 2,500 row writes per second. If half of the workspaces change in every 30 second period, snapshots add about 1,700 commits per second. Four primaries leave room for both.

| Record | Main fields |
|---|---|
| `workspaces` | `id`, `owner_id`, `name`, `template_version`, `head_snapshot`, `epoch`, `active_sandbox_id` |
| `shares` | `workspace_id`, `user_id`, `mode` |
| `sandboxes` | `id`, `workspace_id`, `epoch`, `host_id`, `status`, `size`, `last_active_at`, `expires_at` |
| `processes` | `id`, `workspace_id`, `sandbox_id`, `idempotency_key`, `command`, `status`, `exit_code` |
| `snapshots` | `id`, `workspace_id`, `parent_id`, `manifest_ref`, `covers_seq`, `label` |
| `templates` | `name`, `version`, `image_digest`, `default_command` |

| Other store | What it holds |
|---|---|
| Object storage | File contents named by hash, snapshot manifests, and finished run logs with a retention limit |
| Save journal (key-value store) | Editor changes since the last snapshot, keyed by `workspace_id`, `epoch`, `seq` |
| Host disk | The live `/workspace` volume, installed packages and the replay buffers |
| Redis | A cache of sandbox to host, plus rate limits. PostgreSQL can rebuild the placement cache. |

- **One active sandbox:** Assignment runs `UPDATE workspaces SET epoch = epoch + 1, active_sandbox_id = :new WHERE id = :w AND epoch = :seen`. Only one of two racing tabs can win, and the other attaches to the winner.
- **Sandbox and process are separate:** The sandbox is the computer, and a process is one command on it.

Sandbox states:

```
PROVISIONING -> WARM -> ASSIGNED -> RUNNING <-> IDLE -> STOPPING -> TERMINATED
                                       |          |
                                       +-- host lease lost --> LOST
```

A used sandbox never returns to the warm pool.

**Architecture:**

```
                         Browser: editor + terminal
                          | HTTPS             | WebSocket
                          v                   v
                   +-------------+     +------------------+
                   | API service |     | Terminal gateway |  any node can serve any user
                   +-------------+     +------------------+
                    |     |     |               ^
      metadata      |     |     | file calls    | bytes with offsets
          v         |     |     v               |
     PostgreSQL     |     |  File service       |
                    |     |     |               |
                    v     |     |               |
          Sandbox manager |     |               |
          + warm pool     |     |               |
            | place, start| run |               |
============|=============|=====|===============|=========== sandbox host ====
            v             v     v               v
          +-------------------------------------------+
          | Supervisor (trusted, holds credentials)   |---> save journal
          | limits, replay buffers, egress proxy      |---> object storage
          +-------------------------------------------+---> run logs (async)
                      | vsock
          +-----------v-------------------------------+
          | microVM (untrusted, one per workspace)    |
          | guest agent -> shells, runs, dev servers  |
          | read-only image + writable /workspace     |
          +-------------------------------------------+
```

**From the Run click to visible output:**

1. The browser flushes pending edits and waits for "Saved". It then sends the run with the last save number.
2. The API checks the caller's edit right and quota, and inserts the process row with status `QUEUED`.
3. It looks up the host and sends the command with the current epoch. If no sandbox is active, the manager claims a warm one first.
4. The supervisor checks the epoch and confirms that the save number has been applied. It then asks the guest agent to start the command in its own control group.
5. The guest agent reads stdout and stderr and passes the bytes to the supervisor. The supervisor gives them offsets and stores them in the replay buffer.
6. The gateway forwards the frames to the browser.
7. On exit, the supervisor sends the exit code to the browser and stores the final status. It uploads the log in the background.

**Deep dives:**

**1. Terminal streaming:**

The path is guest agent, supervisor, gateway, browser. I budget the 100 ms as follows. These are my estimates, and I would measure them.

| Step | Output of a build | Echo of a key press |
|---|---|---|
| Key press travels to the host | none | 32 ms |
| Batching | up to 20 ms | 0 ms |
| Host to gateway | 2 ms | 2 ms |
| Gateway to browser | 30 ms | 30 ms |
| Browser draws | 16 ms | 16 ms |
| Total | about 68 ms | about 80 ms |

- **Batching rule:** The first bytes after a quiet period go out at once. During steady output, the agent flushes every 20 ms or at 16 KB. A fixed 50 ms batch would push a key echo to about 130 ms.
- **Too much output:** A command like `yes` can print far faster than any network. The supervisor always drains the process into a 2 MB buffer and overwrites the oldest bytes. A browser that falls behind gets a `skipped` frame and jumps to the newest text. The build never waits for a slow laptop.
- **Two kinds of process:** A run uses two pipes, so stdout and stderr stay separate. An interactive shell uses a pseudo-terminal, which merges both into one stream. Some programs buffer output when they write to a pipe, so each template turns that buffering off where it can.

**Why I do not put Kafka in the live path:** The common answer sends output through Kafka, partitioned by `sandbox_id`, and it does work at 50 MB/s. It gives ordering, durability and loose coupling. However, each gateway would read whole partitions to serve the few sandboxes attached to it. Kafka also adds a hop and a second source for replay. The direct stream already has one producer and one order. I would use Kafka behind the supervisor for run logs, audit events and usage records. If the interviewer prefers Kafka live, I keep the same offsets, so replay still works.

**2. Refresh and reconnect:**

The browser remembers the last offset for each process. On reconnect it asks for a new ticket and sends those offsets to any gateway. The supervisor replays from that offset and continues with live bytes from the same buffer. There is one source, so the switch has no gap and no repeats.

If replay came from Redis and live text came from Kafka, the client would need sequence numbers to remove the overlap. An hour of output at 1 KB/s is 3.6 MB for each process, so 50,000 processes would need 180 GB of Redis. A buffer on the host avoids that cost. The buffer is lost with the host, but the uploaded log keeps the older text up to its size limit.

A closed tab does not stop the sandbox. The idle timer starts, and commands keep running until it ends.

**3. Fast startup:**

| Warm path | Estimate |
|---|---|
| Authorize, claim a warm sandbox and raise the epoch | 0.1 s |
| Restore 50 MB of project files | 1.0 s |
| Start the shell and attach the socket | 0.4 s |
| Total | about 1.5 s |

- **Pool:** The manager keeps blank sandboxes for each popular template in each region. It claims one with `FOR UPDATE SKIP LOCKED`, so two requests never take the same row.
- **Pool size:** The target is the predicted start rate multiplied by the replacement time, plus a margin. It follows the time of day.
- **Cold path:** The question page puts a container start at 10 to 30 seconds. Layered images that are already on the host remove most of that. Rare templates still take this path, and the browser shows progress.
- **Large projects:** The file tree and the open files arrive first, and the rest loads in the background. A run waits until the files are complete.
- **Clones need new identities:** MicroVMs restored from one memory image share random state and machine IDs. The guest must get fresh randomness and a new ID before user code runs.

**4. Isolation and security:**

I choose one microVM for each workspace. Plain containers share the host kernel, so one kernel bug could expose 87 neighbors.

| Threat | Control |
|---|---|
| Escape to the host | A separate guest kernel, an unprivileged VM process with a system call filter, and fast patching |
| Theft of platform credentials | The guest holds none. The supervisor makes storage calls and fixes the workspace ID itself. |
| Reaching neighbors or cloud metadata | Private ranges and the metadata address are blocked, and sandboxes cannot talk to each other |
| Data theft or attacks on other sites | Outbound traffic goes through a proxy with a registry mirror and an approved list |
| Fork bomb, full disk, memory growth | Limits on processes, disk (10 GB), memory and CPU |
| Coin mining | A CPU budget for each account, plus alerts on long full-speed use |
| A hostile disk image | The host never mounts the guest's file system |
| A hostile web preview | Dev servers are shown on a separate domain, so they cannot read IDE cookies |

A person with edit access can run code, and so can read any secret in that workspace. The share screen must say this. When access is removed, the gateways get an event and close the socket. They also check rights again every 60 seconds in case the event is lost.

**5. Files, autosave and snapshots:**

Two writable copies of a project would drift apart, so one owner accepts writes at any moment. The file service sends edits to the supervisor while a sandbox is active. When no sandbox is active, the file service writes to the journal itself.

1. The browser waits for a short pause in typing and then sends the changed file with its etag.
2. The supervisor passes the file to the guest agent and then appends the change to the journal.
3. The browser shows "Saved" only after the journal append succeeds. If it fails, the browser keeps the edit locally and retries.
4. Every 30 seconds, a workspace with changes takes an atomic copy-on-write snapshot. The guest agent uploads only changed files, through the supervisor.
5. The new manifest records the last save number that it covers. PostgreSQL accepts it only when the epoch still matches.

Folders such as `node_modules` are skipped. They stay on the host disk for the session and are rebuilt from the lock file later. A named snapshot is the same object with a label, so it costs little.

**6. Host failure and fencing:**

- **Detection:** Each host renews a 15 second lease every 5 seconds. A supervisor stops accepting work when its own lease lapses. The manager waits 20 seconds before it declares the host lost.
- **Recovery:** The manager raises the epoch and seals the old journal. It then restores the last snapshot and replays the sealed journal in a new sandbox. The user is back in well under a minute.
- **Why seal first:** Each append is conditional on a header row that names the open epoch. After the seal, a slow old host can no longer append, so the replay reads a complete and final list.
- **What is lost:** Running processes are lost and marked `LOST`. I do not rerun them, because a command may have deployed something or charged a card. Files written by commands may lose up to 30 seconds.

**7. Lifecycle, cost and fairness:**

- **Idle rule:** A sandbox is idle when nobody has typed and no command is using real CPU time. Typing alone is a poor signal, because it would stop a 40 minute test run.
- **Timeouts:** Free users get 5 idle minutes and paid users get 30. At 12 hours the user gets a warning, then a final snapshot, then a stop.
- **Hibernation:** A later step writes the memory of an idle microVM to local disk and frees 4 GB. A return on the same host keeps the installed packages.
- **Quotas:** Each user has a limit on active sandboxes, and each organization has a limit on vCPU. Starts above the limit are refused with a clear message.
- **Shortage:** When capacity is low, starts wait in a weighted fair queue by tenant. One large customer cannot block everyone else.
- **On one host:** CPU weights share the processor during a busy moment. Runs do not wait in a cluster queue, because the sandbox already belongs to the user.
- **Cells:** I split the fleet into 8 cells of about 200 hosts. A bad release or a broken cell then affects about one user in eight.

**8. Cancel:**

The agent sends an interrupt to the whole process group. After 5 seconds it kills the control group, which also catches child processes that ignore signals. It restarts the whole sandbox only if the guest agent does not answer. Killing the sandbox at once would also stop the user's dev server in another tab. If the command exits first, the exit status wins, because the final status is written once.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| MicroVM over container | Much stronger isolation | More work to run | Trusted internal users make hardened containers enough |
| Own supervisor over plain Kubernetes pods | Direct control of start, replay and fencing | We must build it | A small team should start with Kubernetes and a microVM runtime. A cluster is documented for up to 5,000 nodes, so 10,000 small servers would need several clusters. |
| Direct stream over Kafka | Fewer hops and one replay source | Live text depends on the host | Many separate consumers need the live text |
| Local disk with sync over network volumes | Fast installs and fast starts | We own the sync logic | A simpler design is worth slower attach times |
| Warm pool over cold start | Startup well under 5 seconds | About 2,500 reserved sandboxes | Traffic is low or templates are rare |
| Lose packages at session end | Less storage | A slow first run next time | Paid users ask for persistent environments |

**Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| Gateway node dies | A pause of a few seconds | The browser reconnects with random delay and replays from its offsets |
| Sandbox host dies | A restart message, with files intact | Epoch raised, journal sealed, workspace restored |
| Sandbox manager or its database is down | No new sessions. Open terminals still work. | Several stateless managers, database failover, retries |
| Journal is unavailable | "Not saved" appears in the editor | Edits stay in the browser and retry |
| Warm pool is empty | A longer start with a progress bar | Cold starts, fair queue, faster refill |
| Bad image is released | Starts fail for one template | Canary in one cell, then roll back the image digest |
| Redis is lost | Slightly slower attach | Read placement from PostgreSQL |
| Package registry is down | Installs fail | The mirror serves cached packages |

I would watch these signals and page only on the first four:

- **Startup:** The 99th percentile time from open to first prompt, split by warm and cold.
- **Terminal latency:** The 99th percentile from the supervisor's read to the browser's draw, using a probe in a test sandbox.
- **Durability:** The age of the oldest change that is not yet durable, and any rejected write from an old epoch.
- **Isolation:** Any blocked call to metadata or to a neighbor. A scheduled test sandbox attempts these calls, and all of them must fail.
- **Capacity and cost:** Pool depth against target, host memory fill, idle share of sandboxes, and starts waiting in the queue.

**Follow-ups:**

1. **How does text reach the browser?** The path is guest agent, supervisor with offsets, gateway, WebSocket. Deep dive 1 has the latency budget.
2. **How do you avoid cold starts?** I use warm pools sized from the start rate and the replacement time, plus images that are already on the hosts.
3. **How are users isolated?** Each workspace has its own microVM, no credentials inside, a closed network and hard limits. Every request is also authorized by workspace.
4. **What happens on a refresh?** The browser sends its last offsets, and the same buffer serves both the replay and the live text.
5. **How do you control cost?** I use strict idle rules, CPU oversubscription, hibernation and a pool that follows demand. Idle time is the largest saving.
6. **How do the two connections fail?** A REST call is retried with the same key. A WebSocket is replaced, and its state lives on the host, so any gateway can take over.
7. **How do builds work?** A build is an ordinary run in the sandbox. A build cache in object storage uses the hash of the inputs as its key. Its scope is one workspace by default, because a shared writable cache lets one tenant poison another.
8. **Is it a shared editor or a private VM?** Each workspace has a private VM. For live co-editing I would add a document service with a conflict-free data type (CRDT) for each open file. It would write merged text through the same save path.
9. **May we use a cloud VM service?** Yes, for the hosts. One cloud VM for each user is a valid first version, but it starts more slowly and wastes capacity. We would still own the pool, streaming, files and lifecycle.
10. **What if jobs run for hours?** I would move them to a separate batch class with its own quota, no idle timeout and checkpoints in object storage. They could use cheaper machines that may be taken away.
11. **How do you add a language?** I add a template with a pinned image digest and a default command. The control plane does not change.

**The SSH and task scheduler variant:**

I would remove the editor, the terminal gateway and the file sync, once the interviewer confirms that they are out of scope. The design then has two halves.

- **Access:** A user asks for a host and gets a certificate that expires within hours. The connection goes through a bastion that records who connected. Each host accepts only its assigned user.
- **Scheduler:** A task has a command, a resource request, a priority and a retry limit. The scheduler filters hosts that fit, scores them by how tightly they pack, and reserves resources with a conditional update.
- **Execution:** A host agent holds a lease on each task and renews it. If the lease ends, the scheduler raises the attempt number and places the task again if it is safe to repeat. Results from an older attempt are rejected.
- **Fairness:** Each team has a guaranteed share. Unused share can be borrowed, and low-priority tasks can be stopped to return it.
- **Contention:** An SSH session and tasks may share one host. I reserve a fixed slice for the interactive user, so that tasks cannot freeze the shell.

**The devbox variant:**

I would ask three questions before drawing. I need to know who uses it, whether the code is trusted, and what makes setup slow today. For employees in a large repository, the design changes. Hardened containers may be enough, disks should live for weeks, and a nightly prebuild with a warm build cache matters more than a warm pool. Keep about ten minutes for your own questions, because the interviewer may say little.

**What a strong answer shows at each level:**

| Level | What the interviewer should see |
|---|---|
| Mid-level | Clear scope, a correct Run path, REST for files and WebSocket for the terminal, one sandbox for each workspace, and basic limits |
| Senior | Sizing that drives the design, a warm pool with a reasoned size, replay by offset, a clear meaning of "Saved", idle rules, and cancel that handles child processes |
| Staff | Trust boundaries with no credentials in the guest, epochs and sealing after a host failure, a control plane that can fail without ending sessions, cells, fairness, and a clear case for or against Kafka and Kubernetes |
| Engineering manager | The same core design, plus a staged plan. Version one uses rented VMs and one template, and later versions add microVMs and hibernation. The plan names the security review and the on-call load. |
