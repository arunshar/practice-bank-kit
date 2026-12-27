# g085: Offline-first sync client for a data editing app (note sync editor)

**Metadata:** kind system-design, topic ML system design, roles SWE, level L4, round onsite design round, reported Sep 2026, mentions 1

**Source:** a reported Google interview (Sep 2026). The same L4 loop also had Meeting Rooms II (g001) and g043.

## Problem

You are building the client half of an editing app, such as a notes app, that must keep working when the network is slow, flaky or gone. Every edit the user makes is written to local storage at once, so the user never waits on the network. When connectivity comes back, the client sends its pending edits to the server. The same user may edit the same notes from several devices, so two versions of one object can diverge, and the client must detect and resolve those conflicts.

The interviewer wants you to focus on the client components and how they talk to the server. The server side is given and kept simple.

### Hard requirements

1. Local edits must survive an app crash, a force quit or a device restart.
2. Uploads must stay correct when a request times out, is retried, or reaches the server more than once.
3. The UI must show a per-object or per-app sync state: synced, syncing, conflict or failed.

### What the design must cover

1. The client storage model.
2. The log of edit operations that are waiting to upload.
3. The sync protocol in both directions (push local changes, pull remote changes).
4. How versions are tracked.
5. The conflict-resolution strategy.

### Edge cases you must handle

1. A device stays offline for a long time (days or weeks) and builds up many edits.
2. The same operation is sent twice.
3. An upload succeeds on the server, but the response is lost, so the client does not know it succeeded.
4. One device deletes an object while another device updates it.

### Given server capabilities

The server can return the latest copy of an object. It can accept a change. It replies either with the new current version or with conflict details (for example, the server's current version and content).

## Examples (as data)

**Example 1, clean offline edit:** Note N1 is at server version 7. The phone goes offline, the user changes the title from "Groceries" to "Groceries Sat", and the phone queues op1 with base version 7. Back online, the phone pushes op1, the server accepts it and replies with version 8. The note shows synced.

**Example 2, lost response:** The phone pushes op2 (id op-2f9) against version 8. The server applies it and moves to version 9, but the reply never arrives. The phone retries op-2f9. The server sees that op-2f9 was already applied and returns version 9 again with no second write.

**Example 3, concurrent edit:** The laptop and the phone both start from version 9. The laptop changes the body and pushes first, so the server moves to version 10. The phone then pushes a title change with base version 9. The server rejects it with a conflict and returns version 10. The client must merge or ask the user.

**Example 4, delete versus update:** The laptop deletes N1 at version 10. The phone, offline, edits N1's body with base version 10. When the phone reconnects, its update meets a tombstone (a deletion marker) at version 11.

## Variants

1. **Note sync editor (simplified Google Docs):** A trends report lists a design question with this title and the tags sync and conflict resolution. It is most likely the same round. In this framing the interviewer may push toward real-time collaborative text editing.
2. **Generic data editing system:** The same prompt about structured records (for example, a to-do list or a form) where field-level merge is the natural unit.

## Follow-ups

1. How do you keep local edits safe across restarts?
2. How do you make uploads idempotent when the client retries or a response is lost?
3. How do versions work, and how does the server detect a conflict?
4. How do you resolve a conflict? Automatically, or with the user?
5. What happens after a very long offline period?
6. How do you handle a delete that races with an update?
7. How does the client compute and show the sync state?
8. If two users type in the same note at the same time, how would you move toward Google Docs style merging?

## Assumptions

**Assumptions:**

1. **Platform:** The client is a mobile or desktop app with an embedded SQLite database. A browser client would use IndexedDB with the same design.
2. **Data unit:** A note is a record with fields (title, body, tags, folder, pinned). The body is plain or lightly formatted text up to about 100 KB.
3. **Ownership:** Notes belong to one user who may have up to about 5 devices. Real-time multi-user co-editing is a follow-up and not the core design.
4. **Server contract:** Each object has a monotonically increasing integer version on the server. A write carries a base version and a client-generated operation id. The server returns either "accepted, new version V" or "conflict, current version V and content".
5. **Idempotency:** The server keeps a record of applied operation ids per user for at least 30 days, which is longer than any retry window we allow.
6. **Change feed:** The server can list changes after a cursor (a per-user sequence number), so the client can pull deltas. If the interviewer removes this, the client falls back to a full listing with version comparison.
7. **Conflict policy:** Non-overlapping field edits merge automatically. Overlapping edits to short fields use last-writer-wins by server order. Overlapping body edits use a three-way text merge, and the client keeps a conflict copy when the merge fails.
8. **Delete policy:** Deletes are soft deletes (tombstones) on the server for 30 days. An edit to a deleted note restores it, because losing user text is worse than an unexpected undelete.
9. **Clocks:** Device clocks are not trusted for ordering. Server versions and sequence numbers define order.
10. **Auth and encryption:** These are handled by an existing layer and are out of scope beyond a mention.
