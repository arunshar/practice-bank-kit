# q045: Loader that schedules work over several limited resources, answer

**Short answer:** Run one loader agent on each host, and let a single scheduler thread own all of its state. Before an asset starts, the scheduler reserves the memory for its whole life, which removes the deadlock risk. It picks the tenant that has received the least service on its own bottleneck resource. Files are named by content and published atomically, so retries and crashes are harmless. A small quota service leases the shared origin limit to the hosts.

**Plan for 60 minutes:** Spend 6 minutes on questions, 5 on scale, 8 on the API and data model, 12 on the diagram and one full load, 20 on deep dives, and 5 on failures and monitoring. Keep the last 4 for questions. The best deep dives are the multi-resource choice, the deadlock rule and the shared limit.

The report gives only one line. Every number below is an assumption, so say so in the room.

**Clarify:**

| Question to ask | Choice used here |
|---|---|
| What is being loaded, and from where? | Game assets move from origin storage to the disk cache of a server host. |
| Is this one process or many machines? | One agent runs on each host, and all hosts share the origin limit. |
| Which resources are scarce? | CPU, memory, network, disk writes and connections are scarce on a host. Origin requests are scarce in the fleet. |
| Who must be treated fairly? | Each running experience on the host is a tenant. |
| Does a dependency block the download or the use? | It blocks the use, so downloads can overlap. |
| Is a partial result useful? | Yes. Each asset reports its own state. |
| What should users notice? | An experience starts as soon as its required assets are ready. |

**Functional needs:** Callers submit a set of assets, watch progress, change priority and cancel. The loader orders the work, shares it fairly and reports the reason for each failure.

**Main quality needs:** The loader never exceeds a memory or origin limit. Every accepted asset reaches a final state. The busiest resource stays busy while useful work exists.

**Scale:**

First, find the bottleneck on one host. An average asset is 1 MB packed and 3 MB decoded, and it costs 20 ms of one core.

| Resource | Budget | Cost per asset | Limit |
|---|---|---|---|
| Network | 500 MB/s | 1 MB | 500 assets/s |
| CPU | 8 cores | 0.020 core-seconds | 8 / 0.020 = 400 assets/s |
| Disk writes | 600 MB/s | 3 MB | 600 / 3 = 200 assets/s |
| Connections | 64 | 80 ms each | 64 / 0.080 = 800 assets/s |

Disk is the bottleneck for average assets, so the host tops out near **200 assets per second**. A script-heavy or texture-heavy experience can have a different bottleneck.

| Quantity | Arithmetic | Result |
|---|---|---|
| Memory per asset | 1 MB packed + 3 MB decoded | 4 MB |
| Memory needed to keep the disk busy | 200 assets/s x 0.15 s x 4 MB | 120 MB |
| Most assets in flight | 1,024 MB / 4 MB | 256, or about 1.3 s of disk work |
| One experience, empty cache | 400 assets x 3 MB / 600 MB/s | 2 s |
| Normal load on a host | 40 experiences / 1,200 s x 80 cache misses | about 2.7 assets/s |
| Scheduler decisions at the limit | 200 assets/s x 4 steps | 800 per second |
| Tracked steps in the worst case | 40 x 400 x 4 x 500 B | 32 MB |

The normal load assumes 40 experiences per host, a 20 minute life for each, and an 80% cache hit rate on 400 assets. The host is quiet most of the time, so the hard case is a **cold start** in which all 40 experiences load at once.

| Cold start | Arithmetic | Result |
|---|---|---|
| All assets | 40 x 1.2 GB / 600 MB/s | 80 s |
| Required assets only (40 per experience) | 40 x 40 x 3 MB / 600 MB/s | 8 s |
| Required assets, with 10% kept for other classes | 8 s / 0.9 | about 9 s |

This table drives the design. Equal sharing alone would let every experience finish near 80 seconds. When required assets go first, every experience can start after about 9 seconds.

**Fleet:** With 5,000 hosts, the average is 5,000 x 2.67 = about 13,300 origin requests per second, or 13.3 GB/s. If 5% of hosts restart together, they alone could ask for 250 x 200 = 50,000 per second. Origin allows 30,000, so hosts need a shared limit.

**API:**

Local calls from an experience to the agent:

```text
submit_load(tenant_id, load_id, items[]) -> load_id
    item = { asset_hash, packed_bytes, decoded_bytes, class,
             requires[], optional[] }
get_load(load_id)        -> { state, ready, failed, total, items[] }
watch_load(load_id)      -> stream of { asset_hash, state, path | error }
set_class(load_id, asset_hash, class)
cancel_load(load_id)
release_load(load_id)    # lets the cache evict these files later
```

- `load_id` comes from the caller. A repeated submit with the same id returns the existing load.
- The agent takes the tenant from the caller's process identity and does not trust the field alone.
- A submit is rejected when it contains a cycle, an oversized asset or too many waiting items for that tenant.

Calls from the agent to the quota service:

```text
acquire(host_id, origin, wanted_rate) -> { rate, lease_id, expires_in: 10 s }
renew(lease_id, wanted_rate)          -> { rate, expires_in }
```

**Data model:**

The scheduler state lives in memory. Only the cache index and the files stay on disk.

| Record | Main fields | Purpose |
|---|---|---|
| Load | load_id, tenant_id, state, counts | It answers the caller. |
| Asset | asset_hash, state, class, sizes, attempt, waiters, unmet_deps, dependents | It holds one unit of admission, shared by all loads that want it. |
| Tenant | tenant_id, weight, clock, one ready queue per class | It holds the fairness state. |
| Pool | name, capacity, in_use or tokens | It describes one limited resource. |
| Cache entry (disk) | asset_hash, size, checksum, last_used | It survives a restart. |
| Lease (quota service) | origin, host_id, rate, expires_at | It shares the origin limit. |

Asset states:

```text
QUEUED -> ADMITTED -> FETCHING -> DECODING -> WRITING -> STAGED -> READY
   ^                      |           |           |
   +------- BACKOFF <-----+-----------+-----------+     (transient error)
any state before READY -> FAILED | CANCELLED
```

`STAGED` means that the bytes are on disk and one or more dependencies are not READY yet. A staged asset holds no memory. A load ends as READY, PARTIAL, FAILED or CANCELLED.

The resources fall into three kinds, and each kind needs its own rule:

| Kind | Resources | Rule |
|---|---|---|
| Slot | CPU cores, connections | A step takes a slot and returns it at the end of the step. |
| Rate | network, disk writes, origin requests | A token bucket refills over time. |
| Space | memory, disk space | The asset reserves it before the first step and holds it across steps. |

**Architecture:**

```text
   experience A     experience B     experience C        (tenants)
        \                |                /
         v               v               v
   +------------------------------------------------+
   | loader agent (one per host)                    |
   |                                                |
   |  API -> dedupe + graph -> ready queues         |
   |                          (tenant x class)      |
   |                               |                |
   |                        scheduler thread        |
   |          fair pick + reserve memory + backfill |
   |             |            |             |       |
   |         fetch pool   decode pool   write pool  |
   |         net, conns   CPU, sandbox  disk        |
   |             |            |             |       |
   |             +---- completion queue ----+       |
   +-------------|----------------------------|-----+
                 v                            v
        regional cache -> origin      local disk cache + index
                 ^
                 | rate leases
          quota service (replicated, split by origin)
```

**One load from start to end:**

1. The experience submits 400 assets. The agent checks the graph and marks 320 of them READY from the cache. A cached asset counts as READY only if its required dependencies are cached too, because one of them may have been evicted.
2. The other 80 enter the tenant's ready queues. If another tenant is already loading one of them, this load joins it as a waiter.
3. The scheduler picks a tenant, takes its next asset and reserves 4 MB for it.
4. The fetch pool downloads the file. The decode pool checks the hash and decodes the file in a sandbox process.
5. The write pool writes the result to a staging path, and the agent releases the memory.
6. When all required dependencies are READY, the agent renames the file to its final path. This step is the publish.
7. The agent tells every waiter and lowers the `unmet_deps` count of each dependent.

**Deep dives:**

**1. Choosing the next asset when there are many resources**

Equal shares of a single resource are misleading, because tenants have different bottlenecks. Dominant Resource Fairness (DRF) solves this. The dominant share of a tenant is its largest share of any one resource, and DRF tries to make these shares equal.

Take 12 CPU and 24 GB. A task of tenant A needs 1 CPU and 4 GB, so memory dominates at 4/24 = 1/6. A task of tenant B needs 2 CPU and 1 GB, so CPU dominates at 2/12 = 1/6. DRF gives each tenant 4 tasks, which uses all 12 CPU and 20 GB. A fixed half split gives each tenant only 3 tasks.

Loader tasks are short, so I track service over time. Each tenant has a clock. When an asset is admitted, the clock grows by the time that the asset would occupy its worst resource:

```text
cost(asset)   = max over resources of (use / capacity)
clock[tenant] += cost(asset) / weight[tenant]

average asset:  network  1 MB / 500 MB/s               = 2.0 ms
                CPU      0.020 core-s / 8 cores        = 2.5 ms
                disk     3 MB / 600 MB/s               = 5.0 ms   <- charged
                memory   4 MB x 0.15 s / 1,024 MB      = 0.6 ms
```

The scheduler picks the tenant with the smallest clock. When a tenant returns from idle, its clock moves up to the smallest clock among busy tenants. Without this rule, an idle tenant could save credit and then block everyone. When the real cost differs from the estimate, the agent corrects the clock at the end.

This is a simple approximation of a fair queueing method for several resources. It does not carry the formal guarantees of static DRF, so I would test it in a simulator.

**2. The scheduling loop**

One thread owns the clocks, queues and pools. Workers only send messages to it, so the core logic needs no locks. At 800 decisions per second, each decision has 1.25 ms, which is ample for a heap lookup.

```python
def on_event():                     # a submit, a completion, a timer or a token refill
    apply_completions()             # free resources, unlock dependents, plan retries
    start_waiting_steps()           # give slots to assets that already hold memory
    while True:
        cls = pick_class()          # REQUIRED first, 10% for lower ones, skips empty
        tenant = smallest_clock(cls)
        if tenant is None:
            return
        asset = tenant.queue[cls].peek()
        if memory.free < asset.packed + asset.decoded:
            hold_memory_for(asset)  # freed memory now goes to this asset
            backfill_small_assets() # only from memory that the hold does not need
            return
        if not disk_space.reserve(asset.decoded):
            make_disk_space()       # evict, then cancel or fail, as in deep dive 3
            return                  # the freed space raises a new event
        memory.reserve(asset)
        tenant.charge(cost(asset))
        tenant.queue[cls].pop()
        start_fetch(asset)
```

Inside one tenant, the queue favors an asset that many others wait for, because it opens more work. An asset also inherits the highest class of anything that waits for it. Otherwise a PREFETCH texture could block a REQUIRED material.

**3. Deadlock and starvation**

A deadlock needs tasks that hold one resource while they wait for another. If downloads take memory first and decodes ask for more memory later, all memory can fill with packed files that no one can decode. Three rules prevent this:

- The asset reserves packed plus decoded memory before the download starts.
- A step takes all of its slots at once, or it takes none. Waiting for rate tokens is safe, because they refill without help from another task.
- An asset that waits for a dependency holds disk space only. Its memory was released after the write.

Disk space needs the same care. The agent reserves the decoded size on disk at admission and evicts old files first. If staged files fill the disk, it cancels PREFETCH assets first. If that is not enough, it fails the newest load with a clear error, so older loads can finish.

A large asset could starve, because small ones always fit first. The largest asset needs 200 + 600 = 800 MB of the 1,024 MB budget. When it reaches the head, the scheduler holds freed memory for it. At full speed the host frees 200 x 4 = 800 MB each second, so the wait is about one second. The other 224 MB still fits 56 average assets, and the disk needs only about 30 in flight to stay busy.

**4. Why the memory budget is small on purpose**

A larger budget would admit more assets, but the disk would not go faster. The extra assets would only wait in a line that the scheduler no longer controls. A new REQUIRED asset would then sit behind them. With 1 GB, the line behind the disk is at most about 1.3 seconds of average work. The write pool also works in 4 MB chunks, so an urgent file can go between the chunks of a huge one.

**5. Dependencies**

- **Known at submit:** The agent runs a topological sort (Kahn's algorithm), and it rejects a request with a cycle.
- **Found after decode:** A package file can name more assets. The agent adds them to the same load and to the parent's `unmet_deps`. It follows the new edges first and fails the parent if a path leads back to it.
- **Content hashes help:** A file that names its children by content hash cannot be part of a cycle in practice. The check still matters for names that point to a version.
- **Limits:** A load has a maximum depth and a maximum number of assets, so a bad package cannot grow without end.

**6. Sharing work between tenants**

The key of an asset is its content hash, so two tenants that want it share one download. The first tenant pays, and later waiters join for free. Each waiter has its own entry. When the first tenant cancels, the asset continues while any waiter remains. The path returned to each tenant is read-only, and the agent checks that the tenant may use the asset before it joins.

**7. The shared origin limit**

A central check on every download would add a round trip and a single point of failure. Instead, each host leases a request rate for 10 seconds. That costs 5,000 / 10 = 500 calls per second.

Every host always owns a floor of 2 requests per second without any lease. The floors use 5,000 x 2 = 10,000 per second, so the service can lease out the other 20,000. It divides them with max-min fairness: small requests are met in full, and large ones share the rest equally.

- **Quota service down:** Leases expire, and hosts fall back to the floor. The fleet then gets 10,000 per second against a normal need of about 13,300. Loads slow down, but origin stays safe.
- **Mass restart:** Suppose 250 hosts restart. The other 4,750 hosts need about 0.67 each above the floor, or about 3,170. The restarting hosts share about 16,830, which is 67 each, so each one has about 69 requests per second. Required assets then take 1,600 / 69 = about 23 seconds, up from 8.
- **Better fix:** A regional cache absorbs repeated assets, and the deployment system should stagger restarts. The quota protects origin, but it cannot create capacity.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Agent on each host | It is local and fast, and a crash affects one host. | Hosts cannot lend CPU to each other. | Work can run anywhere, as in the central variant. |
| One scheduler thread | The state is simple and free of races. | One thread limits decisions. | Decisions reach tens of thousands per second. |
| Reserve all memory early | Deadlock on memory cannot occur. | Decoded space sits unused during the download. | Decoding can stream in small fixed buffers. |
| Dominant-cost clock | It treats different bottlenecks fairly. | It needs cost estimates. | One resource is always the bottleneck, so a plain fair queue is enough. |
| Classes above fairness | All experiences start sooner. | A class can be abused, so it needs a cap. | All work has the same urgency. |
| No preemption | No finished work is thrown away. | Urgent work may wait for running steps. | Steps become long, such as minutes. |
| No durable queue | The agent stays simple. | Callers must submit again after a crash. | Work costs a lot or has no waiting caller. |
| Rate leases | Downloads need no central call. | Limits react within 10 seconds. | The limit must be exact for each request. |

**Fair sharing against short finish times:** With 40 cold experiences, serving one at a time gives an average full load of about 41 seconds, and the last one ends at 80. Equal sharing ends all of them near 80. Serving one at a time wins on the average, but one tenant may wait 78 seconds before any of its bytes move. The class rule gives most of the benefit, because the small required sets finish first for everyone.

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Timeout, dropped connection or server error | Release all resources, wait in BACKOFF and try again. Use up to 4 attempts with a random delay that grows from 200 ms to at most 5 s. |
| Asset not found or not allowed | Fail at once, because a retry cannot help. |
| Wrong hash | Drop the bytes and fetch once from a different source. Fail if the hash is wrong again. |
| Required dependency fails | Fail its dependents, and name the root cause in each. Unrelated assets continue. |
| Optional dependency fails | Publish the parent with a placeholder and a warning. |
| Origin is slow for everyone | Cap retries at 10% of requests, and open a circuit breaker for that origin. |
| Decoder crashes or hangs | The sandbox process dies or hits its deadline. The agent replaces it and counts one attempt. |
| Output exceeds the declared size | Stop the decoder at the declared limit and fail the asset. |
| Late result of an old attempt | Ignore it, because each message carries an attempt number. |
| Agent crash | Read the cache index, delete staging files and accept new submits. Finished files remain. |
| Bad file after a power loss | Check size and checksum before the first use after a restart. |
| Disk full | Evict unused files by age, and stop PREFETCH work first. |
| Cancel | Drop queued assets with no other waiter. Stop downloads at the next chunk, and let short CPU steps end. |

An asset gives back its memory during BACKOFF. If it kept the memory, a slow origin could freeze all the healthy work.

**Main measures:**

- **User view:** Track the time from submit until required assets are ready, at p50 and p99. Track the share of loads that end PARTIAL or FAILED.
- **Resources:** Track use, waiting time and reserved-but-unused memory for each pool. The current bottleneck should be on the dashboard.
- **Fairness:** Track the gap between the largest and smallest clock among busy tenants, and the oldest waiting asset in each class.
- **Failures:** Track retries by reason and origin, breaker state, and lease refusals.
- **Estimates:** Track the ratio of real cost to estimated cost.

**Alerts:** Page when a pool exceeds its limit, when work is ready but nothing has started for 5 seconds, or when required assets miss their p99 target. The second alert finds a stuck scheduler or a leaked reservation.

**Follow-ups:**

1. **One tenant submits 100,000 assets:** Its clock moves ahead as it is served, so other tenants keep their share. A cap on waiting items per tenant protects the agent's memory, and the caller sends the rest in parts.
2. **One asset needs most of the memory:** The scheduler holds freed memory for it at the head and backfills with small assets. An asset above the total budget is rejected at submit.
3. **The first of two waiters cancels:** The agent removes that waiter only. The asset stops when no waiter is left, and its class is recomputed.
4. **Everyone claims urgency:** Each tenant has a REQUIRED budget, for example 150 MB decoded per load. Assets beyond it are treated as STREAMING. Clocks still apply inside each class.
5. **Origin slows down:** The retry cap, random delays and the circuit breaker limit the extra load. The breaker lets a few probes through and opens the flow slowly.
6. **Late dependencies and cycles:** The agent adds them after decode and checks each new edge for a path back. Depth and count limits stop endless growth.
7. **Loader crash:** The queue and the partial files are lost. Published files survive, so a repeated submit continues from there.
8. **Decoded file is too large:** The sandbox has a hard limit at the declared size. The asset fails with a clear error, and other tenants are not affected.
9. **Preemption:** I would not stop CPU or disk steps, because they are short. I would stop PREFETCH downloads, since they hold memory while they wait for a network.
10. **Proof of fairness and limits:** I would put the scheduler behind a fake clock and run random workloads. The tests check that pools never exceed capacity, that all work ends, and that two busy tenants differ by a bounded cost. They also inject crashes, timeouts and wrong estimates.
11. **Tasks can run on any machine:** A central scheduler keeps free capacity for each machine and picks a machine that fits the whole demand and holds the inputs. Workers need leases and fencing numbers, and the queue must be durable. DRF then applies to the whole cluster.

**Variants in short:**

- **In-process library:** Keep the loop, pools and clocks. Drop the quota service. Return a future for each asset, and use a condition variable or an event loop for completions.
- **Phone client:** Order assets by distance and visibility. Shrink budgets when the system reports low memory or a hot device, and load lower-detail versions first.
- **Central batch loader:** Follow-up 11 covers this variant.

**What a strong answer shows at each level:**

- **IC3:** The candidate defines tasks and resources, draws queues and worker pools, orders work by dependencies, and retries with limits. They keep each pool within its capacity.
- **IC4:** The candidate finds the bottleneck with arithmetic. They explain the memory deadlock, handle shared downloads and cancellation, separate transient errors from permanent ones, and give a clear definition of fairness.
- **IC5:** The candidate leads the vague prompt to a clear scope. They explain dominant shares, starvation of large tasks, class inheritance and the shared origin limit. They state what happens when the quota service fails and name the cost of each choice.
- **Above IC5:** The candidate connects fairness to what players feel, plans for a restart of many hosts, and says which parts to build first. They offer a simulator and a staged rollout to test the policy before it reaches production.
