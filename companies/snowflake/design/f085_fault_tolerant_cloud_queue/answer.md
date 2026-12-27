# f085: Fault-tolerant cloud queue, design answer

**Short answer:** Split the service into shards, and make each shard a Raft group with three replicas in three zones. A send succeeds only after two replicas have the message on disk. A receive does not remove the message. It gives the consumer a lease, and the message becomes available again if the consumer does not acknowledge it in time. This gives at-least-once delivery, so consumers must handle duplicates.

**Time plan for 60 minutes:** Spend 8 minutes on scope, 7 on numbers, 7 on the API and data model, 13 on the architecture, 18 on deep dives and 7 on failures. The prompt is very short, so say early which kind of queue you are building.

**Clarify:**

| Question | Default I would state | Why it matters |
|---|---|---|
| Is this a work queue or a replayable log? | Work queue | It decides whether we track each message or only a read position. |
| Can we lose an accepted message? | No, for one machine or one zone lost | It decides the replica count and when we reply OK. |
| Are duplicates acceptable? | Yes, but they should be rare | It allows at-least-once delivery. |
| What order do we need? | None by default, per key as an option | Strict order for a whole queue would limit it to one shard. |
| How long do we keep unread messages? | 4 days | It drives the storage plan. |
| What is the largest message? | 256 KB | It keeps one message from blocking others. |

**Functional scope:** Users can create queues, send, receive, acknowledge, extend a lease, and read messages that failed too often.

**Out of scope:** I leave out billing, stream processing and active-active regions.

**Scale:**

All inputs are my assumptions. They are 100,000 messages per second on average, a peak factor of 3, 4 KB per message and 3 replicas.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average ingest | 100,000 x 4 KB | 400 MB/s |
| Peak ingest | 400 MB/s x 3 | 1.2 GB/s |
| Peak state records | 300,000 x 2 (lease and delete) x 100 bytes | 60 MB/s |
| Peak data to replicate | (1.2 + 0.06) x 3 replicas | 3.78 GB/s |
| Peak disk writes, each byte written twice | 3.78 x 2 | 7.56 GB/s |
| Peak messages under lease | 300,000/s x 30 s | 9 million |
| Memory for those leases | 9 million x 100 bytes | 900 MB per copy |
| Memory for dedup ids at peak | 300,000/s x 300 s x 100 bytes | 9 GB per copy, or 0.75 GB per broker for three copies on 36 brokers |

The disk line counts each byte twice, because a broker writes first to a shared log and later to a shard file. This is an upper estimate, because a message that is consumed quickly never needs the second write.

**Storage:** A healthy queue is almost empty. If a message lives for 30 seconds, the average content is 100,000 x 30 x 4 KB = 12 GB. The disk size therefore depends on the outage that we want to absorb.

| Backlog to absorb | Arithmetic | Result |
|---|---|---|
| All consumers down for 1 day, one copy | 400 MB/s x 86,400 s | 34.6 TB |
| The same, three copies | 34.6 x 3 | 103.7 TB |
| Disk to buy at 70% full | 103.7 / 0.7 | about 148 TB |
| All consumers down for 4 days, one copy | 34.6 x 4 | 138 TB |

I keep up to one day on local disks and move older closed files to object storage.

**Brokers:** I assume that a broker can safely write 250 MB/s. Then 7,560 / 250 is about 31 brokers. I would run 36, with 12 in each zone and 6 TB of disk each, or 216 TB in total. If one zone is lost, 24 brokers write two copies. That is 1.26 x 2 x 2 = 5.04 GB/s, or 210 MB/s per broker, so the fleet still fits.

**Shards:** I assume that one shard handles 2,000 messages per second. Peak traffic needs 300,000 / 2,000 = 150 shards. I would start with 600 to allow for skew. That gives 1,800 replicas, or 50 per broker. A load test must confirm both assumed limits.

**API:**

```text
CreateQueue(name, lease_seconds, retention, max_attempts, dead_letter_queue)
Send(queue, [{body, dedup_id, delay_seconds?, group_key?}])
    -> [{message_id}] | THROTTLED | RETRY
Receive(queue, max_messages, lease_seconds?, wait_seconds)
    -> [{message_id, body, attempt, receipt}]
Ack(queue, receipt)                     -> OK | STALE_RECEIPT
ExtendLease(queue, receipt, seconds)    -> OK | STALE_RECEIPT
Nack(queue, receipt, retry_after)       -> OK | STALE_RECEIPT
```

- `Send`, `Receive` and `Ack` accept batches of up to 10 messages. Batches of 10 reduce 300,000 sends to 30,000 requests per second.
- `Receive` is a long poll. It waits up to `wait_seconds` when the queue is empty, so idle consumers do not send constant requests.
- `dedup_id` is chosen by the producer. A retry must use the same value.
- `receipt` holds the shard, the message id and the attempt number. The service signs it, so a client cannot invent one.
- `Ack` on a message that is already gone returns OK, so a client can safely retry it.

**Data model:**

**Control data (small Raft store):**

```text
queue:   name, tenant, settings, quota, shard_ids[], routing_version
shard:   shard_id, replica brokers, current leader, term
broker:  broker_id, zone, last heartbeat, free disk
```

**State of one shard, the same on all three replicas:**

```text
message: message_id -> queue, file position, sent_at, attempt, state
         state = DELAYED(until) | READY | LEASED(seconds) | gone
dedup:   (queue, dedup_id) -> message_id, kept for 5 minutes
```

**Lists that only the leader keeps in memory, and can rebuild:** The leader keeps a ready list per queue and a heap of leases by end time. It loads only the next part of a long backlog. One day of backlog is 8.64 billion messages, and 100 bytes for each would need 864 GB per copy.

**Files:** Each broker has one write-ahead log that all its shards share, so one disk flush covers many shards. Message bodies then move to append-only files per shard. A file is deleted when all its messages are gone. If fewer than 20% of its messages remain, the broker copies them to a new file and deletes the old one.

**Queues and shards:** A small queue shares a shard with many other queues, because 100,000 separate Raft groups would be wasteful. A large queue is spread over many shards.

**Architecture:**

```text
 Producers                                     Consumers
     | Send                                       ^  | Receive, Ack
     v                                            |  v
 +------------------ Load balancer ----------------------+
                          |
 +------------- Front ends (stateless) -----------------+
 | login, quotas, routing cache, batching, long polls   |
 +------------------------------------------------------+
     | to the shard leader                    ^ routing updates
     v                                        |
 +--------- Brokers in three zones --------+  |  +----------------+
 |  Zone 1       Zone 2       Zone 3       |  +--| Control plane  |
 |  S1 leader -> S1 follower  S1 follower  |     | Raft, 5 nodes  |
 |  S2 follower  S2 leader -> S2 follower  |<--->| placement,     |
 |  S3 follower  S3 follower <- S3 leader  |     | health, config |
 +-----------------------------------------+     +----------------+
     | old closed files
     v
  Object storage
```

Each leader sends its log to both followers. The picture shows only one arrow per shard.

**Send path:**

1. The front end checks access and quota. It then picks a shard by a hash of `dedup_id` over the shards of the queue.
2. The shard leader checks the dedup table. The check also covers sends that are still waiting for their commit. If the id is there, the leader returns the old message id, but only after that first entry is committed.
3. The leader groups sends for up to 5 ms, appends them to its log, and sends them to the followers.
4. The entry is committed when two of the three replicas have flushed it to disk.
5. The leader marks the message READY and replies OK. It also wakes a waiting long poll.

**Receive and acknowledge path:**

1. The front end picks a shard of the queue that recently had messages. If it finds nothing, it tries the other shards and then waits.
2. The leader takes ready messages and commits a lease record for them. It returns the bodies only after this commit.
3. The consumer does the work and sends `Ack` with the receipt.
4. The leader commits a delete record. The file space is freed later.

**Deep dives:**

**1. Durability and leader failover**

- **Why two of three:** Any two majorities share at least one replica. A new leader must win a majority, and Raft lets a replica win only when its log is recent enough. The new leader therefore has every committed message.
- **Disk flush before the reply:** Two replicas flush before we reply, so a power loss in all zones does not lose an accepted message. The price is a few milliseconds, and the 5 ms batch shares it across many messages.
- **Failover:** Followers start an election after about 2 seconds without a heartbeat. An old leader cannot commit anything, because it cannot reach a majority. It also cannot give out a message, because each lease needs a commit.
- **Sends during a failover:** For the first few seconds the front end retries the same shard, because the dedup table is there. After 5 seconds it may use another shard. This keeps the queue available, but a duplicate becomes possible.
- **Repair:** If a broker is gone for 10 minutes, the control plane builds new replicas elsewhere. In the worst planned backlog a broker holds 103.7 / 36 = 2.9 TB. New replicas must stay in the zone of the lost one, so only 11 brokers can receive them. At average load each of the 11 writes about 2,520 / 3 / 11 = 76 MB/s, so it can take 150 MB/s more. The repair then needs 2,900,000 / 1,650 = about 1,760 seconds, or 29 minutes. At peak load each one already writes 229 MB/s and has only about 21 MB/s to spare. The same repair would then take about 3.5 hours, so I would keep it slow until the peak ends.

**2. Leases, locks and contention**

A lease is a lock with an end time. Each shard has one leader thread that decides all leases, so no two consumers compete for a row lock.

```text
# runs on the leader, one thread per shard
receive(queue, n, seconds):
    picked = take up to n from ended_leases(queue), then ready(queue)
    records = [Lease(m.id, m.attempt + 1, seconds) for m in picked]
    if not raft.commit(records):
        return RETRY                   # result unknown, see below
    granted = [r for r in records if r.applied]    # an ack may have come first
    for r in granted:
        timers.start(r.id, r.attempt, seconds)
    return [(message[r.id], receipt(shard, r.id, r.attempt)) for r in granted]

ack(receipt):
    if not raft.commit(Delete(receipt.id, receipt.attempt)):
        return RETRY
    return the result of apply

# runs on every replica, in log order
apply(Lease(id, attempt, seconds)):
    if message[id] exists and attempt == message[id].attempt + 1:
        message[id].attempt = attempt
        message[id].state = LEASED(seconds)
        return APPLIED
    return SKIPPED

apply(Delete(id, attempt)):
    if message[id] does not exist:       return OK
    if message[id].attempt != attempt:   return STALE_RECEIPT
    remove message[id]
    return OK
```

- **Unknown result:** If a commit times out, the leader does not put the messages back at once. It either sees the record commit later and lets the lease run out, or it loses its role and the new leader rebuilds the lists from the log.
- **Acknowledgment during a receive:** A late `Ack` can enter the log just before the new lease record. The message is then gone, so the lease record is skipped and the receive must leave that message out.
- **Extend and nack:** `ExtendLease` and `Nack` are log records with the same attempt check as `Delete`.
- **Late acknowledgment:** If a lease has ended but nobody else has the message, the attempt number still matches. We accept the acknowledgment, because the work is done.
- **Clocks:** Only the leader decides when a lease ends, and it uses a clock that never jumps. The log stores a length in seconds and no wall-clock time. After a failover, the new leader starts every open lease again at its full length. A message may wait longer, but it never becomes free too early.
- **Consumer side:** The client counts the lease from the moment it sent the request, so it stops before the leader does. A background thread extends the lease at one third of its length.
- **Batching:** One commit can hold leases and deletes for many messages. This keeps the number of disk flushes low.

**3. Duplicates and exactly-once processing**

Duplicates come from three places:

| Cause | What the queue does | What remains |
|---|---|---|
| The producer retries after a lost reply | It checks `dedup_id` for 5 minutes | A later retry, or one sent to another shard, can repeat |
| The consumer finishes but its `Ack` is lost | The client retries the `Ack` | The lease can end first |
| The lease ends while the consumer still works | It rejects the old receipt | The work itself may run twice |

The queue cannot fix the last two alone, because the work happens outside it. The consumer should save its result and the `message_id` in the same database transaction. A second run then finds the id and skips the work. For a store that keeps versions, the consumer can send the attempt number as a fencing token, and the store rejects a lower number.

**4. Backpressure and fairness**

- **Quotas:** Each queue has limits on requests, bytes and backlog size. The front end replies `THROTTLED` with a wait time, and the client library waits with random delays.
- **Shared shards:** The leader serves queues in turn, so one busy queue cannot block the others on that shard.
- **Growth:** When a queue stays above 70% of its shard capacity for a few minutes, the control plane adds shards. New sends use the new list. Receives read both lists until the old messages are gone. For the 5-minute dedup window, a send also checks the shard that the old list would have chosen.
- **Consumers:** Each consumer pulls only what it can process within one lease. The queue never pushes work to a slow consumer.

**Trade-offs:**

| Choice | What we gain | What we give up |
|---|---|---|
| Acknowledge each message | A slow message does not block others, and any number of consumers can help | There is more state per message than one offset per partition |
| At-least-once delivery | No accepted message is dropped after a consumer crash | Consumers must be idempotent |
| Raft with two of three | One failure is hidden, and failover is automatic | Writes stop on a shard that loses two replicas |
| Lease records go through Raft | Attempt counts and leases survive a failover | Each message needs three log records in its life |
| Flush to disk before the reply | We survive a power loss everywhere | A send takes a few more milliseconds |
| No strict order by default | A queue can use many shards | Users who need order must choose a key |
| Longer lease | Fewer duplicates from slow work | A crashed consumer delays its messages longer |

**Alternative for leases:** The leader could keep leases only in memory. That removes one log record per message. After a failover, every message under lease would then be delivered again, and the attempt count would be lost. I keep the record because the count finds messages that always fail.

**Alternative for storage:** We could store messages directly in object storage. That gives very cheap durability with no replicas of our own. Each write takes longer and has a request price, so messages must be grouped into larger objects. I would choose it if a delay of a few hundred milliseconds is acceptable.

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Consumer crash | Its messages stay hidden until the lease ends | Another consumer receives them |
| Shard leader crash | The shard stops for a few seconds | Followers elect a leader, and clients retry |
| Zone loss | Every shard keeps two replicas | Service continues with no spare, so page the on-call engineer |
| Two replicas of one shard lost | The shard accepts no writes, and its messages wait | Send new messages to other shards, and restore a replica. Force a stale copy to lead only with human approval, because it can lose data. |
| Control plane down | Front ends use the routing they have cached | Traffic continues, but no new queue or placement is possible |
| Front end crash | Open requests fail | Clients retry through the load balancer |
| Corrupt record on disk | The checksum fails | Copy the record again from another replica |
| Disk filling up | Backlog grows faster than it drains | Move old files to object storage, and throttle at 85% |
| Network split | The side without a majority cannot commit | Clients on that side get errors and retry elsewhere |

**Metrics that page someone:**

- The age of the oldest ready message in a queue, compared with its limit. This number shows user harm better than the queue length does.
- Shards without a leader, and shards with only two healthy replicas for more than 30 minutes.
- Send and receive errors, and p99 latency for each.
- Messages close to the 4-day limit, because they will be deleted without being processed.

**Metrics for dashboards:** Track queue length, leases that ended without an acknowledgment, attempts per message, dead-letter growth, elections per hour, disk use and throttled requests.

**End-to-end check:** A probe sends numbered messages through every shard all the time. It reports lost messages, duplicates and the real delay.

**Failure tests:** Kill leaders, pause processes, cut the network and fill disks in a test cluster under load. Compare the list of accepted messages with the list of delivered ones. Any accepted message that is missing is a release blocker.

**Follow-ups:**

1. **Leader dies before the reply:** The producer does not know the result, so it sends again with the same `dedup_id`. If the first entry was committed, the new leader has the id and returns the old message id. If it was not committed, the retry stores the message. A duplicate is possible only after 5 minutes or on another shard.
2. **Paused consumer:** Its lease ends, and a second consumer runs the same work. The queue rejects the old receipt, but it cannot undo a write to an outside system. That write needs the message id check or the fencing token from deep dive 3.
3. **Exactly once:** The queue gives at-least-once delivery. The consumer adds an idempotent write, and the effect then happens once. I would not promise that the code itself runs only once.
4. **Pseudocode and contention:** Deep dive 2 has the code. The only contention point is the leader thread of a shard. We reduce it with batches, and we add shards when it stays busy.
5. **Message that always fails:** The leader counts attempts. After `max_attempts`, for example 5, it copies the message to the dead-letter queue and then deletes the original. The copy uses the original message id as its `dedup_id`, so a crash between the two steps leaves no second copy if the leader tries again within the 5-minute window. A later retry can leave one. The team gets an alert, fixes the bug, and sends the messages back.
6. **One hour without consumers:** Sends continue, and the backlog of a full outage grows by 100,000 x 3,600 = 360 million messages, or 1.44 TB per copy. If consumers can later process 300,000 per second, they gain 200,000 per second on new traffic. The backlog clears in 1,800 seconds, or 30 minutes. If old work has lost its value, a time limit per message can drop it.
7. **Zone loss:** Two of three replicas remain, so sends and receives continue after new elections. About one third of the shards need a new leader. We do not rebuild 12 brokers at once inside the other zones, because that would remove the spread over three zones and add load.
8. **Sudden hot queue:** Its quota limits it first. The control plane then gives it more shards, and moves small queues away from the busy ones.
9. **Order per key:** Send all messages with one `group_key` to one shard. The leader gives out only one message per key at a time, and it holds the next one until the first is acknowledged. A failing message blocks its key, so the user must choose between waiting and the dead-letter queue. Adding shards must first drain the old shard for each key that moves.
10. **Delivery in 30 minutes:** Store the message at once with the state DELAYED and its remaining time. The leader keeps a heap by due time, and it marks the message READY when the time comes. After a failover, a delay should not start again from zero, so the leader commits its progress about once a minute. The message can then be up to about a minute late.
11. **Region loss:** Copy committed messages to a second region in the background. A failover can lose the last few seconds and repeat messages whose delete was not copied yet. Waiting for the second region on each send removes the loss, but every send then pays the delay between regions.

**Replayable log version:** Keep each partition as a log, and let each consumer group store one position. Many groups can then read one copy, and they can read it again. One slow message blocks the rest of its partition, and the number of partitions limits the consumers in a group.

**Small version:** For 500 messages per second, I would use the database that the team already runs. A replicated table is enough, and this query lets consumers skip rows that others have locked:

```sql
WITH picked AS MATERIALIZED (           -- runs once, so LIMIT 10 holds
  SELECT id FROM messages
  WHERE  visible_at <= now()
  ORDER  BY visible_at
  LIMIT  10
  FOR UPDATE SKIP LOCKED)
UPDATE messages m
SET    attempt = m.attempt + 1, visible_at = now() + interval '30 seconds'
FROM   picked
WHERE  m.id = picked.id
RETURNING m.id, m.attempt, m.body;

DELETE FROM messages WHERE id = :id AND attempt = :attempt;
```

This version has the same lease rules, and it is a good way to start the interview. It reaches its limit when one database can no longer take the updates and the cleanup of dead rows.

**What a strong answer shows at each level:**

The source states no level, so these are my own bars.

- **Mid-level:** The candidate defines send, receive and acknowledge, and explains why a receive must not delete the message. The design has replicas, a lease and a dead-letter queue.
- **Senior:** The candidate says exactly when a send is accepted, and traces a leader crash before and after that point. They name each source of duplicates, write the lease code with an attempt number, and size the backlog for an outage.
- **Staff:** The candidate uses the numbers to change the design, for example by noticing that outage length sets the disk size. They cover shared shards, fairness, repair time, failure tests and the real cost of each guarantee. They also say when a database table is enough.

**Common mistakes:** Weak answers delete a message when it is received, or promise exactly-once delivery without limits. Others say "use a managed queue" and stop there, or add replicas without saying when the producer gets its OK.
