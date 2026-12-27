# f086 answer: Google Calendar frontend and API design

**Short version:** The server expands recurring events and returns plain occurrences for a time range, so the web client never has to run recurrence rules. The client keeps the server's data in one normalized store and lays the user's unsaved changes on top of it. A drag therefore moves at once and can be undone cleanly. Every write carries an idempotency key and a version, so retries are safe and two editors cannot silently overwrite each other. A small signal tells open tabs which calendar changed, and the tabs then ask for the changes.

**Time plan for 60 minutes:** Spend 6 minutes on scope, 4 on numbers, 12 on the API, 5 on the data model and 8 on the architecture. Use 20 minutes for two or three deep dives and 5 for failures. Ask early whether the interviewer wants more frontend or more API, because the title names both.

**Clarify:**

Ask these questions first, and state the default if the interviewer has no preference.

1. How should I split the time between the client, the API and the backend? The default is 40%, 40% and 20%.
2. Which views do we need? The default is day, week and month.
3. Are recurring events and invitations in scope? The default is yes, because both change the shape of the API.
4. Does an overlap block a save? The default is no. The client only draws the overlap.
5. Is this a web client only? The default is a web client, with an API that mobile clients can share.
6. Must it work offline? The default is reading offline now and editing offline later.

**Functional requirements:** A user views a period, creates and edits events by form or by drag, edits one occurrence or a series, invites guests and answers invitations.

**Non-functional requirements:** The screen must respond at once to a click or a drag. A saved event must never be lost. No edit may disappear without a message. The product must work with a keyboard and a screen reader.

**Say this aloud:** "The hard part of the client is telling server truth apart from the user's unsaved work. The hard part of the API is recurrence. I will design those two first."

**Scale:**

All inputs are assumptions, because the source gives no numbers. The peak is taken as 5 times the average.

**On the server:**

| Quantity | Arithmetic | Result |
|---|---|---|
| View opens | 100M x 10 / 86,400 s | about 11,600 per second, peak about 58,000 |
| Range reads that reach the server | 58,000 x 40%, if the client store answers 60% | about 23,000 per second at peak |
| Calendar lookups behind those reads | 23,000 x 5 visible calendars | about 115,000 per second at peak, before the cache |
| Writes | 100M x 1 / 86,400 s | about 1,160 per second, peak about 5,800 |
| Calendar rows written | 5,800 x 4 (organizer and 3 guests, an upper bound) | about 23,000 per second at peak |
| New storage | 40M new events per day x (1 KB + 4 rows x 200 B) | 72 GB per day, about 26 TB per year before copies |
| Open streams | 100M x 10% online at once | 10M, or 100 gateways at 100,000 each |

**On the client:** Assume 5 visible calendars, 30 occurrences per calendar per week and 400 bytes for each occurrence.

| Quantity | Arithmetic | Result |
|---|---|---|
| Week payload | 5 x 30 x 400 B | 60 KB, or about 12 KB if text compresses 5 to 1 |
| Month payload | a 6-week grid: 5 x 180 x 400 B | 360 KB, or about 72 KB compressed |
| Month blocks if all are drawn | 5 x 180 | 900 blocks |
| Month blocks with a limit | 42 day cells x 4 | at most 168 blocks |
| Time for one drag frame at 60 Hz | 1,000 ms / 60 | about 16.7 ms |
| Requests if every drag frame saved | 60 per second x 2 seconds | 120 requests, compared with 1 on drop |

**Lessons from the numbers:**

- The data of a whole month is small, so the client can hold several months in memory.
- The number of drawn blocks matters more than the number of bytes, so the month cell needs a limit and a "more" link.
- A drag must stay inside the browser until the user lets go.
- The 72 GB assumes that 40% of the writes create a new event. The rest are edits, deletes and answers.
- The server load is read-heavy and easy to shard. It does not need the most time in this round.

**API:**

I choose REST with JSON. The resources are simple, browsers and partners can call it directly, and HTTP already gives us `ETag`, `If-Match` and status codes.

| Call | Request | Response |
|---|---|---|
| `GET /v1/me/calendars` | none | calendars with `id`, `name`, `role`, `color`, `visible` |
| `GET /v1/occurrences` | `calendar_ids`, `from`, `to`, `tz`, `event_ids` (optional), `page_token` | `occurrences[]`, `cursors{calendar: seq}`, `next_page_token` |
| `POST /v1/calendars/{cal}/events` | `event_id` (made by the client), `title`, `time`, `recurrence`, `guests[]`, `location`, `description` | `201`, `event`, `ETag` |
| `GET /v1/calendars/{cal}/events/{id}` | none | full `event` with its rule, guest counts and `my_response` |
| `PATCH /v1/calendars/{cal}/events/{id}` | changed fields, `scope`, `original_start` | `event`, `ETag`, `affected_event_ids[]` |
| `DELETE /v1/calendars/{cal}/events/{id}` | `scope`, `original_start` | `affected_event_ids[]` |
| `GET /v1/calendars/{cal}/events/{id}/guests` | `page_token` | `guests[]` with their answers |
| `PUT /v1/calendars/{cal}/events/{id}/my-response` | `status`, `original_start` (optional), `time_version` | `my_response` |
| `GET /v1/calendars/{cal}/changes` | `since` (a cursor) | `changed_event_ids[]`, `deleted_event_ids[]`, `next_cursor`, `has_more` |
| `GET /v1/stream` | server-sent events | `{calendar_id, seq}` |

**One occurrence on the wire:**

```json
{
  "calendar_id": "c1",
  "event_id": "e42",
  "original_start": "2026-11-02T09:00",
  "title": "Team sync",
  "time": {
    "kind": "timed",
    "start_local": "2026-11-02T09:00",
    "end_local": "2026-11-02T09:30",
    "tz": "America/New_York",
    "start_utc": "2026-11-02T14:00:00Z",
    "end_utc": "2026-11-02T14:30:00Z"
  },
  "recurring": true,
  "my_response": "accepted",
  "can_edit": true,
  "version": 7
}
```

An all-day event sends `{"kind": "all_day", "start_date": "2026-12-24", "end_date": "2026-12-27"}`, and its end date is exclusive.

**Decisions to defend:**

- **One range call for all views:** The client turns "week of 26 October" into `from` and `to`. A new view then needs no new endpoint. The server limits a range to about one year.
- **Occurrences for the screen, rules for the form:** The range call returns expanded occurrences. Only the event call returns the rule, because the edit form needs it.
- **A stable name for each occurrence:** The pair `(event_id, original_start)` names one occurrence, even after someone moves it. The original start is the time that the rule produced.
- **An explicit scope:** A change to a series must send `scope` as `this`, `following` or `all`. The server returns 400 when a series edit has no scope, because guessing could change years of meetings.
- **Safe retries:** `POST`, `PATCH` and `DELETE` carry an `Idempotency-Key`. The server stores the key with the result in the same transaction as the write, and it keeps the key for 24 hours.
- **No silent overwrite:** `PATCH` and `DELETE` carry `If-Match` with the version. A missing header gets 428, and an old version gets 412 with the current event in the body.
- **A separate call for the guest's answer:** A guest may answer without the right to edit the event. The `time_version` field shows which time the guest answered. If the organizer has moved the event since then, the server returns 409 and the client asks the guest again.
- **Paging:** `next_page_token` is an opaque string that encodes the last sort key. An offset would skip or repeat rows when events change between pages.

**Errors:** Every error has the same body, with `code`, `message`, `field` and `retryable`.

| Status | Meaning | What the client does |
|---|---|---|
| 400 or 422 | A field is wrong, such as an end before the start | Mark the field in the form and keep the draft |
| 401 | The session ended | Sign in again and keep the draft |
| 403 or 404 | No access, or the event is gone | Remove the block and explain |
| 409 | The invitation changed after it was shown | Show the new time and ask again |
| 410 | The change cursor is too old | Load the visible range again |
| 412 | Someone else saved first | Start the merge flow |
| 429 or 503 | Too many calls, or a short outage | Wait for `Retry-After`, add a random delay and retry with the same key |

**Privacy on the wire:** The server removes the title, guests and location for a viewer with only the free-busy role. Hiding those fields in the browser would leak them, because anyone can read the network response.

**Data model:**

**On the client:** I keep four kinds of state apart, because they have different owners.

| State | Examples | Where it lives |
|---|---|---|
| Address state | view, date | the URL, so that back, refresh and links work |
| Server state | occurrences, calendars, cursors | a normalized store, with a copy on disk in IndexedDB |
| Pending changes | a move that is not confirmed yet | an ordered list of operations |
| Screen state | open dialog, drag position, form draft | the component that uses it |

```ts
type OccKey = string;                       // calendar_id | event_id | original_start

interface Store {
  occurrences: Map<OccKey, Occurrence>;     // what the server last said, with the cursor of that response
  keysByDay: Map<string, Set<OccKey>>;      // "2026-11-02" -> keys, in the viewer's zone
  loaded: Map<CalendarId, DateRange[]>;     // which ranges we already have
  cursors: Map<CalendarId, number>;         // every loaded range is complete up to this change number
  pending: PendingOp[];                     // {opId, idempotencyKey, eventId, baseVersion, patch, status}
}
// The screen always draws: occurrences + pending changes, then the calendar filter.
```

**On the server:** I choose a relational database such as PostgreSQL, sharded by `calendar_id`. One save must change the event, the calendar row, the change number and the outbox together, and a transaction on one shard does this.

```sql
event(calendar_id, event_id, title, description, location,
      kind, start_local, end_local, tz,       -- timed events: wall clock and zone name
      start_date, end_date,                   -- all-day events, exclusive end
      rrule, version, time_version, status,
      PRIMARY KEY (calendar_id, event_id))

event_exception(calendar_id, event_id, original_start,   -- one changed occurrence
      is_canceled, new_start, new_end, title, location,
      PRIMARY KEY (calendar_id, event_id, original_start))

guest(calendar_id, event_id, user_id, original_start, response)

calendar_entry(calendar_id, event_id, original_start,    -- one row per calendar that shows it
      title, times, rrule, span, my_response, source_version, change_seq, is_deleted)
      -- range index on (calendar_id, span), B-tree on (calendar_id, change_seq)

calendar(calendar_id, owner_id, name, default_tz, change_seq)
calendar_acl(calendar_id, principal_id, role)
calendar_list(user_id, calendar_id, color, visible)      -- on the user's shard
idempotency(calendar_id, key, request_hash, response, expires_at)
outbox(id, topic, payload)
```

- The `event` row is the single true record on the organizer's calendar. A `calendar_entry` is a small copy on each guest's calendar, so reading one calendar touches one shard. A view of 5 calendars can touch up to 5 shards, and the service reads them in parallel.
- The `span` column covers one event, or the whole life of a series. One overlap query on `span` finds both kinds.
- Any change to an event or to one of its exceptions raises `version`. Only a change of time raises `time_version`.
- An all-day event has no UTC time. A birthday must stay on the same date in every zone.

**Architecture:**

```text
 Browser
 +---------------------------------------------------------------+
 |  Router (URL: view + date)                                    |
 |     |                                                         |
 |  CalendarPage                                                 |
 |   |- Sidebar: mini month, calendar list                       |
 |   |- Toolbar: today, previous, next, view switch              |
 |   |- TimeGrid (day, week)          |- MonthGrid               |
 |   |    |- AllDayBand               |    |- WeekRow > DayCell  |
 |   |    |- DayColumn > EventBlock   |    |- "3 more" popover   |
 |   |    |- DragLayer                                           |
 |   |- EventDialog, ScopeDialog, ConflictDialog                 |
 |     |  draws from selectors                                   |
 |  Store: occurrences + pending changes  <--> IndexedDB         |
 |     |                                                         |
 |  Sync layer: fetch ranges, send changes, listen to the stream |
 +-----|---------------------------------------^-----------------+
       | HTTPS (JSON)                          | server-sent events
       v                                       |
  API gateway (sign-in, rate limits)     Stream gateways
       |                                       ^
  Calendar service ----> Redis                 |
  (roles, expansion,     (month of entries)    |
   versions)                                   |
       |                                       |
  PostgreSQL shards (key = calendar_id)        |
       | outbox                                |
       v                                       |
  Durable log --> guest copies, email, change notifier
```

**First load:**

1. The page shell and the script come from a content delivery network. The script holds only the current view, and the edit form loads when it is first needed.
2. The client draws the grid at once from the URL. It fills the grid from IndexedDB if this user has a saved copy.
3. The client calls `/occurrences` for the visible range and replaces the saved copy.
4. When the browser is idle, the client fetches the previous and the next period.

**Drag to a new time:**

1. The user presses on a block. The client moves a light copy of the block and sends nothing.
2. On drop, the client snaps to 15 minutes. If the event repeats, the scope dialog opens.
3. The client adds a pending change and draws the block at the new time.
4. The client sends `PATCH` with the version and an idempotency key.
5. On success, the client stores the server's event and removes the pending change. It then calls `/occurrences` with `event_ids` for each affected event in the loaded range.
6. On a refusal, the client removes the pending change. The block returns to its true place, and a message explains why.

**Server write:** The service checks the role and the version. One transaction changes the event and the organizer's entry, raises `change_seq`, and inserts the idempotency row and the outbox row. Workers then copy the entry to each guest and notify the open tabs.

**Deep dives:**

### 1. Drawing overlapping events

The day column turns time into pixels: `top = minutes since midnight x pixels per minute`. The hard part is the horizontal position.

1. Sort the events by start, and put the longer one first when starts are equal.
2. Build groups. A group is a chain of events in which each new event starts before the latest end so far.
3. Give each event the first column that is free at its start time.
4. Let an event widen to the right until it meets a column with an event that overlaps it.
5. Set the width to `columns filled / columns in the group`.

```python
def layout(events):
    """events: [(id, start, end)] -> {id: (column, columns_filled, columns_in_group)}"""
    out, group, col_end, group_end = {}, [], [], None

    def flush():
        for i, s, e, c in group:
            filled = 1
            while c + filled < len(col_end) and not any(
                c2 == c + filled and s < e2 and s2 < e for _, s2, e2, c2 in group
            ):
                filled += 1
            out[i] = (c, filled, len(col_end))

    for i, s, e in sorted(events, key=lambda x: (x[1], -x[2], x[0])):
        if group_end is not None and s >= group_end:   # the chain is broken
            flush()
            group, col_end, group_end = [], [], None
        c = next((k for k, end in enumerate(col_end) if end <= s), len(col_end))
        if c == len(col_end):
            col_end.append(e)
        else:
            col_end[c] = e
        group.append((i, s, e, c))
        group_end = e if group_end is None else max(group_end, e)
    flush()
    return out
```

**Cost:** The sort takes O(n log n) time. Finding a column takes O(n x k) time for k columns. The simple widening step can take O(n^2 x k) time in one large group. A day has tens of events, so this runs well inside one frame.

**Check:** This function gives the table in Example 1 of `question.md`. It was also run on 20,000 random small cases. The boxes of two overlapping events never covered each other, even after widening. Every group used exactly as many columns as its largest number of simultaneous events.

**Details that a strong candidate raises:**

- A 5-minute event needs a minimum height, such as 20 minutes of space. The layout must use the drawn interval and not the true one, or the boxes will cover each other.
- An event that crosses midnight is cut into one piece per day for drawing. Both pieces keep the same key, so a click opens the same event.
- All-day and multi-day events go in the band above the hours. The same idea works there, with days in place of minutes and rows in place of columns.
- The month grid limits each cell to about four rows. A bar that spans several days must keep the same row across its week.

### 2. Client state and pending changes

**Why a separate list:** If a drag wrote directly into the server data, a failed save would need the old value from somewhere. A signal from the server could also overwrite the drag. With a separate list, the screen is always a function of two inputs, and undo means deleting one operation.

**Two quick edits of one event:** The user drags an event twice before the first answer arrives. The client sends one change at a time for each event. The second waits, and then it uses the version from the first answer. Changes to different events run in parallel.

**A slow read that arrives after a write:** Each range response carries `cursors`, which tell how fresh each calendar's data is. The client compares that number with the stored cursor.

- **The response is older:** The client drops that calendar's part and asks for the range again. Keeping it could bring back an event that was already moved or deleted.
- **The response is newer:** The client uses it for this range, but it does not raise the stored cursor. Other loaded ranges may still miss the changes in between, so the client calls `/changes` from the stored cursor. Only the first load of a calendar and a finished `/changes` run may set the cursor.
- **Two responses cover the same event:** Each stored row remembers the cursor of its response, and an older response never replaces a newer row.

A response to an old "next week" click fills the store and does not change the screen, because the URL decides what is shown.

**A new event:** The client makes the `event_id`, which is a random UUID. The block therefore keeps the same key before and after the save, and a retry cannot create a second event.

**Undo:** After a delete, the message offers "undo" for a few seconds. The client waits for that time before it sends the call. If the page closes first, the pending list in IndexedDB still holds the delete.

### 3. Recurring events

**Storage:** The server stores the rule and expands it inside the requested range. A daily event with no end has infinite occurrences, so it cannot store them all.

**Order of steps:** Expand in local time, apply the exceptions and then convert to UTC. The Monday meeting at 09:00 in New York is at 13:00 UTC on 26 October 2026 and at 14:00 UTC on 2 November 2026.

| Scope | Server action | What the client must do |
|---|---|---|
| `this` | Write an exception under `original_start` | Refresh this event |
| `following` | End the old series before this date and create a new series, in one transaction | Refresh both events from `affected_event_ids` |
| `all` | Change the rule or the shared fields | Refresh this event |

- If "all" changes the time, older exceptions may no longer match an occurrence. The server drops those that do not match, and the dialog warns the user first.
- An exception can move an occurrence into a different week. The range query therefore looks up exceptions by their new time and by their original time.
- The client may guess the result for `this`, because only one block moves. For `following` and `all`, it moves the visible blocks as a preview and then trusts the server's answer.

**Why the server expands:** One tested implementation serves web, mobile and partners. The cost is that a client without a network can show only the ranges it has saved.

### 4. Speed in the browser

**Targets:** I would use the public Web Vitals limits at the 75th percentile. The largest content should draw within 2.5 seconds, and an interaction should respond within 200 ms. A drag should hold 60 frames per second.

- **Drag:** Move the copy with a CSS `transform` inside `requestAnimationFrame`. The rest of the grid does not draw again until the drop.
- **Small updates:** Each day column reads only its own keys from `keysByDay`. A change on Tuesday then redraws Tuesday only.
- **Remembered layout:** The layout result is stored for each day. It is computed again only when that day's events change.
- **Quick navigation:** Previous and next periods are already loaded. The client cancels requests for periods that the user has left behind.
- **Many calendars:** Calendars are switched on and off by a filter in the client. Showing a hidden calendar again needs no request if its range is loaded.
- **Drawing method:** I use normal page elements and not a canvas. At most a few hundred blocks are visible, and page elements give focus, text selection and screen reader support.

### 5. Changes from other people

1. The browser opens one stream. It receives `{calendar_id, seq}` and no event details.
2. If `seq` is higher than the stored cursor, the client calls `/changes`.
3. The client removes deleted events. For changed ones, it calls `/occurrences` with their `event_ids` for the loaded ranges. The answer replaces every stored occurrence of those events, so an occurrence that moved out of the range disappears.
4. The client repeats this while `has_more` is true, and then it stores the new cursor. Pending changes stay on top during the whole process.

I choose server-sent events, because the data flows only from server to browser and the browser reconnects by itself. A lost signal does no lasting harm, because the next signal or the check on reconnect finds the gap. When a user opens several tabs, one tab holds the stream and shares it with the others through `BroadcastChannel`.

If someone has the event dialog open when a change arrives, the form must not change under their hands. The client shows a note that a newer version exists and keeps the draft.

### 6. Two people edit one event

The server returns 412 with the current event. The client now has three copies: the one the user started from, the user's version and the server's version.

- If the two people changed different fields, the client merges them and sends the change again with the new version.
- If both changed the same field, the client shows both values and asks. For example, "This event was moved to 15:00 while you edited it. Use 15:00 or your 11:00?"
- Start and end count as one field. Merging one person's start with another person's end could create a time that nobody chose.
- If the event was deleted, the client says so and offers to save the user's version as a new event.

### 7. Time on the screen

- The client sends the viewer's zone in `tz`. The server uses it to decide which all-day events touch the range and where each day begins.
- The grid shows 24 hours of wall-clock time for the viewer. On the day when clocks go back, 01:30 happens twice, so two different times share one place. The client adds the offset to those labels.
- An event keeps its own zone. The dialog shows both times when that zone differs from the viewer's.
- The red "now" line and the "today" mark must move when the clock passes midnight or the device changes zone.
- The first day of the week and the 12-hour or 24-hour clock come from the user's settings, and the browser's `Intl` functions format the text.

### 8. Accessibility

- The grid follows the ARIA grid pattern. Arrow keys move between cells, and only one cell is in the tab order.
- Every block has a full label, such as "Team sync, Monday 2 November, 09:00 to 09:30, accepted".
- Every drag has another way to do the same thing. The dialog has time fields, and a keyboard mode moves the block by 15 minutes per key press. Escape cancels it.
- A dialog takes focus when it opens, and it returns focus to the block when it closes.
- Color never carries meaning alone. A declined event also has a crossed-out title.
- A live region announces "saved", "could not save" and the new time.

### 9. Security in the browser

- Other people write the title and description, so they are untrusted text. The client prints titles as plain text, and the server cleans formatted descriptions with a list of allowed tags. A content security policy limits the damage of a mistake.
- The session is in an `HttpOnly`, `Secure` and `SameSite` cookie, and writes also carry a token against cross-site requests.
- The IndexedDB copy is removed at sign-out. On a shared computer, the user can turn it off.
- When access to a calendar ends, the next call returns 403, and the client deletes its saved events.

### 10. Serving the API at scale

- **Shards:** With 64 databases, the peak is about 360 entry rows written and 1,800 calendar lookups per second for each one, before the cache. New data is about 410 GB per database per year.
- **Cache:** The key is `(calendar_id, month, change_seq)`. A write raises the number, so the next read uses a new key and nothing has to be deleted. The service first reads the current number from the calendar row by primary key. The cache therefore saves the range scan, and one small database read remains for each lookup. The value holds rows before expansion and before the role filter, so it serves every viewer.
- **Change numbers:** The number is raised under the calendar's row lock. A reader who has seen 500 can therefore not miss a later commit of 499.
- **Guest copies:** A worker writes a copy only when its `source_version` is higher than the stored one. A repeated or late message then changes nothing.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Server expands the rules | One implementation, and a simple client | More server work, and larger responses | A client that must edit offline for days needs the rules |
| REST | Simple, cacheable and easy for partners | Several calls for a complex screen | GraphQL, if many teams build different screens on the data |
| Changes drawn before the save | The screen reacts at once | Needs undo and a conflict flow | Room booking, where the user must wait for a real answer |
| Signal and then fetch | One code path applies all data | One more round trip | Send small changes in the signal if delay matters more |
| Server-sent events | Simple, one-way and reconnects by itself | No messages from the client on it | WebSocket, for shared cursors or live editing |
| Version check with 412 | No silent loss | The user sometimes gets a question | Last save wins for private fields such as color |
| Page elements for blocks | Focus and screen readers work | Slower with thousands of blocks | Canvas for a schedule of hundreds of rooms |
| Single-page application | Quick moves between views | A larger first download | A server-rendered page for a public, read-only calendar |

**Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| A save times out | The block stays at the new time with a "saving" mark | Retry with the same key, so it applies once |
| A save is refused | The block returns, with a reason | Remove the pending change and keep any form draft |
| The network is gone | Saved ranges stay readable, with an "offline" note | Pause the queue and send it on reconnect |
| One calendar fails to load | The other calendars still appear | Return partial results with an error for that calendar |
| The stream drops | Other people's changes arrive late | Reconnect after a random delay and compare the cursors |
| A script error in one block | One block shows a fallback | An error boundary stops it from emptying the page |
| Guest copying falls behind | Invitations arrive late | The log keeps the messages, and workers scale on lag |
| A database primary fails | Saves on that shard pause | A synchronous replica takes over, and the client retries |
| A release breaks the client | Many users see errors | Release to 1% first, watch the errors and roll back |

**Measures from the browser:**

- The load time and the interaction delay at the 75th percentile, split by view and device class.
- The share of saves that were undone, with the reason. A rise here means that the client promises things that the server refuses.
- The rate of script errors for each session and each release.
- The time from another person's commit to the moment when this tab draws it.

**Measures from the server:**

- The latency at the 50th and 99th percentiles, and the error rate for each call.
- The rates of 409, 410, 412 and 429 answers.
- The age of the oldest outbox row and the count of mismatches between events and guest copies.

**Alerts:** Page someone when failed saves exceed 1% for 5 minutes, or when the outbox is more than 60 seconds behind. These limits are starting points to tune.

**Follow-ups:**

1. **How do you draw overlapping events?** Sort by start, build groups, give each event the first free column and widen it to the right. Deep dive 1 has the code and the cost.
2. **How does one occurrence change?** The client sends `scope=this` and the `original_start`. The server stores an exception under that key, and the rule stays the same.
3. **How does a change reach an open tab?** The stream sends a calendar id and a number, and the tab asks for the changes after its own number.
4. **What if two people edit together?** The second save gets a 412. The client merges different fields and asks about the same field.
5. **How does it work offline?** Saved ranges come from IndexedDB, and a service worker serves the page. For editing, the pending list is kept on disk and sent in order after reconnect. Each operation has its base version, so conflicts use the same flow. Offline changes to a rule need the recurrence library in the client, so I would limit offline edits to single events at first.
6. **How do you handle time zones?** Store the local time and the zone name, expand in local time and convert to UTC. All-day events are plain dates.
7. **How does the month view stay fast with 20 calendars?** The response would be about 1.4 MB before compression (20 x 180 x 400 B). I would ask for a short form with only the id, title, times and color, and load details on click. The client draws at most four rows per cell. The server reads the calendars in parallel and returns partial results if one is slow.
8. **How does it work without a mouse?** The grid supports arrow keys, each block has a full label, and the dialog can do everything that a drag can do.
9. **How would you add "find a time"?** Add `POST /v1/free-busy` with user ids and a range. It returns only busy intervals. The server merges them in O(n log n) time and returns the gaps that are long enough. The caller needs at least the free-busy role for each person.
10. **How does the API change over time?** Adding a field is safe, so clients must ignore fields they do not know. A breaking change gets a new version in the path. I would log which clients use the old one, announce an end date and keep both until traffic is close to zero.
11. **How do you invite 10,000 people?** The organizer's save returns after one transaction. Workers copy the entry in batches through a separate lane, so small meetings do not wait. The dialog shows counts and loads the guest list in pages.
12. **How do you test the client?** Unit tests cover the layout, the time functions and the pending list, with random cases for the layout. Component tests run against a fake server that can delay, fail and reorder answers. A few browser tests cover create, drag, series edit and conflict. Contract tests check the client and the server against the same API schema, and all time tests use a fixed clock and several zones.

**What a strong answer shows at each level:**

The source gives no level and no grading notes. The levels below use the IC1 to IC4 names that other reports in this bank mention, and the split is this bank's judgment.

- **IC1 to IC2:** The candidate defines the main calls with clear fields, uses one range query and splits the page into sensible components. The overlap test is right, and loading and error states exist.
- **IC3 (senior):** The candidate raises recurrence scope, idempotency, version checks and slow responses without a prompt. Server data and pending changes are separate. The layout algorithm is correct, and the numbers support the choices.
- **IC4 and above:** The candidate sets the scope in the first minutes and says what is left out. They explain which work belongs on the server and what that costs offline. They cover API change over time, accessibility, privacy on the wire, rollout and the measures that would show a bad release. They also say what to build first.

**Common mistakes:**

- The candidate spends the round on sharding, although the title names the frontend and the API.
- The API returns one record per series and leaves the recurrence rules to each client without saying so.
- The design stores UTC only, so a weekly meeting shifts by an hour after a clock change.
- The client sends a request on every drag movement.
- The candidate says "optimistic update" and has no plan for a refusal.

**What to build first:** Release one-time events with day and week views, the range call and version checks. Add recurrence next, then invitations, then the live stream. The occurrence key and the `scope` field should be in the API from the first day, because adding them later would break clients.
