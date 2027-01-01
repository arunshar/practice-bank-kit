# j044 solution: Feature flag SDK

The two forms of `get` and the discussion topics come from the source. The snapshot format and the other methods are my choice. The round lasts 45 minutes and moves fast, so I present the design with a local snapshot at once.

**Clarifying questions:**

1. Who calls the SDK, and how often? I assume backend services that check flags on almost every request.
2. How old may a flag value be? I assume that some seconds are fine, and that a kill switch should arrive sooner.
3. What should a caller get when the service is down? I assume the last known value, and then a default that each feature declares.
4. Are flags only on or off? The reported `get` returns a boolean. My data format also allows numbers and strings.
5. What is the unit of a rollout: a user, a merchant or a request? I use the `userId` field of the context.
6. What should happen when the JSON context is broken? I answer as if there were no context, and I report it.
7. Should the SDK also edit flags? I add a small store that stands in for the service.

**Brute force:** I name this version in one sentence and do not write it. Call the flag service on every lookup. This is always fresh, but each lookup costs a network round trip, and an outage of the flag service becomes an outage of every caller. For $q$ lookups it makes $q$ remote calls. For the percentage, the simple idea is `random.random() < 0.25`. A user then sees the feature appear and disappear between requests.

**Optimal approach:** Split the work into two paths that share one reference.

- **Read path:** A lookup reads an immutable snapshot in memory and applies the rules. It uses no network call and no lock.
- **Update path:** A poll or a push parses the new data completely, checks the version, and then replaces the reference in one step. A reader has either the old snapshot or the new one, never a mix.

A lookup evaluates in a fixed order:

1. An unknown flag, or no data at all, gives the declared default.
2. A switched-off flag gives its off value. This is the kill switch, so it comes before every rule.
3. The rules run in order. A rule needs all its conditions to hold.
4. A rule with a percentage also needs the unit to be inside the rollout.

`get` parses the JSON text, takes `userId` as the unit id and passes all fields on as attributes. A broken text must not turn a switched-off flag on, so the lookup still runs, only without attributes. The reason `BAD_CONTEXT` makes the mistake of the caller visible.

The percentage needs no stored data. Hash the flag key and the unit id into a slot from 0 to 9999. The unit is admitted when its slot is less than `rollout_bps`. This gives all the required properties:

- The slot depends only on the text, so every process and every restart agrees.
- A higher limit keeps all lower slots, so growth only adds units.
- The flag key is part of the text, so two flags pick different units. Without it, the same unlucky users would test every new feature.

Each part of the update path has one job:

1. **Validation:** Parsing happens before the swap. Bad data raises inside the refresh, and the old snapshot stays.
2. **Version check:** A slow fetch can return after a newer push. The client compares versions under a lock and drops the older one.
3. **Backoff:** Each failure doubles the wait, up to a limit. A success resets it.
4. **Age:** `age_seconds` tells the owner how old the data may be, so stale data can raise an alert.

**Why it is optimal:** Under this contract, a lookup that must examine a rule list in order can need every rule, because the last rule may be the only one that applies. The evaluation does constant work for each condition, so it matches that need up to a constant factor. The network cost of a lookup is zero, and no design can use fewer calls. The price is staleness: without push, the data can be as old as one poll interval plus the fetch time, and older during an outage.

The rollout stores no state per unit. A table of assigned units would need space that grows with the number of units, and all processes would have to share it.

**Complexity:** Let $c$ be the number of conditions in the flag's rules, $r$ the number of rules, $w$ the number of split entries in the rules, and $S$ the size of a snapshot. Let $J$ be the length of the JSON context. Ids and values are short, so I count hashing one as $O(1)$. Hash lookups are expected $O(1)$.

| Operation | Time | Extra space |
|---|---|---|
| `get` | $O(J + r + c + w)$ | $O(J)$ |
| `is_enabled`, `get_value`, `evaluate` | $O(r + c + w)$ | $O(1)$ |
| `view` | $O(1)$ | $O(1)$ |
| `refresh`, `apply_snapshot` | $O(S)$ plus the fetch | $O(S)$ |
| `put_flag`, `delete_flag` with $k$ subscribers | $O(S)$ for each subscriber | $O(S)$ |

An `in` list becomes a set during parsing, so a long allow list does not slow the lookup. In practice, parsing the JSON text can cost more than the rules. A form of `get` that takes a map would avoid this, and I would suggest it to the interviewer.

**Variants:**

1. **Weighted values:** Give each value a range of slots as wide as its weight, and pick the range that holds the unit's slot. The split must use a second hash that is independent of the rollout hash. With one shared slot, a 10 percent rollout admits slots 0 to 999. All of those fall in the first half, so a 50/50 split would give everyone the first value. The code adds the word `rollout` or `split` to the hashed text. Changing a weight moves the borders, so some units change value. For a running experiment, freeze the weights.
2. **One version for a whole request:** `view()` copies the reference once. A request that checks `new_checkout` at the start and at the end then gets one consistent answer. It costs nothing extra, because the snapshot is immutable.

**The interface in Java:** I wrote this part by hand, and I have not compiled or run it. The Python code is the tested version.

```java
public final class FlagClient {
    private volatile Snapshot snapshot;              // immutable, null before any data
    private final Map<String, Boolean> defaults;

    public FlagClient(Snapshot bootstrap, Map<String, Boolean> defaults) {
        this.snapshot = bootstrap;
        this.defaults = Map.copyOf(defaults);
    }

    public boolean get(String featureKey) {
        return get(featureKey, null);
    }

    public boolean get(String featureKey, String jsonContext) {
        Snapshot current = snapshot;                 // read the field once per lookup
        boolean fallback = defaults.getOrDefault(featureKey, false);
        Flag flag = current == null ? null : current.flags().get(featureKey);
        if (flag == null) return fallback;
        if (!flag.enabled()) return flag.offValue();
        // parse returns an empty context for null or broken text
        return flag.evaluate(Context.parse(jsonContext));   // rules, then percentage
    }

    synchronized boolean install(Snapshot next) {    // called by the poller and by pushes
        if (snapshot != null && next.version() <= snapshot.version()) return false;
        snapshot = next;
        return true;
    }
}
```

The field is `volatile`, so every thread sees the new snapshot soon after the write. `Map.copyOf` and the maps in `Snapshot` reject null keys, so a real version must check `featureKey` first.

**Follow-ups:**

1. **Caching:** The SDK keeps the whole rule set in memory. It does not cache results per user, because that cache would be large and hard to clear. Invalidation is then one swap: the new snapshot replaces the old one, and nothing else can be stale. The age of the data shows how old it may be.
2. **Pull or push:** With polling every $T$ seconds, a change arrives within about $T$ plus the fetch time, and the service sees $N/T$ requests per second from $N$ clients. Push, through a stream of server-sent events or a long poll, usually arrives much sooner but needs open connections and reconnect logic.
   - **During an outage:** A polling client fails, waits longer and keeps its old data. It recovers by itself at the next good poll. A streaming client loses its connection and may have missed messages, so it must fetch a full snapshot after it reconnects.
   - **My choice:** I would use push for speed and slow polling as the repair path. Each push carries the whole snapshot and its version, so a lost message heals at the next push or poll. If snapshots grow large, I would send changes since version $v$ and fall back to a full snapshot after a gap.
   - **Consistency:** Clients do not all switch at the same moment, so two services can disagree for a short time. When they must agree, evaluate once at the edge and pass the result along.
3. **Percentage rollouts:** Stickiness comes from the hash. I would check fairness with a test on many ids: the share must be close to the limit, and two flags at 10 percent must overlap on about 1 percent of units. Taking 8 bytes modulo 10000 favors some slots, but the difference in probability between two slots is at most $2^{-64}$. Two things can still break stickiness: a change of the id, such as a guest who logs in, and a change of an attribute that a rule uses.
4. **Open or closed:** A running client first keeps its last good data, with no time limit, and an alert fires when `age_seconds` passes a threshold. The default matters only when there is no data. No single answer fits all flags, so each feature declares its own. A new checkout page is closed, because the old page works. A flag that guards an existing safety check is open, because turning the check off is the dangerous side. Dropping old data after some age is a choice for a few risky flags, and I would not make it the default.
5. **Storage backend:** Flag settings are small and change rarely, and reads are far more frequent than writes.
   - **Source of truth:** I would keep them in a relational database such as PostgreSQL. One table holds the current flags, and an append-only table holds every version with its author and time. A write checks the old version number, so two editors cannot overwrite each other without notice.
   - **Reads:** Clients never query the database. Each change builds one snapshot with a version number and puts it in a cache such as Redis and behind a content delivery network or a small relay. With 10,000 clients that poll every 30 seconds, this layer sees about 333 requests per second. An ETag turns most of them into short 304 replies.
   - **Failure:** If the database is down, flags cannot be edited, but the cached snapshot still serves every read.
6. **Startup:** The client starts with `bootstrap`, which is a snapshot from the deploy package or from disk. It then fetches, and the service waits for that first fetch for a short, fixed time. If the fetch fails, the service starts anyway and serves the bootstrap data, or the declared defaults when there is none. A flag problem must not stop a deploy. After each good refresh I would write the snapshot to disk, first to a temporary file and then with a rename, so that a crash cannot leave half a file. The code takes `bootstrap` and does not write to disk.
7. **Audit and observability:** Two records answer two questions.
   - **Who changed a flag:** The store writes an append-only log with the author, the time, and the old and new definition.
   - **Who looked up a flag, and at what time:** The hook receives the flag, the value, the reason and the version of each lookup. The time, the service name and a hashed user id must be added there, because `Evaluation` does not hold them. The hook should only put the event in a bounded queue. A background thread sends batches, removes repeats, and drops and counts events when the queue is full. At thousands of lookups per second I would send counts per flag and value, and full events only for experiments. A lookup must not wait for metrics.
8. **Lookup speed:** A lookup is a JSON parse, a dictionary read, a few comparisons and at most two SHA-256 hashes for each rule with a partial rollout or a split. I would benchmark it in the real service and track the 99th percentile, because a garbage collection pause or a slow metrics hook shows up there. If hashing matters, a faster non-cryptographic hash works, because nobody attacks the slot.
9. **Many clients at once:** All clients restart together after a deploy, so they also poll together. I would add random jitter to each wait. The code has backoff but no jitter, and I would say that aloud.
10. **Malformed or unknown data:** The store validates every write, so a bad flag should not get out. The client checks again and refuses the whole snapshot. This is simple and safe, but it has a real cost: an old SDK that meets one new operator stops getting all updates, including kill switches. For production I would keep the old definition of the bad flag, update the others, and report the error. I would also send a schema version so that the server can avoid new operators for old clients. Ignoring an unknown field is dangerous. If an old SDK ignores a new `start_at` field, it turns the feature on early.
11. **Several languages:** The exact text and hash become a contract. I would write the byte layout down, avoid language features such as Python's `hash`, and share one file of test cases that every SDK must pass. JSON escaping can differ between languages, so a layout with length prefixes in UTF-8 is safer than the JSON text in my code. A sidecar process that evaluates flags is the other option. It keeps one implementation but adds a local call and one more thing to run.
12. **Private data:** Server-side SDKs may hold the full rules. A browser or phone must not, because a rule can reveal customer ids or an unreleased feature. For those clients, evaluate on the server and send only the values. A flag is not a permission check, and secrets belong in a secret manager. Each service should have its own read key, and only the management side may write.
13. **Testing and cleanup:** A test builds a client from a `bootstrap` snapshot, so it needs no network and no mocks. Test both sides of each flag. For cleanup, give each flag an owner and an expected end date, and use the evaluation counts to find flags that return only one value. Remove the code first and delete the flag after the deploy, because a deleted flag returns its default.

**Pitfalls:**

- Do not return early with the default when the JSON context is broken. A flag that someone switched off could then come back on.
- Do not read `userId` from a global or make one up. Without an id, a partial rollout must answer no.
- Python's built-in `hash` of a string changes from process to process. Rollouts would then change at every restart.
- The test must be `slot < limit`. With `<=`, a rollout of 0 still admits one slot.
- Joining the parts with a plain colon lets `("a", "b:c")` and `("a:b", "c")` give the same text. The code hashes a JSON list.
- `True == 1` in Python. A rule for the number 1 would match a boolean attribute without the type check.
- Changing the live dictionary in place shows readers a half-updated state. Build a new snapshot and swap it.
- Reading the reference twice in one lookup can mix two versions. Copy it to a local variable once.
- The version check assumes that versions only grow. If the service is restored from an old backup, it must continue from a higher number, or clients will ignore it.
- Do not hold the swap lock during a fetch, because a push would then wait for the network.
- Swallowing every error hides problems. That is why each result has a reason, and why failures and age are visible.

**How to say it in the interview:**

1. "I will confirm the use first. Backend services call `get` on each request, some seconds of delay are fine, and a flag outage must not hurt the caller. Is that right?"
2. "So I go straight to a local design. The SDK holds all rules in memory as one immutable snapshot, and `get` never makes a network call."
3. "The order is fixed: unknown flag, kill switch, targeting rules, then the percentage. I will write that first and run it."
4. "For 10% of users in the US, the rule checks the country. Then I hash the flag key and the user id into 10000 slots. The answer is sticky, nothing is stored, and a higher percentage only adds users."
5. "For updates, I parse the new data fully, compare versions and swap one reference. If a fetch fails, I keep the last good rules and wait longer before the next try."
6. "Each feature declares whether it is open or closed when there is no data, because the safe side differs per feature."
7. "I will test an unknown flag, a broken context, a user who stays in when 10 percent becomes 20 percent, a failed refresh, and an old answer that arrives late."
8. "With more time I would add push updates, jitter, a snapshot on disk and exposure events. The main trade-off is that values can be stale for a short time, and in return the caller does not depend on our uptime."
