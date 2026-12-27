# t027 answer: Collaborative shared playlist

**Short version:** Store one row per playlist entry, and give each row its own `itemId`. Every edit runs in one database transaction that locks the playlist, changes the rows, raises a version number and saves an event. Clients send edits over HTTP and receive events over a server-sent event stream. They apply events in version order, so all screens reach the same list.

**How to use 60 minutes:** Spend 5 on questions, 15 on the schema, 15 on the APIs, 15 on events and conflicts, and 10 on the client. In the screen version, take 20 minutes from these parts for code.

## **Clarify:**

I would ask these questions first. The assumed answer follows each one.

1. Can the same song appear twice? Yes, so an entry needs an ID that differs from the song ID.
2. Who may edit? Owners and editors may edit, and viewers only watch.
3. How fast must others see a change? About one second is enough.
4. What happens when two people move the same song? The last commit decides, and nobody sees a blocking dialog.
5. How long can a playlist be? The limit is 2,000 entries.
6. Does "webhook" mean delivery to browsers or to other companies' servers? A browser cannot receive a webhook, so I will cover both paths separately.

**Requirements that drive the design:**

- All clients must converge to the same order.
- A retry must not add a song twice.
- An edit must keep the user's intent when the list has changed underneath it.
- The editor's own screen must respond at once, before the server replies.

## **Scale:**

Scale is out of scope, so this arithmetic only shows that one database is enough. All inputs are my assumptions.

- **Edits:** 10,000 daily users x 20 edits = 200,000 edits per day. Dividing by 86,400 seconds gives 2.3 per second. A peak of ten times that is about 23 per second.
- **Fan-out:** With 3 open screens per playlist, the peak is 23 x 3 = about 70 event deliveries per second.
- **Connections:** If 10% of users are online at once, the server holds 1,000 open streams.
- **Entries:** 100,000 playlists x 50 entries = 5 million rows. At 200 bytes each, that is about 1 GB.
- **Events:** 200,000 events x 500 bytes = 100 MB per day, or 3 GB for 30 days.
- **Snapshot:** A full playlist of 2,000 entries x 250 bytes is 500 KB before compression. A typical one is 50 x 250 = 12.5 KB.
- **Lock limit:** If one edit holds the playlist lock for 5 ms, one playlist can take 200 edits per second. A group of people cannot reach that by hand.

## **API:**

Edits name entries and neighbors. They never send an index, because index 5 can point to a different song by the time the request arrives.

| Endpoint | Purpose | Request | Success |
|---|---|---|---|
| `POST /playlists` | Creates a playlist. | `{title}` | `201 {playlistId, version: 0}` |
| `GET /playlists/{pid}` | Loads the page, or reloads it after too long a gap. | none | `200 {playlistId, title, role, version, items: [...]}` in play order |
| `POST /playlists/{pid}/items` | `addSong` | `{itemId, songId, afterItemId, beforeItemId?}` | `201 {applied: true, event}` |
| `DELETE /playlists/{pid}/items/{itemId}` | `removeSong` | none | `200 {applied, event?}` |
| `POST /playlists/{pid}/items/{itemId}/move` | `reorderSong` | `{afterItemId, beforeItemId?}` | `200 {applied, event?}` |
| `GET /playlists/{pid}/events?after=7` | Fills a gap in the event sequence. | none | `200 {events: [...], version}` |
| `GET /playlists/{pid}/stream?after=7` | Delivers live events. | none | an open `text/event-stream` |
| `PUT /playlists/{pid}/members/{userId}` | Shares the playlist or changes a role. | `{role}` | `200` |

**Rules for the three mutating calls:**

- **Operation ID:** Each call carries an `Idempotency-Key` header. Its value is a UUID that the client makes once per user action, and I call it `opId`. A retry with the same `opId` returns the saved event.
- **Entry ID:** The client also makes the `itemId` for an add. The user can then move the new song before the add is confirmed.
- **Anchors:** `afterItemId: null` means the top of the list. The server uses `afterItemId` when that entry still exists, and it tries `beforeItemId` when it does not.
- **No change needed:** Removing an entry that is already gone, or moving an entry to where it already sits, returns `applied: false`. The server saves no event for it.

**Errors:**

| Status | Code | Client action |
|---|---|---|
| 400 | `BAD_REQUEST` | Fix the call, for example a missing `afterItemId`. |
| 403 | `READ_ONLY` | Undo the local edit, and show that the user is a viewer. |
| 404 | `PLAYLIST_NOT_FOUND` | Leave the page. Non-members also get this code, so they cannot test which IDs exist. |
| 409 | `ANCHOR_GONE` | Catch up, pick a new neighbor and send again with a new `opId`. |
| 409 | `PLAYLIST_FULL` | Undo the local add and tell the user. |
| 410 | `ITEM_GONE` | Drop the pending move, because someone removed the song. |
| 410 | `EVENTS_EXPIRED` | Load a fresh snapshot. |
| 422 | `OP_ID_REUSED`, `ITEM_ID_REUSED` or `SELF_ANCHOR` | Report a client bug. |

**Example of `reorderSong`:**

```http
POST /playlists/p1/items/A/move
Idempotency-Key: 5f0c-ana-1

{"afterItemId": "C", "beforeItemId": "D"}
```

## **Data model:**

**Options for storing the order:** This is the part that the round scores. `n` is the number of entries.

| Option | Cost of one move | Cost of a full read | Main problem |
|---|---|---|---|
| One ordered array in the playlist row | It rewrites the whole array. | One row is read. | Each small edit writes O(n) data, and two edits can overwrite each other. |
| One row per entry with a dense index 0, 1, 2 | It updates every row between the two places, up to O(n). | One sorted index scan returns the list. | Moving entry 400 to place 10 changes 391 rows. |
| One row per entry with a link to its neighbor | It updates at most 3 rows with one stored link. | It loads n rows and then follows the links in memory. | SQL cannot sort by order or fetch a page of entries directly. |
| One row per entry with a gapped position | It updates 1 row. | One sorted index scan returns the list. | A gap can fill up, and then the playlist is renumbered. |

**My choice:** I use gapped positions. Writes are as cheap as with links, and reads stay in sorted order. The linked list is the answer that candidates report as accepted, so I also have its schema ready below. The API works unchanged with either one, because it speaks in neighbors.

```sql
CREATE TABLE playlists (
  playlist_id uuid PRIMARY KEY,
  title       text   NOT NULL,
  version     bigint NOT NULL DEFAULT 0,   -- It rises by 1 per saved edit.
  item_count  int    NOT NULL DEFAULT 0,
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE playlist_members (
  playlist_id uuid REFERENCES playlists,
  user_id     uuid,
  role        text NOT NULL CHECK (role IN ('owner', 'editor', 'viewer')),
  PRIMARY KEY (playlist_id, user_id)
);

CREATE TABLE playlist_items (
  playlist_id uuid REFERENCES playlists,
  item_id     uuid,                        -- One entry, not one song.
  song_id     uuid   NOT NULL,             -- The same song may repeat.
  pos         bigint NOT NULL,             -- Neighbors start 2^32 apart.
  added_by    uuid   NOT NULL,
  added_at    timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (playlist_id, item_id),
  UNIQUE (playlist_id, pos) DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE playlist_events (
  playlist_id  uuid REFERENCES playlists,
  version      bigint,
  op_id        uuid  NOT NULL,
  request_hash bytea NOT NULL,             -- It detects a reused op_id.
  event        jsonb NOT NULL,             -- The exact payload that is sent.
  created_at   timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (playlist_id, version),
  UNIQUE (playlist_id, op_id)
);
```

**How a position is chosen:**

- An add at the end takes the last position plus 2^32, and an add at the top takes the first position minus 2^32.
- Any other add or move takes the midpoint of its two neighbors.
- A gap of 2^32 allows 32 inserts at the same spot, because each one halves the gap. The next insert finds no free number.
- The server then renumbers that playlist in the same transaction, which touches at most 2,000 rows. Clients never notice, because no API or event shows `pos`.

**The linked list version:** Replace `pos` with one link to the previous entry. The unique rule says that no two entries can follow the same entry, and it also gives a fast lookup of the next entry. `NULLS NOT DISTINCT` needs PostgreSQL 15 or later, and it allows only one head.

```sql
prev_item_id uuid,
FOREIGN KEY (playlist_id, prev_item_id)
  REFERENCES playlist_items (playlist_id, item_id) DEFERRABLE INITIALLY DEFERRED,
UNIQUE NULLS NOT DISTINCT (playlist_id, prev_item_id) DEFERRABLE INITIALLY DEFERRED
```

To move `X` after `A`, run three updates while the playlist is locked. If `X` already follows `A`, do nothing.

1. The entry after `X` now points to the entry before `X`.
2. The entry that follows `A` now points to `X`.
3. `X` now points to `A`.

An add writes 2 rows, and a remove deletes 1 row and updates 1. If the interviewer wants both neighbors on each row, add `next_item_id`. A move then touches up to 5 rows, and the two links can disagree after a bug.

**How to defend the read cost:** The server fetches all rows of one playlist through one index and builds the order with a hash map in O(n). For 2,000 entries that work is small next to the network time. The larger costs are that a page of entries is hard to fetch, and that one broken link can hide the rest of the list.

## **Architecture:**

```text
 Ana's browser                                       Ben's browser
 +---------------------------+                       +---------------------------+
 | list view                 |                       | list view                 |
 | store: confirmed + pending|                       | store: confirmed + pending|
 +-----+---------------^-----+                       +-------------^-------------+
       | 1. POST move  | 4. reply holds the event                  | 5. SSE event
       v               |                                           |
 +-----+---------------+-------------------------------------------+-------------+
 | Application server: auth, playlist service, stream hub                        |
 +-----+-------------------------------^-----------------------------------------+
       | 2. one transaction            | 3. commit, then read new events
       v                               |
 +-----+-------------------------------+-------+      +-------------------------+
 | PostgreSQL: playlists, members,             |----->| Webhook sender, only    |
 | items, events                               |      | for partner servers     |
 +---------------------------------------------+      +-------------------------+
```

**The write path is the same for all three operations:**

```text
BEGIN
  check that the caller is an owner or editor
  SELECT version FROM playlists WHERE playlist_id = :pid FOR UPDATE
  if op_id is already in playlist_events: return its event
     (return 422 if request_hash differs)
  check the entry and find the anchor
  change playlist_items
  UPDATE playlists SET version = version + 1
  INSERT the event with that new version
COMMIT
wake the stream hub, and return the event
```

The lock comes before the duplicate check, so two copies of one retry cannot both pass it. The rows and the event commit together, so a crash cannot save one without the other.

**The read path:** The snapshot reads `version` and the entries in one `REPEATABLE READ` transaction. Two separate reads could pair an old version with new rows. The client then opens the stream with `after` set to that version, so no edit falls between the two calls.

## **Deep dives:**

### 1. How an edit reaches the other users

1. Ana drops the song. Her store shows the move at once and marks it as pending.
2. The server commits the move and its event as version 8.
3. The server wakes the stream hub. The hub reads events after each connection's last sent version and writes them out.
4. Ben's store checks the version. Version 8 follows his version 7, so he applies it.
5. Ana gets the same event in the HTTP reply and also on her stream. Her store applies it once and clears the pending edit by `opId`.

| Transport | Fit here |
|---|---|
| Polling `GET /events` | It is simple and works as a fallback. A 2-second poll is slower and mostly returns nothing. |
| Server-sent events (SSE) | This is my choice. Edits already use HTTP, so only the server needs to push. The browser reconnects by itself and sends the last event ID. |
| WebSocket | It suits two-way, frequent traffic. I would switch if we add live cursors or presence. |
| Webhook | It sends HTTP calls to another server. A browser has no public address, so a webhook cannot update Ben's screen. |

On a reconnect, the browser repeats the old URL and adds a `Last-Event-ID` header. The server must therefore prefer that header over the `after` value.

SSE has two practical limits. `EventSource` cannot set an authorization header, so I use a same-site session cookie. Browsers also allow only about six HTTP/1.1 connections per site, so many open tabs need HTTP/2.

### 2. The exact event for each mutating API

Every event uses one envelope, and only `type` and `data` change. This is the full event for a move:

```json
{
  "eventId": "p1:8",
  "schemaVersion": 1,
  "type": "song.moved",
  "playlistId": "p1",
  "version": 8,
  "opId": "5f0c-ana-1",
  "actor": {"userId": "u-ana", "displayName": "Ana"},
  "occurredAt": "2026-07-30T17:04:05Z",
  "data": {"itemId": "A", "afterItemId": "C", "previousAfterItemId": null}
}
```

| API | `type` | `data` |
|---|---|---|
| `addSong` | `song.added` | `{"itemId": "E", "afterItemId": "B", "song": {"songId": "s9", "title": "...", "artist": "...", "durationMs": 201000, "artworkUrl": "..."}}` |
| `removeSong` | `song.removed` | `{"itemId": "C", "songId": "s3", "previousAfterItemId": "B"}` |
| `reorderSong` | `song.moved` | `{"itemId": "A", "afterItemId": "C", "previousAfterItemId": null}` |

**Each field has a purpose:**

- `version` gives the order, and it exposes duplicates and gaps.
- `opId` lets the sender match the event to its pending edit.
- `afterItemId` is the real neighbor at commit time. It can differ from the request when the server used the fallback anchor.
- `song` lets the other screens draw the row without another request.
- `previousAfterItemId` supports an undo button and a short animation.
- `actor` supports a message such as "Ana moved this song".

On the SSE stream, the frame is `id: 8`, then `event: song.moved`, then `data:` with the JSON on one line.

**For partner webhooks:** Send the same JSON body to the registered address. Sign the timestamp and body with HMAC, and put the signature in a header. Delivery is at least once and may be out of order, so the receiver removes duplicates by `eventId` and orders by `version`. Retry with growing delays, and mark the address as failed after a day.

### 3. Two people edit at once

The playlist lock gives every edit one place in a single order. The examples start from `A B C D` at version 7.

- **Different songs:** Ana moves `A` after `C`, which gives `B C A D`. Ben moves `D` to the top, which gives `D B C A`. Both edits survive because Ben's request names an entry and a neighbor.
- **The same song:** Ana moves `A` after `C`, and then Ben moves `A` after `D`. The result is `B C D A`, and Ana sees the song move again with Ben's name.
- **A vanished neighbor:** Ben wants `A` between `C` and `D`, but Ana has removed `C`. The server uses `beforeItemId` and puts `A` before `D`. If both are gone, it returns `ANCHOR_GONE`.

**Why I do not reject stale versions:** A strict version check would fail Ben's edit whenever Ana changed anything. Anchors already carry the intent, so most edits can merge without a retry.

**What goes wrong without the lock in a linked list:** Take the order `A C B`, and let two requests read it at the same time. Ben moves `B` after `A` and commits, so the links say `A B C`. Ana moves `A` after `B`, and her writes still use the old links. She sets `C` as the head and points `A` at `B`. Now `A` and `B` point to each other, and a walk from the head finds only `C`. The unique rule does not catch this, because no two entries share a link.

### 4. The client store, which is also the likely coding part

The store holds two things: the list that the server confirmed, and a queue of pending edits. The screen shows the confirmed list with the pending edits applied on top. A rejected edit is removed from the queue, so no separate rollback code is needed.

```js
function applyChange(items, change) {
  const { type, data } = change;
  const at = items.findIndex(i => i.itemId === data.itemId);
  if (type === "song.added") {
    if (at !== -1) return items;
  } else if (at === -1) {
    return items;                       // The song is already gone.
  }
  const row = type === "song.added" ? { itemId: data.itemId, song: data.song } : items[at];
  const rest = items.filter(i => i.itemId !== data.itemId);
  if (type === "song.removed") return rest;
  return insertAt(rest, slotFor(rest, data), row);
}

function slotFor(rest, { afterItemId, beforeItemId }) {
  if (afterItemId === null) return 0;   // null means the top of the list.
  const after = rest.findIndex(i => i.itemId === afterItemId);
  if (after !== -1) return after + 1;
  const before = rest.findIndex(i => i.itemId === beforeItemId);
  return before !== -1 ? before : rest.length;
}

const insertAt = (list, i, row) => [...list.slice(0, i), row, ...list.slice(i)];

class PlaylistStore {
  constructor(snapshot, fetchEventsAfter) {
    this.version = snapshot.version;
    this.confirmed = snapshot.items;
    this.pending = [];                  // Local edits that have no event yet.
    this.early = new Map();             // Events that arrived before their turn.
    this.fetchEventsAfter = fetchEventsAfter;
  }
  view() {
    return this.pending.reduce(applyChange, this.confirmed);
  }
  editLocally(change) { this.pending.push(change); }
  dropPending(opId) { this.pending = this.pending.filter(p => p.opId !== opId); }
  reload(snapshot) {                    // Use this after EVENTS_EXPIRED.
    this.version = snapshot.version;
    this.confirmed = snapshot.items;
    this.early.clear();
  }
  receive(event) {
    if (event.version <= this.version) {             // The list already has it.
      this.dropPending(event.opId);
      return;
    }
    this.early.set(event.version, event);
    while (this.early.has(this.version + 1)) {
      const next = this.early.get(this.version + 1);
      this.early.delete(next.version);
      this.confirmed = applyChange(this.confirmed, next);
      this.version = next.version;
      this.dropPending(next.opId);
    }
    if (this.early.size > 0) this.fetchEventsAfter(this.version);
  }
}
```

Each change costs O(n) time, and `view()` costs O(p x n) for `p` pending edits. Both numbers are small here. `fetchEventsAfter` must merge overlapping calls, because each early event can trigger it. A reload keeps the pending edits, and the app sends them again with the same `opId`. If the snapshot already holds such an edit, the reply carries an old version, and `receive` then only clears the pending entry.

The app sends pending edits one at a time, so a move never reaches the server before its own add. An `applied: false` reply or a final error also calls `dropPending`.

**Tests to say aloud:** Send an event twice, deliver events in reverse order, and move an entry after a removed neighbor. Also confirm a pending edit after another user's edit, and confirm one that a reloaded snapshot already holds.

### 5. The list on the screen

- **Keys:** Each row uses `itemId` as its key. An index key would mix up rows after a move, and `songId` fails for repeated songs.
- **Drag in progress:** Remote events keep updating the store, but the dragged row stays under the pointer. The app reads the two neighbors only when the user drops the row.
- **Long lists:** The app draws only the visible rows plus a small margin.
- **Accessibility:** Users can move a row with the keyboard, and a live region announces the new place. Focus follows the row by `itemId`.
- **Connection state:** A small banner shows "Reconnecting" or "3 edits waiting to send".

## **Trade-offs:**

| Decision | Benefit | Cost | When I would change it |
|---|---|---|---|
| Gapped positions over links | A move writes one row, and reads are sorted. | A full gap needs a rare renumbering. | I would use links if the interviewer prefers them, because the API stays the same. |
| Integers over string keys | They are short and easy to inspect. | Renumbering exists as a code path. | String keys suit clients that must choose positions while offline. |
| One lock per playlist | All edits have one clear order. | Edits to one playlist run one at a time. | I would revisit it if one playlist needed hundreds of edits per second. |
| Server order over a CRDT | The logic is short, and the result is easy to explain. | Edits need the server to become final. | A CRDT (a data type that merges copies without a server) suits long offline work. |
| SSE over WebSocket | It uses plain HTTP and reconnects by itself. | It pushes in one direction only. | Presence or live cursors would justify a WebSocket. |
| Event data over a "please reload" signal | Screens update without another request. | Payloads need versioned schemas. | For a first release, reloading on each signal is acceptable. |

## **Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| The reply is lost after commit. | The client retries with the same `opId` and gets the saved event. |
| The server stops after commit and before the push. | The event is in the table. Clients reconnect with their last version and read it. |
| The stream drops an event. | The next event shows a gap, and the client fetches the missing versions. |
| The last event before a quiet period is lost. | A heartbeat every 20 seconds carries the current version, so the client still sees the gap. |
| A client returns after 30 days. | The events were deleted, so it gets `EVENTS_EXPIRED` and loads a snapshot. |
| An editor loses access. | The next write fails the role check, and the server closes that user's stream. |
| A slow client falls behind. | The hub closes the connection when its buffer fills, and the client catches up from the table. |

**What I would watch:** I would track write latency at the 95th percentile, the time from commit to screen, and the count of open streams. I would also track gap fetches, `ANCHOR_GONE` replies, renumberings and duplicate `opId` hits. To find divergence, a sample of clients sends a hash of its `itemId` order with its version, and the server compares it. An alert fires if any hash differs at the same version.

## **Follow-ups:**

1. **How does an edit reach other users?** The server saves the edit and its event in one transaction. It pushes the event over SSE, and clients apply events in version order. A gap triggers a fetch from the event table.
2. **What does each API emit?** `addSong` emits `song.added`, `removeSong` emits `song.removed`, and `reorderSong` emits `song.moved`. Deep dive 2 gives the full fields.
3. **Why not one ordered list?** Each edit would rewrite the whole list. A row per entry changes 1 row with gapped positions, or up to 3 rows with a single link.
4. **Can you defend the linked list?** People edit small groups of rows, and a playlist is short enough to order in memory. The cost appears when we need pages or sorted SQL reads, and then I would use positions.
5. **What if we add a second server?** After each insert, the transaction calls `NOTIFY` with the playlist ID and version. PostgreSQL delivers it only on commit, and each server then reads the new events from the table. The signal stays small, and a lost signal is repaired by the heartbeat.
6. **How would undo work?** The client sends a new edit that reverses the old one, using `previousAfterItemId`. Undoing a remove is an add with a new `itemId`. History is never rewritten.
7. **How would you show who is online?** I would keep presence in memory with a short expiry. It does not belong in the event table, because losing it does no harm.

## **What a strong answer shows at each level:**

- **Entry level:** The candidate writes working tables with one row per entry. They define the three endpoints clearly and name a way to push changes.
- **Mid level:** The candidate compares order models by rows written and rows read. They separate `itemId` from `songId`, handle retries, and write out the event payloads without prompting.
- **Senior level:** The candidate uses neighbors in place of indexes and explains why this keeps intent. They cover version gaps, the snapshot race, optimistic edits and a removed neighbor.
- **Staff level:** The candidate holds the scope to what was asked and says what would change each choice. They keep the order model hidden behind the API, plan schema versions for events, and define how to detect divergence in production.

**Common mistakes:** Candidates send array indexes, use webhooks to reach browsers, spend time on sharding, or draw boxes without writing a table.
