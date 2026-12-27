# u080 answer: Role-based access control in a graph database

**Summary:** The graph stores users, roles and resources as nodes, and it stores memberships and grants as edges. A check is a bounded two-hop lookup that starts at the user. A stateless decision service caches each hop separately, and an ordered change stream invalidates exactly the entries that changed. Sensitive checks skip the cache. Migration moves reads first and write authority second, and the old store stays in sync until the rollback window closes.

**Clarify:**

I would ask these questions first, and I state the answer that I assume.

1. Does access come only through roles? Yes, and there are no direct user grants.
2. Are there deny rules or inherited roles? The base version has neither, and I leave room for both.
3. How fast must a revocation take effect? Ordinary checks may lag by 5 seconds, and sensitive checks may not lag.
4. What holds the data today? A relational database holds a user-role table and a role-permission table.
5. Can one user belong to two tenants? Each membership is a separate tenant-scoped user record.
6. Do we need reverse queries, such as "who can open this file"? Yes, for administrators, but not on the check path.

**Scale:**

| Item | Arithmetic | Result |
|---|---|---|
| Nodes | 10M users + 1M resources + 0.1M roles | 11.1M |
| Membership edges | 10M users x 5 roles | 50M |
| Grant edges | 100K roles x 200 grants | 20M |
| Node storage | 11.1M x 300 bytes | 3.3 GB |
| Edge storage with indexes | 70M x 200 bytes | 14 GB |
| One full copy | 3.3 + 14 | about 17 GB |
| Three copies | 17 x 3 | about 52 GB |
| Strict checks | 50K/s x 10% | 5K/s on the leaders |
| Ordinary checks | 50K/s x 90% | 45K/s |
| Ordinary misses at a 95% hit rate | 45K/s x 5% | 2,250/s on replicas |
| Decision servers | 50K/s / 5K/s each = 10, plus 50% spare | 15, with 5 per zone |

If one zone fails, 10 servers remain and each one carries 5K/s. The bytes per record, the hit rate and the 5K/s per server are planning guesses, and a load test must replace them.

The table leads to one conclusion. The data fits in the memory of one machine, so storage is not the hard part. The hard parts are the check rate, the tail latency and fast revocation.

**API:**

```text
Check(user_id, resource_id, action, consistency)
    consistency = BOUNDED | AT_LEAST(revision) | STRICT
    -> {allowed, revision, reason_code}
BatchCheck([{user_id, resource_id, action}], consistency) -> [{allowed, ...}]

AssignRole(user_id, role_id, request_id)                -> {revision}
UnassignRole(user_id, role_id, request_id)              -> {revision}
GrantAccess(role_id, resource_id, action, request_id)   -> {revision}
RevokeAccess(role_id, resource_id, action, request_id)  -> {revision}
DisableRole(role_id, request_id)                        -> {revision}

ListUserResources(user_id, action, page_token)          -> {items, next_page_token}
ListResourceUsers(resource_id, action, page_token)      -> {items, next_page_token}
Explain(user_id, resource_id, action)                   -> {granting_roles}
```

- **Tenant:** The service takes the tenant from the verified token and never from the request body.
- **Retries:** `request_id` makes each write safe to repeat.
- **Revision:** Each tenant has a counter that rises with every permission change. A write returns the new value, and a later check can demand data at least that new.
- **Admin rights:** A caller of the write API needs an admin permission, and the same check path decides it. An installation step creates the first admin.

**Data model:**

```text
(:Tenant   {id, revision})
(:User     {tenant_id, id, status})
(:Role     {tenant_id, id, name, status})
(:Resource {tenant_id, id, type, status})

(:User)-[:HAS_ROLE {created_at, created_by}]->(:Role)
(:Role)-[:GRANTS   {grant_key, action, created_at, created_by}]->(:Resource)

grant_key = tenant_id | role_id | resource_id | action
```

| Constraint or index | Purpose |
|---|---|
| Unique `(tenant_id, id)` on User, Role and Resource | It finds both ends of a check with one index lookup each. |
| Unique `grant_key` on GRANTS | It blocks duplicate grants and allows a direct lookup. |
| Index `(tenant_id, name)` on Role | It serves the admin screens. |

- **Why an action is an edge property:** A role usually has few actions per resource, and nothing else attaches to an action. A separate `Permission` node would add a hop to every check.
- **Why one edge per action:** Revoking `write` deletes one edge and leaves `read` alone. A list of actions on one edge would need a read, a change and a write.
- **When a grant becomes a node:** Some graph databases cannot enforce uniqueness on edges. There I use a `Grant` node with a unique `grant_key`. A grant node also helps when grants need approvals or conditions.
- **Tenant isolation:** Every write finds both ends with the same trusted `tenant_id`, so it cannot create an edge across tenants. A nightly query also searches for such edges and pages someone if it finds one.
- **Status field:** Disabling a popular role is one small write that takes effect at once. A background job then deletes its edges in batches.

A write runs as one transaction. It raises the tenant revision first, which locks the tenant record and puts that tenant's writes in order.

```cypher
MATCH (t:Tenant {id: $tenant})
SET t.revision = t.revision + 1
WITH t
MATCH (u:User {tenant_id: $tenant, id: $user})
MATCH (r:Role {tenant_id: $tenant, id: $role})
MERGE (u)-[h:HAS_ROLE]->(r)
  ON CREATE SET h.created_at = datetime(), h.created_by = $admin
RETURN t.revision AS revision
```

If the query returns no row, a user or role is missing, and the service rolls the transaction back. An audit record with the actor, the change and the revision goes into the same transaction.

**Architecture:**

```text
 product services
       |  Check
       v
+-------------------------+   miss, AT_LEAST    +------------------+
| decision service (x15)  |-------------------->| read replicas    |
| cache: user -> roles    |                     +------------------+
| cache: grant_key -> y/n |   STRICT                     ^ replication
| cache: status flags     |-------------------->+------------------+
+-------------------------+                     | graph leader     |
       ^                                        | (quorum writes)  |
       | ordered invalidations                  +------------------+
+-------------------------+    committed log       ^          |
| change stream           |<-----------------------|----------+
+-------------------------+                        |
       |                                           | writes
       v                                  +------------------+
 audit store, reverse-query index         | admin service    |<-- admins
                                          +------------------+
```

The check query on the store looks like this.

```cypher
MATCH (u:User {tenant_id: $tenant, id: $user, status: 'active'})
MATCH (x:Resource {tenant_id: $tenant, id: $resource, status: 'active'})
RETURN EXISTS {
  MATCH (u)-[:HAS_ROLE]->(r:Role {status: 'active'})
        -[:GRANTS {action: $action}]->(x)
} AS allowed
```

1. The service reads the tenant and the user from the verified token.
2. It finds the user and the resource by index. A missing record returns no row, and the service answers deny.
3. It walks from the user to at most 200 roles. For each role it asks whether the one matching grant exists.
4. It stops at the first grant that matches. It never builds the list of everything that the user can reach.

The direction matters. A user has about 5 roles, but a popular role can have millions of members and a popular resource can have thousands of grants. I would read the query plan and confirm that it expands from the user. If the planner expands a large role, I split the check into two queries: fetch the role ids, then look up the exact `grant_key` values.

**Deep dives:**

**1. What to cache:** The simple choice caches the final decision for a user, resource and action. One grant change on a role with 1 million members can then make decisions for 1 million users wrong. I cache the two hops separately:

- `user -> {status, role ids}` changes only when that user changes.
- `grant_key -> yes or no` changes only when that grant changes.
- `role -> status` and `resource -> status` change only when that object changes.

Each permission change now invalidates one entry. A check costs one user lookup, one resource lookup and a few in-memory lookups for each role. All user entries need about 2 GB at 200 bytes each, and all 20 million grant entries need about 1.2 GB at 60 bytes each. A server can therefore hold most of the working set. The "no" entries have no natural limit, because most pairs of role and resource have no grant. They share a fixed memory budget, and the least recently used entries leave first.

The 95% hit rate in the scale table counts whole checks. One check reads several entries, so each kind of entry needs a higher hit rate than that.

**2. How ordinary checks stay within 5 seconds:** A time-to-live limits staleness, but it also discards good entries. I use the change stream for speed and a heartbeat for proof.

- The stream follows the commit order of the database log. If the product has no such feed, I write an outbox record in the same transaction and number the records with one counter per partition. Plain auto-increment ids are unsafe, because a lower id can commit after a higher one.
- The leader commits a heartbeat record every second. When a server has processed a heartbeat, it has also processed every change before it.
- If the newest heartbeat is more than 4 seconds old, the server stops trusting its cache. The remaining second covers clock error and requests in progress.

**3. The race when filling the cache:** A server can read an old value from a slow replica, receive the invalidation, and then store the old value. No later event would remove it. The fix has three steps.

- The fill reads the tenant revision first and the data second, on the same replica. The data is then at least as new as the revision says.
- The server compares that revision with the newest revision that it has applied from the stream.
- If the fill is older, the server drops it and reads from the leader. The comparison and the insert happen under the same lock that applies stream events.

**4. Strict checks:** A strict check runs the whole query on the leader. The promise is that a check that begins after a revoke call returns will see the revoke. An isolated old leader could still answer reads for a short time in some products. I would confirm that the product offers linearizable leader reads through a lease or a quorum. If it does not, the strict path needs a quorum operation.

**5. Changes that depend on each other:** Suppose an admin removes Bob from a role and then grants that role a secret document. A server that mixes an old membership with the new grant would let Bob in, although no moment in history allowed it. The caller passes the revision from the second write as `AT_LEAST(revision)`. A server that has applied that revision has also applied the removal. Google's Zanzibar system uses the same idea with its consistency tokens.

**6. Migration:** The old database stays the authority until step 6.

| Step | Work | Gate to continue | Way back |
|---|---|---|---|
| 1. Map | Write down exactly what each old rule means. List rules that the new model cannot express. | No unmapped rule remains. | Nothing has changed. |
| 2. Copy | Take a consistent snapshot tied to log position P. Load it in batches with repeatable upserts. | Counts match the snapshot. | Delete the graph. |
| 3. Catch up | Replay changes after P in order for each tenant. Skip any change older than the stored version. Keep delete markers, so an old insert cannot bring back a revoked grant. | Lag stays under 1 second. | Delete the graph. |
| 4. Compare | Compare edge sets by tenant with checksums. Run shadow checks on live traffic, while the old answer decides. | No unexplained mismatch for 7 days. | Turn shadowing off. |
| 5. Move reads | Shift ordinary checks by tenant: 1%, 10%, 50%, 100%. Strict checks stay on the old database. | Latency and mismatch targets hold. | Flip the tenant flag back. |
| 6. Move writes | For one tenant, pause writes for a few seconds, drain the stream, compare, and raise an authority number. Each write path rejects an old number. Strict checks move to the graph leader in the same step. A reverse stream now feeds the old store. | The reverse stream is healthy. | Run the same step in the other direction. |
| 7. Retire | Stop the reverse stream after 30 days and archive the old tables. | A rollback drill passed earlier. | Restore from the archive. |

- **Load time:** 70M edges at an assumed 50K edges per second take 1,400 seconds, or about 23 minutes.
- **Two types of mismatch:** A false allow is a security incident, so one case stops the rollout. A false deny breaks a user's work, so it blocks the next step.
- **Lag is not a bug:** The shadow check records the log position of both answers. It compares again after the graph catches up, and it reports only mismatches that remain.
- **Strength of the evidence:** A 1% sample of 50K/s gives 500 comparisons per second, or 43.2M per day at a constant peak rate. If a sample of 43.2M shows no false allow, the 95% upper limit on the rate is about 3 / 43.2M, or 7 in 100 million. This assumes independent samples, and live traffic repeats itself. The full edge comparison is therefore still necessary.
- **Strict checks move last:** Until step 6, the graph is a copy that lags the old database by up to a second. Even the graph leader could miss a revoke that the old database has just accepted. Strict checks must therefore run wherever the write authority is.
- **Heartbeats during step 5:** The old database still accepts the writes, so the heartbeat records must start there and pass through the replay. A heartbeat from the graph leader would hide the copy lag, and the 5-second limit would no longer hold.
- **No uncoordinated double writes:** An application that writes to both stores can fail between the two writes. One authority and an ordered log avoid that problem.
- **Rollback safety:** Going back to a store that missed a revocation would restore access that someone removed. Rollback is allowed only when the old store has reached the current log position.

**7. Growth:** I partition by tenant, because no check crosses tenants. Small tenants share a partition, and a tenant map lets me move one. Partitions also limit the damage of a failure and spread strict checks over several leaders. For a very large tenant, I hash users and their membership edges across shards, and I copy that tenant's roles, resources and grants to every shard. All 20M grants need about 4 GB, and the role and resource nodes add about 0.3 GB. The copies are affordable, and every check stays on one shard. The cost is that a grant, role or resource change must reach every shard before a strict revoke can return.

**Trade-offs:**

| Decision | Choice | What I give up |
|---|---|---|
| Graph or relational store | Graph, because the prompt asks for it | For two fixed hops, two indexed tables work as well. The graph pays off with inheritance, groups, folder trees and "why does she have access" questions. |
| Cached hops or cached decisions | Hops | Each check does a few more memory lookups. |
| Strict or bounded checks | The caller chooses, and sensitive actions default to strict | Two paths need tests, and strict checks load the leaders. |
| Fail closed or fail open | Closed | An authorization outage becomes a product outage. |
| Precomputed user-to-resource pairs | No | Lookups would be faster, but one role change could rewrite millions of pairs. 10M users x 5 roles x 200 grants is up to 10 billion pairs. |
| One writer per tenant | Yes | One tenant's writes are serial. If a write holds the lock for 5 ms, the limit is about 200 per second. |

The central trade-off is flexible traversal against predictable latency and immediate revocation. The cached hops give the latency, and the strict path gives the revocation.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The change stream stalls | Caches could go stale. | Heartbeats age out after 4 seconds, and servers read from the leader or from a replica with proven low lag. Load limits protect the store. |
| The leader fails | Strict checks and writes stop, and heartbeats stop too. | A quorum elects a new leader. Strict checks deny in the meantime. Ordinary checks also deny once the last heartbeat is too old, because no server can prove freshness. A tenant may allow a longer limit for low-risk reads, and the system logs each use. |
| A replica lags | Fills are old. | The revision comparison rejects them. |
| Many servers restart together | Cold caches send up to 50K/s to the store. | Restart in small groups, preload hot entries, merge identical reads and shed load. |
| A role has millions of members | A bulk delete holds locks for a long time. | Disable the role first, and delete its edges in batches. |
| Someone deletes grants by mistake | Many users lose access. | Limit the size of one change, require a second approval above it, and replay the audit log to restore. |

- **Availability target:** 99.99% allows about 4.3 minutes of failure in a 30-day month.
- **Correctness signals:** I track shadow false allows, cross-tenant edges, and a probe that revokes a test grant and measures the time until deny.
- **Freshness signals:** I track heartbeat age, replication lag and rejected fills.
- **Traffic signals:** I track p50, p99 and p99.9 latency by path, hit rate, deny rate by tenant, and roles visited per check.
- **Pages:** Any confirmed false allow pages someone immediately. A sudden jump in the deny rate also pages, because it often means a bad change.

**Follow-ups:**

- **Role inheritance:** Add `(:Role)-[:INHERITS]->(:Role)`, and reject a write that would create a cycle. Limit the depth to 5. Cache the expanded role set for each role. A change to a parent role then invalidates every role below it.
- **Deny rules:** Store `effect` on the grant, and let deny win. The check can no longer stop at the first allow, so it looks for a matching deny first and then for an allow. Both lookups stay bounded by the number of roles.
- **Folders and groups:** Add `(:Resource)-[:CHILD_OF]->(:Resource)` and `(:User)-[:MEMBER_OF]->(:Group)`. These changes make the graph model clearly better than fixed table joins.
- **Temporary access:** Put `expires_at` on `HAS_ROLE`, and compare it with the server clock at check time. A cached entry keeps the expiry time, so no event is needed.
- **List everything a user can reach:** Run a paginated query on a replica or on an index built from the change stream. Check each item again before opening it, because the list can be old.
- **Access at a past time:** Replay the audit log up to a revision, or keep start and end revisions on each edge in a separate store.
- **Ten times the traffic:** 500K checks per second needs about 150 decision servers under the same guess. Strict checks reach 50K/s, so I add partitions and review which actions truly need strict mode.
- **Several regions:** Each tenant has a home region for writes and strict checks. Other regions serve bounded checks from local copies, and strict checks there pay the cross-region delay.

**What a strong answer shows at each level:**

The report has no level tag, so these bars are coaching judgment.

- **SDE II:** The candidate draws the nodes and edges, adds unique tenant-scoped keys, and writes the two-hop check. The candidate denies by default and describes a copy, compare and switch migration.
- **Senior (L5):** The candidate also does the arithmetic and sees that the data is small. The answer covers cache invalidation, large roles, shadow checks, ordered replay and a rollback that keeps revocations. The candidate separates bounded staleness from immediate revocation without a prompt.
- **Staff (L6):** The candidate also questions whether a graph is needed for two hops. The answer handles the cache-fill race, dependent changes and the switch of write authority. The candidate sets rollout gates and names who owns a false allow.
