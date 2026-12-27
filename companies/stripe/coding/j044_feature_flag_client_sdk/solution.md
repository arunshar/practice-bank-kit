# j044 solution: Feature flag SDK

Only a two-sentence summary of this question was available. The themes come from the source, and the exact API is my choice. Listen for the interviewer's own version and rename things to match.

**Clarifying questions:**

1. Who calls the SDK, and how often? I assume backend services that check flags on almost every request.
2. How old may a flag value be? I assume that some seconds are fine, and that a kill switch should arrive sooner.
3. What should a caller get when the service is down? I assume the last known value, and then the caller's default.
4. Are flags only on or off, or can they hold strings and numbers? I support bool, number and string.
5. What is the unit of a rollout: a user, a merchant or a request? I let the caller pass the id.
6. Should the SDK also edit flags? The summary says "manage", so I add a small store that stands in for the service.

**Brute force:** Call the flag service on every lookup. This is always fresh, but each lookup costs a network round trip, and an outage of the flag service becomes an outage of every caller. For $q$ lookups it makes $q$ remote calls. For the percentage, the simple idea is `random.random() < 0.25`. A user then sees the feature appear and disappear between requests.

**Optimal approach:** Split the work into two paths that share one reference.

- **Read path:** A lookup reads an immutable snapshot in memory and applies the rules. It uses no network call and no lock.
- **Update path:** A poll or a push parses the new data completely, checks the version, and then replaces the reference in one step. A reader has either the old snapshot or the new one, never a mix.

The key insight for the percentage is that nothing needs to be stored. Hash the flag key and the unit id into a slot from 0 to 9999. The unit is admitted when its slot is less than `rollout_bps`. This gives all the required properties:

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

**Complexity:** Let $c$ be the number of conditions in the flag's rules, $r$ the number of rules, $w$ the number of split entries in the rules, and $S$ the size of a snapshot. Ids and values are short, so I count hashing one as $O(1)$. Hash lookups are expected $O(1)$.

| Operation | Time | Extra space |
|---|---|---|
| Lookup | $O(r + c + w)$ | $O(1)$ |
| `view` | $O(1)$ | $O(1)$ |
| `refresh`, `apply_snapshot` | $O(S)$ plus the fetch | $O(S)$ |
| `put_flag`, `delete_flag` with $k$ subscribers | $O(S)$ for each subscriber | $O(S)$ |

An `in` list becomes a set during parsing, so a long allow list does not slow the lookup.

**Variants:**

1. **Weighted values:** Give each value a range of slots as wide as its weight, and pick the range that holds the unit's slot. The split must use a second hash that is independent of the rollout hash. With one shared slot, a 10 percent rollout admits slots 0 to 999. All of those fall in the first half, so a 50/50 split would give everyone the first value. The code adds the word `rollout` or `split` to the hashed text. Changing a weight moves the borders, so some units change value. For a running experiment, freeze the weights.
2. **One version for a whole request:** `view()` copies the reference once. A request that checks `new_checkout` at the start and at the end then gets one consistent answer. It costs nothing extra, because the snapshot is immutable.

**Follow-ups:**

1. **Lookup speed:** A lookup is a dictionary read, a few comparisons and at most two SHA-256 hashes for each rule with a partial rollout or a split. I would benchmark it in the real service and track the 99th percentile, because a garbage collection pause or a slow metrics hook shows up there. If hashing matters, a faster non-cryptographic hash works, because nobody attacks the slot.
2. **Propagation:** With polling every $T$ seconds, a change arrives within about $T$ plus the fetch time, and the service sees $N/T$ requests per second from $N$ clients. Push, through a stream of server-sent events or a long poll, usually arrives much sooner but needs open connections and reconnect logic. I would use push for speed and slow polling as the repair path. Each push carries the whole snapshot and its version, so a lost message heals at the next push or poll. If snapshots grow large, I would send changes since version $v$ and fall back to a full snapshot after a gap. Clients do not all switch at the same moment, so two services can disagree for a short time. When they must agree, evaluate once at the edge and pass the result along.
3. **Outage:** A running client keeps its last data with no time limit, and an alert fires when `age_seconds` passes a threshold. A process that is just starting has no data. It can load `bootstrap`, which is a snapshot from disk or from the deploy package. Without one, it serves the caller's defaults. I would let the service wait for a first fetch for a short, fixed time and then start anyway. Dropping old data after some age is a choice for a few risky flags, and I would not make it the default.
4. **Sticky and fair:** Stickiness comes from the hash. I would check fairness with a test on many ids: the share must be close to the limit, and two flags at 10 percent must overlap on about 1 percent of units. Taking 8 bytes modulo 10000 favors some slots, but the difference in probability between two slots is at most $2^{-64}$. Two things can still break stickiness: a change of the id, such as a guest who logs in, and a change of an attribute that a rule uses.
5. **Many clients at once:** All clients restart together after a deploy, so they also poll together. I would add random jitter to each wait. I would also put a cache or a small relay between the clients and the service, and use an ETag so that an unchanged snapshot costs a short 304 reply. The code has backoff but no jitter, and I would say that aloud.
6. **Malformed or unknown data:** The store validates every write, so a bad flag should not get out. The client checks again and refuses the whole snapshot. This is simple and safe, but it has a real cost: an old SDK that meets one new operator stops getting all updates, including kill switches. For production I would keep the old definition of the bad flag, update the others, and report the error. I would also send a schema version so that the server can avoid new operators for old clients. Ignoring an unknown field is dangerous. If an old SDK ignores a new `start_at` field, it turns the feature on early.
7. **Several languages:** The exact text and hash become a contract. I would write the byte layout down, avoid language features such as Python's `hash`, and share one file of test cases that every SDK must pass. JSON escaping can differ between languages, so a layout with length prefixes in UTF-8 is safer than the JSON text in my code. A sidecar process that evaluates flags is the other option. It keeps one implementation but adds a local call and one more thing to run.
8. **Recording exposure:** The hook receives the flag, the value, the reason and the version. It should only put the event in a bounded queue. A background thread sends batches, removes repeats, and drops and counts events when the queue is full. A lookup must not wait for metrics. The current `Evaluation` has no unit id, so I would add it for experiments after checking the privacy rules.
9. **Private data:** Server-side SDKs may hold the full rules. A browser or phone must not, because a rule can reveal customer ids or an unreleased feature. For those clients, evaluate on the server and send only the values. A flag is not a permission check, and secrets belong in a secret manager. Each service should have its own read key, and only the management side may write. I would log who changed each flag.
10. **Testing and cleanup:** A test builds a client from a `bootstrap` snapshot, so it needs no network and no mocks. Test both sides of each flag. For cleanup, give each flag an owner and an expected end date, and use the evaluation counts to find flags that return only one value. Remove the code first and delete the flag after the deploy, because a deleted flag returns the call-site default.

**Pitfalls:**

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

1. "I will confirm the use first. Backend services check flags on each request, some seconds of delay are fine, and a flag outage must not hurt the caller. Is that right?"
2. "So a lookup reads memory only. A separate path refreshes that memory. I will write the lookup with defaults first and run it."
3. "Now targeting. Rules are plain data, and the first one that applies wins. For the percentage I hash the flag key and the user id into 10000 slots, so the answer is sticky and nothing is stored."
4. "For updates, I parse the new data fully, compare versions and swap one reference. If a fetch fails, I keep the old data and wait longer before the next try."
5. "I will test an unknown flag, 0 and 100 percent, growth from 10 to 25 percent, a failed fetch, and an old answer that arrives late."
6. "With more time I would add streaming updates, jitter and exposure events. The main trade-off is that values can be stale for a short time, and in return the caller does not depend on our uptime."
