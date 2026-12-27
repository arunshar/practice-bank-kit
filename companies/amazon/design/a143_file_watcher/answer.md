# a143: File watcher for millions of files, design answer

**The answer in one minute:** An agent on each host listens to the operating system for file notifications. It compares each notification with a small local index, then saves the index change and the event together on local disk. It sends events through an ingestion service to Kafka, which gives durable storage, fan-out and replay. Notifications can be lost, so a scan regularly compares the disk with the index and repairs the difference. Delivery is at least once, and a version on every event lets consumers ignore duplicates and old events.

This was the third technical question in a phone screen. Say the paragraph above first, draw the diagram, and spend the remaining time on lost events and ordering.

## **Clarify:**

Ask these questions, then state a default if the interviewer leaves the choice to you.

| Question | Default used here | Why it matters |
|---|---|---|
| Are files on local disks, a network drive or object storage? | Local disks on Linux hosts | Native notifications work only where the kernel sees the change |
| May I install an agent? | Yes, one per host | Without an agent, only remote scans remain |
| Do consumers need every write or the latest state? | Latest state | This decides whether merging edits is allowed |
| How fresh must events be? | p99 of 2 seconds, and 10 seconds for edits | This sets the batch and merge windows |
| Which order matters? | Order per file | Global order would force one partition |
| How far back is replay needed? | 14 days live, older from the archive | This sets log storage |

**In scope:** The design covers detection, delivery, repair and replay.

**Out of scope:** It does not copy file content, and it does not block a write before it happens.

## **Scale:**

All inputs are assumptions, and the arithmetic follows from them.

| Quantity | Calculation | Result |
|---|---|---|
| Files per average host | 50,000,000 / 1,000 | 50,000 |
| Directories, at 20 files each | 50,000,000 / 20 | 2.5 million |
| Directories on the largest host | 5,000,000 / 20 | 250,000 |
| Kernel memory for watches there | 250,000 x about 1 KB | about 250 MB |
| Raw notifications per day | 5 million active files x 40 | 200 million |
| Raw average rate | 200,000,000 / 86,400 | about 2,300 per second |
| Raw peak rate, at 20 times average | 2,315 x 20 | about 46,000, so plan for 50,000 per second |
| Published events, merged 5 to 1 | 200 million / 5 | 40 million per day, 10,000 per second at peak |
| Main topic storage | 40 million x 500 B x 3 copies x 14 days | 840 GB |
| Raw topic storage | 200 million x 500 B x 3 copies x 2 days | 600 GB |
| Local index, all hosts | 50 million x 300 B | 15 GB, and 1.5 GB on the largest host |

**Bandwidth:** The main topic needs 10,000 x 500 B = 5 MB per second at peak. The raw topic needs 25 MB per second. Kafka handles this easily, so bytes are not the bottleneck.

**Partitions:** Suppose the slowest consumer spends 10 ms on each event and handles a partition serially. One partition then gives 100 events per second, so 10,000 events per second need 100 partitions. I choose 128 to leave some room.

**Scan time:** A scan limited to 5,000 file checks per second needs 5,000,000 / 5,000 = 1,000 seconds on the largest host, which is about 17 minutes. An average host needs 10 seconds. A scan starts every 6 hours, so the worst repair delay is a little over 6 hours.

**Spool size:** A very busy host may publish 2,000 events per second, which is 1 MB per second. A 10 GB spool then lasts 10,000 seconds, or about 2.8 hours. An average host writes 40,000 events per day, or 20 MB, so its spool lasts for months. These figures cover the main events. Raw events get a separate, smaller quota.

The hard parts are the watch count on large hosts, the short bursts that overflow the kernel queue, and correctness after a loss.

## **API:**

**Agent to ingestion service:**

```text
POST /v1/roots/{root_id}/events:batch
  body:  {epoch, first_seq, last_seq, events[]}
  200:   {acked_through_seq}      sent only after Kafka confirms the batch
  409:   {current_epoch}          this agent no longer owns the root
  429:   {retry_after_ms}         slow down and keep events in the spool

POST /v1/agents/{host_id}/heartbeat
  body:  {agent_version, roots: [{root_id, epoch, last_seq, last_scan_at, spool_bytes}]}
```

**Control plane:**

```text
PUT  /v1/roots/{root_id}          {host_id, path, include[], exclude[], scan_interval, merge_window_ms}
POST /v1/roots/{root_id}/scans    {path_prefix, priority}
POST /v1/roots/{root_id}/claim    {host_id} -> {epoch}     raises the epoch atomically
```

**Consumer interface:** Consumers read Kafka directly with their own consumer group. The topics are `file-events`, `file-events-raw` and `file-state`. The state topic is compacted, so it keeps the latest record for each file. A small stream job builds it from `file-events` and uses the same version check. Raw events have their own sequence, so they do not affect gap checks on the main topic.

## **Data model:**

**Event:** This extends the suggested schema in question.md.

```json
{
  "event_id": "root-9:3:88121",
  "event_type": "CREATE | MODIFY | DELETE | RENAME",
  "file_key": {"filesystem_id": "fs-1", "inode": "12345", "birth_time": "..."},
  "parent_key": {"filesystem_id": "fs-1", "inode": "900", "birth_time": "..."},
  "path": "/root/a.txt",
  "old_path": "/root/old-a.txt",
  "is_dir": false,
  "root_id": "root-9",
  "epoch": 3,
  "seq": 88121,
  "size": 1024,
  "mtime": "...",
  "observed_at": "...",
  "host_id": "host-17",
  "source": "native_watch | reconciliation",
  "schema_version": 1
}
```

- **Identity:** An inode number can be reused after a deletion. Birth time separates the old file from the new one. If the file system has no birth time, the agent stores a generated id in its index.
- **Hard links:** One inode can have several paths. The index therefore stores links as (parent_key, name) pairs, and removing one link is a DELETE only when it is the last one inside the root. Other link changes are sent as path updates on the same file.
- **Version:** The pair (epoch, seq) is the version. One agent owns a root and raises seq by one for each published event. The epoch rises when ownership changes or the local index is lost. Versions compare only inside one root, so a move between two roots is a DELETE in the first and a CREATE in the second.
- **Event id:** The id is built from root, epoch and seq. The agent saves it before sending, so a resend has the same id.
- **Control records:** OVERFLOW, SCAN_START and SCAN_END describe a root and not a file. They have no file key, so the ingestion service copies them to every partition.
- **Clock:** `observed_at` is for people and metrics. It never decides order, because host clocks differ.

**Local store on each host:** One embedded key-value store holds four sets of records.

| Records | Key | Value |
|---|---|---|
| Index | file_key | links, size, mtime, ctime, last version |
| Children | (parent_key, name) | file_key |
| Spool | (root_id, epoch, seq) | event bytes |
| Scan cursor | (root_id, scan_id) | last finished directory |

**Central stores:** A metadata database holds roots, owners, epochs and scan status. A copy of the snapshots can be sharded by (host_id, root_id, path_prefix) for queries. Kafka holds the events and the consumer offsets.

## **Architecture:**

```text
 HOST (x 1,000)
 +----------------------------------------------------------+
 | file system                                              |
 |    | notifications             ^ throttled scan          |
 |    v                           |                         |
 | [watcher] --> [state machine per root] <-- [reconciler]  |
 |                   |  one local transaction               |
 |                   v                                      |
 |            [index + spool on disk] --> [sender]          |
 +-------------------------------------------|--------------+
                                             | batches, mutual TLS
                                             v
 [control plane] <---- heartbeat ---- [ingestion service]
  roots, owners,                             |
  epochs, scans                              v
                               Kafka: file-events (128 partitions)
                                      file-events-raw (short retention)
                                      file-state (compacted)
                                 |          |            |
                                 v          v            v
                              indexer    security     archive in S3
                                         scanner      and gap auditor
```

**Path of one edit:**

1. The kernel queues a notification, and the watcher reads it quickly into memory.
2. The state machine waits for the merge window, checks the file on disk and compares it with the index.
3. If the state differs, one local transaction updates the index and adds the event to the spool.
4. The sender posts a batch, and the ingestion service writes it to Kafka with `acks=all`.
5. The agent removes the spool entries after the ingestion service confirms them.
6. Each consumer applies the event and then commits its offset.

**Why an ingestion service exists:** It checks that a host may write to a root, validates the schema and limits rates. It also keeps 1,000 agents from holding their own Kafka connections and credentials.

## **Deep dives:**

### 1. Collecting notifications correctly

Linux inotify watches one directory at a time and does not include subdirectories. The agent must add a watch for every directory, and this creates several traps.

- **New directory race:** Files can appear in a new directory before its watch exists. The agent adds the watch first and then lists the directory. The index removes any double sighting.
- **Rename pairs:** A rename arrives as two halves with the same cookie. The agent joins them. If the second half does not arrive within a short wait, the file left the root and the agent emits DELETE.
- **Move into a root:** A directory that moves in brings files that never produced notifications. The agent scans that subtree at once.
- **Queue overflow:** The kernel queue has a limit, often 16,384 entries by default. A burst of 20,000 per second fills it in 0.8 seconds if the reader stops. The reader thread therefore only copies entries to memory, and the limit is raised.
- **Watch limits:** On the largest hosts, fanotify can mark a whole file system with one mark. It needs higher privileges and a recent kernel, so I use it only where inotify becomes costly.

macOS has FSEvents and Windows has ReadDirectoryChangesW. A small adapter hides these differences, and the state machine stays the same.

### 2. Making loss repairable

A notification is treated as a hint to look at a file. The disk is the truth. This idea makes the design simple, because every event comes from comparing the disk with the index.

**Local atomic write:** The index update and the spool entry must commit together. If the index were saved first and the process crashed, the next scan would see no difference and the event would be lost forever.

**Reconciler:** It walks each root, lists a directory, and compares names and metadata with the index. It emits CREATE, MODIFY, RENAME or DELETE events with the source set to `reconciliation`. The same file key at a new path means a rename. Two paths swapped between scans are also visible through the file keys.

**Scan and watcher race:** A scan can read old metadata while a new notification arrives. Both paths therefore send candidates to the same state machine for the root. It checks the file again just before it commits, so an old scan result cannot overwrite a newer state.

**Triggers:** A full scan runs every 6 hours with a random start offset. A priority scan runs after a restart, a queue overflow or a watch setup error. An overflow also raises an OVERFLOW marker, so consumers know that the root may be behind until the scan completes. The kernel does not say which directory lost events, so an inotify overflow requires a scan of the roots that share that queue.

**Limits of repair:** A file that is created and deleted between two scans, with its notifications lost, leaves no trace. The design promises the correct final state, and it does not promise the full history. An edit that restores size, mtime and ctime also cannot be seen without a checksum, so I would add sampled checksums only for sensitive roots.

### 3. Order, duplicates and versions

Kafka keeps order only inside a partition. The key is `file_key`, so all events for one file go to the same partition.

**Duplicates still occur:** The idempotent producer removes duplicates caused by its own retries. It does not know when an agent sends the same batch again through a different ingestion server. That case can also place an old copy after a newer event. The version check at the consumer handles both.

```sql
UPDATE files
SET path = :path, size = :size, deleted = :deleted, epoch = :epoch, seq = :seq
WHERE root_id = :root AND file_key = :file_key
  AND (epoch, seq) < (:epoch, :seq);
```

An insert handles the first event for a file. A deleted file keeps a tombstone row for the replay period, so a late old edit cannot bring it back.

**Order between files:** Consider case 3 in question.md. The old `a.txt` and the new `a.txt` have different keys, so they may be in different partitions. A consumer that stores data by path could apply the new CREATE and then the old DELETE. It must delete a path only when the stored file key matches the key in the DELETE event.

```sql
DELETE FROM paths WHERE root_id = :root AND path = :path AND file_key = :file_key;
```

An insert or update of a path also needs a version check. A delayed edit of the old `a.txt` could otherwise take the path back from the new file. Both files are in one root, so their versions compare, and the consumer changes a path row only when the event is newer than that row.

Many editors save by writing a temporary file and renaming it over the original. The path then points to a new file key. The same check keeps this common case correct, and the event for the replaced file is a DELETE.

### 4. Repeated updates

The agent merges edits to one file while they keep arriving. It publishes after 1 quiet second, or after 5 seconds in total if the writes never stop. The limit matters because an active log file would otherwise never produce an event.

A DELETE or RENAME ends the window. The agent publishes the waiting edit first and then the boundary event. Sequence numbers are assigned after merging, so merging does not create false gaps.

### 5. Progress, recovery and replay

- **Progress:** Each consumer group commits its offset after its side effect is durable. A crash between the two steps repeats some events, and the version check makes the repeat harmless.
- **External actions:** A consumer that sends an email or calls another service stores `event_id` as an idempotency key.
- **Failed events:** Transient errors are retried with a delay. An event that always fails goes to a dead letter topic with an alert. Later events for that file still carry the full current state, so a state consumer can recover on the next one.
- **Recent replay:** The consumer looks up offsets by time and reads with a new group, so live processing is not disturbed.
- **Old replay:** Events older than 14 days are read from the archive in S3.
- **New consumer:** It first records the `file-events` offsets that the state job has committed. It then loads `file-state` to its end and reads events from the recorded offsets. The current end of `file-events` would be the wrong start, because the state job may be behind it and the events between them would be skipped. The state job commits an offset only after its output is durable, so any overlap is safe because of versions.

**Gap auditor:** Sequence numbers are continuous for each (root, epoch). A small consumer reads all partitions and tracks the highest number with no gap before it. The heartbeat gives the newest number at the agent, so a missing tail is visible too. A gap that lasts longer than a few minutes starts a resend or a scan.

### 6. Backpressure

If Kafka is slow, the ingestion service returns 429 and the spool grows. If the spool passes 80% of its quota, the agent stops sending raw events and lengthens the merge window. If it is full, the agent drops the spool and marks the root for a full resync. It claims a new epoch as soon as it can reach the control plane. The file system is still intact, so the final state is recoverable while the detailed history is lost.

A resync sends one record per existing file. It carries a scan id with start and end markers for the root. The agent sends the end marker only after Kafka has confirmed every earlier record. When a consumer reads the end marker in a partition, it removes that partition's files from the root if their epoch is older than the new one.

A slow consumer does not slow the agents, because Kafka stores its backlog. The team adds consumer workers up to the partition count.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Notifications plus scans | Events are fast and errors are repaired | Two code paths and extra disk reads | Scans alone are enough if hours of delay are acceptable |
| Partition by file key | Load is spread and each file is ordered | No order between files | Partition by root if consumers need directory order and accept hot partitions |
| Agent on each host | Local notifications and an outage buffer | Fleet rollout and local resource use | Use storage events when files are in S3 |
| At least once with versions | Simple recovery | Every consumer needs a version check | A shared client library reduces this work |
| Merge edits | Five times fewer events in this estimate | Intermediate states are hidden | Read the raw topic for audit work |
| Kafka | Replay, fan-out and order per key | A cluster to operate | Kinesis lowers operations work, and SQS fits one consumer with no replay |
| Six-hour scan | Low disk load | A silent miss can last about 6 hours | Scan important roots more often |

**Partition growth:** Adding partitions changes which partition a key uses, so order can break during the change. I start with extra partitions. A later change uses a new topic and a planned consumer move.

## **Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| Agent crashes | Heartbeat is missing | Restart, resend the spool, scan all its roots |
| Kernel queue overflows | Overflow count rises | Priority scan, faster reader, higher queue limit |
| Network or Kafka is down | Spool size and age rise | Keep events locally and send them in order later |
| Host disk is almost full | Spool quota alert at 80% | Longer merge window, then a full resync if needed |
| Host is lost | Missed heartbeats and an owner check | Files on its local disk are unavailable, so mark the root as unreachable and do not emit deletions |
| A mount disappears | Root file system id changes or the root is empty | Stop the scan and alert, because a missing mount must not look like millions of deletions |
| Two agents claim one root | An old epoch reaches ingestion | Reject the batch with 409 |
| Consumer is stuck | Consumer lag and oldest event age rise | Add workers, or move the failing event to the dead letter topic |
| Bad agent release | Mismatch rate rises on the first hosts | Stop the rollout and return to the last version |

**Main health metrics:**

- Time from observation to Kafka confirmation shows event lag. I alert when p99 is above 2 seconds for create, delete and rename events.
- The mismatch rate is the share of scanned files that the watcher missed. It is the best measure of correctness.
- Scan age and scan duration show how old the last full check is.
- Spool size, overflow count, consumer lag and event rate per root show where load is building.

**End-to-end check:** A probe on each host creates, edits, renames and deletes one test file every minute. A consumer measures arrival time. This catches a watcher that is running but blind.

**Security:** Paths can reveal private data. Traffic is encrypted, agents have read-only access, topic access is limited per team, and roots can exclude paths.

## **Follow-ups:**

No follow-up was reported. These are the practice follow-ups from question.md.

1. **Shared network drive:** A client kernel does not see changes made by other clients, so inotify on a client is not enough. I would run the agent on the file server or use the storage vendor's change log. If neither is available, several workers scan different path prefixes and hold leases with epochs.
2. **Objects in S3:** I would remove the agents and use S3 Event Notifications into SQS or EventBridge, with S3 Inventory for repair. These notifications are at least once and may arrive out of order. The `sequencer` field compares events for the same key. A rename in a general purpose bucket is a copy and a delete, so the design needs a rule to link them.
3. **Rename of a large directory:** The agent emits one RENAME event for the directory. Children keep their file keys and parent keys, so the index does not change one million rows. A consumer that stores full paths can rewrite the prefix, or it can read an expanded topic made by a separate rate-limited job.
4. **Every single write:** I cannot promise this with file notifications. The kernel can merge identical notifications, and a queue can overflow. The raw topic contains every notification that the agent received. A true write audit needs kernel auditing or a log in the application that writes the files.
5. **New consumer:** It loads the compacted state topic and then follows the event log, as deep dive 5 explains.
6. **Exactly once:** Kafka transactions can give exactly-once processing from one Kafka topic to another. They do not cover the file system or an outside database. I offer at-least-once delivery with idempotent effects.
7. **Agent rollout:** I release to 1% of hosts, then 10%, then all. Each step waits for normal mismatch rate, CPU use and lag. The spool format must be readable by the previous version so that rollback works.

## **What a strong answer shows at each level:**

The report did not state a level. This table is coaching judgment and does not come from the report.

| Level | What the interviewer should see |
|---|---|
| L4 | A clear flow from agent to Kafka to consumers. The candidate defines the event, uses a key for order, and commits offsets after the work is done. |
| L5 | The candidate raises lost notifications without a prompt and adds the spool, scans, versions and merging. The arithmetic supports the partition count and the scan interval. |
| L6 | The candidate states exactly what is and is not promised. They find the crash gap between index and spool, the path reuse problem across partitions, and the missing mount. They also plan rollout, ownership and cost. |

**Common mistakes:**

- One central process polls every remote file.
- The path is used as the identity of a file.
- The candidate assumes that inotify never loses events or that it watches subdirectories.
- The candidate says that Kafka makes the whole system exactly once.
- Offsets are committed before the side effect is saved.
