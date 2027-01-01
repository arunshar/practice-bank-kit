# g085 answer: Offline-first sync client (45-minute design)

**Time plan:** Clarify for 5 minutes, scale for 3, API and data model for 8, architecture for 7, deep dives for 15, and trade-offs, failures and follow-ups for the last 7.

## Clarify

**Clarify:** I would confirm the scope out loud before drawing anything.

Functional requirements:

1. The user can create, edit and delete notes with no network, and every edit is durable the moment the UI shows it.
2. When the network returns, pending edits upload in order, and remote edits from other devices download.
3. Uploads are idempotent, so a retry or a duplicate never applies an edit twice.
4. The client detects version conflicts and resolves them, automatically when safe and with the user otherwise.
5. Each note and the app as a whole show a sync state: synced, syncing, conflict or failed.

Non-functional requirements:

1. Local writes finish in under 20 ms, so typing never waits on disk or network.
2. No acknowledged local edit is ever lost, including after a crash.
3. Sync converges, so all devices reach the same state once they are online and idle.
4. Sync is light on battery and data, so it batches and backs off.

Non-goals for the core design:

1. Real-time character-level co-editing by many users. I treat this as a follow-up.
2. The server's storage and sharding, which the prompt says to keep simple.
3. End-to-end encryption and sharing permissions.

The listed topic is ML system design, but this prompt has no model to train. I would say so in one sentence and treat it as a client and sync design round. I would not invent an ML component.

## Scale

**Scale:** The numbers matter mostly for the local store and the retry budget, so I keep them per device first.

Per device:

1. A heavy user has 10,000 notes at an average of 5 KB, so the local store holds 10,000 x 5 KB = 50 MB. SQLite handles this easily.
2. While typing, every change is saved at once, and changes within 2 seconds fold into one unsent operation. One hour of typing gives 3,600 / 2 = 1,800 operations.
3. A two-week offline trip with 2 hours of editing a day gives 14 x 2 x 1,800 = 50,400 raw operations. Coalescing consecutive edits to the same note before upload shrinks this to roughly a few hundred net changes, because most raw operations touch the same few notes.
4. If each raw operation stores a field diff of about 200 bytes, the outbox for that trip is 50,400 x 200 B = about 10 MB before compaction. That fits on device without trouble.

Server-facing load:

1. Assume 100 million daily active devices, each syncing 50 batches a day. That is 100,000,000 x 50 / 86,400 = about 58,000 sync requests per second on average, and perhaps 3 times that at peak, about 175,000 per second.
2. The idempotency table stores one row per applied operation. At 100 million devices x 200 operations a day x 30 days of retention x 50 bytes per row, the table holds about 30 TB. That is large but routine for a sharded key-value store, and it tells us to keep only the op id, object id and resulting version.

## API

**API:** The client talks to four endpoints. All requests carry an auth token and a device id.

```
POST /sync/push
  body: { device_id, ops: [ { op_id, object_id, base_version, kind: create|update|delete,
                              fields: {title?, body?, tags?, ...}, client_ts } ] }
  reply per op: { op_id, status: accepted|duplicate|conflict|rejected,
                  new_version?, server_object? (on conflict), error? }

GET  /sync/pull?cursor=<seq>&limit=500
  reply: { changes: [ { object_id, version, deleted, fields } ], next_cursor, has_more }

GET  /objects/<object_id>
  reply: { object_id, version, deleted, fields }

GET  /sync/snapshot?page_token=...
  reply: { objects: [ { object_id, version, deleted } ], next_page_token,
           cursor }   (change log position when the snapshot started)
```

1. `op_id` is a UUID that the client creates when the user makes the edit. It is the idempotency key, so the same op_id always gets the same answer.
2. `base_version` is the server version that the edit was made against. The server compares it with the current version to detect a conflict.
3. `duplicate` means the server already applied this op_id. It returns the version that the original write produced, which handles the lost-response case.
4. `snapshot` is the fallback when the client's cursor is too old for the change feed.

## Data model

**Data model:** The client keeps four SQLite tables in one database file, so a single transaction can update them together.

```
notes            (object_id PK, title, body, tags, folder, pinned,
                  deleted BOOL, local_updated_at)
note_base        (object_id PK, server_version, title, body, tags, folder, pinned, deleted)
outbox           (seq PK autoincrement, op_id UNIQUE, object_id, base_version, kind,
                  fields_json, state: pending|inflight|acked|conflict|failed,
                  attempts, last_error, created_at)
sync_meta        (key PK, value)   -- pull cursor, last full sync time, schema version
```

1. `notes` is what the UI reads. It is the server state with all pending local edits applied on top.
2. `note_base` is the last version the client knows the server has. It is the common ancestor for a three-way merge, and it lets the client rebuild `notes` from scratch if needed.
3. `outbox` is the durable, ordered operation log. Its rows are deleted only after the server acknowledges them.
4. The sync state of a note is derived and not stored. A note is "conflict" if any outbox row for it is in conflict, "failed" if any row failed permanently, "syncing" if any row is pending or in flight, and "synced" otherwise.

Server side, as given: each object has `(object_id, version, deleted, fields, updated_seq)`, plus a table `applied_ops(user_id, op_id) -> (object_id, result_version)` and a per-user change log ordered by `seq`.

## Architecture

**Architecture:** The client has five parts, and only the sync engine talks to the network.

```
 +-----------+     reads/subscribes      +----------------------+
 |  Editor   | <-----------------------  |   Local store        |
 |   UI      |                           |   (SQLite, WAL mode) |
 +-----+-----+                           |  notes | note_base   |
       | user edit                       |  outbox | sync_meta  |
       v                                 +----------+-----------+
 +-----------+   one transaction:                   ^
 | Repository| --  write notes row + append outbox -+
 +-----------+                                      |
                                                    | reads outbox, applies results
 +-------------------+   triggers   +---------------+---------------+
 | Connectivity and  | -----------> |          Sync engine          |
 | lifecycle monitor |              |  push loop | pull loop        |
 +-------------------+              |  coalescer | conflict resolver|
                                    +---------------+---------------+
                                                    |  HTTPS, batched
                                                    v
                                         +----------------------+
                                         |  Sync API (server)   |
                                         |  push | pull | get   |
                                         +----------------------+
```

Request path for one edit:

1. The user types, and the editor saves each change at once. Changes made within about 2 seconds fold into the same unsent outbox row, and the upload waits for that window to close.
2. The repository opens one SQLite transaction. It updates the `notes` row and appends an `outbox` row with a fresh op_id and the base version from `note_base`. It commits with the write-ahead log flushed, and only then does the UI treat the edit as saved.
3. The connectivity monitor tells the sync engine that the network is up, or a timer fires.
4. The push loop reads pending outbox rows in `seq` order, coalesces them, marks them in flight, and sends one batch.
5. For each reply, the engine runs one transaction. On `accepted` or `duplicate`, it updates `note_base` with the new version, rebases later outbox rows for that note onto the new version, and deletes the acked row. On `conflict`, it hands the row to the conflict resolver.
6. After the push drains, the pull loop fetches changes after the stored cursor. For each remote change, it updates `note_base` and recomputes `notes` as base plus pending local ops. It saves the new cursor in the same transaction.
7. The UI observes the store and redraws sync badges from the derived state.

The engine runs pushes before pulls in each cycle. That order means the server sees our edits first, and the pull then returns a state that already includes them.

## Deep dives

**Deep dives:** I would spend most of the time on three parts: the durable outbox with idempotent retries, versioning and conflict resolution, and deletes plus long offline periods.

### Deep dive 1: Durable outbox and idempotent upload

The options for recording local changes are:

1. **Dirty flag per note:** The client marks a note dirty and uploads the whole note later. It is simple, but it loses the edit history and cannot do a field-level merge.
2. **Operation log (outbox):** The client appends each change as an operation with its own id. It supports ordering, coalescing, idempotency and merge.
3. **Full event sourcing with replay:** The client stores every keystroke and replays it. It is too heavy for this scope.

I choose the operation log. The key correctness rule is that the notes row and the outbox row are written in one transaction. If the app dies before commit, neither change exists, and the user never saw a "saved" state. If it dies after commit, both exist, and the sync engine finds the outbox row on the next launch.

For idempotency, the op_id is created once at edit time and never changes, even across retries and app restarts. The server checks `applied_ops` before applying a write. If the op_id is present, it returns `duplicate` with the stored result version, and it does not write again. This one rule handles three edge cases at once: a timeout, a retry, and a success whose response was lost.

Rows marked `inflight` when the app crashes go back to `pending` on the next launch. Resending them is safe because of the op_id check.

Coalescing happens only on rows that have never been sent. Two pending updates to the same note merge into one row that keeps the earlier base version and the union of changed fields, with later values winning. The merged row gets a new op_id because no server has seen either original. I never coalesce a row that was already in flight, because the server may have applied it under its original op_id.

Retries use exponential backoff with jitter, starting at 1 second and capped at 5 minutes. Network errors and 5xx replies retry forever. A 4xx validation error marks the row `failed` and shows it to the user, because retrying a bad request will never succeed.

### Deep dive 2: Versions and conflict resolution

The options for versioning are:

1. **Server integer version per object:** It is simple and gives a total order per object. It detects that a conflict happened but not which fields differ.
2. **Version vectors per device:** They detect true concurrency without a central server, but they grow with the number of devices and are more than this design needs, because a server exists.
3. **CRDTs (conflict-free replicated data types):** They merge automatically by construction. They fit real-time text, but they add metadata and complexity.

I choose a server integer version per object, plus a per-field base copy in `note_base`. The server rejects a write whose base version is older than the current version. The client then has three versions: the base (common ancestor), the server's current copy, and the local copy.

Resolution runs field by field:

1. If only one side changed a field, the client takes that side's value.
2. If both sides changed a short field (title, pinned, folder), the local value wins and is pushed again, because it reaches the server later and the last writer wins by server order. I record the overwritten server value in a local history so the user can restore it.
3. If both sides changed the body, the client runs a three-way text merge (diff3) against the base. Clean merges are pushed again as a new operation with the server's version as base.
4. If the body merge has overlapping hunks, the client keeps the server copy in place and saves the local text as a "conflict copy" note. It marks the note as conflict, and the UI offers "keep mine", "keep theirs" or "view both".
5. Tags are a set, so the client merges them as a set union of additions with removals applied from both sides.

This keeps the guarantee that no user text is silently lost. The auto-merge handles the common case, and the conflict copy handles the rare hard case.

### Deep dive 3: Deletes, races and long offline periods

Deletes are tombstones on both client and server. The local `notes` row keeps `deleted = true` until the server acknowledges the delete, so the outbox still has an object to refer to.

For a delete that races with an update, the four orderings resolve like this:

1. **Remote delete, then local update arrives:** The server sees an update against a tombstone and returns a conflict with `deleted = true`. My policy is to restore the note with the local edits, because the user who edited it clearly still wants it. The other device then pulls the restored note. Some products prefer "delete wins". I would name that as a product choice and make it a single flag in the resolver.
2. **Local delete, then remote update arrives first:** The local delete op has an old base version, so the server returns a conflict. The client shows the note as conflict with the message "this note was changed on another device". The user then confirms the delete or keeps the note.
3. **Local edits followed by a local delete of the same note while offline:** The coalescer drops the earlier unsent updates and keeps only the delete, because the final local intent is deletion. If an update was already in flight, the delete stays a separate row with the version that update produced as its base.
4. **Create then delete while offline:** The coalescer removes both, because the server never needs to know.

For long offline periods, three things can go wrong, and each has a fix:

1. **Outbox growth:** Coalescing collapses the many raw ops into a few hundred net changes, as the scale section showed.
2. **Stale pull cursor:** The server keeps its change log for 30 days. If the cursor is older, the server returns `cursor_expired`. The client then calls `snapshot`, compares versions for every object, fetches only the changed ones, and saves the snapshot's cursor. The server purges old tombstones, so a synced local note that is missing from the snapshot was deleted, and the client removes it. If a pending update refers to an object the server no longer knows, the client sends the note as a new create so that the text is kept. It still pushes its outbox first, so no local edits are lost.
3. **Huge first push:** The engine sends batches of 100 ops, and it commits progress after each batch. A crash in the middle resumes from the first unacked row.

## Trade-offs

**Trade-offs:**

1. **Server version versus CRDT:** The integer version keeps the protocol small and easy to reason about. The cost is that body conflicts sometimes need the user. A CRDT would remove that cost but would add metadata to every note and make the server more complex.
2. **Edit restores a deleted note:** This choice never loses text. The cost is that a deleted note can come back, which can surprise users.
3. **Last writer wins on short fields:** This is predictable and needs no trusted device clock. The cost is that an old offline edit that uploads late can overwrite a newer edit from another device, so I keep a local history to soften it.
4. **Push before pull:** This order reduces conflicts and wasted downloads. The cost is slightly higher latency before remote changes appear when the outbox is large.
5. **Coalescing:** It saves battery, data and server load. The cost is that the server does not see the fine-grained history, which matters only if the product needs per-edit audit.
6. **Thirty-day idempotency retention:** It is cheap enough and covers realistic retries. Ops that were never sent are unaffected by the window. One corner case remains: an op whose response was lost and that is retried after more than 30 days misses the duplicate check. Its base version is then older than the version its own first write produced, so the server reports a conflict. The three-way merge sees that the server copy already equals the local copy and resolves it with no user prompt.

## Failure modes and monitoring

**Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| App crash mid-write | Transaction rollback on next launch | Nothing is half-written, so no repair is needed |
| Crash with rows in flight | Rows found in `inflight` state at startup | Reset to `pending` and resend, which is safe by op_id |
| Lost response | Retry returns `duplicate` | Apply the returned version and ack the row |
| Poison op (always 4xx) | Same row fails with a client error | Mark `failed`, stop blocking later rows for other notes, show the user |
| Expired cursor | Server returns `cursor_expired` | Push outbox, then run snapshot reconciliation |
| Local database corruption | SQLite integrity check fails | Export the outbox to a side file, rebuild from the server, replay the outbox |
| Retry storm after an outage | Server sees request spike | Client jitter and backoff, plus server `Retry-After` honored by the client |
| Schema change between app versions | `sync_meta.schema_version` mismatch | Migrate the local store before the sync engine starts |

A note on ordering: the outbox is ordered per note, not globally. A failed row for note A must not block rows for note B, so the push loop skips past notes with a blocking row.

Client metrics I would log with privacy-safe counters:

1. Outbox depth and the age of the oldest pending row, as a percentile across devices.
2. Time from local edit to server ack, as p50 and p99.
3. Conflict rate per thousand pushes, split into auto-merged and user-resolved.
4. Duplicate rate, which shows how often responses are lost.
5. Failed-row count and the top error codes.
6. Snapshot fallback rate, which shows how often devices stay offline past 30 days.

Alerts would fire on a rise in p99 edit-to-ack time, a jump in failed rows after a release, or a rise in conflict copies, which would suggest a merge bug.

## Follow-ups

**Follow-ups:**

1. **How do you keep local edits safe across restarts?** The notes row and the outbox row commit in one SQLite transaction in WAL mode before the UI shows "saved". On launch, the sync engine resets in-flight rows to pending and resumes. The outbox is the source of truth for unsent work, so a restart loses nothing.

2. **How do you make uploads idempotent?** Each operation gets a client UUID when the user makes the edit, and that id never changes across retries. The server records applied op ids and returns the original result for a repeat. This makes timeouts, retries and lost responses all safe with one mechanism.

3. **How do versions work, and how is a conflict detected?** Each object has a server integer version. Every write carries the base version it was made against. If the base version is older than the current version, the server rejects the write and returns its current copy, which is optimistic concurrency control.

4. **How do you resolve a conflict?** The client runs a three-way merge field by field, using `note_base` as the common ancestor. Non-overlapping changes merge automatically. Overlapping short fields take the later write, which is the local value being pushed, and overlapping body edits get a diff3 merge or, if that fails, a conflict copy and a prompt to the user.

5. **What happens after a very long offline period?** The client coalesces the outbox, pushes in batches of 100, and commits progress after each batch. If the pull cursor has expired, it uses snapshot reconciliation by version. The user's offline work is never dropped, because the outbox is pushed before any rebuild.

6. **How do you handle a delete racing an update?** Deletes are tombstones, and the server reports a conflict when an update meets a tombstone or a delete meets a newer version. My default restores the note with the update, so no text is lost. The opposite policy is one flag if the product team prefers it.

7. **How does the client show sync state?** The state is derived from the outbox for each note: conflict beats failed, failed beats syncing, and an empty outbox means synced. An app-level badge rolls up the worst state, and an offline banner comes from the connectivity monitor.

8. **How would you move toward Google Docs style co-editing?** I would replace whole-body updates with fine-grained text operations. One path is operational transformation, where the server orders operations and transforms concurrent ones against each other. The other path is a sequence CRDT (such as RGA or a Yjs-style structure), which merges without a central order and suits offline work better. I would keep the same outbox, op ids and idempotency, but the body would become a CRDT document. Presence and cursors would go over a websocket, and the HTTP sync would stay as the offline fallback.

## What a strong L4/L5 answer shows

**What a strong L4/L5 answer shows:**

1. **L4 signal:** The candidate puts the local write and the outbox append in one transaction, explains why op ids make retries safe, and walks through the lost-response case without prompting.
2. **L4 signal:** The candidate defines version-based conflict detection clearly and gives a concrete resolution rule that never silently drops user text.
3. **L4 signal:** The candidate handles each of the four required edge cases with a specific mechanism.
4. **L5 signal:** The candidate keeps a base copy for three-way merge, explains safe coalescing (never coalesce sent ops), and handles an expired cursor with snapshot reconciliation.
5. **L5 signal:** The candidate names product policy choices, such as delete wins versus edit wins, and isolates them behind a flag.
6. **L5 signal:** The candidate defines client-side metrics, separates per-note ordering from global ordering so one bad op does not block all sync, and can sketch the path to CRDT or operational transformation.
