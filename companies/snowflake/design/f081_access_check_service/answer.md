# f081 answer: ACL authorization service for another service

**Summary:** The service stores ACL entries, group memberships and the resource tree in a sharded SQL store. A stateless check tier caches the raw facts and computes each decision in memory. Each check server polls the change log of every shard, so it can prove how old its cache is. Sensitive checks skip the cache and read the shard leader. Each caller has its own quota, and a missing answer always means deny.

**Plan for the 60 minutes:** Spend 6 minutes on scope, 6 on arithmetic, 8 on the API and data model, 10 on the diagram and check path, 20 on the deep dives and 10 on failures and questions.

## **Clarify:**

I would ask these questions first. Each default is my own assumption.

| Question | Default |
|---|---|
| Are there groups, or only direct entries? | Groups exist, and they do not nest at first |
| Do resources form a tree that passes rights down? | Yes, with at most five levels |
| Are there deny rules? | Yes, and any matching deny wins |
| How soon must a revoked right stop working? | Within 5 seconds, or at once for strict checks |
| Who changes the ACLs? | The calling service, on behalf of its administrators |
| Does one check ever cross customer accounts? | No |
| Do we prove who the user is? | No, an identity system has already done that |
| What should happen if we cannot answer? | The caller denies |

**Priorities:** A wrong allow exposes data, so correctness comes first. Availability comes second, because each request of the caller waits for us. Latency comes third, and administrative screens come last.

**Two roles:** The calling service is the enforcement point, because it blocks or performs the action. Our service is the decision point. We can return deny, but only the caller can stop the action.

## **Scale:**

All inputs are assumptions, and I would offer to change them.

**Storage:**

```text
ACL entries     300M x 150 bytes x 2 (row + index by principal)      =  90 GB
Memberships     20M users x 10 groups = 200M
                200M x 100 bytes x 2 (row + index by group)          =  40 GB
Resources       100M x 100 bytes                                     =  10 GB
One full copy                                                        = 140 GB
Three replicas                                                       = 420 GB
```

The saved request rows and the change log come on top. At a constant peak, 500 changes per second x 86,400 seconds is about 43 million request rows per day. At 200 bytes each, they add about 9 GB per copy. Old log rows move to the audit archive.

**Reads:** A check needs one group list plus the entries of each resource on the path to the root. With four levels on average, that makes five lookups.

```text
All lookups     100,000 checks/s x 5                                 = 500,000/s
Strict          100,000 x 5% x 5 lookups, always on leaders          =  25,000/s
Ordinary        100,000 x 95% x 5                                    = 475,000/s
  at a 98% hit rate per lookup, misses go to followers               =   9,500/s
```

**Shards:** I assume that one node serves 10,000 of these lookups per second. The strict checks alone then need three leaders. I start with eight shards, so each leader gets about 3,125 strict lookups per second. That leaves room for writes, hot accounts and growth.

**Check servers:** I assume 5,000 checks per second per server. The peak needs 20 servers. I run 30, with 10 in each zone, so 20 remain after one zone fails.

**Writes:** 500 changes per second over eight shards is about 63 per second per shard.

A load test must replace the per-node figures and the hit rate.

**What the numbers say:** The data is small, and there are 200 checks for each change. Caching ordinary checks is easy. The 5% of strict checks cause more database reads than the other 95%, so I would control who may ask for them.

## **API:**

```text
Check(account, subject, resource, action, consistency)
    consistency = BOUNDED | AT_LEAST(token) | STRICT
    -> OK {decision: ALLOW | DENY, token}

BatchCheck(account, subject, [{resource, action}], consistency)      at most 100 pairs
    -> OK {[{decision}], token}

PutEntry(account, resource, principal, action, effect, expires_at?, request_id) -> {token}
DeleteEntry(account, resource, principal, action, request_id)                   -> {token}
AddMember / RemoveMember(account, group, user, request_id)                      -> {token}
CreateResource / MoveResource / DeleteResource(account, resource, ..., request_id) -> {token}

ListEntries(account, resource, cursor)          -> who has access, for administrators
Explain(account, subject, resource, action)     -> the entries that decided the result
```

- **Errors are not decisions:** `UNAVAILABLE` and `RESOURCE_EXHAUSTED` are separate from `DENY`. The caller blocks the action in all three cases, but it shows a different message and raises a different alert.
- **Caller identity:** The calling service proves itself with mutual TLS. We read the namespace from its certificate and never from the request body. One client therefore cannot query the rules of another.
- **Subject identity:** The caller tells us who the user is, and we trust it inside its own namespace. For higher safety, it can forward the signed user token, and we check that the token matches the subject.
- **Token:** Every change returns an opaque token that holds the shard revision. A later check can demand data at least that new.
- **Retries:** `request_id` makes each write safe to repeat. We save it in the same transaction as the change and keep it for 24 hours.
- **Write rights:** Only the client service that owns a namespace may change it. It must first check that its administrator holds the `manage` action on that resource.
- **Deny reasons:** `Check` does not explain a deny, because the reason can leak the existence of a resource. `Explain` needs an administrator right.

## **Data model:**

I would use a SQL store with quorum replication and transactions inside a shard. The namespace is part of every `account_id` below.

```text
resources      PK (account_id, resource_id)
               parent_id, status

acl_entries    PK (account_id, resource_id, action, principal)
               effect (allow | deny), expires_at, created_by
               INDEX (account_id, principal, resource_id)

group_members  PK (account_id, user_id, group_id)
               INDEX (account_id, group_id, user_id)

shard_state    PK (shard_id)      revision

changes        PK (shard_id, revision, item_no)
               account_id, changed_key, old_value, new_value, actor, at

requests       PK (account_id, request_id)      result, expires_at
```

- **One row per principal and action:** Effect is not in the key, so one principal cannot have both an allow and a deny for the same action on the same resource. A second put replaces the first.
- **Principal:** This is a string such as `user:ana` or `group:analysts`.
- **Placement:** All rows of an account live on one shard. A check then needs one shard, and a strict check can read one snapshot. A small table maps each account to its shard.

**Write transaction:**

```text
BEGIN
  if (account_id, request_id) exists in requests: return the saved result
  UPDATE shard_state SET revision = revision + 1 RETURNING revision     -- row lock
  validate: the parent exists, a move makes no cycle, and the whole moved
            subtree still fits in 5 levels
  apply the change
  INSERT the change rows with this revision
  INSERT the request row with this revision as its result
COMMIT
```

The lock on `shard_state` puts the commits of a shard in revision order. A plain auto-increment ID cannot promise this, because a lower ID can commit after a higher one. A poller would then skip a change forever. The lock also stops two concurrent moves from forming a cycle together.

**Cost of the lock:** If a transaction holds it for 5 ms, a shard can commit about 200 transactions per second. The expected 63 use about a third of that. A directory sync must therefore put up to 500 membership changes into one transaction.

## **Architecture:**

```text
  +----------------------------+
  | Calling service            |  enforces the decision
  |   SDK: 1 s decision cache, |
  |   deadline, one retry      |
  +-------------+--------------+
                | Check (mTLS)                        admin changes
                v                                          |
  +----------------------------+                           v
  | Load balancer              |                 +-------------------+
  |  account -> 6 of 30 servers|                 | Write service     |
  +-------------+--------------+                 +---------+---------+
                v                                          |
  +----------------------------+                           |
  | Check servers (30, 3 zones)|                           |
  |  quota -> cache -> evaluate|                           |
  +---+-----------+--------+---+                           |
      | misses    | strict | poll changes, every 500 ms    |
      v           v        v                               v
  +-----------+  +--------------------------------------------+
  | Followers |<-| Shard leaders (8)                          |
  +-----------+  |  resources, acl_entries, group_members,    |
                 |  changes                                   |
                 +---------------------+----------------------+
                                       | change log
                                       v
                          audit archive, reverse index
```

**Check path:**

1. The SDK looks for a decision that is less than one second old. Strict and `AT_LEAST` checks skip this step.
2. The load balancer sends the request to one of six servers for that account. The same accounts then meet a warm cache. Very large accounts get more servers.
3. The server applies the caller's quota and confirms that its cache for this shard is fresh enough.
4. It loads the user's groups and the chain of resources, mostly from memory.
5. It evaluates the rules and returns the decision with a token.

**Evaluation:**

```python
def decide(user, groups, chain, action, now):
    """chain holds the ACL of the resource and of each ancestor.
    Each ACL maps (action, principal) to (effect, expires_at or None)."""
    if not chain:                       # unknown or deleted resource
        return "DENY"
    principals = [f"user:{user}"] + [f"group:{g}" for g in groups]
    allowed = False
    for acl in chain:
        for principal in principals:
            entry = acl.get((action, principal))
            if entry is None:
                continue
            effect, expires_at = entry
            if expires_at is not None and expires_at <= now:
                continue
            if effect == "deny":
                return "DENY"           # any deny wins, so stop here
            allowed = True              # keep looking for a deny
    return "ALLOW" if allowed else "DENY"
```

An allow cannot end the loop early, because a deny may still exist higher in the tree. The average cost is 4 levels x 11 principals, which is 44 hash lookups. The worst case is 5 x 501, or 2,505 lookups.

## **Deep dives:**

**1. What to cache**

Suppose we cached only final decisions on the server. Removing one entry from `db:sales` could then change millions of decisions for the tables below it, and we could not find them all. I cache the facts:

| Cached item | Removed when |
|---|---|
| user -> list of groups | that user's membership changes |
| resource -> parent, status and entries | that resource changes |

One change now removes one item, or a few items when a transaction holds several changes. An unknown resource is cached as "missing" for the same reason, and its creation removes that item. Missing items get a small separate memory budget, so a caller that invents names cannot push out useful data.

The SDK does cache final decisions, but only for one second. That is short enough to need no invalidation.

**2. How a server proves that its cache is fresh**

A lifetime of 5 seconds on each item would be simple. It would also discard good items all the time. Polling the change log is better here:

- Every 500 ms, each server asks each shard leader for the changes after the last revision it applied.
- It removes the changed items in order, and then it records the time at which it **sent** that poll.
- An empty reply is also useful. It proves that the server has every change that committed before the poll was sent.
- This proof holds only if the reply comes from the real leader. The leader must therefore hold a valid lease or ask a quorum before it answers a poll. An old leader that lost contact could otherwise send empty replies and hide a revoke.
- The age of the cache is the time since the last successful poll was sent. One server measures both times on its own clock, so clock differences do not matter.

The load is small: 30 servers x 8 shards x 2 polls = 480 indexed queries per second.

```text
Freshness budget for an ordinary check
  server refuses to use a cache older than          3 s
  SDK keeps a decision for at most                  1 s
  spare, for slow requests in flight                1 s
  total                                             5 s
```

**3. The race during a cache fill, with locks**

A server can read an old value from a slow follower, then apply the change that removes the item, and then store the old value. No later change would remove it, so a revoked user could keep access for a long time.

A second problem is a stampede. When a popular item is removed, thousands of requests miss together. One lock protects against both problems, and no thread holds it during a database call.

```python
import threading

class Flight:
    """One database read that several requests can share."""
    def __init__(self, min_revision):
        self.min_revision = min_revision
        self.done = threading.Event()
        self.value = None
        self.error = None

class ShardCache:
    def __init__(self, store):
        self.store = store
        self.lock = threading.Lock()
        self.items = {}
        self.flights = {}
        self.applied = 0                # last revision applied from the log

    def get(self, key, timeout=0.02):
        with self.lock:
            if key in self.items:
                return self.items[key]
            flight = self.flights.get(key)
            owner = flight is None
            if owner:
                flight = Flight(self.applied)
                self.flights[key] = flight
        # The lock is free here, so other keys are not blocked.
        if owner:
            self._fill(key, flight)
        elif not flight.done.wait(timeout):
            raise TimeoutError(key)     # the caller treats this as no answer
        if flight.error is not None:
            raise flight.error
        return flight.value

    def _fill(self, key, flight):
        error = TimeoutError(key)
        try:
            for source in ("follower", "leader", "leader"):
                # The value and its revision come from one snapshot.
                value, revision = self.store.read(key, source)
                with self.lock:
                    if revision >= flight.min_revision:
                        self.items[key] = value
                        flight.value = value
                        # Same lock hold as the store, so nobody joins late.
                        del self.flights[key]
                        error = None
                        break
        except Exception as exc:
            error = exc
        finally:
            if error is not None:
                with self.lock:
                    flight.error = error
                    del self.flights[key]
            flight.done.set()

    def apply(self, revision, changed_keys):
        """Called by the poller, in revision order."""
        with self.lock:
            for key in changed_keys:
                self.items.pop(key, None)
                if key in self.flights:
                    self.flights[key].min_revision = revision
            self.applied = revision
```

- **Why it is correct:** The read must include every change that was applied before the fill began. If the same key changes during the fill, `apply` raises the bar. A change that has not been applied yet will remove the item later.
- **Why the flight ends in the same lock hold:** Suppose the code stored the value, released the lock, and removed the flight later. A change could be applied in that gap, and a new request could then join the finished flight and get the old value.
- **Why other changes do not matter:** Only a change to this key raises the bar. A busy shard therefore does not cause endless repeats.
- **Lock contention:** The lock covers a few dictionary operations. If a profile shows waiting, I split the cache of a shard into 64 parts by key hash. For each change, the poller visits every part, and under that part's lock it removes the changed items and raises that part's `applied` together. Only after all parts are done does it record the new cache age and the shard revision that `AT_LEAST` checks use.
- **Real limits:** The database driver has its own timeout, and the cache removes the least recently used items when memory is full.

**4. Strict checks and dependent changes**

A strict check runs all five lookups in one snapshot on the shard leader. The leader must hold a valid lease or ask a quorum. Otherwise, an old leader that lost contact could still answer. The promise is precise: if a revoke has returned, every strict check that starts afterwards sees it.

Ordinary checks have a subtler problem. An administrator removes Ben from a group and then adds a secret table to the folder that the group can read. A server that knows about the table but not about the removal would let Ben in. The calling service can prevent this:

1. After it saves protected content, it asks us for the current token and stores that token with the content.
2. Each later check on that content passes `AT_LEAST(token)`.
3. A server that has not applied that revision polls at once, or it reads the leader.

Google's published Zanzibar design uses the same idea.

**5. Throttling and overload**

| Layer | Rule |
|---|---|
| Per calling service | A token bucket with an agreed rate. The first client gets 120,000 checks per second, which is 20% above its peak. |
| Strict checks | A separate bucket of 6,000 per second, because these reach the leaders. |
| Per account | No account may use more than 25% of its caller's rate without an agreed exception. |
| Per server | A limit on requests in progress. Above it, the server refuses work at once and keeps no long queue. |
| Store reads | A limit on concurrent reads per shard, so a cold cache cannot flood a leader. |

- **Sharing a rate over many servers:** A shared counter would add a network call to each check. Each server holds a local bucket and gets a share of the rate, based on its use in the last few seconds. The total can go over the limit for a short time, and I accept that.
- **What gets dropped first:** Administrative lists go first, then batch checks, and single checks go last.
- **A refused check blocks a user:** The caller must deny when it is over quota. A quota that is too tight therefore looks like an outage. We alert the client team at 80% of its rate.
- **Retries:** The SDK allows one retry on a server in another zone, within a total deadline of 50 ms. Retries may add at most 10% to its traffic, so they cannot make an overload much worse.
- **Batching:** A page with 100 items sends one `BatchCheck`. The server loads the user's groups once and reuses shared ancestors. A batch counts as 100 checks in the quota.

**6. Sharding and hot spots**

- **Placement by account:** This keeps each check and each write on one shard. The cost is uneven load. I move an account by copying it, following the change log, pausing its writes for a moment and switching the map. The target shard first raises its revision above that of the source, so old tokens stay valid.
- **An account too large for one shard:** I split its resources by the top of each tree, so a chain stays together. Its memberships are copied to each of its shards. A membership change must then reach all of them before the call returns.
- **A hot resource:** The caches absorb the reads. A root such as `db:sales` sits in memory on each server of that account.
- **A hot item that is removed:** The shared read above turns thousands of misses into one read per server.

## **Trade-offs:**

| Decision | Choice | Alternative | When the alternative wins |
|---|---|---|---|
| Where the decision runs | A central service with a thin SDK | A sidecar that holds all rules locally | Each caller has small rule sets and needs answers in under 1 ms |
| What to cache | Facts on the server, decisions for 1 s in the SDK | Final decisions on the server | Rules almost never change |
| How to invalidate | Poll the change log | A message broker that pushes changes | There are hundreds of servers, or many other consumers |
| Freshness | Bounded by default, strict on request | Strict for everything | Traffic is low. Here it would need 500,000 leader lookups per second |
| No answer | Deny | Allow | The action is harmless. The owner of the data must choose this |
| Deny rules | Supported | Allow only | Nobody needs exceptions. Checks can then stop at the first match |
| Store | Sharded SQL | A key-value store | Traffic outgrows SQL, and we can build the change order ourselves |

**The central trade-off:** Caching gives speed and makes revocation slower. I do not hide this inside a cache lifetime. The caller sees it in the API and chooses for each action.

**Failing closed:** A failure on our side blocks the calling service. I accept that for private data. It is also the reason for three zones, few dependencies and a cache that keeps working during short database problems.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A check server dies | A few requests time out | The SDK retries in another zone, and the balancer removes the server |
| One zone is lost | 20 servers carry the peak | Each one runs at its planned 5,000 checks per second |
| A shard leader fails | Strict checks and changes stop for that shard. Ordinary checks continue for up to 3 seconds | A quorum elects a new leader. If that takes longer than 3 seconds, checks for those accounts return `UNAVAILABLE` |
| Polls fail while the leader is healthy | Caches reach their age limit | Servers use the leader and followers with proven low lag, up to the store limit. The rest is refused, and the team is paged |
| Many servers restart together | Cold caches would send up to 475,000 lookups per second to the store | Restart one or two at a time, load the hottest items first, and enforce the store limit |
| A bad change removes a large group's access | Many users are denied | Limit the size of one change, ask for a second approval above it, and reverse it from the change log |
| A faulty release allows too much | Private data is exposed | Compare decisions of old and new code on live traffic, release to 1% first, and roll back on any unexplained allow |

**An optional grace period:** A client may accept a longer cache age, such as 60 seconds, for low-risk reads during a leader failure. It must opt in for each action, and we record each use. The risk is limited, because a shard without a leader accepts no new revokes. Revokes that committed just before the failure are the ones that could be missed.

**What I measure:**

- latency at p50, p99 and p99.9 for ordinary and strict checks
- the share of checks that got no answer. The target of 99.99% allows about 4.3 minutes per month
- cache age per shard, hit rate per item type, and fills that were rejected as too old
- quota use and refused calls for each caller
- time spent waiting for the cache lock and for the `shard_state` row
- the deny rate for each caller, because a sudden jump often means a bad change

**Synthetic revoke test:** Every minute, a test user loses access, and the probe measures the time until deny. A result above 5 seconds pages the team.

**Audit:** Every permission change is kept with its actor, old value and new value. I log all denies and 1% of allows. Logging every check would write 100,000 x 200 bytes = 20 MB per second, or about 1.7 TB per day at a constant peak. I would do that only for resources that need it by law.

## **Follow-ups:**

**1. Groups inside groups**

I add group-to-group membership and reject any change that makes a cycle. The cached item becomes user -> all groups, both direct and indirect. A change to a parent group can now affect many users, so I would not remove every user item. I cache group -> parent groups as its own item and expand it during the check. I cap the depth at five. If one user reaches thousands of groups, a background job precomputes the flattened list.

**2. Role-based access control**

Rights go to roles, and users receive roles. A role behaves like a group in this model, and a role hierarchy behaves like nested groups. Snowflake's own product grants privileges on objects to roles, and roles can be granted to other roles. To follow it closely, I would also check that the user holds the usage privilege on the parent database and schema. That rule means "all of these must match", so it needs a small change in `decide`.

**3. List everything that a user can read**

I would not run this on the check path. The index by principal finds the entries for the user and each group. A worker expands them down the tree into a separate reverse index, fed by the change log. That index can be a few seconds old, so the caller runs `BatchCheck` on each page before it shows the results.

**4. A hot resource or a hot account**

Memory caches serve a hot resource, and one shared read refills it. A hot account first gets more check servers. If its strict checks load the leader, it moves to its own shard. The account limit protects everyone else in the meantime.

**5. The service is down**

The SDK retries once and then reports that there is no decision. The caller blocks the action and shows a temporary error. For a few low-risk reads, the client may opt in to the grace period. I would never let the SDK allow an action by default. An attacker could then gain access by overloading us.

**6. A signed token or a library**

A token that lists permissions needs no network call. It grows with the number of resources, and it stays valid until it expires. It suits a few coarse rights and a short life. A library that reads the database directly avoids one hop. Each client then needs database access, and a bug fix needs every client to deploy. I prefer the service, with the SDK kept thin.

**7. Conditions**

The entry already holds an expiry time, and `decide` compares it with the current time on each check. A network range needs the caller to send the client address as context. I would support a short list of condition types and avoid a general language at first. The SDK must not cache a decision past its expiry, and it must include the context in its cache key.

**8. Several regions**

Each account gets a home region for its writes and strict checks. Other regions keep followers and check servers, and these poll the home region. If a poll takes 150 ms across regions, ordinary checks still meet the 5-second limit. A strict check from a remote region pays the full round trip. If the link to the home region fails, remote caches reach their age limit in 3 seconds. The product team must then choose between denial and a longer agreed limit.

**9. Ten times the traffic**

One million checks per second needs about 300 servers under the same assumption. Direct polling would grow to 300 x 8 x 2 = 4,800 queries per second. I would put a few relay servers between the leaders and the check servers. A relay must pass on the send time of its own poll, so that the cache age stays honest. Strict checks would cause 250,000 lookups per second. I would use at least 50 shards, for 5,000 each, and review which actions truly need them.

**10. Move a live service onto this one**

1. List the old rules, and write down each one that our model cannot express.
2. Copy the rules from a snapshot, and then follow the changes.
3. Run both systems on live requests, while the old one still decides.
4. Study each difference. A new allow that the old system denied is a security problem, and it stops the rollout.
5. Switch account by account, with a flag that can go back.

A rollback is safe only while the old store still receives every change. Otherwise, going back could restore a right that someone removed.

**11. A first version with a small team**

I would build one PostgreSQL primary with standbys, three stateless servers and the same API. At about 1,000 checks per second, every check can read the primary, and no cache is needed. The API keeps the consistency choice from the first day. We can then add caching without changing any caller.

## **What a strong answer shows at each level:**

The report has no level tag, so these bars are coaching judgment.

- **Mid-level:** The candidate asks about groups, the tree and deny rules. The answer has a clear entry table, a correct evaluation order and default deny. It adds a cache with a stated lifetime and a limit for each caller.
- **Senior:** The candidate also does the arithmetic and finds that strict checks dominate the store. The answer states an exact freshness promise, caches facts for precise invalidation, and explains the cache-fill race. The candidate writes the lock pseudocode without holding a lock during a database call.
- **Above senior:** The candidate also puts the freshness choice in the API and handles dependent changes. The answer covers a caller that fails closed, quotas that can cause an outage, moving accounts between shards, and a safe migration. The candidate explains which parts version one can leave out.

**Common mistakes:**

- The design has a decision cache but no answer for a removed group member.
- The evaluation stops at the first allow and misses a deny higher in the tree.
- The answer treats a timeout as an allow to keep the product running.
- The design trusts a namespace or an account from the request body without checking the caller.
- The candidate draws a rate limiter in front and never says what the caller does when it is refused.
