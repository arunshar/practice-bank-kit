# b108: Real-time auction bidding, design answer

**Short version:** Each auction is one ordered sequence of bids that drives a small state machine. The API appends each bid to a Kafka log that is partitioned by auction. One processor per partition decides the bids in log order and commits each decision, the new auction state and its log position in one MySQL transaction. Redis and the push gateways only carry copies of committed state, so losing them can delay a screen but can never change a winner.

The source confirms the requirements and a similar architecture with Kafka, MySQL, Redis and an SSE server. It gives no numbers. Every number here is an assumption from `question.md`, or it is computed from one. I have not load-tested this design.

**Plan for the 60 minutes:** I would spend 5 minutes on questions, 5 on scale, and 10 on the API and data model. The architecture and the bid path get 15 minutes, deep dives get 20, and failures and trade-offs get the last 5.

## **Clarify:**

Ask these questions first, and offer a default for each one. The source names questions 3 to 5 as points that the candidate should settle.

1. What kind of auction is it? I assume an open ascending auction with a fixed increment.
2. How does it close? I assume a fixed end time that a late bid extends by 15 seconds.
3. What is a stale bid, and what does the bidder hear? I assume two cases. A bid below the current minimum gets `TOO_LOW` with the new minimum, and a bid stored at or after the end gets `CLOSED`. The time comes from the server's log, because client clocks can be wrong or forged.
4. What happens when a client sends a bid twice? I assume that each bid carries an idempotency key, and that the second call returns the first decision.
5. What does "close exactly once" mean? I assume one durable move from `OPEN` to a final state, one winner and one event for the payment service.
6. How large is the busiest auction? I assume 5,000 bids per second and 1 million watchers.
7. Must every watcher see every bid at once? I assume that each update carries the latest price and the 5 newest accepted bids, while the stored history keeps every bid.
8. May the bid call answer later when the system is slow? I assume yes, as long as the client can look up the decision.
9. Do we collect the payment here? I assume that we only publish the winner.

I would write these four rules on the board, because every later choice protects one of them:

- **One order:** Each auction has exactly one order of bids, and replaying that order gives the same winner.
- **Rising price:** Each accepted bid is at least one increment above the last one. Only an administrator's void can lower the price.
- **No lost decision:** A client hears "accepted" only after the decision is durable.
- **One winner:** An auction closes once, and no bid is accepted after that.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Active auctions on average | 2 million x 600 s / 86,400 s | about 13,900 |
| Active auctions at peak | 13,900 x 5 | about 70,000 |
| Bids per day | 2 million x 100 | 200 million |
| Bids per second on average | 200 million / 86,400 | about 2,300 |
| Bids per second at peak | 2,315 x 10 | about 23,000 |
| Bids per second in a normal auction at peak | 23,000 / 70,000 | about 0.33 |
| Open connections at peak | 70,000 x 100 + 1 million | 8 million |
| Push gateways | 8 million / 100,000 per node = 80, plus one spare zone of three | 120 nodes |
| Page opens, if a visit lasts 2 minutes | 8 million / 120 s | about 67,000 per second |
| Pushes for normal auctions | 23,000 x 100 | 2.3 million per second |
| Pushes for the hot auction without merging | 5,000 x 1 million | 5 billion per second |
| Pushes for the hot auction with 5 updates per second | 5 x 1 million | 5 million per second |
| Total push payload | 7.3 million x 600 bytes | 4.4 GB/s, or about 35 Gbps |
| Push payload per gateway | 35 Gbps / 120 nodes | about 0.3 Gbps |
| Pushes for the hot auction in its last 30 seconds, with 10 updates per second | 10 x 1 million | 10 million per second |
| Bid history per day | 200 million x 300 bytes | 60 GB |
| Bid history per year | 60 GB x 365 | 22 TB, or 66 TB with three copies |

The push rows assume that every bid is accepted, so they are upper bounds. An update has about 200 bytes of state and 5 bids of about 80 bytes each. The payload rows leave out protocol and encryption overhead.

Three conclusions follow from this table:

- **The total write rate is ordinary:** A sharded SQL database can store 23,000 small rows per second when it writes them in batches.
- **The hot auction is the hard write problem:** Its bids depend on each other, so adding machines does not split the work. One writer must decide them quickly.
- **Fan-out is the hard read problem:** The service must merge updates before it sends them. Merging cuts the hot auction from 5 billion to 5 million messages per second.

## **API:**

```text
POST /v1/auctions/{id}/bids
  Idempotency-Key: <uuid>
  {"amount_minor": 11000, "currency": "USD"}

  200 {"bid_id", "decision": "ACCEPTED", "price_minor", "version", "end_at"}
  200 {"bid_id", "decision": "REJECTED", "reason": "TOO_LOW", "min_next_minor"}
  202 {"bid_id", "decision": "PENDING"}          the decision is not ready yet
  422 the key was used before with a different amount
  429 the bidder is over the rate limit
  503 the log did not confirm the bid, so retry with the same key

GET /v1/auctions/{id}                            current state and version
GET /v1/auctions/{id}/bids?before_seq=&limit=50  history, newest first
GET /v1/auctions/{id}/bids?after_seq=&limit=50   history that a client missed
GET /v1/auctions/{id}/transitions                every state change, with its cause
GET /v1/auctions/{id}/bids/{bid_id}              one decision, for the bidder only
GET /v1/auctions/{id}/stream                     SSE, with Last-Event-ID as the version
GET /v1/auctions/{id}/ws?after_version=          WebSocket, same events, busy final window only

event: state
id: 47
data: {"price_minor":11000,"leader":"j***n","bid_count":46,"end_at":"...","status":"OPEN",
       "recent_bids":[{"seq":81,"bidder":"j***n","amount_minor":11000,"at":"..."}, ...]}
```

- **A rejected bid returns 200:** The request worked, and the decision is a normal business result. Error codes are left for failures.
- **The server builds the bid ID:** It is a hash of the auction, the bidder and the idempotency key. A retry therefore always points to the same bid.
- **Each event carries the full state and the 5 newest accepted bids:** A client can miss events and still show the right price after the next one. `bid_count` is the number of accepted bids so far. If it rises by more than 5 between two events, the client knows that it missed some bids, and it can read them with `after_seq`.
- **Reasons are explicit:** They are `TOO_LOW`, `CLOSED`, `NOT_STARTED`, `ALREADY_LEADING` and `NOT_REGISTERED`.

## **Data model:**

The decision store is a MySQL database that replicates each commit synchronously to a second zone. It is sharded by log partition, so one partition's data always sits in one shard and one local transaction can cover it.

| Table | Key | Main columns |
|---|---|---|
| `auctions` | `auction_id` | `partition_id`, `seller_id`, `status`, `start_price`, `increment`, `reserve`, `price`, `leader_id`, `winning_bid_id`, `start_at`, `end_at`, `max_end_at`, `version`, `epoch` |
| `bids` | `(auction_id, seq)`, unique `(auction_id, bid_id)` | `bidder_id`, `amount`, `decision`, `reason`, `end_at_after`, `logged_at`, `log_offset` |
| `auction_transitions` | `(auction_id, version)` | `from_status`, `to_status`, `cause`, `end_at`, `winning_bid_id`, `logged_at`, `log_offset` |
| `refused_bids` | `bid_id` | `auction_id`, `bidder_id`, `amount`, `reason`, `refused_at` |
| `partition_progress` | `partition_id` | `next_offset`, `last_logged_at` |
| `outbox` | `(partition_id, id)` | `event_type`, `payload`, `sent_at` |

- **`bids` is append-only:** It holds accepted and rejected bids that reached the log. A void adds a new record and changes no old row.
- **`refused_bids` completes the history:** It holds bids that the API refused before the log. The two tables together hold every bid, as the requirement asks. A call that fails the login, the format check or the rate limit does not count as a bid.
- **`auction_transitions` stores the state machine:** It gets one row for each change of `status`, in the same transaction as the change. An extension without a bid, such as the one after an outage, also gets a row. The `auctions` row shows where the auction is now, and this table shows how it got there.
- **`version` orders the visible states:** It rises by one on each change that a watcher can see. `epoch` rises only when an administrator voids a bid.
- **Retention:** Rows stay in SQL for 90 days, which is 5.4 TB, or about 340 GB on each of 16 shards. Older rows move to object storage in a columnar format.
- **A user's own bid list** needs a different key. A change stream feeds a separate table that is sharded by `bidder_id`, and that table can lag by a few seconds.
- **Redis keeps a copy:** The key `auction:{id}` holds the current state, its version and the newest 100 accepted bids. A small script writes it only when the epoch and version are newer.

## **Architecture:**

```text
                       BID PATH (ordered and durable)

 bidder --REST--> Bid API --append--> Log, partitioned by auction (3 copies)
    ^             (auth, limits,              ^            |
    |              price filter)              |            v  in log order
    |                  ^                  heartbeats   Bid processor
    |                  |                 every 250 ms  (one per partition)
    +---- decision ----+                                   |
                       |                                   v  one transaction
                       |               MySQL shard: bids + state + offset + outbox
                       |                                   |
                       +------- after the commit ----------+
                                                           |
          +------------------------------------------------+
          |                                                |
          v  best effort                                   v  reliable outbox
   Redis state cache + sharded pub/sub             winner, payment, notices,
          |                                         user bid list, archive
          v
   Push gateways (latest state per auction, merged)
          |
          +--SSE--> watchers   (WebSocket in a busy final window)

                       WATCH PATH (fast, may skip versions)
```

**Names in the reported design:** The Bid API is the auction service, the bid processor is the bid worker, and the push gateways are the SSE server. The roles are the same.

**The path of one bid:**

1. The API checks the login, the registration, the rate limit and the amount format.
2. It compares the amount with the cached price. If the bid looks too low, it reads the bid ID and the current price from the SQL primary. It returns any stored decision, and it rejects the bid only if the price in SQL confirms that the bid is too low. It stores such a refusal before it answers.
3. It appends the bid to the auction's log partition and waits until at least two copies hold it.
4. The processor reads the bid in log order and decides it in memory.
5. The processor commits the bid, the new auction state, the next log offset and any outbox event in one transaction.
6. After the commit, it sends the decision to the waiting API server over a Redis reply channel, updates the cached state and publishes it.
7. The API answers the bidder. If no decision arrives within 800 ms, it returns 202, and the client looks up the bid ID.

**Latency budget for a decision:** The log append takes about 10 ms, waiting in a batch takes up to 10 ms, and the commit takes about 10 ms. The internal reply adds a few milliseconds. The rest of the 300 ms target covers the mobile network and short queues. These are planning values that a load test must confirm.

## **Deep dives:**

### 1. One order for each auction

A replicated log such as Kafka keeps order inside one partition, so all commands for one auction go to one partition. Create, bid, void and cancel are all commands in the same log. I would use 256 partitions, which gives about 90 bids per second for each one at peak.

The API does not choose the partition with a plain hash at send time. It reads `partition_id` from the auction, and that value never changes while the auction is open. If the partition came from a hash, adding partitions later would send new bids of a live auction to a different partition and break the order.

"First" means first in the log. Two bids from different API servers can be in flight together, and the partition leader puts one before the other. The stored offset is the proof for a later dispute. I would tell the interviewer that this is fair by arrival at the server, and that a bidder with a slow network is still at a disadvantage.

### 2. The state machine, the decision and the commit

An auction is a small state machine, and each log record can move it.

| From | To | Cause |
|---|---|---|
| none | `SCHEDULED` | a create command |
| `SCHEDULED` | `OPEN` | the log time reaches `start_at` |
| `OPEN` | `OPEN` | an accepted bid, an extension after an outage, or a void |
| `OPEN` | `SOLD` | the log time reaches `end_at`, and the price meets the reserve |
| `OPEN` | `UNSOLD` | the log time reaches `end_at` with no bid or with a price below the reserve |
| `SCHEDULED` or `OPEN` | `CANCELLED` | an administrator's command |

`SOLD`, `UNSOLD` and `CANCELLED` are final. No record moves an auction out of a final state, and that is why it can close only once. Changes of `status` and extensions without a bid go to `auction_transitions`. An accepted bid leaves the status at `OPEN`, and its row in `bids` stores the amount and the end time after the bid. A void adds a record there too. The two tables together can rebuild every state of an auction.

The decision depends only on the log and the earlier state, so a replay gives the same result.

```text
apply(record):
    now = max(last_logged_at, record.logged_at)
    gap = now - last_logged_at
    last_logged_at = now

    open every SCHEDULED auction with start_at <= now
    if gap > 5 s:                      # the log was unavailable
        for every OPEN auction:
            move end_at and max_end_at by min(gap, now - start_at)
    close every OPEN auction with end_at <= now      # SOLD or UNSOLD
    if record is a heartbeat: return

    a = state[record.auction_id]
    if record.bid_id was already decided: return that decision   # 422 if the amount differs
    if a.status is SCHEDULED:           reject NOT_STARTED
    if a.status is not OPEN:            reject CLOSED
    if a.leader_id == record.bidder_id: reject ALREADY_LEADING
    minimum = a.start_price if a has no bids else a.price + a.increment
    if record.amount < minimum:         reject TOO_LOW

    accept: set price, leader and version
    if a.end_at - now < 15 s:
        a.end_at = min(max(a.end_at, now + 15 s), a.max_end_at)
```

The processor first looks up the batch's bid IDs in SQL, so it recognizes a retry of an old bid even after a restart. It then applies the batch to a working copy and runs one transaction:

```sql
BEGIN;
UPDATE partition_progress
   SET next_offset = :new_offset, last_logged_at = :now
 WHERE partition_id = :p AND next_offset = :expected_offset;
-- Zero updated rows mean that another processor was faster, so roll back and reload.
INSERT INTO bids ...;      -- all decisions in the batch
UPDATE auctions ...;       -- one row for each changed auction
INSERT INTO auction_transitions ...;   -- changes of status, and extensions without a bid
INSERT INTO outbox ...;    -- accepted, closed and voided events
COMMIT;
```

The offset check does two jobs. It makes each log record count once, because the decision and the position move together. It also stops an old processor that still believes it owns the partition, because its expected offset no longer matches.

If the transaction fails, the processor throws away the working copy and loads the committed state again. It never publishes anything before the commit.

A commit of 10 ms allows about 100 commits per second on one partition. The hot auction then needs 5,000 / 100 = 50 bids in each batch, which is a small batch. Batches with only heartbeats and no state change save their position every 5 seconds, so idle partitions add little load.

**Two ways to keep the highest bid rising:** The source accepts either one, and I would name both.

- **One point of order:** The processor is the only writer of an auction, and the log gives the order. The offset check protects this rule when two processors run by mistake. This is my choice, because it also handles the hot auction.
- **Conditional updates in MySQL:** Any server may write, and the database refuses a bid that does not raise the price. No log is needed for correctness, but every bid of an auction waits for the same row lock.

```sql
UPDATE auctions
   SET price = :amount, leader_id = :bidder, version = version + 1
 WHERE auction_id = :id AND status = 'OPEN'
   AND start_at <= NOW(3) AND NOW(3) < end_at
   AND (leader_id IS NULL OR leader_id <> :bidder)
   AND :amount >= IF(leader_id IS NULL, start_price, price + increment);
-- Zero updated rows mean that the bid is rejected. Insert the bid row in the same transaction.
-- The extension of end_at is left out here.
```

In the second way, a job opens and closes auctions with the same kind of statement. It moves an auction to `SOLD` only if the status is still `OPEN` and the end time has passed. The condition on the status lets only one attempt succeed.

### 3. The hot auction

One auction cannot be split across writers, because each decision needs the result of the one before it. I would use four measures.

- **Filter at the API:** Redis receives a price only after the commit, so a cached price can be old but never too high. A new bid below the cached minimum is certain to lose, and the API can reject it without using the log. When many people bid at once, this can remove a large share of the losing bids.
- **Check for a retry before a filter rejection:** An accepted bid raises the price, so its own retry is now below the minimum. A filter that looked only at the price would tell the winner `TOO_LOW`. The API therefore reads the bid ID and the price in SQL first. The cached price is written after the commit, so any bid that was decided before that price is already in SQL. These are point reads that do not wait for the auction's writer.
- **Limit each bidder:** A person gets a few bids per second for each auction. Extra calls receive a 429.
- **Use dedicated workers:** An auction that is expected to be large gets its own partition and its own processor before it opens. A small auction then never waits behind it.

**Dedicated workers or finer queues:** More partitions for everyone make each queue smaller, so fewer auctions share one worker. That helps when several medium auctions land on the same partition. It does nothing for one huge auction, because its bids still need one queue. A dedicated worker removes its neighbors and gives it a full commit loop. An auction can also become hot without a warning while it is open. Its partition is then fixed, but one machine usually runs several processors. I would move the other partitions to other machines, so the hot one has a machine to itself and no bid changes its log.

The requirement says that all bids are stored, so a refused bid is not dropped. The API appends it to a second log that is partitioned by bid ID, and a worker copies it to `refused_bids`. That log needs no order within an auction, so it scales with more partitions and adds no load to the processor of the hot auction.

A retry of a refused bid normally hears the same answer, because the price only rises. The filter depends on that rising price, and a void can lower it. The administrator tool therefore switches the filter off for that auction before it appends the void. Otherwise a retry could hear `TOO_LOW` while the log later accepts the same bid behind the void. While the filter is off, the API also looks up the bid ID in `refused_bids`, so a retry of an old refusal still hears its first answer. The void's commit raises `epoch` and rewrites the cache, and the filter returns a few seconds later. If Redis then loses that write, the cached price is too high, and the check against the price in SQL prevents a wrong rejection.

### 4. Closing an auction exactly once

A timer in one server is risky, because it can fire late or fire twice, and it can race with a last bid. I would let the log decide the time.

The log stamps each record when the partition leader stores it. In Kafka this is the `LogAppendTime` setting, which must be switched on because the default uses the sender's time. The processor compares that stamp with `end_at`, and it never reads its own clock. A small service also writes a heartbeat to each partition every 250 ms, which is 256 x 4 = 1,024 records per second. An auction with no late bids therefore closes at the next heartbeat.

A bid stored before the end counts even if the processor reads it several seconds later. A bid stored at or after the end is rejected, because the close happens first in the same `apply` call. The closing transaction sets the winner, writes the move to `SOLD` or `UNSOLD`, and adds one `AuctionClosed` event to the outbox. A replay after a crash either finds the final state and does nothing, or runs the whole transaction for the first time. The outbox can deliver its event more than once, so the payment service uses `auction_id` as its idempotency key.

If the stamps of two records are more than 5 seconds apart, the partition was unavailable, because heartbeats should have arrived. Nobody could bid in that time, so the rule moves the end of each running auction by the time that it lost. An auction that has not started keeps its schedule. A stopped heartbeat service can also cause this in a quiet partition. In that case an auction runs a little longer, which is the safer error. I run two heartbeat writers, and duplicates are harmless.

The brokers need synchronized clocks. A new partition leader can have a clock that is slightly behind, so the `max` in the code keeps time from moving backward.

### 5. Pushing the price to watchers

**SSE for normal updates:** Bids already use REST, so the live channel carries data in one direction only. SSE runs over normal HTTP, and the browser reconnects by itself and sends the last event ID. A mobile app that already holds a WebSocket for chat should reuse it for these events.

**WebSocket for a busy final window:** The source allows a switch for the last 30 seconds of a very busy auction. I would offer it under clear rules.

- **Who switches:** Only an auction that passes the limit for a busy final window in `question.md` does.
- **How it switches:** At 60 seconds before the end, the gateway sends an event with the WebSocket address and a random delay of up to 25 seconds. The client opens the WebSocket with its last version, waits for the first state, and then closes the SSE stream. The version number removes duplicates while both are open.
- **What it gains:** WebSocket frames have a smaller header than SSE text events, they can carry binary data, and the client can answer. An answer tells the gateway how far behind a client is, so the gateway can slow down for that client.
- **What it does not gain:** The number of messages depends on merging, and both channels can send 10 updates per second. So I keep merging in both cases, and I measure before I claim a benefit.
- **The risk:** One million clients reconnect shortly before the end. Spread over 25 seconds, that is 40,000 new connections per second, or about 330 per gateway. A client whose WebSocket fails stays on SSE and misses nothing.
- **Extensions:** A late bid can move the end, so a client that has switched stays on WebSocket until the auction closes.

**Merging:** Each gateway keeps one slot per auction for the latest state and its 5 newest accepted bids. It sends a change at once if the auction has been quiet, and then at most once every 200 ms. In a busy final window the limit is 100 ms. Each connection also has one slot and no queue. A slow client skips old prices, and it cannot fill the gateway's memory.

**Bid history on the screen:** The 5 newest bids in each update are enough for a live list in a normal auction. In a hot auction many bids fall between two updates. The client shows a gap marker and loads the missing bids only when the user opens the history. Redis serves the newest 100 accepted bids, and MySQL serves older ones.

**Routing:** If 100 watchers connect to random gateways among 120, they reach about 68 different ones. The message bus would then deliver 23,000 x 68 = 1.6 million messages per second. I would route the watchers of a normal auction to about 3 gateways by a hash of the auction ID, which cuts this to about 70,000. A hot auction uses all the gateways.

**Bus:** Classic pub/sub in a Redis Cluster sends each message to every node. I would use sharded pub/sub, which keeps a channel's messages inside one shard.

**No gap on connect:** The gateway subscribes to the auction first and reads the current state second. It then ignores any message whose version is not newer. If it did this in the other order, it could miss a change between the two steps.

**Repair:** Pub/sub can drop a message. Every 2 seconds the gateway compares the versions of its active auctions with Redis, and it sends any newer state. The closed state and the winner also travel through the reliable outbox.

**Countdown:** The server sends `end_at` and its own current time. The client shows a countdown from the difference, but the server's decision always wins.

### 6. After the close

The payment service reads `AuctionClosed` from the outbox stream, and its idempotency key makes sure that a repeated event creates one charge. If the reserve was not met, the status is `UNSOLD` and no payment starts. Payment never runs inside the bid path, because a slow provider would then block bidding.

## **Trade-offs:**

| Choice | Alternative | Why I chose it, and what it costs |
|---|---|---|
| Log plus one processor per partition | One conditional SQL `UPDATE` per bid | The SQL version is much simpler. A row lock is held until the commit, so a 10 ms commit limits one auction to about 100 bids per second. The hot auction needs 50 times more. The log costs an extra system and a small delay. |
| SQL as the source of truth | A Redis script that decides the bid | The script is very fast and atomic. Redis copies data to its replicas asynchronously by default, so a failover can lose a bid that was already accepted. Money needs the durable store. |
| Wait up to 800 ms, then return 202 | Always return 202 | Most bidders get a clear answer in one call. The API must hold open requests, and clients must handle both cases. |
| REST for bids and SSE for updates | Bids and updates over one WebSocket | REST gives each bid its own status code, rate limit, login check and safe retry, and any API server can take it. A warm WebSocket saves the cost of a new request, which is small when the HTTP connection is reused. It also ties a bidder to one gateway, so a gateway crash interrupts bidding. |
| Dedicated worker for a hot auction | Finer queues for all auctions | A dedicated worker keeps small auctions away from the hot one. Finer queues help only when several auctions share a worker. |
| Full state in each event | Only the change | A full state makes lost messages harmless. It uses more bytes, about 600 for each event with the 5 newest bids. |
| Merged updates for watchers | Every bid to every watcher | Merging makes 1 million watchers possible. Some bids never appear in a live update, but the history keeps them. |
| Late bids extend the end | A hard end | Extensions reduce last-second sniping. The seller cannot know the exact end time. |
| One home region per auction | Several writing regions | One region gives one order without a slow global agreement. Bidders who are far away see more delay. |

**What I would build first:** Most auctions get far fewer than 1 bid per second, so the conditional SQL `UPDATE` is a good first release. I would keep the same API, bid IDs and version numbers, and move to the log when a single auction nears 50 bids per second. That leaves a factor of two below the lock limit.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| An API server dies after the append | The bid is in the log and will be decided. | The client retries with the same key and gets that decision. |
| The append times out | Nobody knows whether the bid was stored. | The API returns 503. A retry with the same key is safe, because the processor ignores duplicates. |
| A processor crashes before its commit | No decision was announced. | A new owner loads the state and replays from `next_offset`. |
| A processor crashes after its commit | The decision is durable, but the push is lost. | The version check repairs the watchers, and the bidder looks up the bid ID. |
| Two processors own one partition | Both reach the same decisions. | The offset check lets only one commit. |
| Redis fails or loses recent writes | Prices on screen are old for a short time. | The processor rewrites the state, and reads fall back to SQL with a limit. No decision changes, because the API confirms the price in SQL before it rejects a bid. |
| A SQL shard fails over | Decisions stop for its partitions, while bids wait in the log. | API calls return 202. Bids keep their stored time, so the delay does not make a timely bid late. Bidders cannot see new prices, so an alert triggers an extend command in the same log if the delay passes 5 seconds. An auction whose end comes before that command in the log keeps its result. |
| A gateway dies | About 67,000 clients reconnect. | Clients wait a random 0 to 10 seconds, which is about 6,700 connections per second. |
| The home region is lost | Copies in other regions can miss the last seconds. | Operators pause the affected auctions, restore the state, tell the bidders, and reopen with extra time. |

If the gateways cannot serve 1 million streams, clients can poll a state that the CDN caches for 1 second. This is a planned fallback with a slower screen, and bidding still works.

**What I measure:**

- **Bid path:** I track p50 and p99 decision time, the share of 202 answers, append errors, and the delay between storing and committing for each partition.
- **Closing:** I count auctions that are still open more than 2 seconds after their end, and I count extensions caused by a gap.
- **Watch path:** I track connections per gateway, merged updates, slow clients, and the age of the price on a sample of clients.
- **Correctness:** A job replays a sample of closed auctions from the archived log and compares the winner and the stored transitions. Another job checks that accepted amounts always rise within one epoch and that each closed auction has exactly one final transition.

I page someone when a partition's commit delay passes 2 seconds, when auctions do not close, or when a replay gives a different winner. The last alert matters most, because it means that the service may have sold an item to the wrong person.

**Abuse and privacy:** The risk service looks for sellers who bid on their own items through linked accounts, and for bots. Registration requires a payment check. Public events show a masked name and never a user ID. Administrator voids need a reason and a second approval, and an audit log records them.

## **Follow-ups:**

1. **Same amount in the same millisecond:** The bid with the lower log offset wins. The stored offset and a replay prove the result.
2. **Five thousand bids per second:** The serial commit becomes the bottleneck. I would batch about 50 bids per commit, filter hopeless bids at the API, and give the auction a dedicated worker. Finer queues only separate it from other auctions. The auction itself cannot be split.
3. **A crash halfway through a batch:** The batch is one transaction, so either all of it counts or none of it does. The offset check prevents a second count.
4. **Redis loses a second of writes:** Screens can be old for a few seconds. The winner cannot change, because Redis never decides a bid.
5. **A million watchers:** Each gateway gets one copy of the state and sends at most 5 updates per second, always with the latest price.
6. **The log is down for 20 seconds:** Bids fail with 503 in that time. When the log returns, the processor sees the gap and moves the end of each running auction by the time that it lost.
7. **SSE or WebSocket:** I would use SSE for normal updates, because the data flows one way. I would offer WebSocket for the last 30 seconds of a very busy auction, and I would spread the switch over 25 seconds. Merging stays on in both cases.
8. **Automatic bidding:** I would store each bidder's private maximum and resolve all of them inside the same `apply` step. The price becomes the smaller of the top maximum and the second maximum plus one increment. If two maximums are equal, the earlier one wins. The maximum never appears in an event or a rejection message.
9. **The winner does not pay:** A deadline such as 24 hours moves the order to `PAYMENT_FAILED`. The seller can then offer the item to the next bidder or list it again. The auction result stays unchanged in the history.
10. **Removing a leading bid:** The void is a command in the same log. The processor finds the best earlier bid that is still valid, lowers the price, and raises `epoch` and `version`. The filter and the Redis script must respect the new epoch, because both assume a rising price. After the close, I would open a manual case and leave the result alone.
11. **One SQL database:** Yes, and I would start there. The statement updates the row only if the amount reaches the minimum and the end time has not passed. The bid row goes into the same transaction. I would change when a single auction nears 50 bids per second.
12. **Stale bids and retries:** The processor compares the amount with the minimum at the bid's place in the log. A bid that is too low hears `TOO_LOW` with the new minimum, and a bid stored at or after the end hears `CLOSED`. A retry carries the same key and so the same bid ID, and it gets the stored decision. The check for a stored decision comes before the price check, because an accepted bid raises the minimum above itself.
13. **Close exactly once:** The log time closes the auction, and the same processor handles bids and the close. The status moves from `OPEN` to a final state in one transaction with the winner, the transition row and the outbox event. A second attempt finds a final state and does nothing.
14. **Bids over WebSocket:** The log, the processor and the idempotency key stay the same. The gateway must now check logins, rate limits and bid formats, and it must match each answer to its request. I would consider it only if measurements show that the REST call is a large part of the delay.

**The live-stream variant:** Auctions under a minute need a shorter extension, such as 5 seconds, and a faster merge for the last seconds. The host's stream is delayed by the video, so the page should show the server's countdown and not the host's words.

**The long marketplace variant:** Most auctions are idle for days. The processor can drop idle auctions from memory and load them again on the next bid. An index on `end_at` finds the auctions that are due to close.

## **What a strong answer shows at each level:**

The report does not state a level. The level names below follow a rough map from the reports.

- **New grad (1-1 to 1-2):** The candidate has a clear API and tables, and stops two bids from both winning by using a transaction or one ordered queue per auction. The candidate explains why polling is wasteful and pushes updates over SSE or WebSocket.
- **Mid level (2-1 to 2-2):** The candidate also does the arithmetic, partitions by auction, and handles retries with idempotency keys. The candidate explains why Redis should not be the only record of a bid, and merges updates for slow clients.
- **Senior (3-1 to 3-2):** The candidate leads with the four rules and finds the hard cases alone, such as the last-second bid, two processors on one partition, and a crash after the commit. The candidate states the limit of the simple SQL design and says when to leave it.
- **Above senior (4-1 and up):** The candidate also covers the fairness policy during an outage, proof of the result in a dispute, fraud, and region loss. The candidate plans a staged release and says what to leave out of the first version.

**Common mistakes:** The source warns against a design that treats bids like chat messages in a general pub/sub system. The write path must read as an ordered update of a state machine. Weak answers also let any API server read the price and then write it, which allows two winners. Others announce a bid before it is durable, trust the client's clock, or close the auction from a timer that can race with the last bid. Another common mistake is to say "Kafka gives exactly once" without explaining how the database write and the offset move together.
