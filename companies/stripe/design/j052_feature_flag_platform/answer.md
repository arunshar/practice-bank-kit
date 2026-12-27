# j052: Design a feature flag system, design answer

The source gives only a rate per cluster. Every other traffic number here is an assumption for practice, so say yours aloud and confirm them with the interviewer.

**Main idea:** Put evaluation in a library inside each application process. A control plane compiles the rules into an immutable snapshot in object storage. Each process pulls the snapshot in the background and evaluates it from memory. A small streaming channel carries emergency kills.

**Clarify:**

| Question | Choice here |
|---|---|
| Who checks flags? | Trusted backend services check them. Browsers and phones come later. |
| What is the rollout unit? | The flag owner picks it. The default is the merchant account. |
| How fresh must rules be? | Ordinary changes arrive within 10 seconds, and kills arrive within 1 second on connected servers. |
| What happens when the platform is down? | Requests keep working on the last good rules. |
| Do we run experiments too? | The core supports variants and exposure events. The analysis is a separate system. |

I would name the four classes of flag early, because each class needs something different:

| Class | Example | Lifetime | Main need |
|---|---|---|---|
| Release | Open the new checkout to 10% | Weeks | A delay of seconds is fine. |
| Experiment | Compare two button texts | Weeks | Each user stays in one bucket. |
| Ops | Turn off a costly report | Long | The kill arrives in under one second. |
| Permission | Give a beta feature to chosen merchants | Long | Targeting is exact, and access is audited. |

A permission flag controls what a merchant sees. It does not replace a real authorization check on money or data.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Evaluations | 50 clusters x 50,000/s | 2.5M/s |
| CPU for evaluation | 2.5M/s x 2 µs | 5 cores for the whole fleet |
| All rules | 10,000 flags x 1 KB | 10 MB, or about 2 MB at an assumed 5:1 compression |
| Rules for one service | 300 flags x 1 KB | 300 KB, or about 60 KB compressed |
| Version checks | 10,000 processes / 5 s | 2,000/s, and most return "not changed" |
| Full push to everyone over 5 s | 10,000 x 2 MB / 5 s | 32 Gbit/s |
| Per-service push over 5 s | 10,000 x 60 KB / 5 s | 0.96 Gbit/s |
| Audit data | 500 edits x 2 KB x 365 days | 365 MB per year |

The 2 µs is a rounded-up planning value. A small Python evaluator on a laptop took about 1 to 2 µs per check. It had one flag, two attribute checks and one SHA-256 hash. A flag with many rules costs more.

The numbers lead to three choices:

- **Evaluate locally:** The CPU cost is tiny. A remote call would cost perhaps 0.5 ms within a data center, so 20 sequential checks would add 10 ms to one request.
- **Ship rules per service:** Per-service files are about 33 times smaller than the full set. They also limit who is touched by one bad edit.
- **Keep the control plane simple:** It handles 500 edits per day, so one replicated SQL database is enough.

**API:**

```text
Control plane (every write needs auth and an Idempotency-Key header)
POST  /v1/flags                       {key, class, unit, owner, expires_on, off_value, default_rule}
GET   /v1/flags?service=&limit=&starting_after=
PATCH /v1/flags/{key}                 If-Match: 7   {rules, reason}   -> version 8, or 412 on a stale edit
POST  /v1/flags/{key}/preview         {rules}       -> how many recent contexts change their answer
POST  /v1/flags/{key}/rollouts        {environment, waves: [...], guardrail_metrics: [...]}
POST  /v1/flags/{key}/kill            {reason}      -> applies the declared off_value
POST  /v1/flags/{key}/rollback        {to_version}  -> publishes the old content as a new version
POST  /v1/flags/{key}/archive
GET   /v1/flags/{key}/audit_events

Delivery (static files behind a CDN)
GET   /{env}/{cell}/{service}/manifest.json         If-None-Match -> 304, or {seq, snapshot_url, sha256, signature}
GET   /snapshots/{sha256}.bin                       immutable, cached for a long time
```

```python
flags = FlagClient(service="payments-api")          # starts the background refresh once per process

view = flags.view()                                 # pins one snapshot for this request
if view.is_enabled("new_checkout", unit=merchant_id,
                   attrs={"country": "US", "plan": "std"}, default=False):
    ...
```

- **No surprises:** `is_enabled` does no network or disk work, takes no lock and never raises an error. A missing flag or a broken rule returns the caller's `default` with a reason code.
- **Typed errors:** A bad edit returns a clear error such as `weights_do_not_sum` with the field name. It never reaches a server.
- **Safe retries:** The idempotency key makes a repeated create or kill return the first result.

**Data model:**

```text
flag(flag_id PK, key UNIQUE, class, unit, owner_team, off_value, salt, state, expires_on, current_version)
flag_version(flag_id, version, rules JSON, created_by, approved_by, reason, created_at,
             PK(flag_id, version))                                  -- rows never change
environment_release(flag_id, environment, cell, version)            -- which version each cell runs
flag_usage(service, flag_id)                                        -- built from code at build time
kill(flag_id, environment, seq, active, reason, actor, created_at)
audit_event(event_id, seq, actor, action, flag_id, before, after, reason, prev_hash, created_at)
outbox(seq PK, flag_id, environment, published_at)
```

- **One transaction:** An edit writes the version, the audit event and the outbox row together. A normal change can then never take effect without an audit record. The emergency tool is the one exception, and its event is added later.
- **Audit protection:** The audit table accepts inserts only. Each row stores the hash of the row before it, and a copy goes to write-once storage. This makes tampering visible.
- **Rules are data:** A rule is a list of `attribute, operator, values` conditions. It holds no code, so it can be validated, previewed and read by every language.
- **Fixed key and salt:** The salt is created with the flag and does not change when a rule or description is edited. A display name can change, but the key cannot.
- **Private data:** Attributes such as country and plan are allowed. Card numbers and other sensitive fields are rejected, because snapshots and logs reach many machines.

**Architecture:**

```text
 CONTROL PLANE (low traffic, strong consistency)
 Engineer -> UI/API -> validate, preview, approve -> [SQL: versions + audit + outbox]
                                                        |                   |
                                          ordinary edit |                   | kill
                                                        v                   v
                                             [Snapshot compiler]      [Kill publisher]
                                                        |               |         |
                                                        v               |         v
                                       [Object storage + CDN] <- kill file   [Stream relays]
 -------------------------------------------------------|-------------------------|--------
 INSIDE EACH APPLICATION PROCESS                        | poll every 5 s          | SSE push
                                                        v                         v
                                          [Background fetcher: verify, parse, swap one reference]
                                                                 |
                        request thread -> evaluate(memory) -> answer
                                                                 |
                                          [Counters, flushed every 60 s] -> metrics -> health gate
```

An ordinary change follows this path:

1. An engineer moves `new_checkout` from 5% to 10%. The API checks the version, the schema and the approver.
2. One transaction stores version 8, the audit event and the outbox row.
3. The compiler builds a new file for each service that uses the flag. It uploads the file and then replaces the manifest.
4. Each process sees a new manifest within 5 seconds and downloads the file. It checks the signature, parses the file off the request path, and swaps one reference.
5. The next request uses version 8.

With 1 second to compile, 2 seconds of CDN caching and 5 seconds of polling, the worst normal delay is about 8 seconds plus the download. This meets the 10 second target.

There is no evaluation service in this picture. Object storage and a CDN are the whole read path for ordinary rules.

**Deep dives:**

*1. The hot path*

```python
def bucket(salt, key, unit):
    digest = hashlib.sha256(f"{salt}:{key}:{unit}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % 10_000

def evaluate(snapshot, key, unit, attrs, default):
    try:
        flag = snapshot.get(key)
        if flag is None:                 return default, "unknown_flag"
        if flag["kill"]:                 return flag["off"], "killed"
        if unit in flag["block"]:        return flag["off"], "blocked"
        if unit in flag["allow"]:        return True, "allowed"
        for conditions, basis_points, value in flag["rules"]:
            if all(attrs.get(name) in values for name, values in conditions.items()):
                if bucket(flag["salt"], key, unit) < basis_points:
                    return value, "in_rollout"
                return flag["off"], "outside_rollout"
        return flag["fallback"], "fallback"
    except Exception:
        return default, "error"
```

- **What it costs:** The work is one map lookup, a few set checks and at most one hash per flag. The hash can move to MurmurHash3 for speed, because a rollout does not need cryptographic strength. Every language must use the same function and pass one shared file of test cases.
- **What could block it:** Parsing a large file can pause a process, so the fetcher parses in the background and scopes files per service. Metrics use in-memory counters that are dropped when full. A request never waits for either one.
- **How threads stay safe:** A snapshot never changes after it is built. The fetcher replaces one reference, so a reader sees the whole old version or the whole new one.
- **Forked servers:** A background thread does not survive a process fork. The client must start after the fork. On hosts with many processes, one small agent can fetch the file to local disk for all of them.
- **Large lists:** An allow list with one million merchants does not belong in a snapshot. I would store membership as an attribute on the account record, which the request has already loaded.

*2. Stable percentage rollouts*

- **Stable:** The bucket depends only on the salt, the key and the unit. Every server computes the same bucket, and nobody stores a row per user.
- **Independent:** The key and salt separate the flags. Without them, the same unlucky 10% of merchants would get every early release.
- **Raising the percentage:** The threshold moves up, so everyone who was on stays on. In my check with 1 million synthetic accounts, 100,094 were on at 10% and 250,003 at 25%. None of the first group dropped out.
- **Independence check:** Two flags at 10% shared 9,974 accounts. That is 9.96% of the first group, which is close to the expected 10%.
- **Lowering the percentage:** The most recently added buckets leave first. Raising it again brings back the same users.
- **Small shares:** With 10,000 buckets, 0.25% means the buckets below 25. In the check, 2,522 of 1 million accounts were on. With 100 buckets this share is impossible.
- **Never change the salt in a live rollout:** At a fixed 10%, a new salt kept only about 10% of the original group in my check, which is what chance predicts. Nearly everyone else in that group lost the feature.
- **Separators matter:** Joining `ab` with `c` gives the same text as joining `a` with `bc`. A separator that keys cannot contain prevents this.
- **Attribute changes:** A merchant that moves from US to FR can leave a country rule. The hash cannot prevent this. A feature that must not be withdrawn needs a stored grant.

*3. Push, poll or both*

| Option | Benefit | Cost |
|---|---|---|
| Poll a file | It uses only storage and a CDN, and it repairs itself on the next poll. | The delay is several seconds. |
| Push on a stream | Changes arrive in under one second. | It needs many open connections, reconnect logic and a way to recover lost messages. |
| Both | Normal changes stay simple, and kills are fast. | There are two paths to test. |

I use polling as the source of truth and a stream only for kills. The stream is an optimization, so losing it slows kills down but does not lose them. Each kill also goes into a small file that processes poll every 5 seconds.

The source names LaunchDarkly, Statsig and OpenFeature as examples of cached rules with local evaluation, refreshed by long poll or by a stream. OpenFeature itself is a vendor-neutral API standard, so the provider behind it decides where evaluation runs.

If the interviewer accepts seconds for every flag, I would delete the stream and keep only the polling path. That is the simplest design that meets the requirement.

*4. Cache invalidation and ordering*

- **Files are never edited:** Each snapshot is named by its own hash, so a cached copy can never be wrong. Only the small manifest changes, and the CDN keeps it for 2 seconds.
- **Only move forward:** Every manifest has an increasing sequence number. A process ignores a lower number, which protects it from an old copy on a slow CDN node. A rollback publishes old content under a new number.
- **Kills and snapshots together:** A process keeps kills in a separate overlay with their own sequence numbers. Each snapshot records the last kill or unkill that it includes. The process drops an overlay entry only when a snapshot has caught up with it, so an older snapshot cannot undo a kill.
- **No crowds:** Poll times have random jitter, and a failed fetch backs off. A new version therefore does not bring 10,000 downloads in the same instant.
- **Consistency within one request:** A request pins one view, so two checks of one flag agree. When one action crosses several services, the first service passes its decision along in the request context.

*5. Limiting the damage from a bad rule*

1. **Before publishing:** The API checks types, percentages and attribute names. The preview runs the new rule on recent sampled contexts and shows how many answers change. A jump from 1% to 100% needs a second approver.
2. **Staging:** The rule runs in a test environment with the same library.
3. **Canary cell:** One small production cell gets the new version first. The health gate compares its error rate, latency and payment success rate with the other cells.
4. **Waves:** The rollout then covers more cells, for example 1, 5, 20 and all 50 clusters. It stops and rolls back when a guardrail fails.
5. **In the library:** A snapshot that fails its signature or parse check is refused, and the process keeps the old one.
6. **Kill:** A kill skips the waves, because speed matters more. It can only apply the off value that was declared and tested when the flag was made. One authorized person can use it, and a review follows.

The percentage controls how many merchants see a feature. The waves control how many servers run a new rule. A bad rule needs both limits, because a wrong condition can hit every merchant at once.

*6. Money flows*

- **Pin the decision:** A payment can be retried minutes later, after the rule has changed. The service stores the chosen path with the payment record and reuses it on retry. Otherwise the retry could run a second code path for the same charge.
- **Pick the right unit:** Bucketing by request would send one merchant through two behaviors at random. Bucketing by merchant avoids this. A large merchant can hold much of the volume, so 1% of merchants is not 1% of payments. The health gate should watch payment volume too.
- **Protect risk controls:** Turning off a fraud check is dangerous, so its off value may be "use the simple rules". The off value is a safe behavior, which is not always `false`.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Library in each process | It needs no network call and survives an outage. | Each language needs a library, and upgrades are slow. | A remote endpoint suits rare languages, one-off scripts and rules that must stay secret. |
| Object storage and CDN for rules | It has very few parts to run. | The delay is seconds. | I would stream all changes if every flag needed sub-second updates. |
| Hash with no stored assignment | It needs no lookup. | It cannot keep a user whose attributes change. | I would store grants for permission flags. |
| Files per service | They are small and limit damage. | Each service must declare its flags. | A small company can use one file for all services. |
| Availability over freshness | Requests never fail because of flags. | Servers can disagree for seconds. | A decision that must be exact belongs in the main database, not in a flag. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Control plane or SQL is down | Nobody can edit. | Checks continue. An emergency tool can write a signed kill file straight to storage, and the event is added to the audit log later. |
| Object storage or CDN is down | Changes stop spreading. | Processes keep the last good snapshot and raise a staleness alert after 60 seconds. |
| New process starts during that outage | It has no rules in memory. | It loads the copy on local disk, then the copy packed with the release, and then uses caller defaults. |
| Stream relay is down | Kills lose their fast path. | The kill file arrives by polling within about 7 seconds (5 of polling plus 2 of CDN caching). |
| A server is cut off from the network | It cannot hear a kill. | No design can reach it. Its age metric stops arriving, and operators remove it from traffic. |
| Compiler crashes halfway | Some files are new. | Each manifest changes only after its file is uploaded. The outbox replays the rest, and repeating a step is harmless. |
| Bad rule passes validation | Some merchants see errors. | The canary gate stops it, or an engineer kills the flag. |

- **Freshness:** Watch the age of the snapshot in each process, the share of processes on the newest sequence number, and the delay from commit to 99% of processes. Test the kill path every day with a dummy flag.
- **Evaluation:** Count answers by flag, value, version and reason. Alert when `unknown_flag`, `error` or caller defaults rise.
- **Volume:** If each process reports 100 active counters every 60 seconds, the total is 10,000 x 100 / 60 = about 16,700 rows per second. Sending every evaluation would mean 2.5 million events per second, which is 150 times more.
- **Diagnosis:** Mark flag changes on the service dashboards, because the first question in an incident is "what changed?".

**Follow-ups:**

1. **Push or poll:** Use polling for ordinary rules and add a stream for kills. Polling also covers any message that the stream loses.
2. **Central service or library:** Use the library. A central call adds latency to every request and makes the flag service a hard dependency. If the application is up 99.95% of the time and the flag service 99.99%, needing both gives about 99.94%.
3. **Hash and salt:** Hash the salt, the flag key and the unit, and take the result modulo 10,000. Store the salt with the flag and leave it alone.
4. **Raising the percentage:** Users already in stay in, and new buckets join. This holds for one on/off threshold. For several variants, changing the weights moves people. A change from 50/50 to 34/33/33 moved 49% of accounts in my check. For experiments, use one hash to decide who takes part and a second hash to pick the variant, and then raise only the first.
5. **Bad rule:** Use validation, preview, staging, one canary cell, waves with a health gate, and a kill that applies a tested off value.
6. **Cache invalidation:** Give snapshots permanent names and change only a small manifest. Sequence numbers stop any process from going backward.
7. **Default on or off:** A release flag defaults to off, so unknown means the old behavior. A flag that protects a running feature defaults to on, because an outage of the flag system must not switch the feature off. The caller passes the default, since the caller knows which behavior is safe.
8. **Safe deletion:** First set the flag to one final value for everyone. Next remove the check from the code and deploy it everywhere. Then wait until the counters show no evaluations for a set time, such as 14 days, and confirm that a code search finds no use. Finally archive the flag and keep its key reserved forever. A reused key could wake up old code on a server that was never updated. Every release flag has an owner and an end date, and an expired flag opens a task for the owner.
9. **Hot path time:** The time goes into a map lookup, condition checks and one hash. The real risks are parsing, locks and synchronous logging, and the design moves all three away from the request.
10. **Removing the evaluation service:** Every rule fits in memory, and evaluation needs no shared counter. A rate limiter needs shared state because servers must add up their counts. A flag check is a pure function of the rules and the user, so Redis and the extra service add failures and give nothing back.

*Variant: experiments and flags on one platform*

- **What stays the same:** The library, the snapshot, the hash and the rollout steps do not change. A flag becomes a set of named variants with weights.
- **What is new:** The library logs an exposure when the user reaches the change. Exposures go through a durable log to a warehouse, where a job removes duplicates and joins them to outcomes.
- **Conflicting tests:** Tests that change the same page share a layer and own separate bucket ranges. Each layer has its own salt, so tests in different layers are independent.
- **Trust in results:** Compare the real split with the planned split before showing any lift. Fix the main metric and the end date in advance.
- **Scope:** I would build flags first and add analysis second, because assignment is needed by both.

**What a strong answer shows at each level:**

The question has no level tag apart from one staff report. The descriptions below are this bank's own judgment.

- **Mid level:** The candidate has a working API, a deterministic hash and a cache inside each process. The answer explains why a raised percentage keeps existing users.
- **Senior:** The candidate starts with local evaluation and proves it with arithmetic. The answer covers push against poll, safe defaults, stale rules, deletion and a rule canary without being asked.
- **Staff:** The candidate derives the design from the requirements and removes parts that are not needed. The four flag classes get different guarantees. The answer covers kill ordering, retries of payments, clean-up of old flags across teams, and what to build first.

**Order for a 60 minute round:** Spend 5 minutes on questions, 5 on scale, 8 on the API and data, and 7 on the diagram. Those 25 minutes plus 10 on hashing and propagation cover the core in 35. Use the rest for the bad rule, failures and the interviewer's questions. When the interviewer pushes back, restate the requirement and test each box against it.
