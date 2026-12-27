# s108 answer: Massive write-heavy log storage with live tailing

**Short version:** I hash each file id to a partition, and three data nodes hold each partition. Producers send batches, the partition leader commits them to a replicated write-ahead log, and a background step writes large compressed extents. A catalog maps each logical file to its physical extents. A follower reads the file up to a committed offset and then receives new data over SSE from that offset. Shared tail gateways serve many readers from one upstream read. When live reading outgrows the data nodes, Kafka takes over the write buffer and the fan-out.

**How to use the hour:** The interviewer adds requirements step by step, so I build the design in the same steps. I start small and name the point where each version breaks.

| Requirement that arrives | Change to the design |
|---|---|
| High write traffic | Append-only files on sequential storage |
| Whole-file reads, no ranges | Hash partitioning by file id |
| Many data nodes | A catalog from file to location |
| Better write efficiency | Batching, group commit and large extents |
| Reads of a growing file | Committed offsets and SSE |
| Many live readers | Tail gateways that share one upstream read |
| Further growth | Kafka for buffering and fan-out, then cells |

## **Clarify:**

I ask these questions first, and I state my assumption if the interviewer has no preference.

1. **How is the data read?** I ask whether anyone needs a time range or a key range. The answer is no, and that decides the partition scheme.
2. **What is a file?** I assume an append-only stream with one id, such as one job run. It is open, and later it is sealed.
3. **How much data arrives?** I assume 10 GB per second and 1 million open files.
4. **What does an acknowledgment promise?** I assume that acknowledged data survives the loss of one node.
5. **How fresh is live data?** I assume 1 second at the 99th percentile.
6. **How many people follow the same file?** This decides whether fan-out is a problem. I assume 100,000 in the worst case.
7. **How long do we keep logs?** I assume 90 days.

**Not in scope:** Search inside logs needs an inverted index and belongs to another system that can consume the same stream.

## **Scale:**

**Writes:**

- 10,000,000 records/s x 1 KB = 10 GB/s raw.
- 10 GB/s x 86,400 s = 864 TB/day raw. At 5 to 1 compression, that is 172.8 TB/day.
- 1,000,000 open files x 24 one-hour periods = 24 million files/day, or about 278 new files per second.
- 864 TB / 24 million = 36 MB raw per file on average, or 7.2 MB compressed.

**Storage:**

- Hot tier: 172.8 TB x 7 days x 3 copies = 3.63 PB. With 70 TB of usable space per node, that is 52 nodes. I run 60, so each holds about 60 TB.
- Cold tier: 172.8 TB x 83 days x 1.5 for erasure coding = 21.5 PB.

**Disk bandwidth on 60 nodes:**

- Write-ahead log: 10 GB/s / 3 x 3 copies = 10 GB/s, or 167 MB/s per node.
- Extents: 10 GB/s / 5 x 3 copies = 6 GB/s, or 100 MB/s per node.
- The total is about 267 MB/s per node. That is comfortable for NVMe drives and leaves room for reads and repair.

**Why batching matters:** Without batching, three copies of 10 million records are 30 million appends per second. That is 500,000 disk syncs per second on each node. With one shared log and a group commit every 10 ms, each log device does 100 syncs per second.

**Requests:** 50,000 hosts x 5 batches/s = 250,000 requests/s. Each batch carries about 40 records, or 40 KB raw.

**Reads:**

- 200 whole-file reads/s x 7.2 MB = 1.44 GB/s of compressed data.
- 200,000 followers x 10 KB/s for an average file = 2 GB/s raw leaving the gateways.

**Conclusion:** Average write bandwidth is manageable. The hard parts are small writes, the number of open files, very popular files and the fan-out to followers.

## **API:**

```text
POST /v1/files
  { "name": "job-8841/stdout", "tenant": "t7", "retention_days": 90 }
  -> 201 { "file_id": "f_01J...", "state": "OPEN" }

POST /v1/append                       (one request holds batches for many files)
  { "producer_id": "h123", "epoch": 4,
    "batches": [ { "file_id": "f_01J...", "seq": 912, "codec": "zstd", "data": "..." } ] }
  -> 200 { "results": [ { "file_id": "f_01J...", "seq": 912, "status": "COMMITTED",
                          "end_offset": 73400 } ] }
  -> 429 with Retry-After when the partition is overloaded

POST /v1/files/{id}/seal               -> 200 { "final_length": 37748736 }

GET  /v1/files/{id}/content            -> the whole file up to the committed end
     header X-Next-Cursor: <cursor>

GET  /v1/files/{id}/tail?cursor=<c>    -> text/event-stream
     id: <cursor after this event>
     event: data
     data: {"text": "..."}

     event: sealed
     data: {"final_length": 37748736}
```

- **Results per file:** One bad batch does not fail the whole request.
- **Opaque cursor:** The client stores the cursor and sends it back. In the first version it holds a byte offset. This lets me change the format when Kafka arrives.
- **JSON in the event data:** SSE is a text format with line breaks as separators. JSON escapes the line breaks inside a log record.
- **Browser reconnect:** The browser's `EventSource` sends the last `id` in the `Last-Event-ID` header. The server prefers that header over the `cursor` in the address, which is older.

## **Data model:**

**Catalog (a sharded, strongly consistent store):**

```text
files
  file_id        primary key and shard key
  tenant, name   unique together, held in a second index
  state          OPEN | SEALING | SEALED | DELETED
  partition_id   fixed when the file is created
  final_length   set at seal
  expires_at

extents
  file_id, start_offset    primary key
  end_offset               exclusive
  tier                     HOT | COLD
  location                 node group plus object path, or cold object key
  checksum, codec

partition_map
  partition_id   0 .. 4095
  replicas       three nodes in three zones
  leader, epoch
  version
```

**On a data node:**

- The write-ahead log holds `(partition, epoch, file_id, start_offset, producer_id, seq, bytes)`.
- A memory buffer for each open file holds compressed blocks that are not yet in an extent.
- A small index holds the committed end of each open file and the last `seq` of each producer for each file.

**Why there are two maps:** The partition map tells a writer who owns an open file. The extents tell a reader where every byte lives. A node replacement changes one row in the partition map, so I do not rewrite millions of file rows.

**Catalog load:** At 36 MB per file and 8 MB per extent, a file has about 5 extents. That gives 278 creates, about 1,390 extents and 278 seals per second, so about 2,000 writes per second. The committed end of an open file stays on the data node, because a catalog write for each append would create a new bottleneck.

## **Architecture:**

```text
WRITE PATH
 producer host            ingest gateway           data nodes (3 per partition)
 +-------------+  batch   +----------------+       +---------------------------+
 | agent       |--------->| auth, quota    |------>| leader                    |
 | 200 ms or   |          | regroup by     |       |  shared WAL, group commit |
 | 64 KB       |<---------| partition      |<------|  replicate to followers   |
 | disk spool  |   ack    +-------+--------+  ack  |  ack after 2 of 3 commit  |
 +-------------+                  |                +-------------+-------------+
                                  | cached map                   | flush at 8 MB
                          +-------v--------+   extent rows  +----v--------------+
                          | catalog        |<---------------| compressed extents|
                          | files, extents |                +----+--------------+
                          | partition map  |                     | after seal
                          +-------^--------+                +----v--------------+
                                  |                         | cold object store |
READ PATH                         | lookup                  +----^--------------+
 +--------+  GET content  +-------+--------+  read extents       |
 | reader |-------------->| read gateway   |---------------------+--> data nodes
 +--------+               +----------------+
 +--------+  SSE tail     +----------------+  one read per file
 | many   |==============>| tail gateway   |----------------------> partition leader
 | readers|  own cursors  | ring per file  |
 +--------+               +----------------+
```

**Write path:**

1. The agent on each host groups records for 200 ms or until it has 64 KB. It keeps a bounded copy on local disk until the ack arrives.
2. The gateway checks identity and quota. It computes `partition = hash(file_id) % 4096` when a file is created, and it uses the stored value later.
3. The gateway groups batches by partition and sends them to each partition leader.
4. The leader drops repeated batches and gives each new batch a start offset. It appends the batch to its log and sends it to two followers.
5. The leader moves the committed end after two of the three copies are on disk, and then it sends the ack.
6. A background step writes an extent when a file has 8 MB of raw data, when its oldest data is 15 minutes old, or when the file is sealed.

**Whole-file read path:**

1. The read gateway looks up the file and its extents.
2. It fetches the extents in parallel and streams them in offset order.
3. If the file is open, it asks the leader for the bytes after the last extent, up to the committed end.
4. It returns the next cursor, so a reader can start to follow the file with no gap.

## **Deep dives:**

### 1. Hash or range partitioning

Whole-file reads need one lookup by id, so hash partitioning fits. It spreads new files evenly, and it avoids a hot node.

Range partitioning by time would place all current writes on the newest range. It helps only when readers scan by time. If the interviewer adds time ranges later, I add a time index over extents and keep the write path unchanged.

I use 4,096 virtual partitions on 60 nodes, so each node leads about 68. A partition carries about 2.4 MB/s raw. A new node takes over some partitions, and no file id has to be hashed again.

### 2. How a reader finds a file

A pure hash is enough for an open file. It is not enough later, because extents move to the cold tier and nodes are replaced. The catalog therefore holds the real locations.

Gateways cache the partition map and its version. A node that no longer leads a partition rejects the request with the new version, and the gateway refreshes. Extents never change, so their rows are safe to cache until the file is moved or deleted. When a file moves to the cold tier, I copy it, verify checksums, update the rows and delete the old copy one hour later. A reader with an old row still finds its data during that hour.

### 3. Write efficiency

Batching happens in four places, and each one removes a different cost.

| Place | Rule | Cost that it removes |
|---|---|---|
| Agent | 200 ms or 64 KB | Network requests |
| Gateway | 10 ms per partition | Small messages to leaders |
| Data node | Group commit every 10 ms | Disk syncs |
| Extent flush | 8 MB, 15 minutes or seal | Small files and catalog rows |

**One shared log per device:** A log for each file would turn 1 million open files into random writes. A shared log keeps the disk sequential.

**Memory:** The average open buffer is half of 8 MB, which is 4 MB raw. For 1 million files, 5 to 1 compression and 3 copies, that is 2.4 TB, or 40 GB per node.

**Log space:** Data can wait 15 minutes before it reaches an extent. The log then holds 10 GB/s x 900 s / 60 nodes = 150 GB per node. The age rule matters because one slow file would otherwise stop the log from being trimmed.

**Overload:** The leader has a limit on unflushed bytes. Above it, the leader returns 429, the agent spools to disk, and batches grow. Larger batches are more efficient, so the system gains capacity under pressure. The agent drops the oldest debug records first if its spool fills, and it writes a record that says how many were lost.

### 4. Commit rule and failover

A leader may show data to a reader only after it is committed on two of three nodes. Otherwise, a reader could see bytes that disappear after a leader crash.

A consensus group for each partition elects a new leader. The new leader must hold all committed entries, and it gets a higher epoch. Followers reject messages with an older epoch, so an old leader cannot commit after it loses its role. Offsets of committed bytes never change, and a reader can therefore resume on the new leader.

**Repeated batches:** The key is `(file_id, producer_id, epoch, seq)`. The last `seq` is part of the replicated state, so the check still works after failover. A gap in `seq` is rejected, and the agent sends the missing batch first.

### 5. Live tailing and what is new for each reader

The answer is one number per reader, which is its next offset. New data is every committed byte from that offset to the committed end.

```python
def tail(file_id, cursor, conn):
    pos = cursor
    while conn.is_open():
        data, pos_after, state = read_committed(file_id, start=pos, max_bytes=65536)
        if data:
            conn.send(event="data", id=pos_after, body=data)   # waits if the socket is full
            pos = pos_after
        elif state.sealed and pos == state.final_length:
            conn.send(event="sealed", id=pos, body=state.final_length)
            return
        else:
            # Returns at once if the committed end is past pos or the file is sealed.
            wait_for_commit_or_seal(file_id, after=pos, timeout=15)
            conn.heartbeat_if_idle()
```

- **No missed wake-up:** `wait_for_commit_or_seal` takes the position and checks it again before it sleeps. A commit between the read and the wait is therefore not lost. A seal wakes the loop too, because an end event would otherwise wait for the 15-second timeout.
- **No gap between history and live data:** The same loop serves both. It starts at offset 0 for a new reader and simply catches up.
- **State:** The client keeps the durable cursor. The server keeps a copy only while the connection is open, so any gateway can serve a reconnect.
- **Delivery promise:** A reconnect may repeat an event that the client received but did not record. The client discards events at or below its cursor.

**Why SSE:** Data flows only from server to client. SSE runs over plain HTTP and has reconnect built in. WebSocket is useful when the client also sends many messages. Long polling is my fallback for proxies that hold back streamed responses.

**Freshness budget:** 200 ms in the agent, 10 ms in the gateway, about 20 ms for commit and about 50 ms in the tail gateway give 280 ms before network time and queues. That leaves room inside the target of 1 second.

### 6. Many live readers

A direct connection from each reader to a data node mixes slow clients with the write path. I put a separate tail gateway tier between them.

- **Shared upstream read:** Each gateway opens one read for each followed file and keeps recent data in a ring buffer in memory. Every local reader has only a cursor into that ring.
- **Popular file:** With 100,000 readers on 20 gateways, the leader serves 20 reads. Without the tier, it would serve 100,000.
- **Routing:** I send readers of one file to a few gateways by hash of the file id. A popular file is allowed on more gateways.
- **Memory:** 200,000 connections x 64 KB of socket buffer = 12.8 GB, or 640 MB on each of 20 gateways. Asynchronous I/O means that a connection does not need its own thread.
- **Slow reader:** The gateway never queues data for one reader without a limit. A reader that falls out of the ring reads stored data at a limited rate, or it chooses to jump to the live end.
- **Merged events:** The gateway sends at most one event every 100 ms to a reader, which reduces small packets.

### 7. Kafka takes over fan-out

The simple design breaks when tail reads compete with commits on partition leaders. Other consumers, such as search and alerting, make it worse. I then put Kafka behind the ingest gateway.

```text
agents -> ingest gateway -> Kafka (4,096 partitions, key = file_id)
                              |-> storage writers -> extents + catalog
                              |-> tail gateways   -> SSE readers
                              |-> search, alerting, other consumers
```

- **One write:** The gateway writes only to Kafka. Two separate writes to Kafka and storage could disagree after a crash. Kafka replaces the write-ahead log of the data nodes.
- **Durability:** I use three replicas, `acks=all` and `min.insync.replicas=2`. Kafka relies on replication and does not sync every message to disk by default, so I place replicas in three zones.
- **Topic shape:** I do not create a topic for each file, because 1 million topics would overload cluster metadata. I also do not create a Kafka consumer for each reader.
- **Tail gateways:** A gateway is assigned partitions, reads each one once and passes records to its readers by file id. An average partition carries about 0.8 MB/s of compressed data, so reading all of it to serve a few files is cheap.
- **Cursor:** The cursor now holds the Kafka partition and offset. Each extent row also stores the first and last Kafka offsets that it covers. A reader gets extents first and then continues from Kafka at the next offset.
- **Storage writer:** It commits its Kafka offset only after the extent and its catalog row are durable. The extent key comes from the file id and the first Kafka offset. After a crash, the writer replays from the last commit. It discards a record whose offset is already covered by an extent.
- **Repeated batches:** An agent can retry through a different gateway, so Kafka's own producer check does not catch every repeat. The storage writer and the tail gateway apply the same rule on `producer_id` and `seq`. The storage writer saves its last `seq` values with its Kafka offset. A tail gateway that takes over a partition first rereads the last few minutes to rebuild them, so a very late repeat can still reach a live reader. The stored file does not contain it.
- **Retention:** Six hours need 3.33 GB/s x 21,600 s x 3 copies = 216 TB. That gives storage writers six hours to recover from a failure.

**Migration:** A file uses one path for its whole life. New files start on Kafka after the switch, and older files finish on the old path. The opaque cursor hides the difference from clients.

### 8. One very large file

Hashing cannot split a single file, so one very fast writer can fill a partition. I first apply a rate limit per file. If a customer really needs more, the file gets several lanes, and each lane goes to its own partition.

The cost is order. Each lane keeps its own order, and the reader merges lanes by timestamp. That merge is approximate, so I make lanes an explicit option.

## **Trade-offs:**

| Decision | Benefit | Cost | When I would change it |
|---|---|---|---|
| Hash by file id | Even load and simple lookup | No range scans | Readers need time ranges |
| Ack after 2 of 3 commits | Survives one node | Adds a few milliseconds | Logs may be lost, so ack from memory |
| 200 ms agent batches | 5 requests/s per host | Adds delay to live data | The freshness target is far below 1 second |
| 8 MB extents | Few rows and fast reads | 40 GB of buffers per node | Most files are tiny, so pack files together |
| Three copies hot, erasure coding cold | Fast repair and cheap storage | Data is moved once | Hot storage dominates cost |
| SSE | Simple and resumes by itself | One direction, text only | Clients must send data on the same stream |
| Kafka added later | Shared buffer and many consumers | Another large cluster to run | Kafka exists already, so use it from the start |

**The main judgment:** I do not start with Kafka. The first version already has offsets, partitions and an opaque cursor, so Kafka replaces parts of it without a new API.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Producer host dies | Unsent records are lost | Sync the spool to disk for important logs |
| Gateway dies | Requests fail | Agents retry, and repeated batches are dropped |
| Leader dies | Writes to its partitions pause for seconds | A follower with all committed data takes over |
| Two replicas are lost | The partition cannot commit | Reject writes, send new files to other partitions and page the operator |
| Data node disk is lost | Copies fall to two | Rebuild from many peers |
| Catalog is down | New files and cold lookups fail | Appends to open files continue with cached maps, and extent rows wait in the log |
| Tail gateway dies | Its readers disconnect | Readers reconnect elsewhere with their cursors |
| Extent is damaged | A checksum fails | Read another copy and repair the bad one |
| Producer never seals | The file stays open | Seal it after a period with no writes, and reject later appends |

**Repair time:** A lost node holds 60 TB. If 59 peers each give 50 MB/s, the rebuild takes 60 TB / 2.95 GB/s, which is about 5.7 hours.

**Reconnect storms:** After a gateway fails, 10,000 readers may return at once. The server sends a random SSE `retry` value in advance, and each gateway limits new connections per second.

**What I watch:**

- Append success rate and time to ack at the 50th and 99th percentiles.
- Time from commit to delivery. A test writer and a test reader measure it all the time.
- Unflushed bytes, age of the oldest unflushed record and free log space on each node.
- Load per partition compared with the median, which shows hot files.
- Partitions with fewer than three copies.
- Connections per gateway, slow readers and the share of reads served from the ring.
- Storage writer lag after Kafka is in place. I alert well before it reaches the six-hour retention limit.
- Records dropped by agents, because silent loss is the worst failure in a log system.

**Security:** Each tenant has its own quota and encryption key. The gateway checks access when a stream opens and again at intervals, because a stream can outlive a permission. Agents remove known secret patterns before they send.

## **Follow-ups:**

**1. How does the server know which data to send to each reader next?**
Every reader has a cursor that names its next offset. The server sends committed bytes from the cursor to the committed end and puts the new cursor in the event id. The client returns that id after a reconnect. The server therefore needs no durable record for each reader.

**2. Does one long-lived connection for each reader overload the server?**
An idle connection costs memory, and it does not need a thread. The real costs are repeated reads and slow clients. Tail gateways read each file once and share the result, and they limit the buffer for each client. Data nodes see a load that depends on the number of gateways. When even that is too much, the gateways read from Kafka.

**3. How do you scale further?**
I scale each tier by its own limit.

- Gateways hold no durable state, so I add more of them.
- Data nodes take over virtual partitions from existing nodes.
- The catalog is sharded by file id.
- Kafka separates the speed of writers from the speed of readers.
- Beyond one cluster, I build cells. Each cell is a full copy of the system with its own tenants, and a small directory maps a tenant to a cell. A failure then affects one cell.
- For several regions, producers write in their own region, and the directory sends readers there. I copy sealed files to another region only when a customer needs disaster recovery.

**4. What changes if the interviewer now asks for time ranges?**
I store the first and last timestamp in each extent row. A query on one file then reads only matching extents. Queries across files go to a separate index that consumes the same stream.

**5. Can a reader see data that is later lost?**
It cannot after the loss of one node, because the server shows only committed bytes. Losing two nodes at the same time can lose data that only those two had stored.

**6. How do you delete old logs?**
A sweeper finds files past `expires_at`, marks them deleted and removes the objects later. Files with the same retention can share cold objects, so one delete removes many files.

## **What a strong answer shows at each level:**

The report does not give a level, so these bars are this bank's judgment.

- **Mid level:** The candidate asks about read patterns and chooses hash partitioning with a reason. The design has a catalog, batching and replicas. With a hint, the candidate explains offsets for live readers.
- **Senior:** The candidate does the arithmetic and finds that small writes and fan-out are the hard parts. The answer covers the commit rule, repeated batches, the change from history to live data, and slow readers. Each new requirement extends the design without a restart.
- **Principal:** The candidate says when each version breaks and does not build the last version first. The answer covers one source of truth with Kafka, migration of open files, cells, cost and operations. The candidate also says what the system does not promise.

**Common mistakes:**

- The candidate proposes Kafka in the first minute and cannot say what it replaces.
- The candidate creates one Kafka topic for each file or one consumer for each reader.
- The candidate shows data to readers before it is committed.
- The candidate updates the catalog on every append.
- The candidate offers SSE and has no answer about what is new for each reader.
