# o051 answer: PC game store and launcher backend (Steam-like)

**Approach:** Split the backend into a small, strongly consistent control plane and a very large, cacheable data plane. The control plane handles orders, entitlements and licenses. The data plane serves immutable, encrypted chunks from a CDN. Show all four systems end to end first, and only then go deep.

**Plan for 60 minutes:**

| Minutes | Work |
|---|---|
| 0 to 5 | Clarify the scope and state the numbers |
| 5 to 15 | Cover entities, APIs and one end-to-end diagram for all four systems |
| 15 to 20 | Walk from browse to launch on the diagram |
| 20 to 35 | Deep dive 1 covers distribution and patches |
| 35 to 48 | Deep dive 2 covers entitlement, launch checks and refunds |
| 48 to 55 | Cover the sale spike, failures and monitoring |
| 55 to 60 | Repeat the walk and name the main trade-offs |

A good opening line is: "I will sketch all four parts first, and then I would like to go deep on distribution and entitlement. Does that match what you want?"

## **Clarify:**

- **Which areas matter most to you?** I assume distribution and entitlement.
- **Do we need offline play?** I assume yes, with a time limit.
- **What is the refund policy?** I assume 14 days and under 2 hours of play.
- **Can users own a game in more than one way?** I assume yes, through a purchase, a gift or a subscription.
- **Can users download before the release date?** I assume yes, because preloading is the best tool against the release spike.
- **What may be stale?** Catalog pages may lag by a minute. Orders and entitlements may not be wrong.

**Functional scope:** Users browse, buy, see a library, download, update, launch and refund. Publishers upload builds and schedule prices.

**Quality targets:**

- Store, library and price reads have a P99 under 200 ms.
- No user is charged twice or refunded twice.
- A real owner is never denied because a cache is behind.
- Downloads already in progress continue during a control plane outage until their token expires.

## **Scale:**

Values marked (assumed) are mine. The interviewer may replace them.

**Store reads:**

- 10M daily users x 50 reads each (assumed) = 500M reads per day.
- 500M / 86,400 s = about 5,800 reads/s on average. A daily peak of 3 times that is about 17,000/s.
- A sale at 100 times the peak gives about 1.7M reads/s.
- With a 99% edge hit ratio, about 17,000 reads/s reach our services. That equals a normal peak with no cache at all.

**Orders:**

- 5% of daily users buy one item (assumed), so there are 500,000 orders per day, or about 6/s.
- The daily peak is about 17/s, and a 100 times sale gives about 1,700/s.
- Each order makes about 5 writes, so the order store takes about 8,700 writes/s. A database sharded by user handles this.

**Entitlements:**

- 100M users x 20 products (assumed) = 2 billion rows.
- 2 billion x 200 bytes = 400 GB, or 1.2 TB with three replicas.

**Launch checks:**

- 10M users x 3 launches (assumed) = 30M per day, or about 350/s on average and 1,000/s at peak.
- If 5M owners start a new game within 10 minutes of release, the rate is about 8,300/s.

**Release-day traffic:** This is the most important number.

- 5M users x 75 GB = 375 PB.
- Spread over 24 hours, that is 375 x 10^15 x 8 / 86,400 = about 35 Tbps on average.
- Squeezed into 6 hours, it is about 139 Tbps.
- A preload spread over 5 days lowers the average to about 7 Tbps.
- At a 99% hit ratio, 35 Tbps at the edge still means about 350 Gbps at the origin. At 99.9%, it means 35 Gbps.
- The release is only one 75 GB object set, so every edge site can hold all of it. Filling 200 sites directly costs 200 x 75 GB = 15 TB. Filling 10 regional shields costs 750 GB at the origin.

**One client:** 75 GB at 100 Mbps takes 6,000 s, or 100 minutes. A token must therefore be renewable during a download.

**Chunks:**

- With 1 MB chunks, a 75 GB build has 75,000 chunks.
- At about 40 bytes per entry, the manifest is about 3 MB.
- 35 Tbps / 8 Mb per chunk = about 4.4M chunk requests/s across the CDN. Our own services must never see these requests.

**Storage:** 100,000 games x 30 GB on average x 1.5 for old versions after deduplication (both assumed) = about 4.5 PB.

**A check on the longer card:** It gives 1M download starts per second during a sale. If each start fetched only 1 GB, demand would be 8 Pbps. The number makes sense only as a short peak of authorization calls. At about 50,000 cached lookups/s per node (assumed), 20 nodes carry it, and I would run 40 for headroom.

## **API:**

All calls carry the user's session. Every call that moves money carries an `Idempotency-Key`.

```text
Store
  GET  /v1/products/{product_id}?region=US
  GET  /v1/campaigns/{campaign_id}?region=US
  POST /v1/orders            {items:[{product_id, price_revision}], region}
                             -> 201 {order_id, state, amount, pay_url, expires_at}
                             -> 409 PRICE_CHANGED {new_quote}
                             -> 409 ALREADY_OWNED
  GET  /v1/orders/{order_id}
  POST /v1/orders/{order_id}/refunds   {order_item_id, reason} -> 202 {refund_id, state}
  POST /internal/payment-callbacks     (signature checked, deduplicated)

Entitlement
  GET  /v1/library?cursor=...
  POST /internal/entitlements:check    {user_id, product_id} -> {allowed, version}

Distribution
  POST /v1/updates:check     {apps:[{app_id, platform, build_id}]}
  POST /v1/downloads         {app_id, build_id, platform, device_id}
                             -> {manifest_url, cdn_hosts[], token, expires_at}
  POST /v1/downloads/{download_id}/token        (renewal)
  GET  {cdn}/depot/{depot_id}/chunk/{hash}      (token checked at the edge)
  POST /v1/depot-keys        {depot_id, build_id, device_id}
                             -> {decryption_key}   (needs a grant, and refused before release)

Launch
  POST /v1/launch-tickets    {app_id, device_id, nonce} -> {ticket, expires_at}
  POST /v1/offline-licenses  {app_id, device_id} -> {license, expires_at}

Publisher
  POST /v1/apps/{app_id}/builds
  POST /v1/builds/{build_id}/rollout   {branch, percent}
  POST /v1/prices            {product_id, region, amount, effective_from, effective_to}
```

## **Data model:**

A **product** is what a user buys. An **app** is what a user runs. A **depot** is a group of files for one platform or one DLC. A bundle maps one product to several apps. For a download or a launch, the authorizer finds every product that contains the app and accepts an active grant for any of them.

| Entity | Main fields | Store |
|---|---|---|
| Product | product_id, publisher_id, app_ids, status | Relational, plus a search index |
| PriceSnapshot | (product_id, region, revision), amount, effective_from, effective_to | Relational, cached at the edge |
| Order | order_id, user_id, idempotency_key, state, amount, currency, expires_at | Relational, sharded by user_id |
| OrderItem | order_item_id, order_id, product_id, price_revision, amount | Same shard as the order |
| PaymentAttempt | attempt_id, order_id, provider_ref (unique), state | Same shard as the order |
| Refund | refund_id, order_item_id, amount, idempotency_key, state, provider_ref | Same shard as the order |
| LedgerEntry | entry_id, order_id, type, amount, created_at (append only) | Same shard as the order |
| EntitlementGrant | (user_id, product_id, source_type, source_id), status, version, granted_at, revoked_at | Same shard as the order |
| Outbox | event_id, type, payload, published_at | Same shard as the order |
| LibraryItem | (user_id, app_id), name, cover, last_played | Key-value read model |
| Build | build_id, app_id, platform, version, manifest_id, state | Relational |
| BranchPointer | (app_id, platform, branch), build_id, previous_build_id, percent | Relational, cached briefly |
| Manifest | manifest_id, files with path, size, permissions and chunk hashes, signature | Object storage, immutable |
| Chunk | hash, size, encrypted bytes | Object storage, immutable |

**Why a grant has its own source:** The obvious key is `(user_id, product_id)` with one status. It breaks when a user has the same game through a subscription and a purchase, because a refund of the purchase would remove both. I store one grant per source. The user has access when any grant is active.

**Constraints that protect money:**

- `UNIQUE (user_id, idempotency_key)` on orders stops a double submit.
- `UNIQUE (provider_ref)` ties each provider payment to one attempt. The callback changes that attempt only if it is still pending, so a repeated callback does nothing.
- One open order per user and product stops two devices from buying the same game twice under different idempotency keys. A gift for another user is exempt. The grant transaction checks ownership again, and a payment for a game that the user has already bought is refunded.
- One open or completed refund per order item stops a double refund.
- We send `user_id` and `attempt_id` to the provider as metadata, so a callback goes straight to the right shard.

## **Architecture:**

```text
                        +------------------+
                        | Launcher / Web   |
                        +--+------------+--+
          small JSON calls |            | large files
                           v            v
        +----------------------+     +------------------------+
        | Edge: page and price |     | CDN edge (many vendors)|
        | cache, waiting room  |     | checks token, serves   |
        +----------+-----------+     | encrypted chunks       |
                   v                 +-----------+------------+
        +----------------------+                 v
        | API gateway, limits  |        +----------------+
        +--+-----+-----+----+--+        | Origin shield  |
           |     |     |    |           +-------+--------+
           v     |     |    v                   v
     +---------+ |     | +-----------+  +----------------+
     | Catalog | |     | | Download  |  | Object storage |
     | Pricing | |     | | and launch|  | chunks,        |
     | Search  | |     | | authorizer|  | manifests      |
     +---------+ |     | +-----+-----+  +-------^--------+
                 v     v       |                |
        +----------+ +---------v--+     +-------+--------+
        | Orders,  | | Entitlement|     | Build pipeline |
        | payments,| | service +  |     | scan, chunk,   |
        | refunds  | | cache      |     | encrypt, sign  |
        +----+-----+ +-----+------+     +-------^--------+
             v             v                    |
        +----------------------------+     Publisher upload
        | Commerce DB, by user_id    |
        | orders, ledger, grants,    |
        | outbox                     |
        +-------------+--------------+
                      v
        Event bus -> library view, cache updates,
                     email, analytics, audit archive
```

**End-to-end walk:** Learn this part by heart, because the interviewer is likely to ask for it.

1. **Browse:** The edge serves the page and the price snapshot. It misses rarely.
2. **Order:** The client sends `POST /orders` with the price revision that it saw. The order service checks that revision against the pricing database and creates the order as `PENDING_PAYMENT`.
3. **Pay:** The user pays at the provider. The provider calls us back.
4. **Grant:** One database transaction marks the order `PAID`, writes the ledger entry, inserts the grant and writes the outbox event.
5. **Library:** A consumer updates the library view. The confirmation page reads the grant directly, so the user never waits for this consumer.
6. **Download:** The authorizer checks the grant and returns a signed manifest URL and a token for the right depots. The client pulls chunks from the CDN.
7. **Launch:** The launcher asks for a launch ticket. The authorizer checks the grant again and signs a short ticket. The game or its wrapper verifies the signature and starts.

## **Deep dives:**

### Deep dive 1: distribution and patches

**Build pipeline:** The publisher uploads a build. The pipeline scans it, splits it into chunks, compresses and encrypts them, and names each chunk by its hash. It uploads only the chunks that the depot does not have. It then writes a signed manifest. A build is visible only when a branch pointer such as `stable` moves to it. All data is immutable, so a rollback only moves the pointer back.

**Download steps:**

1. The client gets the manifest and verifies its signature.
2. It compares the manifest with the chunks on disk and lists the missing ones.
3. It downloads chunks in parallel from the best CDN host and changes host after repeated errors.
4. It checks the hash of each chunk and records it in a local journal. A restart reads the journal and continues.
5. It builds the new files in a staging folder, verifies them, and then swaps them in with a rename. A crash leaves either the old version or the new one.

**Patch choices:**

| Method | Download size | Cost | When I use it |
|---|---|---|---|
| Full package | Largest | Simplest | First install |
| Changed files | Large when a game packs its assets into huge files | Simple and safe | Many small files |
| Changed chunks | Close to the real change | Manifest compare, and some work on the client | Default |
| Binary delta | Smallest | One delta per old and new version pair, more CPU, needs exact old bytes | Hot fixes on very large files |

**Example:** If 3% of the chunks in a 75 GB build change, the patch is 2.25 GB. For 5M users, that is about 11 PB instead of 375 PB.

**Chunk boundaries:** Fixed 1 MB blocks are simple. One inserted byte near the start of a file moves every later block, and then every hash changes. Content-defined chunking picks boundaries from the data, so only nearby chunks change. I use it for large packed files.

**Delta explosion:** With 20 old versions, there are 20 possible deltas to the newest one. I build deltas only from the last two versions. Everyone else uses chunks.

**Absorbing a release:**

1. **Preload:** Encrypted chunks go out days early. At release time, the client asks only for a small decryption key. Five million keys in 10 minutes is about 8,300 requests/s.
2. **Warm the edge:** We push the build to the shields and the large edge sites before the preload opens.
3. **Stagger:** The launcher starts background preloads at a random time in a window. A user who presses the download button goes first.
4. **Origin shield:** Many edge misses for one chunk become one origin read.
5. **Several CDNs:** The authorizer returns a ranked host list. We change the weights by region when one vendor slows down. Capacity is booked in advance.
6. **Staged patches:** A patch goes to 1%, 10%, 50% and then 100% of clients. We stop when crash or patch errors rise. Security fixes skip most of the wait.

**Learning about updates:** Clients poll every 30 minutes with random jitter. Even 10M connected clients make only about 5,600 calls/s. For urgent fixes, a push message tells clients to poll sooner. The push is a hint, so losing it does no harm.

**Protecting links:** The token is signed and holds the user, device, depot IDs and expiry. It covers a path prefix, so one token works for all chunks of a depot. It lasts one hour and the client renews it. The edge verifies the signature without calling us. I do not bind it to an IP address, because laptops change networks. A leaked token gives an outsider only encrypted chunks. The decryption key needs its own entitlement check.

### Deep dive 2: entitlement and launch checks

**Grant in one transaction:** Orders and grants share a shard key, `user_id`. A paid order and its grant commit together, so "paid but not owned" cannot occur after the callback is processed. The alternative sends an `OrderPaid` event to a separate entitlement database. That decouples the services, but it adds a delay in which a buyer owns nothing. A gift crosses two users, so it does use the outbox and an idempotent consumer.

**Checks that never deny a real owner:** The cache holds only positive answers, for 60 seconds.

```python
def is_entitled(user_id, product_id):
    if cache.get((user_id, product_id)):
        return True
    # A miss is never a denial. Ask the authoritative copy.
    grants = commerce_db.primary(user_id).active_grants(user_id, product_id)
    if grants:
        cache.set((user_id, product_id), True, ttl_seconds=60)
        return True
    return False
```

Revocation deletes the cache entry after commit. A read that raced with the deletion can put the old answer back. The 60-second lifetime limits that error. If 60 seconds is too long, the cache can keep the newest grant version and refuse an older write. Payment and launch of strict online games read the primary directly.

**Launch ticket:** The launcher sends a random nonce. The service checks the grant, and it returns a ticket signed with a private key. The ticket holds the user, app, device, nonce and an expiry of 5 minutes. The game wrapper verifies it with a public key. An online game server verifies the ticket again, because a client that the user controls can be modified.

**Offline license:** The launcher keeps a signed license that is tied to a device key. It refreshes the license whenever it is online.

- It lasts 3 days while the purchase is refundable, and 14 days after that.
- A user can set the clock back. The launcher stores the latest time it has seen and refuses to go behind it. This stops casual abuse only.
- If our launch service is down, the launcher uses this license. An outage on our side then does not stop paying users.

### Deep dive 3: refunds

```text
REQUESTED -> ELIGIBLE -> ACCESS_SUSPENDED -> PROVIDER_PENDING
                                               |-> REFUNDED -> REVOKED -> COMPLETED
                                               |-> FAILED   -> access restored
```

`REFUNDED` and `REVOKED` are separate names for the audit trail, but step 5 writes both in one transaction.

1. The service checks the policy and creates the refund row with its unique key.
2. It suspends this one grant before it calls the provider. This closes the period in which a user could keep playing while money moves back.
3. It calls the provider with `refund_id` as the idempotency key.
4. A timeout means that the result is unknown. The worker asks the provider for the state, and it never creates a second refund.
5. On success, one transaction writes the ledger entry, revokes the grant and writes the outbox event. The library removes the game, and token renewal stops.

A subscription grant for the same game stays active, because it has a different source. A download token can live for up to one hour after the refund, and an offline license for up to 3 days. I would state both limits to the interviewer as product choices.

**Security summary:** Internal services authenticate each other with mutual TLS, and sensitive data is encrypted at rest. Token and key requests have a rate limit per account. Unusual numbers of devices or locations on one account trigger a review for sharing. The audit log records payments, provider callbacks, grant changes and refunds.

### Deep dive 4: the sale spike

**What is cached:** Product pages, images, campaign pages and price snapshots are cached at the edge. Personal data, such as the wish list, loads in a separate call. This keeps the main page the same for all users in a region.

**Prices at the boundary:** Each snapshot holds the current price and the next scheduled price, with their times. We publish it hours before the sale. The edge chooses the right one from its own clock, so the start of the sale needs no mass cache purge. The cache lifetime is the smaller of 60 seconds and the time left before the next change. An emergency price fix sends a purge, and the 60-second limit covers a lost purge.

**Stampede control:** The edge merges identical misses into one request, adds jitter to lifetimes, and can serve an old page while it refreshes. It must not serve an old price after its `effective_to` time. In that case, the page shows "see price at checkout".

**What is never decided from a cache:** Order creation reads the price from the pricing database or from its strongly consistent copy. A changed revision returns `409 PRICE_CHANGED` with a new quote. The user is never charged an amount that they did not see.

**Protecting checkout:**

- A waiting room at the edge admits users to checkout at a set rate. The store pages stay open to all.
- Each user has a request limit, and each provider has a concurrency limit and a circuit breaker.
- There is no limited stock, so a wait is annoying but nobody misses the item. We can also say that the price holds for users in the queue.
- We turn features off in a fixed order: recommendations, reviews and then live search ranking. Launch and download run in separate pools, so a sale cannot stop people from playing.

## **Trade-offs:**

| Decision | Choice | What I give up | When I would change it |
|---|---|---|---|
| Orders and grants | Same shard, one transaction | Two domains share a database | Separate teams or stores need independent scaling |
| Refund order | Suspend first, then pay back | A user loses access during a failed refund | Policy says that access must last until the money returns |
| Entitlement cache | Positive answers only | Extra primary reads on misses | Attackers flood the miss path, and then I add rate limits |
| Chunk size | 1 MB | 75,000 requests per install | Patches are rare, and then 4 MB lowers overhead |
| Deltas | Only for selected files | Some patches are larger | Hot fixes on huge files dominate traffic |
| Token | One hour, per depot | A stolen token works for up to an hour | Abuse grows, and then I shorten it |
| Offline license | 3 or 14 days | Some play after a refund | A publisher demands always-online play |
| Sale prices | Published early with times | Upcoming prices could leak from the cache payload | Leaks matter, and then the edge keeps the next price private |

## **Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| Payment callback is lost | The order stays pending | A reconciliation job queries the provider for old pending orders |
| Callback arrives twice | Nothing | The attempt is no longer pending, so the second one changes nothing |
| Two payment attempts succeed for one order | The user is charged twice for a short time | The order accepts the first success, and the other attempt is refunded automatically |
| Download authorizer is down | New downloads wait | Running downloads continue until the token expires. Clients keep their journal and retry with backoff |
| Payment succeeds after the order expired | A charge without a game | Grant the game if the price still holds. Otherwise refund automatically |
| Event bus is behind | The library view is late | The library page merges recent grants from the primary |
| Commerce shard fails over | Checkout pauses for some users | Use a synchronous replica. Launch falls back to offline licenses |
| One CDN vendor slows down | Slow downloads | Clients change host, and the authorizer moves traffic |
| Bad patch | Crashes | Stop the rollout and move the pointer back |
| Corrupt chunk | A hash check fails | Fetch it from another host and report the bad object |
| Signing key leaks | Forged tokens | Rotate keys by key ID, and keep the old key only for its short overlap |

**Regions:** Each user has a home region for orders and grants. Catalog, prices, manifests and library views are replicated for reading everywhere. The audit log is append only and is copied to locked storage.

**Metrics with alerts:**

- **Money:** I watch checkout success rate, orders pending for more than 10 minutes, and differences between our ledger and the provider. Any difference pages someone.
- **Entitlement:** I watch paid orders without a grant, denial rate, and denials that a later check reverses. The first and the last should be zero.
- **Distribution:** I watch edge hit ratio, origin traffic, download speed by region and vendor, and patch failure rate by build.
- **Store:** I watch P99 latency, price age after a sale boundary, and waiting room length.
- **Events:** I watch outbox age and consumer lag.

**Test before a sale:** Replay last year's traffic shape at the planned peak, fail one CDN vendor, and move one database shard to its replica.

## **Follow-ups:**

1. **How does the full flow work?** Use the seven steps under Architecture. Name the store of truth at each step.
2. **How do you manage the catalog and libraries?** The catalog is relational with a search index and edge cache. The library is a read model that is built from grants, and it can be rebuilt from them. Installed versions stay on the client, which sends them in the update check.
3. **How do you cache promotions?** Publish snapshots early with start and end times, let the edge switch by time, and check again at order creation.
4. **How do you ship patches fast?** Send only changed chunks, warm the edge, push a hint to poll, and roll out in stages.
5. **What does the ownership check do at launch?** Online, it issues a signed 5-minute ticket. Offline, it uses a license tied to the device.
6. **How do refunds stay consistent?** A durable state machine suspends the grant, refunds once with a stable key, and then revokes.
7. **What if two games share the same engine files?** Deduplication across depots would save storage. It also lets one publisher's token or key reach shared data, so I deduplicate only inside a depot.
8. **How do you support family sharing?** Add a grant with the source type `FAMILY` and a limit on simultaneous sessions. A session service with a renewed lease enforces the limit.
9. **What if daily users double to 20 million?** Average reads and launches double. The shard count grows, and the design stays the same.
10. **What would you build first?** I would build orders, grants, chunked downloads with one CDN, and launch tickets. Binary deltas, a second CDN and automatic staged rollout come later.

## **What a strong answer shows at each level:**

The reports do not tag a level, so this ladder is my own judgment.

- **Entry level:** The answer covers all four systems, uses a CDN for large files, and stores orders and ownership in a database. It mentions idempotent payment with a hint.
- **Mid level:** The answer adds the traffic arithmetic, chunked and resumable downloads, signed tokens, a price check at checkout and a refund flow. It names what may be stale.
- **Senior:** The answer sets the scope early and keeps an end-to-end picture. It handles unknown payment results, the race between a cached grant and a refund, preloading, patch trade-offs and offline limits without being asked.
- **Staff:** The answer questions the given numbers, separates failure domains so that a sale cannot block play, and explains cost through hit ratio and patch size. It turns offline access after a refund into an explicit product decision and gives a build order.
