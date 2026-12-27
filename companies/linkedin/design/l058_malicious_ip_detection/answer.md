# l058 answer: Detect and block malicious IP addresses across data centers

**Short version:** Split the system into a fast data plane and a slower control plane. Each gateway holds the full policy in memory, so a request never waits for a remote call. Each data center runs its own streaming detector and writes bans that expire. Data centers share bans and partial counts through asynchronous replication. When a link breaks, each site keeps working with its last good policy and its own detector.

All scale numbers below are assumptions, because the reports give none. State them aloud and ask the interviewer to correct them.

**Clarify:**

Ask these questions in the first five minutes.

1. Should I spend more time on finding bad addresses or on blocking them at the gateway? I will cover both.
2. What are the peak request rate and the number of data centers?
3. Which endpoints matter most? Login, sign-up, messaging and public profile pages have different abuse and different costs of a mistake.
4. How fast must a new ban take effect, both locally and globally?
5. Which mistake is worse on each endpoint, a blocked real user or an attacker who gets through?
6. Does another layer already absorb raw packet floods? I assume that it does.

The functional goals are to detect, score, act, record, expire and appeal. The other goals are these:

| Goal | Target |
|---|---|
| Added gateway latency | Under 1 ms at p99 |
| Local ban delay | 10 s at p99 from the event that crosses the threshold |
| Ban delay in other data centers | 30 s at p99 |
| Approved emergency block, everywhere | 5 s at p99 |
| Dependence on a remote call per request | None |

**Scale:**

- **Traffic per site:** The peak is 2,000,000 requests per second. With one of five sites lost, each remaining site takes 2,000,000 / 4 = 500,000 per second.
- **Gateways:** One gateway handles about 20,000 requests per second. A site needs 500,000 / 20,000 = 25 gateways, and 40% headroom makes that 35. Five sites need 175.
- **Raw events:** One event is about 200 bytes. The peak is 2,000,000 x 200 B = 400 MB/s. The average is 800,000 x 200 B x 86,400 s = 13.8 TB per day, which is a lot to ship and keep.
- **Local summaries:** Each gateway adds up counts for one second per (IP, endpoint class). If that reduces records by four times, a site sends 125,000 records per second. At 100 bytes each, that is 12.5 MB/s.
- **Evidence:** Assume that 5% of requests get an action other than allow, and keep all of those. Keep 1% of the rest. That is 40,000 + 7,600 = 47,600 records per second on average. At 300 bytes each it is 14.3 MB/s, or 1.23 TB per day. Thirty days take 37 TB before replication.
- **Window state:** Assume 5 million active addresses per site in ten minutes, at 300 bytes each. That is 1.5 GB, so it fits in memory across a few stream workers.
- **Policy in the gateway:** Assume 2 million active exact entries at 64 bytes and 200,000 ranges at 100 bytes. That is 128 MB + 20 MB = 148 MB. A swap briefly holds two copies, so reserve about 300 MB.
- **Policy updates:** If a ban lasts one hour on average, 2,000,000 / 3,600 gives about 556 new bans per second. At 64 bytes that is about 36 KB/s per gateway, so a full stream to every gateway is cheap.
- **Cold start:** A packed snapshot has 2.2 million entries at 40 bytes, or 88 MB. If all 35 gateways restart together, a distributor with a 10 Gb/s link needs about 2.5 s to serve them.

The main lesson is that the policy is small and the event stream is large. So copy the policy everywhere, and reduce the events close to where they arrive.

**API:**

The gateway filter calls a local library, so this first interface is a function call and not a network call.

```text
decide(client_ip, endpoint_class, account_id?, device_id?)
  -> { action: allow | challenge | rate_limit | block,
       rule_id, reason_code, policy_version, retry_after? }
```

The control plane has a network API. Every write needs a role, a reason and an idempotency key.

```text
POST   /v1/policies            { cidr, action, scope, reason, expires_at, mode: shadow | enforce }
DELETE /v1/policies/{id}       { reason }
POST   /v1/emergency-blocks    { cidr, scope, reason, expires_at, approver }
GET    /v1/ips/{ip}            -> matching rules, winning rule, score, reasons, history
POST   /v1/appeals             { case_id, contact, statement }
POST   /v1/appeals/{id}/decision { uphold | reverse, note }
GET    /v1/snapshots/latest    -> version, signature, blob          (distributor to gateway)
STREAM /v1/deltas?after=seq    -> ordered policy changes            (distributor to gateway)
```

A blocked client receives status 403, and a rate-limited client receives 429 with a retry time. Both carry a random case ID for an appeal. The response never names the rule, because that would teach the attacker how to avoid it.

**Data model:**

| Record | Key | Main fields | Store |
|---|---|---|---|
| Policy entry | policy_id | cidr, action, scope, tier, reason, source, origin_dc, mode, created_at, expires_at, version | Replicated relational store for human rules, and a regional key-value store for automatic bans |
| Policy change log | (origin, sequence) | operation, entry, actor, signature | Durable append-only log |
| Window counters | (prefix, endpoint class, minute) | requests, failures, errors, distinct-account sketch | State inside the stream processor, with checkpoints |
| Reputation | prefix | score, last offence, offence count, shared-address flag, feed labels | Regional key-value store |
| Decision evidence | (day, prefix hash, time) | features, score, rule and model version, action, case_id | Object storage in columns, with a small index for case lookup |
| Audit record | (time, actor) | before, after, approver, reason | Append-only store with write-once retention |

Store an address as 16 bytes plus a prefix length. Convert an IPv4 address that is wrapped in IPv6 form back to one standard form first. Otherwise one client has two keys and can dodge a ban.

`origin_dc` matters later. Each automatic ban has one site that owns it, so two sites never write the same row.

**Architecture:**

```text
                         ONE DATA CENTER (five copies)
 client
   |
   v
 [L4 load balancer / packet flood protection]
   |
   v
 +--------------------------- API gateway ---------------------------+
 | 1 find true client IP                                             |
 | 2 look up local policy (hash table + prefix trie, in memory)      |      backend
 | 3 token bucket if the action is rate_limit                        |----> services
 | 4 act: allow / challenge / rate_limit / block                     |
 | 5 add to 1 s summary, sample evidence (async, bounded buffer)     |
 +-------^------------------------------------+----------------------+
         | snapshot + deltas                  | summaries, evidence
         |                                    v
 [regional distributor]              [regional durable stream] <--- login results,
         ^                              |                 |         user reports
         |                              v                 v
 [snapshot compiler]            [window features]   [evidence store] -> investigation,
         ^                              |                              appeals, labels
         |                              v
 [regional policy log] <--- [rules, then score, then action + TTL] <--- threat feeds
         ^
         |  asynchronous replication, both ways
         v
 =========================== BETWEEN DATA CENTERS ===========================
   automatic bans (each owned by one site) | partial counts for suspects
   human rules and emergency blocks from a global policy service (quorum write)
```

**One request, step by step:**

1. The gateway finds the client address. It uses the address of the TCP connection unless that peer is one of our own proxies.
2. If the peer is trusted, it reads the forwarding header from right to left and skips our known proxies. The first address that we do not own is the client. Anything further left was written by the client and may be false.
3. The gateway collects every live rule that matches, and picks the winner by priority.
4. It acts, then adds the request to an in-memory summary. A full buffer drops evidence and counts the drops. It never slows the request.

**One detection, step by step:**

1. The gateway sends one-second summaries to the regional stream, partitioned by client prefix.
2. The stream processor updates one-minute buckets and evaluates windows of 1 minute, 10 minutes and 1 hour.
3. Rules decide the clear cases, and the scorer handles the rest.
4. The decision service writes a ban with a reason, evidence pointer and expiry to the regional policy log.
5. The distributor pushes the change to the gateways and to the other sites.

The local time budget is 1 s for the summary, 2 s for the stream, 2 s for evaluation, 1 s for the log write and 1 s for the push. That is 7 s, which leaves 3 s of slack against the 10 s target.

**Deep dives:**

**1. Matching and rule priority**

Keep a hash table for exact addresses and a compressed prefix trie for ranges. A hash hit must not end the search, because a range rule can have a higher priority. The gateway therefore gathers matches from both structures and applies this order:

1. Emergency override, which needs a second approver and an expiry.
2. Allowlist.
3. Permanent block, created by a person.
4. Temporary block that has not expired.
5. Rate limit or challenge.
6. Default allow.

Within one tier the longest prefix wins. If two rules still tie, the stricter action wins. For the partner example, the allowlisted /24 beats the automatic ban on one address inside it. If that partner host is really compromised, a person uses an emergency override. An allow entry skips reputation checks, but it keeps a high safety rate limit.

The gateway checks `expires_at` during the lookup. An expired ban therefore stops working even if the control plane is down. The compiler must not reduce overlapping rules to one precomputed answer, because that answer would be wrong when the top rule expires.

**Cost:** The hash probe takes O(1) expected time. The trie walk is bounded by the address length, 32 or 128 bits. If both take about 2 microseconds, 20,000 lookups per second use about 4% of one core.

**2. Features and windows**

Each key has ten one-minute buckets for the 10-minute window. Adding a bucket and dropping the oldest gives a sliding result with a step of one minute. The 1-hour window uses six ten-minute buckets, so its step is ten minutes. A separate current-second counter catches sudden spikes.

| Feature | What it catches |
|---|---|
| Request rate per endpoint class | Scraping and simple floods |
| Failed logins / login attempts | Password guessing |
| Distinct accounts tried | Use of stolen password lists |
| Share of 4xx and 5xx responses | Scanning for weak endpoints |
| Distinct accounts with a good history | Shared addresses, which lowers risk |
| User reports about accounts created here | Spam |
| Network type and feed labels | Known hosting ranges and proxies |

Count distinct accounts exactly up to a small limit, then switch to a HyperLogLog sketch. With 1,024 registers the standard error is 1.04 / sqrt(1024) = 3.25%. Sketches merge by taking the maximum of each register, which is useful between sites. If 1% of the 5 million keys need sketches of 768 bytes in ten buckets, the extra state is 384 MB.

Use event time and accept records up to 30 seconds late. The stream may deliver a summary twice, so each summary carries (gateway, sequence) and the processor drops repeats.

**3. Rules, score and action**

Start with rules, because they are fast to write and easy to explain. An example is "at least 50 login attempts in 10 minutes, at least 20 accounts, and at least 90% failures". The minimum count matters, since 3 failures out of 3 attempts prove little.

Then add a scorer for the unclear cases.

- **Framing:** Predict the chance that traffic from this prefix on this endpoint class is abusive during the next hour.
- **Labels:** Use confirmed account takeovers, reviewed cases, upheld appeals and confirmed spam. Challenge results are weak labels, because bots can pay people to solve challenges. Labels arrive late, so train on windows that are old enough to be settled.
- **Baseline:** Compare against the rules alone, then logistic regression, then gradient-boosted trees. Trees suit table data and give reasons that a reviewer can read.
- **Offline test:** Split by time and by network, so that one attack does not appear in both training and test data. Report precision at the block threshold and recall at a fixed false positive rate.
- **Online test:** Run the new model in shadow mode, then on a small share of traffic. Watch appeals and good sign-ins.
- **Feedback loop:** A blocked address produces no more behavior, so the model can never learn that it was wrong. On low-risk endpoints, give a small random share of would-be blocks a challenge, and use the results for evaluation.

The base rate explains why the block threshold must be strict. Assume 10 million active addresses, of which 0.5% (50,000) are bad, and a detector that finds 90% of them.

| False positive rate | True detections | False detections | Precision |
|---|---|---|---|
| 0.1% | 45,000 | 9,950 | 81.9% |
| 0.01% | 45,000 | 995 | 97.8% |

A false positive rate of 0.1% sounds good, but almost one block in five would hit an innocent address. So use a high threshold for block, and send the middle band to a challenge or a rate limit.

Penalties grow with repeat offences. A first ban lasts 10 minutes, the next lasts 1 hour, and later bans last 24 hours at most. The offence count decays after 7 quiet days.

**4. Shared, changing and IPv6 addresses**

- **NAT and company proxies:** Mark a prefix as shared when many accounts with a good history use it. For a shared prefix, block only the bad account, device or endpoint, and challenge the rest.
- **Changing addresses:** Short expiry times keep the next owner of an address from inheriting a long ban.
- **IPv6:** One customer usually controls a whole /64, so per-address bans are useless there. Count by /64. Move up to /56 or /48 only when many child prefixes misbehave and few good accounts share the parent. A /48 holds 65,536 /64 prefixes.
- **Spoofing:** A completed TCP handshake shows that the sender can receive replies at that address. Forged headers are the real risk here, and the trusted-proxy rule handles them.

**5. Rate limits inside one site**

A load balancer spreads one address over many gateways, so a local bucket sees only part of the traffic. Each gateway keeps a local bucket and exchanges counts with a regional counter every 100 ms. The extra traffic that gets through is about the attack rate times the delay. An address that sends 10,000 requests per second gets about 1,000 extra requests, which the backend can absorb. A synchronous shared counter would be exact, but it would add a network call to each limited request.

**6. Low and slow attacks**

An attacker can use thousands of addresses with a few requests each. No single IP crosses a threshold, so IP counting alone fails. Count the same events by account under attack, device fingerprint, network number and request pattern. When one account sees failures from many addresses, protect the account with a challenge. Say clearly that IP reputation is one signal among several.

**Trade-offs:**

| Choice | Picked | Alternative | Reason |
|---|---|---|---|
| Where the policy lives | A full copy in each gateway | A remote store with a cache | The policy is about 148 MB. A local copy removes a remote failure from every request. |
| Update method | Ordered deltas plus periodic snapshots | Polling full snapshots | Deltas are fast. Snapshots repair gaps and speed up restarts. |
| Consistency of automatic bans | Eventual | Global agreement per ban | A few seconds of delay cost less than a stopped detector during a partition. |
| Consistency of human rules | Quorum write, asynchronous delivery | Fully asynchronous | These writes are rare, and two people must not overwrite each other silently. |
| Detection method | Rules first, then a scorer | A model only | Rules give quick control in an incident and clear reasons in an appeal. |
| Uncertain cases | Challenge or rate limit | Block | A real user can still get through. |
| Bloom filter in the gateway | Not used | Bloom filter before the table | The full table fits in memory, and it also returns the action and expiry. |

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Control plane is down | Gateways keep the last good policy. Temporary bans still expire by local clock. |
| Stream is slow or down | Existing bans and local rate limits still work. New detection is late, and an alert fires. |
| Gateway misses a delta | It sees a gap in the sequence numbers and fetches a snapshot. |
| Snapshot is corrupt or bad | The gateway checks the signature and size, refuses it and keeps the old one. A valid one is swapped in with one pointer change. |
| New gateway has no policy | It is not marked ready until it has loaded a signed snapshot. |
| Policy module crashes | The endpoint class decides. Public reads fail open with a plain rate limit. Login and sign-up fall back to a challenge. |
| A bad rule blocks real users | Shadow mode, a canary, automatic rollback and a kill switch per site limit the damage. |
| Attackers poison the detector | They may send bad traffic through a shared proxy to get it banned. The shared-address flag and account history protect it. |

**Limit on damage:** Before a new block goes live, the compiler replays it against the last hour of successful signed-in traffic. If it would stop more than 0.1% of that traffic, it needs a person. The system also caps how many new bans automation may create per minute. When the cap is reached, it falls back to challenges and pages the on-call engineer.

Monitor these groups:

- **Speed:** Track lookup p99, ban delay per site, the age of each gateway's policy, and stream lag.
- **Correctness:** Track precision on a reviewed random sample, appeal reversals, and false positives by country, network type and IP version.
- **Effect:** Track failed logins per good login, account takeovers, spam reports and backend errors. A high block count alone does not prove success.
- **Safety:** Track the share of signed-in users who meet a block or a challenge, and alert on sudden jumps.

**Privacy:** Treat an IP address as personal data. Keep raw evidence for 30 days, limit who can read it, and log each read. Plain hashing does not hide IPv4 addresses, because there are only about 4.3 billion of them and an attacker can hash them all. Use a keyed hash with a rotating key for analysis data, and keep the key in a separate service.

**Appeals:** The user gives the case ID. A reviewer sees the evidence, the rule version and the history. A reversal removes the ban, adds a short allow entry and becomes a training label.

**Follow-ups:**

**1. How do you extend it to several data centers?**

Run the full path in every site: gateways, stream, detector, evidence store and distributor. No request waits for another site. Three kinds of data cross the link, and all of them move asynchronously: automatic bans, partial counts for suspects, and human rules.

**2. How do you partition the data?**

Raw events and evidence stay in the site that received the request. Inside a site, the stream is partitioned by client prefix. For global totals, a consistent hash gives each prefix a home site, and the next site on the ring is its backup. The home site only adds up counts, so losing it delays global detection and does not affect requests.

A very hot address can overload one partition. The gateways already reduce it to at most one record per gateway, endpoint class and second, so 35 gateways send at most 35 records per class per second.

**3. How do you catch an address that spreads its traffic over all sites?**

Use the fact that a large total must have a large part. If the global threshold is T and there are D sites, an address that reaches T must reach at least T / D in one site.

1. Take T = 6,000 requests in 10 minutes and D = 5. Each site reports every prefix with at least 6,000 / 5 = 1,200 requests in the window.
2. The home site asks all sites for their counts of that prefix over the same event-time minutes.
3. It adds the counts and compares the total with T. If the total reaches T, it runs the same rules, score and shared-address check as a local detection, and only then publishes an action. A busy office address can pass T and still be allowed.

This finds every address whose total reaches T, as long as all sites answer. The number of reports is also bounded. A site with 240 million requests in 10 minutes can have at most 240,000,000 / 1,200 = 200,000 such prefixes. The rule also works for distinct accounts, because a union is never larger than the sum of its parts. The home site then merges sketches instead of adding counts. A sketch can read low, so I set the local trigger for distinct accounts about 10% below T / D, which is three standard errors of 3.25%.

**4. How do you find the global top-k addresses?**

Merging each site's own top-k list can give a wrong answer. Suppose k = 1. Site 1 counts A = 10 and C = 9. Site 2 counts B = 10 and C = 9. The lists hold only A and B, but C is first with 18.

Two methods fix this. The exact method takes a first round of local lists, computes a lower bound for the kth total, and then fetches every key that could still beat it. The approximate method keeps a Space-Saving summary in each site and merges the summaries. With 1 million counters and 240 million requests, the count error in one site is at most 240. Use top-k for dashboards and investigation. Use the threshold method for bans, because an address is not bad merely for being busy.

**5. How do policies and threat data stay in sync?**

- **Automatic bans:** Each ban belongs to the site that made it, and each site numbers its own log. Other sites replay the log in order. No two sites edit one row, so there is no write conflict. If two sites ban the same address, both entries exist and the priority order picks one.
- **Human rules:** A global policy service commits them with a quorum across sites and gives them rising version numbers.
- **Removal:** A person who clears an address writes an allow entry that outranks bans from every site. This also beats a ban that arrives late.
- **Threat feeds:** One site fetches each feed, checks it and publishes a versioned set. A second site takes over if the first fails. An outside feed raises the score and cannot create a permanent block.
- **Repair:** Sites compare checksums of their policy sets every few minutes and resend the parts that differ.

**6. What happens during a partition or replication lag?**

Each site continues with its last good policy and its own detector. An attacker who moves to a cut-off site is found again there within about 10 seconds if the traffic is heavy enough. Global slow-attack detection is weaker, so the site lowers its local thresholds for challenges while the link is down. Block thresholds stay the same, because less information should not lead to harsher action.

Bans from the lost site expire on time. When the link returns, sites replay the missing log entries and skip those that have already expired. If the global quorum is lost, new human rules wait, but an approved emergency block can be written locally in each reachable site.

**7. What do you give up?**

The design picks availability and low latency over global consistency. The cost is that a banned address may still work in another site for up to about 30 seconds. That is acceptable, because rate limits already bound what one address can do in that time.

**What a strong answer shows at each level:**

These levels are coaching judgment. The reports support two points: one candidate was on a Senior application track, and a design that stays inside one service is capped at Senior.

- **Mid level:** The candidate builds a working path from logs to counters to a blocklist, uses expiry times, and avoids a database call per request.
- **Senior:** The candidate separates the data plane from the control plane and shows the arithmetic. They define rule priority, handle NAT, IPv6 and forged headers, choose fail open or fail closed per endpoint, and give each data center its own path.
- **Staff:** The candidate also proves why the T / D rule misses nothing when counts are exact and shows why merged top-k lists fail. They give each write one owner, limit the damage from a bad rule, and explain the base-rate problem. They cover appeals, privacy, rollout and the teams that own each part.

**Common mistakes:**

- The candidate calls a central store on each request.
- The candidate trusts the leftmost address in the forwarding header.
- The candidate bans single IPv6 addresses, or bans a shared address for a day.
- The candidate stops at the first hash hit and ignores a stronger range rule.
- The candidate adds global agreement to every ban and loses availability in a partition.

**Plan for a 60-minute round:** Spend 5 minutes on questions, 5 on scale, 10 on the request path and rules, and 12 on detection. Then spend 15 on several data centers, 8 on failures and false positives, and 5 on a summary.
