# l062: Real-time collaborative code editor, design answer

The source gives 10,000 concurrent sessions, tens of viewers per session and a delay of tens of milliseconds. The other figures below are assumptions from `question.md`.

**Short answer:** The document is the result of applying an ordered list of edits. One admin means that one server can number the edits 1, 2, 3 and so on. The server saves each edit, then sends it to every viewer. A viewer applies edits strictly in number order. A new viewer loads a snapshot and then the edits after it. With one editor there are no conflicting edits, so the whole family of merge algorithms is not needed.

**Clarify:**

I would ask these questions first and state a default for each.

1. Is there exactly one writer at any moment? The prompt says yes, and this is the fact that makes the design simple.
2. Can the edit right move to another person, for example when the admin disconnects? I assume yes, by an explicit step.
3. How many viewers can one session have? The prompt says tens. I plan with 30 on average and 100 at most.
4. How fresh must a viewer be? The prompt says tens of milliseconds. I use less than 100 ms at p95 within one region, from keystroke to screen.
5. May a viewer see an edit that is later lost in a crash? I assume no, so the server saves an edit before it broadcasts it.
6. Is code execution in scope? It is optional, and the interviewer signals that it is not the focus. I name a separate sandbox service in two sentences and return to it only if asked.
7. What should a viewer see during a short network interruption? I assume the last known text with a "reconnecting" label, and then a quick catch-up.

The functional scope is create, join, edit, watch, catch up, and optionally run. Cursor positions are useful but may be lossy.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Open connections | 10,000 sessions x (1 admin + 30 viewers) | 310,000 |
| Edit batches written | 10,000 x 2 per second | 20,000/s |
| Messages delivered | 20,000 x 30 viewers | 600,000/s |
| Write traffic at 150 bytes | 20,000 x 150 B | 3 MB/s |
| Delivery traffic | 600,000 x 150 B | 90 MB/s, or 720 Mbit/s |
| Log for a one-hour session | 3,600 x 2 x 150 B | 1.08 MB |
| Log per day at 100,000 session hours | 100,000 x 1.08 MB | 108 GB |
| Log for 30 days with 3 copies | 108 GB x 30 x 3 | about 9.7 TB |
| Gateways at 50,000 connections each | 310,000 / 50,000 = 6.2 | 7 needed, 10 deployed |

- With 10 gateways, each holds 31,000 connections. If one fails, the other 9 hold about 34,400 each.
- One ordinary session with 30 viewers and 10 batches per second sends only 10 x 30 x 150 B = 45 KB/s. The load comes from the number of sessions.
- In variant 1, a session with 10,000 viewers and 10 batches per second sends 10,000 x 10 x 150 B = 15 MB/s, or 120 Mbit/s. One process should not send all of that, so the fan-out has two levels.
- Sending the full 50 KB text on each change would cost about 333 times more than sending a 150-byte edit.

The write volume is modest. The hard parts are order, catch-up and failover.

**API:**

Ordinary HTTP requests handle setup, and one WebSocket carries the live session.

```text
POST /sessions                     -> {session_id, admin_token, viewer_link}
GET  /sessions/{id}/state          -> {snapshot_seq, text, edits_after[], head_seq}
GET  /sessions/{id}/edits?from=&to= -> an ordered range, for gap repair and playback
POST /sessions/{id}/runs           -> {run_id}   body: {seq, language, idempotency_key}

WebSocket, client to server
  hello  {token, last_seq}
  claim  {}                                    admin only, asks for the edit right
  edit   {writer_epoch, client_seq, changes:[{op, pos, length, text}]}
  cursor {pos, selection}                      may be dropped

WebSocket, server to client
  granted {writer_epoch, last_client_seq, head_seq}
  ack     {client_seq, seq}
  edit    {seq, changes}
  beat    {head_seq, checksum}                 every 2 seconds
  resync  {}                                   the client must reload the state
  run_output {run_id, chunk_no, text}
```

- A change is an insert or a delete with a position, a length and a payload, which is the form that the source expects. A delete has no payload. Replacing text is a delete followed by an insert in the same batch.
- `seq` is the server's number for an edit, and it defines the order of the document.
- `client_seq` is the admin's own counter, and it lets the server recognize a resend.
- `writer_epoch` rises each time the edit right is granted, so an old tab can be refused.
- The changes in one batch apply one after another. Each `pos` refers to the text after the earlier changes in that batch.
- Positions count UTF-16 code units, because browser strings do. The server must count the same way, or one emoji would make the copies differ.

**Data model:**

```text
session   (session_id PK, admin_id, status, head_seq, owner_epoch,
           writer_epoch, last_client_seq, latest_snapshot_seq, created_at)
edit      (session_id, seq, writer_epoch, client_seq, changes, created_at)
           PK (session_id, seq)
snapshot  (session_id, seq, object_key, checksum)      PK (session_id, seq)
run       (run_id PK, session_id, seq, idempotency_key, status, exit_code, output_key)
           UNIQUE (session_id, idempotency_key)
```

- All rows of one session live on one database shard, because the shard key is `session_id`. One small transaction can then update the session row and insert the edit.
- The `edit` table is an append-only log for each session. Nothing updates or deletes a row until the 30-day retention ends.
- At a planning figure of 5,000 small transactions per second per shard, 20,000 writes need 4 shards. I would start with 8 and confirm the figure with a load test.
- Each shard copies a commit to a second machine before it reports success, so the loss of one machine loses no acknowledged edit. The third copy follows in the background.
- Snapshot text goes to object storage, and the database keeps only the pointer.
- Cursor positions live in memory only.

**Architecture:**

```text
 Admin browser                                     Viewer browsers
      | edit                                             ^ edit, beat
      v                                                  |
 +--------------------------- Gateways (10) ----------------------------+
 |  WebSockets, token check, per-client queue, cached snapshot and tail |
 +------+-------------------------------------------------^-------------+
        | route by session                                | one copy per gateway
        v                                                 |
 +----------------+   2. publish after commit      +------+------+
 | Session owner  |------------------------------->|   Pub/sub   |
 | order, check,  |                                | per session |
 | text in memory |                                +------^------+
 +---+--------+---+                                       | output
     |        | snapshot in background              +-----+------+
     | 1.     v                                     | Run service|--> sandboxes
     | commit Object storage                        +-----^------+
     v                                                    | run at seq n
 +-----------------+      +--------------------+          |
 | Edit log and    |      | Coordinator        |     POST /runs
 | session rows    |      | partition leases   |
 +-----------------+      +--------------------+
```

The path of one edit has six steps.

1. The admin's editor shows the change immediately, keeps it in an unacknowledged list and sends the batch.
2. The gateway checks the token and forwards the batch to the session's owner.
3. The owner checks the role, `writer_epoch`, `client_seq` and the position bounds.
4. The owner commits the edit with `seq = head_seq + 1`.
5. The owner updates its in-memory text, acknowledges the admin and publishes the edit once.
6. Each gateway with viewers in the session receives one copy and writes it to its local sockets.

The delay budget at p95 is 10 ms for batching, 20 ms for the upload, 10 ms for the commit, 5 ms for the publish step, 20 ms for the download and 16 ms to draw. The sum is 81 ms, which leaves 19 ms of room under the 100 ms target. The budget is tight, so three choices matter. The batch window is short, the commit copies to a second machine in the same region only, and viewers on other continents get a looser target. Adding p95 values is only a rough guide, so the real number must be measured end to end.

**Deep dives:**

**1. Deriving the propagation model:**

I start with the simplest idea and fix what fails.

- **Send the whole text:** This is correct if old copies are never drawn over new ones, but it wastes bandwidth. It also shows that copies need a version number.
- **Send only the change:** This is small, but position 12 has meaning only for one exact text. Every viewer must therefore hold the same text that the admin had before the change.
- **Number the changes:** Let T(0) be the empty text, and let T(n) = apply(T(n-1), edit n). The `apply` step gives the same result everywhere. If two viewers have applied edits 1 to n in order, then both hold T(n) by induction.

The model needs three rules.

1. There is one order, and only the current owner extends it.
2. A viewer that holds T(n) applies only edit n+1. It drops anything numbered n or lower, and it treats a higher number as a gap.
3. An edit is saved before anyone else sees it.

The usual conflict arises when two people edit the same version at once. Here the only writer always works on a text that contains all earlier edits. Its edits arrive in its own order, so position 12 already means the right place. No position ever needs to be adjusted, and that is why no conflict algorithm is needed.

This is the insight that the interviewer checks, so I say it aloud: "Operational transform and CRDTs solve the problem of two edits that start from the same version. With one editor that case cannot happen, so an ordered log is enough. If you add a second editor, the case returns, and I would need one of those families or a lock."

**2. Joining without a gap:**

A naive client loads the text and then subscribes. It misses any edit that is made between the two steps. The safe order is the reverse.

1. Subscribe first, and hold the incoming edits in a buffer.
2. Load the newest snapshot, at number S, and the saved edits after S.
3. Apply those edits in order, which brings the text to number H.
4. Go through the buffer, drop every edit with `seq <= H`, and apply the rest in order.
5. If a number is still missing, request that range from the log.

The owner requests a snapshot every 500 edits. At 2 edits per second, this is one snapshot every 250 seconds, or 40 per second across 10,000 sessions. An average join reads 50 KB of text plus about 250 edits x 150 B = 37.5 KB. If 1,000 people join per second, the total is 87.5 MB/s, or 70 Mbit/s for each of 10 gateways. The gateway caches the snapshot and the recent edits, so a rush of joins does not hit the database. The same pattern of a snapshot plus a log also helps in other questions, such as l057 (metrics_platform), and the source suggests that you review it.

**Short network interruptions:** The prompt requires that viewers survive these. The page keeps showing the last text with a "reconnecting" label, and it retries with short random delays. On reconnect the viewer sends `last_seq`. The gateway keeps the last 500 edits of each active session in memory, so it can answer without the database. An interruption of 5 seconds misses about 10 edits, or 1.5 KB. If more than 500 edits are missing, the viewer reloads the state. The viewer never applies an edit out of order, so the text is briefly old but never wrong.

**3. Lost messages and the silent last edit:**

Pub/sub may drop messages, and the numbers make this safe because edit 9 after edit 7 reveals a gap. The dangerous case is the loss of the last edit before the admin pauses, because no later edit reveals it. The owner therefore publishes `head_seq` every 2 seconds. This costs at most 310,000 / 2 = 155,000 small deliveries per second.

The same message carries a checksum of the text at `head_seq`. A viewer at that number compares it with its own text. A mismatch is a bug, so the viewer reports it and reloads.

**4. Owner failure and two owners:**

Sessions are hashed into 1,024 partitions. Each owner process holds leases on some partitions, and each new lease carries a higher epoch number. A lease lasts 10 seconds and is renewed every 3 seconds.

A paused owner may wake up and believe that it is still in charge. The lease alone does not stop it, so the database must. When a new owner loads a session, it writes its `owner_epoch` to the session row, and the write succeeds only if the stored value is lower. Without that condition, an old owner that wakes up late could write its lower number over the new one. Each append then runs this transaction.

```sql
BEGIN;
UPDATE session
   SET head_seq = head_seq + 1, last_client_seq = :client_seq
 WHERE session_id = :id
   AND owner_epoch = :my_owner_epoch
   AND writer_epoch = :writer_epoch
   AND head_seq = :expected_head
   AND last_client_seq = :client_seq - 1;
-- If no row changed, roll back and find out which condition failed.
INSERT INTO edit (session_id, seq, writer_epoch, client_seq, changes, created_at)
VALUES (:id, :expected_head + 1, :writer_epoch, :client_seq, :changes, now());
COMMIT;
```

There are three crash points to walk through.

- **Before the commit:** The admin gets no acknowledgment and resends the edit to the new owner, which accepts it once.
- **After the commit and before the acknowledgment:** The admin resends the edit. The new owner sees that `client_seq` is already recorded, so it only acknowledges.
- **After the commit and before the publish:** The new owner's first `head_seq` message shows viewers that they are behind, and they fetch the edit.

The admin can keep typing during the failover, because the edits stay in the local list. Viewers may see a pause of about 10 seconds plus the load time. A shorter lease reduces the pause but causes more false failovers.

**5. Admin disconnect, handover and two tabs:**

The source suggests that you prepare this case. A short interruption and a real absence need different answers.

- **Short interruption:** The edit right stays with the admin for a grace period of 30 seconds. Viewers see "admin disconnected". The admin can keep typing, because the browser holds the unsent edits and resends them under the same `writer_epoch`.
- **Longer absence:** After the grace period, a person whom the admin named as a backup may claim the edit right. Without a named backup, the session stays read-only until the admin returns. The server never gives the right to a random viewer.
- **What is safe:** Every acknowledged edit is in the log on two machines, so the handover loses none of them. Edits that never left the old admin's browser are not in the log. If the old admin returns after a handover, those edits are refused, and the page offers them as a copy.

A `claim` raises `writer_epoch` and resets `last_client_seq` to zero in one transaction. The older tab's next edit fails the check, and that tab becomes read-only. The losing tab keeps its unsaved text and offers it as a copy. The server must not merge that text silently, because its positions refer to an older version.

A tab that only reconnects must not send a new `claim`. A claim would reset the counter, and an edit that was committed but not acknowledged would then be saved twice. The tab instead keeps its `writer_epoch` beside its unsaved edits and resends them under that epoch. The owner acknowledges the ones that it already holds.

The same step moves the edit right to another person. The current admin approves or the grace period has passed, the server raises the epoch, and the new writer must reach `head_seq` before its editor opens for typing. The raised epoch is the real protection, because it makes the database refuse the old writer even when that writer does not know about the handover.

**6. Slow viewers and large sessions:**

Each connection has a bounded queue of 256 KB. If it fills, the gateway empties it and sends `resync`. The viewer then jumps to the current text, which is more useful than a long delayed replay. One slow viewer never blocks the owner or the other viewers.

An ordinary session with tens of viewers fits on a few gateways. In variant 1, 10,000 viewers spread over 10 gateways, and the owner still publishes once per batch and gateway. Each gateway writes to about 1,000 sockets. At 10 batches per second this is 10,000 writes per second, or 1.5 MB/s per gateway.

**7. Code execution:**

The interviewer signals that this is not the focus, so the first answer has three sentences. "Runs go through a queue to a separate service. Each run uses an isolated light container or a micro virtual machine such as Firecracker, with no network and strict limits. Each session has a run limit, so one session cannot use up the pool." I add the following only if asked.

- A run names an exact `seq`, so everyone knows which code produced the output. An idempotency key makes a double click start one run.
- The code is untrusted. The machine has no credentials, a read-only base image, and limits on CPU time, memory, processes and output size. It is destroyed afterward.
- A session may have one active run and at most 6 runs per minute. If each session runs code once every 5 minutes, the load is 10,000 / 300 = about 33 runs per second. At 3 seconds each, about 100 runs are active at once. I would keep about 200 slots for bursts.
- Output is sent in numbered chunks to the whole session. If the run service is down, only the Run button is disabled.

**8. Security:**

The server checks the role on each edit, because hiding the cursor in the browser is not a control. Tokens name the session and the role, and they expire. Revoking a link also closes its open sockets. The page draws code as text and never as HTML. Edit size, document size and message rate have limits.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| One owner orders each session | The order is simple, and checks run in memory | A failover pauses the session | Several people must type at once |
| Save, then broadcast | Viewers never see an edit that later vanishes | It adds about 10 ms to a tight budget | If the commit is too slow, the log can be a copy in the memory of three machines, with the disk write afterward |
| WebSocket | One connection carries both directions | Gateways hold connection state | Viewers could use server-sent events, since they only receive |
| Lossy pub/sub plus the saved log | The live path is fast, and the log repairs it | Clients need gap logic | A durable stream fits if many other systems read the edits |
| Edits plus snapshots | Messages are small, and playback needs no extra data | There are two forms to keep consistent | Full text is enough for tiny documents with rare edits |
| Batches of 10 ms | A paste or a held key becomes a few messages | It saves little for normal typing | Use batches of 50 ms for very large sessions, where the looser delay saves most of the traffic |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Gateway crash | About 31,000 clients disconnect | Clients reconnect with random delays over 10 seconds, which is about 3,100 per second, and they send `last_seq` |
| Owner crash | Edits pause for that owner's sessions | A new lease and epoch start, and the admin resends |
| Database shard down | Edits on that shard cannot commit | Promote a replica that has every acknowledged write, and show the admin "not saved" |
| Pub/sub down | Viewers fall behind | Viewers notice the missing `beat` after 6 seconds and poll the log at a limited rate |
| Snapshot job fails | Joins become slower | Older snapshots plus a longer log are still correct, and an alert fires on the log length |
| Copies differ | A viewer sees wrong code | The checksum detects it, the client reloads, and the event is counted as a defect |
| Admin loses the network | Viewers see no progress | The page shows "admin disconnected", and the browser keeps unsent edits in local storage. After 30 seconds a named backup may take over |

I would watch these signals.

- **User-facing delay:** I measure p50, p95 and p99 from the admin's keystroke to the viewer's screen. Test sessions with synthetic clients avoid the problem of clocks that disagree.
- **Join time:** I measure the time from opening the link to the current text, split by document size.
- **Correctness:** I count checksum mismatches, gap repairs, resyncs and refused old epochs. The mismatch target is zero.
- **Health:** I watch commit delay, unacknowledged edits, queue depth, lease changes and connections per gateway.
- **Runs:** I watch queue wait, timeouts and sandbox start failures.

Alerts fire on delay, join time, failed commits and any mismatch. Before launch, I would run a test that drops, repeats and reorders messages and kills owners at random. Every viewer must still end with the admin's exact text.

**Follow-ups:**

1. **One editor and several editors:** With one editor, each edit is made on a text that already contains all earlier edits, so positions are always right. With several editors, two edits can start from the same version, and a position in one of them may point to the wrong place after the other is applied. I would first offer handover or one writer per file. If true shared typing is required, one of two families is needed.
   - Operational transform keeps positions. The server shifts the positions of an edit past the edits that it did not know about.
   - A CRDT, which is a data type whose copies can be merged in any order, stops using positions. It gives each character a permanent unique ID. An insert then says "place this after character K", and a delete marks one ID. Copies agree if all of them use the same tie rule for inserts at the same place. The IDs and deleted marks cost memory.
2. **Admin disconnect:** Keep the right for a grace period, then let a named backup claim it through a higher `writer_epoch`. Acknowledged edits are safe in the log. Deep dive 5 gives the steps.
3. **Safe execution:** A run names a `seq` and uses an isolated container or micro virtual machine that has no network and strict limits. Each session has one active run and at most 6 per minute.
4. **Join during typing:** Subscribe first, then load, then drop the overlap by number. Deep dive 2 gives the steps.
5. **Crash in the middle of an edit:** The log decides. An edit is either committed, and then it is delivered, or not committed, and then the admin resends it.
6. **Two admin tabs:** The newest claim wins through `writer_epoch`.
7. **Slow viewer:** The bounded queue is emptied, and the viewer jumps to the current text.
8. **Playback:** Load the snapshot before the chosen time, then apply the saved edits at their recorded times. Seeking uses the nearest earlier snapshot.
9. **Several continents:** Keep the owner and the log in the admin's region. Send one copy to a relay in each region, and let the relay serve its local viewers. Distant viewers see added network delay, so the target of tens of milliseconds cannot hold for all of them. The order stays the same.
10. **Several files (variant 3):** Add a `file_id` to each change and keep one number sequence for the session. File creation and renaming then stay in order with text edits.
11. **Undo:** The admin's editor sends the reverse change as a normal new edit. The history only grows.

**What a strong answer shows at each level:**

The source does not tag a level, so these are coaching expectations and not an official LinkedIn rubric. Candidate reports do say that a design which stays inside one service tends to cap the result at Senior.

- **Mid level:** The candidate chooses a push connection, numbers the edits, stores them and shows how a new viewer catches up. The role check happens on the server.
- **Senior:** The candidate derives the model from the single writer and states the rules that keep copies equal. The answer closes the join race, handles resends, limits slow viewers and shows the arithmetic.
- **Staff:** The candidate covers the full system of gateways, owners, log, pub/sub and run service, with clear failure boundaries. The answer fences old owners inside the database, finds the silent last edit and names the cost of each choice. It also explains exactly which assumption breaks with several writers.

**Common mistakes:**

- The candidate names a conflict algorithm even though one writer creates no conflicts. The prompt also forbids it.
- The candidate plans for 300 ms or more, although the prompt asks for tens of milliseconds.
- The candidate loads the text before subscribing and loses edits.
- The candidate trusts a lease without a check at the database.
- The candidate spends half of the hour on code execution, which is optional.

**A plan for the 60 minutes:** Spend 5 minutes on questions, 5 on scale, 10 on the derivation, 15 on the API and architecture, and 15 on joining and failover. Use the last 10 minutes for execution, trade-offs and follow-ups.
