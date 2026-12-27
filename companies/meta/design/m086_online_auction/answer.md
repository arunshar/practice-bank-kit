# m086 answer: Online auction with concurrent bids

**Short version:** All bids for one auction go to one partition of a durable log, and one processor reads that partition in order. The processor decides each bid, commits the result, and then publishes the new price. Watchers receive prices over server-sent events (SSE). The close command travels through the same partition as the bids, so the log order settles the race at the end.

State three choices early, because the reported interviews reward them: pub/sub, SSE, and partitioning by auction id. Then spend the remaining time on closing and on hot items.

**Clarify:**

I would ask these questions and then state my default for each.

1. Is this an open ascending auction where the highest bid wins? I assume yes, with no automatic bidding.
2. Whose clock decides the deadline? I assume the server side decides, at the moment the bid becomes durable.
3. Do late bids extend the auction? I assume a 60-second window.
4. How fresh must the price be? I assume 1 second for watchers. The bid decision itself always uses the exact price.
5. Can a bid be withdrawn? I assume no, so the price only rises.
6. Is payment in scope? I assume no. The design emits an event when an auction closes.

**Correctness rules:**

- An auction has at most one winner, and the winner never changes after the close.
- The accepted price only rises.
- A bid that the user was told is accepted is never lost.
- A retried request never creates a second bid.

I choose consistency over availability for bids. I choose availability over freshness for the price display.

**Scale:**

These inputs are assumptions, because the source gives none.

| Quantity | Arithmetic | Result |
|---|---|---|
| Auctions closed per day | 10M live / 5-day average length | 2M per day |
| Average closes | 2M / 86,400 s | about 23 per second |
| Peak closes, since sellers pick round times | 23 x 20 | about 460 per second |
| Average bids | 2M auctions x 10 bids / 86,400 s | about 230 per second |
| Peak bids | 100,000 auctions in their final minutes x 5 active bidders x 0.02 bids per second | 10,000 per second |
| Hottest auction | 10,000 active bidders x 0.1 bids per second | 1,000 per second |
| Bid storage | 20M bids per day x 200 bytes | 4 GB per day, about 1.5 TB per year before replication |
| Open SSE connections | 1M on the hottest item + 2M on others | 3M |
| SSE servers | 3M / 100,000 connections each | 30, so I run 45 for headroom |

The average bid rate is small, and one database could hold it. Two other numbers drive the design. One auction can take 1,000 bids per second on a single row, and one auction can have 1 million watchers.

Sending every bid on the hot item to every watcher would need 1,000 x 1M = 1 billion messages per second. People cannot read a price that changes 1,000 times per second, so I send at most 5 updates per second. That gives 5M messages per second. At 200 bytes each this is 1 GB per second, or about 22 MB per second on each of 45 servers.

I use 256 log partitions. The peak is then 10,000 / 256, or about 39 bids per second on an average partition. The extra partitions let me add processors later without changing the key mapping.

**API:**

```text
POST /v1/auctions
  { title, start_price_cents, reserve_price_cents?, end_at }
  -> 201 { auction_id }

POST /v1/auctions/{id}/bids
  Idempotency-Key: <uuid made by the client>
  { amount_cents }
  -> 200 { bid_id, status: ACCEPTED | REJECTED, reason?, price_cents, end_at }
  -> 202 { bid_id, status: PENDING }    the result was not ready in 2 seconds
  -> 503                                the bid could not be confirmed as stored,
                                        so retry with the same key

GET /v1/auctions/{id}                   snapshot with price, end_at, status, seq
GET /v1/auctions/{id}/bids/{bid_id}     result of a pending bid

GET /v1/auctions/{id}/stream            Accept: text/event-stream
  id: 1842
  event: price
  data: {"price_cents":5500,"end_at":"12:00:30Z","status":"OPEN"}
```

- The bidder id comes from the login session. It is never read from the request body.
- The same key with the same amount returns the first result. The same key with a different amount returns 409.
- Each event carries the full public state. A client that misses ten events needs only the newest one.

**Data model:**

```text
auctions   (auction_id PK, seller_id, start_price_cents, reserve_price_cents,
            price_cents, leader_bidder_id, leading_bid_id,
            end_at, status OPEN|SOLD|UNSOLD, seq,
            route_epoch, last_offset, last_ts)
bids       (auction_id, bid_id PK, bidder_id, amount_cents, idempotency_key,
            append_ts, status, reason,
            UNIQUE (auction_id, bidder_id, idempotency_key))
outbox     (event_id PK, auction_id, type, payload, published_at)
index      auctions (status, end_at)     used by the close timer and the sweeper
```

The store is a relational database with 16 shards. Each shard owns 16 of the 256 partitions, so every auction in a partition lives in one shard. A processor can therefore commit the bids, the auction row, its log position and the outbox event in one local transaction. The peak averages 10,000 / 16 = 625 bid inserts per second per shard. The shard with the hottest auction takes more, about 1,000 + 9,000 / 16 = 1,560 per second. Batched commits make both loads modest.

**Architecture:**

```text
 bidder --POST--> Bid gateway --append, key=auction_id--> +----------------+
                  auth, limits,                           |  Bid log       |
                  cheap price check                       |  256 partitions|
                                                          +----------------+
 Close timer ----------CLOSE_CHECK, same key-------------------^   |
   ^                                                               | in order
   | reads end_at                                                  v
 +-----------------+   one transaction per batch   +---------------------+
 | Sharded SQL     | <---------------------------- | Auction processor   |
 | auctions, bids, |                               | one per partition   |
 | outbox          |                               +---------------------+
 +-----------------+
       | outbox relay
       +--> Price pub/sub --> SSE edge servers ==SSE==> watchers
       +--> Result channel --> the waiting bid gateway
       +--> Auction-closed topic --> payment, notifications, search
```

The path of one bid has six steps:

1. The gateway checks the login, the rate limit and that the bidder is not the seller.
2. The gateway compares the amount with a cached price. The check runs only when the cache shows a leader, because a first bid may equal the start price. A cached price is never above the true price, because the price only rises. A new bid at or below the leading price can therefore be rejected at once. A retry needs care, because the first attempt may be the bid that set this price. The gateway therefore reads the cached price first, then looks up the idempotency key in the primary database, and returns the stored result if one exists.
3. The gateway appends the bid to the partition for its auction and waits until the replicas confirm it.
4. The processor reads the partition in order and decides each bid in memory.
5. The processor commits a batch, for example every 10 ms or 500 records.
6. The relay publishes the new price and the bid result only after the commit.

**Deep dives:**

**1. Ordering and the partition invariant:**

The invariant has three parts. Every bid and close command for one auction goes to one partition. One processor owns that partition. The processor applies records in offset order. The auction state is then a pure function of the log, so there is no lock and no lost update.

```text
apply(record, a):
  if (record.epoch, record.offset) <= (a.route_epoch, a.last_offset): return
  t = max(record.append_ts, a.last_ts)          # time never moves back
  if record is BID:
     if key already used:           result = the first result
     elif a.status != OPEN or t >= a.end_at:       reject CLOSED
     elif amount < minimum_next_bid(a):            reject TOO_LOW
     else:
        a.price, a.leader = amount, bidder
        a.end_at = max(a.end_at, t + 60 s)
        a.seq += 1
  if record is CLOSE_CHECK and a.status == OPEN and t >= a.end_at:
     a.status = SOLD if there is a bid and it meets the reserve, else UNSOLD
     a.seq += 1; add AuctionClosed to the outbox
  a.last_ts, a.route_epoch, a.last_offset = t, record.epoch, record.offset
```

The processor can crash between the commit and the acknowledgement to the log. The next owner reads the same records again, and the stored offset makes them no-ops. An old owner that is still running does no harm either. Its write is conditional on the `last_offset` that it read, so a stale write fails and that owner stops.

**2. The race at the close:**

A plain scheduled job that writes `status = CLOSED` races with bids that are still in flight. I remove the race by sending the close through the same partition.

- The log broker stamps each record with its append time. One leader stamps a whole partition, so the clock differences between gateways do not matter.
- A bid counts when its stamp is earlier than `end_at`. The user interface should say that the time of receipt by the server decides.
- The timer appends `CLOSE_CHECK` at `end_at`. The processor closes the auction only when the stamp on that record has reached `end_at`. A timer that fires early changes nothing, so it tries again a moment later.
- A new partition leader may have a slower clock. The `max` in the code keeps time from moving back.
- A timer that fires 3 seconds late is safe. A bid stamped after `end_at` is rejected even though the auction is still marked open.

The timer service loads auctions that end within the next minute and holds them in memory. A sweeper runs every 30 seconds and looks for open auctions whose `end_at` has passed. Duplicate close commands are harmless, so both may run at once.

**3. Anti-sniping:**

An accepted bid in the last 60 seconds sets `end_at` to 60 seconds after its stamp. The first timer still fires, but the processor sees a later `end_at` and ignores it. The processor then schedules the new check through the outbox. I never need to cancel a timer, which is the hard part of most scheduler designs.

Rejected bids do not extend the auction, because otherwise anyone could hold it open for free. I also avoid a cap on extensions. A cap creates a new fixed deadline, and sniping returns at that point. The minimum raise makes each extension cost money, so the auction ends by itself.

**4. Contention arithmetic for optimistic locking:**

Suppose the design skipped the log and each request ran read, check, then `UPDATE ... WHERE version = v`. Let w be the time from read to commit, and let L be the rate of bids that must commit on one row. Two successful windows cannot overlap, so one row can commit at most 1/w times per second. With random arrivals, the average number of attempts per commit is about 1 / (1 - L x w).

| Bids per second on one auction (w = 10 ms) | L x w | Attempts per commit |
|---|---|---|
| 5 | 0.05 | 1.05 |
| 50 | 0.50 | 2 |
| 90 | 0.90 | 10 |
| 100 or more | 1.0 or more | the queue of retries grows without limit |

Optimistic locking is a good choice for a normal auction with fewer than about 10 bids per second. It fails at 1,000 bids per second. A burst is worse than the average suggests: if 100 bidders read together and all retry in step, one wins each round, and the total is 100 + 99 + ... + 1 = 5,050 attempts.

Real load is a little lower, because a retry stops when the price has passed its amount. I would not count on that when I plan capacity.

**The fallback when retries grow** is a strict budget. A request gets 3 attempts with random backoff, and then the auction switches to a serialized path. In this design every auction already uses the serialized path, so no switch is needed during the busiest minute.

**5. Pessimistic locking on a hot item:**

`SELECT ... FOR UPDATE` avoids wasted retries, and it is simple. Its limit is the time that the lock is held. A 5 ms hold allows 200 bids per second on one row, which is below the 1,000 that I need. Waiting requests also hold database connections, so one hot item can block other auctions.

The partition gives the same serial order as a pessimistic lock, but the bids wait in a log and hold no connections. One processor compares prices in memory and commits up to 500 bids in a batch. At 1,000 bids per second and a 10 ms batch, each commit carries about 10 bids. If the interviewer prefers a pessimistic lock for the hot path, I would agree with the reason and describe the partition as its queued form.

**6. A hot auction and its neighbors:**

One hot auction can delay the other auctions in its partition. Each shard keeps a few spare partitions for this case. When an item is expected to be popular, the listing service assigns a spare partition before bidding starts.

Moving a live auction needs more care:

1. The router raises `route_epoch` and appends a `MOVED` marker to the old partition.
2. The old processor stops at the marker and rejects later bids for that auction with a retry code.
3. The new processor waits for the marker to be committed, loads the row, and starts.

The spare partition belongs to the same database shard, so no data moves. The hot auction itself cannot be split, because its bids need one order.

**7. Live updates to watchers:**

SSE is a one-way stream from server to browser over plain HTTP, and it reconnects by itself. WebSocket is two-way, which helps chat or games, but it adds a protocol upgrade and connection state that a price feed does not need. Long polling works almost everywhere, but each update costs a new request, so it is only my fallback for networks that block streams.

- Each edge server subscribes only to the auctions that its clients are watching.
- The edge keeps the newest event per auction and sends at most 5 per second. It sends a close event at once.
- A client that reconnects sends `Last-Event-ID`. The edge replies with the current snapshot when its `seq` is newer.
- The client ignores any event whose `seq` is not newer than the one it shows.
- The edge sends a heartbeat every 15 seconds, and proxies must have response buffering turned off.
- I serve SSE over HTTP/2, because browsers allow only about six HTTP/1.1 connections per site.
- After an edge server fails, clients reconnect with random delay so that they do not all arrive together.

**Trade-offs:**

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Bid path | Log with one processor per partition | The result is asynchronous, and there is more to operate | At a few hundred bids per second in total, a conditional update in one database is simpler |
| Deadline clock | Broker append time | A bidder on a slow network loses a little time | A legal rule may require the time of arrival at the gateway |
| Bid response | Wait up to 2 seconds, then return PENDING | The gateway holds open requests | A mobile client could always receive the result by push |
| Live updates | SSE | Traffic flows one way only | I would use WebSocket if live chat joined the page |
| Price display | At most 5 updates per second | Watchers miss some middle prices | Bid history is still complete through the read API |
| Extensions | No cap | The end time is not fixed | A live event with a schedule would need a hard stop |

The simple alternative deserves a clear mention. A single conditional statement decides a bid correctly without any log:

```sql
UPDATE auctions SET price_cents = :x, leader_bidder_id = :user, seq = seq + 1,
       end_at = GREATEST(end_at, now() + interval '60 seconds')
 WHERE auction_id = :id AND status = 'OPEN' AND end_at > now()
   AND :x >= CASE WHEN leader_bidder_id IS NULL THEN start_price_cents
                  ELSE price_cents + :raise END;
```

The same transaction inserts the bid row. The closing job uses the opposite condition, `status = 'OPEN' AND end_at <= now()`, so an extended auction stays open. The row lock then puts the last bid and the close in one order. I would start there for a small product, and I would move to the log when one row becomes the limit.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Processor crashes | Bids wait in the log | A new owner loads the state and resumes from the stored offset |
| Log partition is unavailable | New bids fail with 503 | The client retries with the same key. If the outage overlaps the final minutes, the timer and the sweeper stop sending `CLOSE_CHECK` for that partition. After recovery, an operator policy appends an `EXTEND` record first. The processor applies it only while the auction is still open |
| Database shard is down | Decisions stop for its 16 partitions | Bids stay in the log, a replica takes over, and results arrive late |
| Timer service is down | Auctions stay marked open | Late bids are still rejected by their stamp, and the sweeper closes the auctions |
| Price pub/sub is down | Watchers see an old price | The edge polls the snapshot, and the page shows that prices are delayed |
| Gateway times out on the append | The bid may or may not be stored | The client retries with the same key, and the unique key removes the duplicate |
| Winner does not pay | The sale fails | A separate workflow offers the item to the next bidder. The auction record does not change |

I would alert on these signals:

- **Correctness:** Auctions with more than one winner must be zero. A daily job replays a sample of the log and compares the winners.
- **Close delay:** This is the time from `end_at` to the committed close, with a target of 2 seconds at p99.
- **Bid latency:** This is the time from request to result, with a target of 500 ms at p99.
- **Partition lag:** I measure it in seconds, for each partition, so one hot partition is visible.
- **Fan-out delay:** This is the time from commit to delivery at the edge, with a target of 1 second at p99.
- **Business signals:** I watch the rejection rate by reason, extensions per auction, and the bid rate against the same hour last week.

**Follow-ups:**

1. **SSE, WebSocket or long polling:** SSE fits a one-way price feed and reconnects by itself. WebSocket adds two-way traffic that this page does not use. Long polling is the fallback for networks that break streams.
2. **A bid at the instant of closing:** The log order and the broker stamp decide. The bid and the close command are in one partition, so one of them is first, and every replay gives the same answer.
3. **Anti-sniping:** The processor moves `end_at` in the same transaction that accepts the bid. The old close command becomes a no-op, and a new one is scheduled.
4. **Optimistic locking arithmetic:** Attempts per commit are about 1 / (1 - L x w). At 5 bids per second and 10 ms the cost is 5% extra work. At 100 bids per second the retries never catch up.
5. **Fallback when retries explode:** I limit a request to 3 attempts with random backoff, then send that auction's bids through one serialized queue.
6. **Pessimistic locking for a celebrity item:** Serial order is right for that path. A row lock held for 5 ms stops at 200 bids per second, so I use a partition with batch commits.
7. **Keeping order:** The key is the auction id, one processor owns each partition, and the stored offset makes repeats harmless. Order across different auctions is not needed.

**What a strong answer shows at each level:**

The source does not state a level for this question. The guide below is coaching judgment.

- **Mid level (E4):** The candidate covers all five actions, names pub/sub, SSE and partitioning by auction id, and gives a correct atomic update for one bid. The rate estimate is reasonable.
- **Senior (E5):** The candidate raises the closing race without a prompt and solves it with one ordering point. The candidate shows the contention arithmetic, handles retries with an idempotency key, and limits the fan-out for a hot item.
- **Staff (E6):** The candidate narrows the scope early and says when the simple database design is enough. The candidate also covers whose clock is official, failover without double processing, moving a hot auction, and how to prove afterward that each winner was right.

**A 45-minute plan:**

| Minutes | Work |
|---|---|
| 0 to 5 | Clarify the rules and state the correctness rules |
| 5 to 9 | Estimate the load and point out the hot row and the fan-out |
| 9 to 14 | Write the API and the data model |
| 14 to 22 | Draw the architecture and walk through one bid |
| 22 to 38 | Go deep on ordering, closing, anti-sniping, contention and SSE |
| 38 to 45 | Cover failures, monitoring and trade-offs |
