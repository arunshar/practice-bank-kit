# s116: Scale a design from one client to many, answer

The answer keeps one product for the whole round, a shared task list. Each stage adds a component only when a number shows that the previous stage has run out of room.

**Clarify:**

- "What does the system do?" I would suggest a shared task list if the interviewer has no preference.
- "Does client mean a customer organization, a user or a device?" I assume an organization, and I call it a tenant.
- "How far should it grow?" I assume 100,000 tenants and 20 million users.
- "Is the load mostly reads?" I assume 90 percent reads.
- "How fresh must the data be?" Users see their own writes at once, and teammates see them within two seconds.
- "Which failures must it survive?" It must survive the loss of one machine or one zone without losing an acknowledged write.

I would then say the plan aloud: "I will build the smallest version first. At each stage I will name what breaks, and then fix that one thing."

**Scale:**

Requests per day equal users times 50. The average divides by 86,400 seconds, and the peak is ten times the average.

| Stage | Tenants | Users | Requests per day | Average per second | Peak per second | Peak writes per second |
|---|---|---|---|---|---|---|
| 0 | 1 | 100 | 5,000 | 0.06 | 0.6 | 0.06 |
| 1 | 100 | 10,000 | 500,000 | 5.8 | 58 | 5.8 |
| 2 | 10,000 | 1,000,000 | 50,000,000 | 579 | 5,790 | 579 |
| 3 | 100,000 | 20,000,000 | 1,000,000,000 | 11,574 | 115,741 | 11,574 |

Storage comes from task creation, which is 10 percent times one fifth, or 2 percent of requests.

- **Stage 2 storage:** 50M x 0.02 = 1M tasks per day. At 2 KB each, that is 2 GB per day, 730 GB per year and about 2.2 TB in three years.
- **Stage 3 storage:** 1B x 0.02 = 20M tasks per day. That is 40 GB per day, 14.6 TB per year and about 44 TB in three years.

I need two capacity numbers, and I would measure both with a load test. These are planning guesses:

- **App server:** One instance handles 500 requests per second at its limit. I plan for 60 percent of that, which is 300.
- **Database primary:** One primary handles 2,000 small write transactions per second. I also cap it at 1 TB, because restoring 1 TB at 200 MB per second takes 5,000 seconds, or about 83 minutes.

These numbers size each stage:

- **App servers at stage 2:** 5,790 / 300 = 19.3, so I run 21, with 7 in each zone. If a zone fails, 14 servers carry about 414 requests per second each, which is 83 percent of the limit.
- **App servers at stage 3:** 115,741 / 300 = 386, so I run 387, with 129 in each zone. If a zone fails, 258 servers carry about 449 each, which is 90 percent of the limit. That is tight, so autoscaling must add servers quickly.
- **Shards by writes:** 11,574 / 2,000 = 5.8, so 6 primaries could take the writes.
- **Shards by storage:** 44 TB / 1 TB = 44 primaries. Storage decides the count. I choose 64, which gives about 0.68 TB and 181 peak writes per second on each.
- **Database reads at stage 3:** Peak reads are about 104,167 per second. With an 80 percent cache hit rate, 20,833 reach the databases, or about 326 per shard.
- **Cache size:** Suppose each of the 20M users opens 3 projects, and 10 users share each project. That makes 6M hot lists. At 20 KB each, the cache holds 120 GB.
- **Bandwidth:** 115,741 responses x 5 KB is about 579 MB per second, or 4.6 Gbps.

The main lesson is that stage 0 needs one machine and stage 2 needs only one primary database. Sharding is a stage 3 tool.

**API:**

```text
POST  /v1/projects                          {name}
GET   /v1/projects/{pid}/tasks?cursor=&limit=50
POST  /v1/projects/{pid}/tasks              {title, assignee, due}
      Idempotency-Key: <uuid>
PATCH /v1/projects/{pid}/tasks/{tid}        {status: "done"}
      If-Match: <version>                   412 if the version is old
GET   /v1/projects/{pid}/changes?after=<seq>
```

- The tenant ID comes from the signed login token. The server never trusts a tenant ID in the request body.
- The idempotency key makes a retry safe. This matters more once a load balancer may retry requests.
- Cursor pages stay fast on long lists, while large offsets do not.
- A client that is over its limit gets status 429 with a `Retry-After` header.

The API stays the same at every stage. This is what lets the backend change without breaking clients.

**Data model:**

```sql
projects(tenant_id, project_id, name, change_seq, created_at,
         PRIMARY KEY (tenant_id, project_id))

tasks(tenant_id, project_id, task_id, title, status, assignee_id,
      due_at, version, updated_at,
      PRIMARY KEY (tenant_id, project_id, task_id))

idempotency(tenant_id, key, request_hash, response, expires_at,
            PRIMARY KEY (tenant_id, key))

outbox(tenant_id, event_id, project_id, seq, payload, created_at,
       PRIMARY KEY (tenant_id, event_id))

-- control plane, small and separate, added at stage 3
tenants(tenant_id, bucket, plan, status)
bucket_map(bucket, shard_id, epoch)
memberships(user_id, tenant_id, role)
```

- Every tenant-owned row carries `tenant_id` from the first day, even with one tenant. The column costs almost nothing now, and adding it to a live 1 TB table later is slow and risky.
- The tenant ID leads every primary key. One tenant's rows stay together, and the key is ready to be the shard key.
- IDs are random or time-ordered 128-bit values. A database counter would collide when two shards merge or a tenant moves.
- The task change, its outbox event and its idempotency record commit in one transaction.

**Architecture:**

Stage 0 serves one tenant from one machine.

```text
client --> [ app + PostgreSQL on one machine ] --> nightly backup + log archive
```

This handles 0.6 requests per second with ease. The weak point is failure, since one crash stops the service. Tested backups come first, because lost data is worse than downtime.

Stage 1 serves 100 tenants. Load is still tiny at 58 requests per second, so availability drives the change.

```text
clients --> managed load balancer --> app A (zone 1)
                                  --> app B (zone 2)
                                         |
                              PostgreSQL primary (zone 1)
                                 == synchronous standby (zone 2)
```

The app moves away from the database and becomes stateless. Two app servers can now sit behind a load balancer.

Stage 2 serves 10,000 tenants at 5,790 requests per second. App processor time and database reads now run out.

```text
clients --> load balancer (3 zones) --> 21 stateless app servers
                                           |        |        |
                                        cache    primary   outbox
                                                 + standby   |
                                                 + read    queue --> workers
                                                 replica             (email, push)
```

One primary still takes all 579 peak writes per second. Its data passes 1 TB after about 500 days, and that date tells me when sharding must be ready.

Stage 3 serves 100,000 tenants.

```text
            clients
               |
     DNS + regional load balancer (3 zones)
               |
     387 stateless app servers  <---- cached bucket map ---- control plane DB
        |               |
     cache         connection poolers
     cluster            |
        +-------+-------+------- ... -------+
     shard 1  shard 2  shard 3          shard 64
     (each: primary, synchronous standby, read replica)
        |
     outbox --> queue --> workers
```

**Deep dives:**

*1. Load balancing*

- **Layer:** A layer 7 balancer reads HTTP, so it ends TLS, routes by path and balances each request. A layer 4 balancer works on connections and is faster, but it cannot see requests. I use layer 7 here because the traffic is ordinary HTTP.
- **Algorithm:** Round robin works when requests cost the same. I prefer least outstanding requests, because slow servers then receive less work. When there are many balancer nodes, each node can pick two servers at random and use the less busy one. This avoids sending every node to the same server.
- **Health checks:** The readiness check asks whether this server can work. It must not fail just because the shared database is slow. If it did, every server would leave at once and a slowdown would become a full outage.
- **Draining:** During a deploy, a server stops taking new requests and finishes the current ones before it exits.
- **Slow start:** A new server gets a small share of traffic while its caches and connections warm up.
- **Retries:** The balancer retries only safe requests, and only once. A retry budget of about 10 percent of traffic stops retries from multiplying an overload.
- **Sessions:** I avoid sticky sessions. They make load uneven, and users lose state when a server dies.

*2. Horizontal scaling*

Stateless servers make this possible. Any server can handle any request, because state lives in the database, the cache or the signed token.

- **Autoscaling:** I scale on processor use and on requests in flight per server. Working hours are predictable, so I also add servers on a schedule before the morning peak.
- **Bigger machines first:** Moving the database to a larger machine is a good early step. It needs no code change, and it buys time.
- **Read path:** The app checks the cache first and then the database. The key includes the tenant, the project and the page. The entry has a short lifetime, and the outbox events also delete it after a write.
- **Cache stampede:** When a hot entry expires, one request reloads it and the others wait briefly for the result.
- **Own writes:** A write returns the project's new `change_seq`. The client sends that number on its next read. If the cache or the replica is behind it, the app reads from the primary.
- **Teammates:** An open project page keeps one server-sent events connection to a small pool of gateway servers. After a write, a worker reads the outbox event and sends the change with its `seq` to the gateways that hold connections for that project. The browser applies the change. It calls `/changes?after=<seq>` only when it reconnects or sees a gap in the numbers. This aims to meet the two-second target without frequent polling. The `/changes` call reads the outbox, so the outbox needs an index on `(tenant_id, project_id, seq)` and keeps its rows for one day. A browser that is further behind reloads the project. The request numbers above do not include this traffic. If all 10 users of each project have it open, the stage 3 peak is 11,574 x 9, or about 104,000 small messages per second. I would size the gateway pool from that number and from the count of open pages.
- **Slow work:** Email and push messages go through a queue. Workers may see an event twice, so they record the event ID and skip repeats.
- **Connection limit:** This limit is easy to miss. With 387 servers and a pool of 20 connections per shard, each database would face 7,740 connections. A pooler in front of each shard shares about 50 real connections among all the servers.

*3. Database sharding*

I shard only after I have added indexes, a cache, a larger machine and read replicas, and after I have archived old data. Replicas and caches help reads. They do not add write or storage capacity, and only sharding does that.

The shard key decides most of the outcome.

| Shard key | Benefit | Problem |
|---|---|---|
| `tenant_id` | Almost every query uses one shard, and transactions stay local | A very large tenant can fill a shard |
| `project_id` | Load spreads more evenly | Tenant-wide lists and permission checks touch many shards |
| `task_id` | The spread is the most even | Listing one project touches every shard |
| Creation date | Old data is easy to archive | All new writes hit the newest shard |

I choose `tenant_id`, because a request nearly always belongs to one tenant.

I also avoid `hash(tenant_id) % 64`. Growing to 65 shards would then move almost every tenant. I use a fixed set of buckets:

```text
bucket = hash(tenant_id) % 4096          assigned once, stored in tenants
shard  = bucket_map[bucket]              can change at any time
```

There are 64 buckets per shard, and each holds about 10.7 GB. Adding a shard moves only some buckets. App servers keep the map in memory, so a lookup adds no network trip. If the control plane is down, they keep using the last map they had.

*4. Moving a bucket without downtime*

1. Copy a snapshot of the bucket to the new shard.
2. Stream the later changes from the log until the delay is under a second.
3. Compare row counts and checksums.
4. Block writes to this bucket on the old shard, and let the last changes arrive.
5. Raise the epoch in `bucket_map` and point it to the new shard.
6. Allow writes on the new shard. Keep the old copy read-only for a few days, and then delete it.

Writes pause for about a second, and clients retry safely with their idempotency keys. Each shard stores the epoch of every bucket that it owns. It rejects a request with an old epoch, and the app server then reloads the map. This check stops a server with an old map from writing to the wrong shard.

After step 6, new writes exist only on the new shard. A rollback then needs a copy in the reverse direction, so I stream changes back to the old shard until I trust the move.

The first split, from one database to many, uses these same steps. I would first run the bucket map with all 4,096 buckets pointing to the one database. The routing code is then tested before any data moves.

**Trade-offs:**

- **Shared tables or one database per tenant:** Separate databases isolate tenants strongly, but 100,000 of them are hard to upgrade and watch. I share tables and offer a dedicated shard to very large or regulated tenants.
- **Own sharding or a distributed SQL database:** A distributed database splits and moves data by itself. It costs more per write and adds a new system to learn. I would choose it if the team is small and the budget allows it. I explain manual sharding here because the interviewer asked about it.
- **Synchronous or asynchronous standby:** A synchronous copy in another zone adds a few milliseconds to each write. I accept that cost, because an acknowledged write must survive the loss of a zone.
- **Cache or fresh data:** The cache removes about 80 percent of database reads. In return, a teammate may see data that is up to two seconds old.
- **Early or late sharding:** Early sharding slows every feature. Late sharding means a move under pressure. I start the work when the trend shows about six months left before the 1 TB cap.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| App server dies | Its current requests fail | Health checks remove it, and clients retry with the same key |
| Zone fails | One third of servers are lost | Two zones carry the load while autoscaling adds servers |
| Shard primary fails | 1 in 64 shards, or about 1.6 percent of tenants, cannot write | The synchronous standby takes over, and the old primary is fenced off |
| Cache cluster fails | Database reads rise fivefold | Limit database concurrency, drop low-priority reads and refill slowly |
| Control plane fails | Tenants cannot be moved or created | Servers keep the last map, and normal traffic continues |
| Queue is delayed | Emails arrive late | The outbox keeps the events, and task writes still succeed |
| Bad deploy | Errors rise everywhere | Release to a few servers first and roll back automatically |

I would watch these signals:

- **User view:** Track success rate and 99th percentile latency, split by endpoint, shard and tenant size. An average can hide one failing shard.
- **Capacity:** Track processor use, requests in flight, pool wait time, disk use and days left before each shard reaches 1 TB.
- **Balance:** Track the ratio of the busiest shard to the median shard, and the top 20 tenants by load.
- **Freshness:** Track replica delay, outbox age and cache hit rate.
- **Safety:** Alert on any request where the row's tenant differs from the token's tenant. The right count is zero.
- **Recovery:** Restore one shard from backup every month and record the time it takes.

The 99.95 percent target allows about 22 minutes of downtime in a 30-day month. Alerts should fire on how fast that budget is being used.

**Follow-ups:**

1. **How do you balance load across servers?** See deep dive 1. The short answer is a layer 7 balancer in three zones that uses least outstanding requests, with readiness checks and draining.
2. **How do you scale the service horizontally?** See deep dive 2. The short answer is to make servers stateless, add a cache and replicas for reads, and move slow work to a queue.
3. **How do you shard the database?** See deep dives 3 and 4. The short answer is to shard by tenant through 4,096 fixed buckets and a map to the physical shards.
4. **What if one client is far larger than the rest?** The largest tenant has 2.5 percent of the load. That is about 2,894 peak requests and 289 peak writes per second, and about 365 GB of new tasks per year. It gets a bucket of its own on a dedicated shard. That shard passes the 1 TB cap after about 2.7 years, so before then I split only this tenant by `project_id`. Its tenant-wide reports then come from a separate reporting copy.
5. **How do you move a client to another shard without downtime?** Deep dive 4 gives the steps. The epoch check is the part that keeps it safe. The write pause lasts about a second.
6. **How do you handle a query that needs many shards?** Few user requests need one. A user who belongs to three tenants is looked up in `memberships`, and the app asks at most three shards in parallel. Company-wide analytics read a warehouse that is fed from the outbox events. They never scan the live shards.
7. **What if the load balancer fails?** A managed balancer runs several nodes in several zones behind one name. DNS or a shared address moves traffic away from a bad node. If I ran my own, I would use at least two nodes and a floating address.
8. **How do you stop one client from slowing the others?** Each tenant has a token bucket limit and a cap on concurrent database queries. Workers take jobs from tenants in turn, so one large import cannot block the queue. Every query has a time limit.
9. **How would you run several regions?** Each tenant gets a home region that holds its primary shard. This keeps writes simple and helps with data location rules. A copy in a second region is asynchronous, so a regional disaster can lose the last few seconds of writes. I would say that loss aloud and agree on the limit. I would not accept writes in two regions for one tenant without a clear need.
10. **What would you build first with two engineers?** I would build stage 1: two app servers, a managed balancer, a managed database with a standby, and tested backups. I would put `tenant_id` in every key and add tests for tenant isolation. I would leave out the cache, the queue and the shards until the numbers ask for them.

**What a strong answer shows at each level:**

The report gives no level, so these bars are my own reading.

- **SDE I to SDE II:** The candidate builds a working single-client design first. They then add a balancer, stateless servers, a cache and shards in a sensible order. They explain round robin, health checks and why the shard key matters.
- **Senior:** The candidate ties each step to a number and says what breaks next. They choose a shard key by comparing queries, plan for a very large tenant, and explain an online move. They raise retries, connection limits and stale reads without a prompt.
- **Principal:** The candidate also questions whether sharding is needed at all. They compare building it with buying a distributed database, and they limit how many tenants one failure can reach. They plan the migration, the team's effort and the cost, and they say what they would postpone.

Common mistakes are these:

- The candidate never picks a product, so the talk stays abstract.
- The candidate shards at stage 1 with 58 requests per second.
- The candidate says that read replicas increase write capacity.
- The candidate uses `hash % N` and has no plan for adding a shard.

**A 45-minute plan:**

| Minutes | Topic |
|---|---|
| 0 to 6 | Product, meaning of client, growth numbers |
| 6 to 12 | Stage 0, API and data model |
| 12 to 20 | Stage 1 and load balancing |
| 20 to 28 | Stage 2, horizontal scaling and cache |
| 28 to 40 | Stage 3, shard key, bucket map and moving a tenant |
| 40 to 45 | Failures, monitoring and what to build first |
