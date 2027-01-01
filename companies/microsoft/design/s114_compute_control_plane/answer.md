# s114 answer: Azure Compute control plane

**Short version:** The API saves what the customer wants in a database and returns an operation id. Background workflows then reserve a host, set up the network and disk, and update a list of the VMs that each host should run. Host agents pull that list and make it true. A reconciler keeps comparing the wanted state with the real state and repairs the difference. Running VMs never depend on the control plane being up.

**Plan for 25 to 30 minutes:** A coding problem shares the phone screen. Spend 4 minutes on scope, 3 on scale, 5 on the API and data, 7 on the diagram and one create, 7 on two deep dives, and 2 on monitoring. The best two deep dives are safe retries and host failure.

The report gives only the topic. Every number below is an assumption, so say so in the room.

## **Clarify:**

| Question to ask | Default used here |
|---|---|
| Is the scope VMs only, or every Azure resource? | VMs only. Network and disk services already exist. |
| How large is one region? | It has 50,000 hosts and 1 million VMs in 3 zones. |
| Must a create finish before the reply? | No. The API accepts the work and the client follows an operation. |
| What must never happen? | Two hosts must never run the same VM, and quota must never be exceeded. |
| What happens to running VMs in an outage of this service? | They keep running with their network and disks. |
| Can one VM move between regions? | No. One region owns it for life. |

**The split:**

| Plane | Its job | If it stops |
|---|---|---|
| Control plane | It stores intent, checks access and quota, places VMs, and runs create, change and delete. | Customers cannot change anything for a while. |
| Data plane | Hypervisors run VMs, the virtual network moves packets, and storage serves disks. | Customer workloads stop. |

The data plane therefore needs the higher availability. It must work from its last known settings and never call the control plane on the path of a packet or a disk read.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| VMs per host | 1,000,000 / 50,000 | 20 |
| Average creates | 2,000,000 / 86,400 s | about 23 per second |
| Peak creates | about 11 x the average | 250 per second |
| All changes per day | 2M creates + 2M deletes + 1M updates | 5M, about 58 per second |
| Peak changes | about 10 x the average | 600 per second |
| Workflow step writes at peak | 250 x 8 steps + 350 x 4 steps | 3,400 per second |
| Host heartbeats | 50,000 / 10 s | 5,000 per second |
| Creates in flight at peak | 250 per second x 40 s | 10,000 |
| Live VM records | 1M x 4 KB | 4 GB |
| Operation records for 30 days | 5M x 2 KB x 30 | 300 GB |
| Step events for 30 days | (2M x 8 + 3M x 4) x 0.3 KB x 30 | about 252 GB |
| Allowed downtime at 99.99% | 0.0001 x 43,200 minutes | about 4.3 minutes per month |

**Partitions:** The API adds one transaction for each change, which makes 3,400 + 600 = 4,000 write transactions per second at the peak. Workers also renew the leases of about 10,000 running creates every 10 seconds, which adds 1,000. The total is about 5,000 per second. I assume that one database partition handles 1,000 of these safely, so five partitions would be the minimum. I start with 16, so each one sees about 310 per second and has room to grow.

**Workers:** I assume that one worker process can hold 200 waiting workflows. Then 10,000 creates need 50 workers. I run 75, with 25 in each zone, so losing a zone still leaves 50. Deletes and updates share a second pool.

**What the numbers say:** The data is small. The hard parts are correctness across many steps, host capacity, and failures. Heartbeats are frequent but cheap to lose, so they stay out of the main database.

## **API:**

```text
PUT    /subscriptions/{sub}/groups/{group}/vms/{name}
         Idempotency-Key: k1
         { region, zone, size, image, network, disks }
       -> 202 { vm_id, provisioning_state: "CREATING" }
          Operation-Location: /subscriptions/{sub}/operations/op-9

GET    /subscriptions/{sub}/groups/{group}/vms/{name}     -> 200, ETag: "7"
GET    /subscriptions/{sub}/groups/{group}/vms?cursor=... -> 200, one page
PATCH  .../vms/{name}          If-Match: "7"   -> 202, 409 or 412
POST   .../vms/{name}/start | stop | restart   -> 202
DELETE .../vms/{name}                          -> 202
GET    /subscriptions/{sub}/operations/{op}
       -> { status, step, percent, error: { code, message, retryable } }
```

| Status | Meaning |
|---|---|
| 202 | The intent is saved. The work is not finished. |
| 401, 403 | The caller is unknown, or the caller lacks the right. |
| 409 | Another change is running, the quota is full, or the key was reused with a different body. The error code says which. |
| 412 | The caller edited an old version of the VM. |
| 429 | The caller is sending too fast. `Retry-After` gives the wait. |

**Two kinds of status:** The operation says how one request went. The VM says how the resource is now. A failed resize gives a FAILED operation, while the VM itself may still be running well.

**Host agent calls** go over mutual TLS, and the server takes the host identity from the certificate.

```text
GET  /agent/goal?after_version=41      long poll, returns this host's goal list
POST /agent/status { goal_version, vms: [{vm_id, generation, state, error}] }
```

## **Data model:**

**Resource database, partitioned by subscription inside one region:**

| Table | Key | Main fields |
|---|---|---|
| `vms` | (sub, vm_id), unique (sub, group, name) | desired_state, spec, generation, etag, provisioning_state, power_state, host_id, active_op_id |
| `operations` | (sub, op_id) | vm_id, generation, type, status, step, step_outputs, lease_owner, lease_epoch, lease_until, error |
| `quota` | (sub, vm_family) | limit, used |
| `quota_charges` | (sub, vm_id) | vm_family, vcpus |
| `idempotency` | (sub, key) | request_hash, op_id, expires_at |
| `outbox` | (partition, sequence) | op_id, published_at |

**Capacity database, partitioned by cluster of 1,000 hosts:**

| Table | Key | Main fields |
|---|---|---|
| `hosts` | host_id | zone, rack, free_vcpu, free_memory, health, goal_version |
| `placements` | vm_id | host_id, generation, state (HELD, COMMITTED, RELEASING), hold_until |
| `host_goals` | (host_id, vm_id) | generation, spec, action (RUN, STOP, REMOVE) |

- **Why partition by subscription:** Quota, VM, operation, key and outbox rows then sit in one partition. One local transaction covers all of them. The cost is that one huge customer can heat one partition, and the follow-up on noisy customers handles that.
- **Why a separate capacity database:** Hosts are shared by all customers, so they cannot live in a customer's partition. A workflow joins the two databases with safe retries.
- **Replication:** Each partition has three copies in three zones and commits on two. It survives the loss of one zone without losing a committed write.
- **Heartbeats:** The newest heartbeat for each host lives in a memory store that can be rebuilt from the next round of heartbeats.

## **Architecture:**

```text
  client
    |
    v
 +-------------+    +--------------------+
 | API gateway |--->| identity, policy   |
 | rate limits |    | (cached decisions) |
 +------+------+    +--------------------+
        v
 +-------------+  one transaction   +---------------------------+
 | Compute API |------------------->| Resource DB (16 parts)    |
 | (stateless) |                    | vms, operations, quota,   |
 +-------------+                    | idempotency, outbox       |
                                    +-----+---------------^-----+
                                          | relay         | step results
                                          v               |
                                    +-----------+   +-----+----------+
                                    | Work queue|-->| Workflow       |--> network service
                                    | per tenant|   | workers        |--> disk service
                                    +-----------+   +-----+----------+
                                                          | reserve, commit
 +-------------+   compare and repair                     v
 | Reconciler  |------------------------>  +---------------------------+
 +------^------+                           | Placement service and     |
        |                                  | Capacity DB (goals)       |
        | status, heartbeats               +-------------^-------------+
 +------+--------+                                       |
 | Agent gateway |---------------------------------------+
 +------^--------+        reads goals
 =======|=================== control plane above, data plane below ==========
        | the agent calls out
 +------+--------------------------+
 | Host: agent + hypervisor + VMs  |   x 50,000
 +---------------------------------+
```

**One create, step by step:**

1. The gateway checks the token and applies the rate limit. The API checks that the caller may create VMs in this group.
2. The API runs one transaction. It stores the idempotency key, adds to `quota.used` only if the limit allows it, and writes the VM, the operation and the outbox row.
3. The API returns 202 with the operation id.
4. A relay reads the outbox and puts the operation on the work queue.
5. A worker takes a lease on the operation. It asks the placement service to hold space on a host.
6. The worker creates the network interface and the disk at the same time.
7. The worker commits the placement. The same capacity transaction adds the VM to that host's goal list.
8. The host agent sees the new goal version, starts the VM and reports it as running.
9. The worker marks the VM and the operation as SUCCEEDED in one transaction.

**Time budget:** Accept takes 0.1 s, queueing 1 s, placement 0.2 s, network and disk 10 s, the agent pull 2 s, and boot 25 s. The total is about 38 seconds, which fits the 40-second assumption.

## **Deep dives:**

### 1. Repeated requests and retries

**At the API:** The key and a hash of the body are saved in the accept transaction. The same key and body returns the first operation. The same key with a new body returns 409. If the key has expired, the VM name still protects the customer, because a PUT with the same name and body finds the existing VM.

**Between the database and the queue:** A crash between "save" and "publish" would lose work if they were two separate writes. The outbox row is part of the transaction, so the relay can always find it. The relay may publish twice, so workers must accept duplicates. A sweeper also re-queues any operation that has made no progress for 60 seconds.

**Inside the workflow:** Every step has a fixed name built from the VM id, the generation and the step. The disk for generation 1 of a VM always has the same id. If a worker crashes after creating it, the next worker sends the same request and gets the same disk back.

**Which errors to retry:** Timeouts and overload are retried with growing waits and random jitter, up to a deadline for the step. A bad image or a denied policy fails at once. A timeout means "unknown", so the worker repeats the same request with the same id and never picks a new id.

**Undoing a failed create:** The worker works backward in a safe order:

1. In one capacity transaction, move the placement to RELEASING and set any goal for this VM to REMOVE. A late commit by an old worker then fails, because a commit needs a HELD row. Wait until the agent confirms that the VM is gone.
2. Delete the disk and the network interface.
3. Give the host space back and delete the placement.
4. In one transaction, delete the `quota_charges` row, lower `quota.used`, and mark the operation FAILED.

The quota drops only if the charge row was still there, so running the last step twice is harmless.

### 2. Old workers and fencing

A worker holds a lease on an operation for 30 seconds and renews it every 10 seconds. A paused worker can wake up after its lease has moved to someone else. A lease alone does not stop its next write.

- **Epoch:** Each new lease raises `lease_epoch`. Every write to the operation or the VM includes the check "epoch is still mine and generation is still current". An old worker's write changes zero rows, and the worker stops.
- **Generation:** Each accepted change to a VM raises its generation. The placement service rejects a hold or a commit from an older generation. It can do this because it remembers the highest generation for each VM. Each cluster can check only its own rows, and two workers with the same generation could pick different clusters. A worker therefore saves the held host in the operation, with the epoch check, before it commits. Only a saved host may be committed, and a worker releases the old hold before it saves a different host.
- **Undo decision:** A worker saves the choice to undo, with the epoch check, before it removes anything. An old worker therefore cannot undo work that a newer worker is finishing.
- **Goal lists:** Workers never send "start this VM" to a host. They change the goal list through a conditional write. A late message therefore cannot start anything, because the agent acts only on the current list.
- **External calls:** An old worker may still ask the disk service to create something. The fixed id makes that call a repeat of work already done. If the VM was deleted meanwhile, the leak sweeper removes the leftover.

### 3. Placement

**Two levels:** The region has 50 clusters of 1,000 hosts. A light summary, a few seconds old, picks a few good clusters. The allocator of a cluster then makes the exact choice.

**Choosing a host:** The allocator filters first and scores second.

- **Filters:** The host must have enough CPU and memory, the right hardware, the right zone, good health, and a rack that keeps the customer's replicas apart.
- **Score:** I prefer hosts that are already partly full, so that large empty hosts remain for large VMs. I subtract points for many recent starts on the same host.

**Reserving:** One transaction checks the free space, lowers it and writes a HELD placement that expires in 10 minutes. If two requests want the last slot, one fails and tries the next host. The worker later moves the placement from HELD to COMMITTED only if it is still HELD. A cleanup job may release only HELD rows that have expired. The two moves check the same row, so they cannot both win.

**No space:** The allocator tries three clusters. Then the operation fails with a clear "no capacity" error that names the size and zone. Endless retries would only hide the problem from the customer.

### 4. Reaching the wanted state

The design stores the wanted state, and each part repeatedly compares it with reality. A lost message then causes a delay and nothing worse.

- **On the host:** The agent compares its goal list with the VMs that are really there. Each heartbeat carries the goal version and a hash of the VM states.
- **In the reconciler:** A changed or wrong hash triggers a full compare for that host. A slow sweep also checks every VM once an hour. That is 1,000,000 / 3,600, or about 278 checks per second.

| Difference found | Repair |
|---|---|
| The goal says RUN, and the VM is missing on a healthy host | The agent starts it. After three failures, the reconciler marks it unhealthy. |
| The VM runs, but the record says CREATING | The operation is resumed and finishes. |
| A host runs a VM that has no goal | The host reports an orphan. It is removed only after a fresh read of the main record and a wait of 15 minutes. |
| A placement is HELD past its time | The cleanup job releases it. |

**Missing data is never an order to stop:** An agent that gets an empty reply, an error or an older goal version keeps every VM running. It removes a VM only when it sees an explicit REMOVE entry with the current generation.

### 5. A silent host

A host that misses three heartbeats (30 seconds) becomes SUSPECT, and no new VMs go there. Its VMs may still be running, because the fault may be in the network. Starting copies elsewhere now could give two VMs that write to one disk.

1. After 3 minutes, the recovery workflow tries to prove that the host is off. It uses the separate management controller of the machine to cut the power.
2. In every case, it asks the disk service to give the disk a new writer epoch. The storage servers then refuse all writes from the old host. The network service also moves the address. A successful power cut is not enough alone, because the host may boot again and restart its VMs from the goal list on its local disk.
3. Only then does it raise the VM generation, place the VM on a new host and start it.
4. When the old host returns, its goal list says REMOVE for those VMs.

**Limits:** A VM whose data lives only on the host's local disk cannot be restored this way, so the customer gets a clear event. If more than 2% of the hosts in a cluster go silent together, automatic recovery stops and pages a person. That pattern usually means a network fault.

### 6. Access, quotas and noisy customers

- **Authentication:** The gateway checks signed tokens with cached public keys, so a short outage of the identity service does not stop valid callers.
- **Authorization:** The API checks the caller, the action and the resource path. Decisions are cached for up to 60 seconds. If no decision can be made, the request is refused.
- **Workers:** A worker uses its own service identity with narrow rights. The operation records who asked. User tokens are never put on the queue.
- **Hosts:** An agent can read only its own goal list. Secrets for a VM are encrypted for the one host that will run it.
- **Quota:** The check and the charge are one conditional update inside the accept transaction. This is why the race in Example 4 has one winner.
- **Fair use:** Each subscription has a token bucket at the gateway and its own queue lane. Workers serve the lanes in turn. Deletes have reserved workers, because they free capacity.
- **Audit:** Every accepted, refused and automatic change goes to an append-only log with the actor and the operation id.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Return 202 and work in the background | The API stays fast, and slow steps can be retried. | Clients must poll or subscribe. | A change that touches one row can reply at once. |
| Goal list pulled by hosts | Lost or late messages do no harm, and hosts need no open port. | A change waits for the next pull, though long polling keeps that near 2 s. | I would add a push hint but keep the pull. |
| Partition by subscription | One transaction covers quota and VM. | One large customer can heat a partition. | I split the largest customers by resource group with quota shares. |
| Hand-built operation table with leases | It is easy to explain and has few parts. | The team must maintain retry and timer code. | With many workflow types, I would use a durable workflow engine. |
| Strong consistency inside a region | Quota and placement are exact. | Writes stop in a partition that loses two of three zones. | I would not switch, because a double placement is worse than a refusal. |
| One owning region per VM | There is no conflict between regions. | A failed region cannot be managed from elsewhere. | I would not switch for VMs, because the hosts are in that region anyway. |
| Packing hosts tightly | Large VMs still find empty hosts. | A host failure hurts more VMs. | I spread VMs when the customer asks for high availability. |

## **Failure modes and monitoring:**

| Failure | What happens | Protection |
|---|---|---|
| The whole control plane is down | No changes are possible, but VMs keep running. | Agents use the last goal list saved on local disk. |
| An API server dies | The client retries with the same key. | Servers hold no state. |
| The queue is down | Accepted work waits in the outbox. | The relay continues later, and the API sheds creates if the delay passes 5 minutes. |
| A worker dies | The lease ends after 30 s, and another worker continues. | Steps are saved, and ids are fixed. |
| One zone is lost | Two copies remain and still commit. | 50 of 75 workers remain. |
| The disk service is slow | Creates slow down, and deletes in other lanes continue. | Each dependency has its own limit and a circuit breaker. |
| A bad release asks to remove many VMs | The damage could be huge. | Automatic removals have a rate cap per cluster, and crossing it stops the job. |

**Service targets:** The API accepts 99.99% of valid requests, and p99 accept time is under 200 ms. I would also promise that 99% of creates finish within 2 minutes.

**Dashboards and alerts:**

- **Customer view:** I track create success rate and time by region, zone, size and error code. Customer mistakes are counted apart from our own faults.
- **Backlog:** I track the age of the oldest queue item and of the oldest outbox row. Age shows trouble better than length does.
- **Convergence:** I track the number of VMs whose real state differs from the wanted state, and how long they have differed.
- **Leaks:** I track expired holds, disks without a VM, and quota charges without a VM.
- **Safety:** I track rejected old epochs, silent hosts, and automatic removals. Any VM seen on two hosts pages a person at once.
- **Tracing:** The operation id goes through every log line, queue message, service call and agent report. Support staff can then follow one request from end to end.
- **Probe:** A small test client creates and deletes a VM in every zone each minute. It catches faults when customer traffic is quiet.

## **Follow-ups:**

1. **The control plane is down:** VMs, networks and disks continue. Agents restart a crashed VM from the saved goal list. Customers cannot create, resize or delete, and failed hosts are not replaced until the service returns.
2. **A worker wakes up late:** Its epoch is old, so its database writes change nothing. The placement service refuses its old generation, and calls with fixed ids repeat finished work.
3. **Delete during create:** The delete raises the generation, sets the wanted state to ABSENT and marks the create as CANCELED. The create worker fails its next check and stops. The delete workflow then removes whatever exists under that VM id, in the undo order above.
4. **Silent host:** It is safe to restart VMs only after the disk access of the old host is revoked. A power cut helps, but the host can boot again with an old goal list. Time alone is not proof.
5. **1,000 VMs in one request:** I create one parent operation and charge the quota once for the whole group. Child operations run in batches of 50 across zones. The customer chooses all-or-nothing or best effort. All-or-nothing holds every placement before any VM starts.
6. **One huge customer:** The gateway limit and separate lanes protect others. If the quota row itself is hot, I split the limit into shares. For example, a limit of 10,000 vCPU becomes 10 shares of 1,000, and a background job moves unused quota between shares. The total never exceeds the limit, but a request may be refused while another share still has room, so the API tries a second share first.
7. **Region failure:** Other regions work as usual, because they share only identity, policy and names. VMs in the failed region cannot be changed. Reads may come from an old copy, and the reply gives its time. Customers who need more run VMs in two regions. No other region takes over ownership.
8. **Leaks:** Every disk, address and placement carries the VM id and generation. A daily job joins these lists with the VM table. Items without an owner are marked first and deleted after 24 hours.
9. **Safe release:** I ship to a test region, then to one zone of a quiet region, and then region by region with waiting time between them. Database changes stay compatible with the previous version. New placement rules first run in shadow, where they log a choice without using it.
10. **Testing:** I model the state machine and check two rules on random schedules: quota is never exceeded, and a VM never has two committed hosts. Fault tests kill the worker after every step and repeat every message. A simulator with 50,000 fake agents covers load.

**Growing to 10 times the size:** I would split the region into cells. Each cell has its own databases, queues and workers for about 10,000 hosts. A thin router maps a subscription to its cell. This also limits how far a bad release can spread.

## **What a strong answer shows at each level:**

The report gives no level, so this is a guide from this bank.

- **SDE II:** The candidate separates the two planes, returns 202 with an operation id, and uses a queue with workers. Create is idempotent, and the candidate can walk one request from start to end.
- **Senior:** The candidate closes the gap between database and queue, makes every step repeatable, and undoes partial work in a safe order. Quota and placement use conditional writes. The candidate explains fencing and shows arithmetic for the main loads.
- **Principal:** The candidate designs for the control plane being down, limits the damage of automation, and refuses to restart VMs until the old copy can no longer write. Cells, regional ownership and release safety come up without a prompt.

**Common mistakes:**

- The candidate holds the HTTP request open until the VM boots.
- The candidate writes to the database and then to the queue, and does not notice the gap.
- The candidate trusts a lease without fencing.
- The candidate treats a missed heartbeat as proof that a host is dead.
- The candidate spends all the time on the API and never reaches the hosts.
- The candidate uses the whole phone screen on design and leaves no time for the coding problem.
