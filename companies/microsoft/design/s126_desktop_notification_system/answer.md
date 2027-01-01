# s126 answer: Windows-style desktop notification system

**Short version:** One broker service per signed-in user owns all notification state in a small transactional database. Applications call it over authenticated local inter-process communication (IPC). A publish is on disk before the call returns, and everything the user sees is rebuilt from that database.

**Order for the round:** State the requirements and invariants yourself before you open the assistant. Then prompt for one part at a time and check each answer against the invariants. Deep dive 1 gives the prompts.

**Where the numbers come from:** The source gives no numbers. Every limit here is an assumption, and none of them describes how Windows really behaves.

## **Clarify:**

| Question | Choice here |
|---|---|
| Is this one machine or a cloud service? | It is one machine, with separate data per user. |
| What does a successful publish promise? | The notification is durable. The banner is best effort. |
| Must an application be running to receive a click? | No. The system starts it. |
| Can an application see if the user muted it? | Yes. It can read its own setting and nothing else. |
| Does Do Not Disturb delete anything? | No. It suppresses the banner and the sound only. |
| Are all applications sandboxed? | No. Classic applications run with the user's rights, so their isolation is weaker. |
| How much code do you want to see? | I plan to show one critical transaction and leave the rest as interfaces. |

**Invariants:** I write these six lines down first, because I later test the assistant's output against them.

1. An acknowledged publish survives a crash and a power loss.
2. A retry of one request within 24 hours never creates a second entry or a second banner.
3. At most one active entry exists for each application, group and tag.
4. A dismissed, withdrawn or expired entry never becomes active again.
5. No application can read, change or act on another application's entries.
6. Policy is checked immediately before a banner is shown.

## **Scale:**

A single machine has small data volumes. The hard limits are disk flushes, misbehaving applications and the user's attention.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average rate, heavy user | 2,000 / 86,400 s | 0.023 per second |
| New data per day | 2,000 x 2 KB typical | 4 MB |
| Worst-case active payloads | 100 apps x 100 entries x 5 KB | 50 MB |
| Burst at sign-in | 50 apps x 10 notifications in 5 s | 100 per second |
| Flush time, one flush per publish | 100 x 5 ms | 500 ms of each second |
| Flush time, commits grouped every 20 ms | at most 50 x 5 ms | 250 ms of each second |
| Time to show that burst one banner at a time | 500 x 5 s | 2,500 s, about 42 minutes |

The numbers lead to three conclusions.

- **An embedded database is enough:** The volume does not justify a server process or a message broker product.
- **Attention is the bottleneck:** A 5-second burst would fill the screen for 42 minutes. Grouping and summary banners are therefore part of the core design.
- **Quotas matter more than throughput:** A buggy loop can send thousands per second. Each application gets a token bucket of 5 per second with a burst of 20.

**Latency budget:** IPC takes 1 ms, validation 1 ms, the commit wait up to 20 ms, the flush 5 ms, policy 1 ms, IPC to the presenter 1 ms and two frames at 60 Hz 33 ms. The total is about 62 ms, which fits a target of 200 ms at p95.

## **API:**

The API is local IPC through a small SDK. The caller never sends its own application ID, because the broker takes it from the operating system.

```text
Application API
  Register(display_name, icon, activator)                       -> setting
  Publish(key, group, tag, payload, priority, expires_at)       -> {id, revision}
  Update(id or (group, tag), data, sequence)                    -> OK | STALE | NOT_ACTIVE
  Withdraw(id | (group, tag) | group | all)                     -> count removed
  ListMine(cursor)                                              -> own active entries only
  GetSetting()                                                  -> allowed | disabled_by_user
  CompleteAction(invocation_id)                                 -> OK

System UI API (only the signed system presenter may call it)
  Snapshot()                                                    -> entries, last_seq
  Subscribe(after_seq)                                          -> ordered changes
  ReportBanner(id, revision, result)
  MarkRead(ids)      Dismiss(ids | app | all)
  InvokeAction(id, revision, action_id, input)                  -> invocation_id
  SetPolicy(app settings, Do Not Disturb schedule)
```

- **Two interfaces:** Applications can withdraw only their own entries. Only the system UI can act for the user.
- **Errors:** The main ones are `DISABLED_BY_USER`, `QUOTA_EXCEEDED` with a retry time, `PAYLOAD_TOO_LARGE`, `KEY_CONFLICT` and `STORE_UNAVAILABLE`.
- **Key choice:** The key should come from the event itself, such as the mail message ID. A random key made in memory is lost in a crash, so the retry after a restart would look new.
- **Payload:** It is declarative data with a title, text, an image reference and up to 5 actions. The system never runs application code to draw a banner.

## **Data model:**

```text
app            (app_id PK, os_identity UNIQUE, display_name, icon, activator, generation)
app_setting    (app_id PK, allowed, banner, sound, lock_screen, may_break_dnd)
notification   (id PK, app_id, grp, tag, revision, update_seq, payload, priority,
                created_at, expires_at, state, removed_reason, read_at, banner_state)
request_log    (app_id, idem_key, body_hash, notification_id, revision, created_at)
                PK (app_id, idem_key), kept for 24 hours
action         (notification_id, action_id, label, arguments)
invocation     (invocation_id PK, notification_id, revision, action_id, input,
                state, attempts, deadline)
                UNIQUE (notification_id, revision, action_id) WHERE state <> 'failed'
outbox         (seq PK, kind, notification_id, revision, created_at, done)
```

**State is three facts and not one chain:** The common sketch is published, eligible, displayed, and then interacted, dismissed or expired. That chain cannot describe an entry that was suppressed, is still in the center and is unread. I store three separate fields.

| Field | Values |
|---|---|
| `state` | active, or removed with a reason (dismissed, withdrawn, expired, acted, evicted) |
| `banner_state` | pending, attempted, suppressed or skipped |
| `read_at` | empty while unread |

- **Unread count:** It is a count of active, unexpired rows with an empty `read_at`. I do not keep a separate counter, so it cannot drift.
- **One active tag:** A partial unique index on `(app_id, grp, tag)` covers active rows with a tag. The database itself then enforces invariant 3.
- **Settings file:** User settings live in their own small database file, because the user cares more about them than about history.
- **Store choice:** I use SQLite in write-ahead logging (WAL) mode with `synchronous=FULL`. In WAL mode, `NORMAL` can lose the latest commits in a power loss, which breaks invariant 1.

## **Architecture:**

```text
  App A      App B      App C
    \          |          /
     v         v         v
  +-------------------------+   identity comes from the OS
  | IPC gateway             |   size limit, quota
  +-----------+-------------+
              v
  +-------------------------+      +------------------------+
  | Notification broker     |<---->| Store: rows + outbox   |
  | owns every state change |      | one file per user      |
  +-----+-------------+-----+      +------------------------+
        |             |
        v             v
  +-----------+  +-------------------+
  | Policy    |  | Action dispatcher |--> starts or calls the app
  +-----+-----+  +-------------------+    with the user's own rights
        v                   ^
  +-------------------------+----+
  | Presenter (separate process) |--> banner, center, badge
  +------------------------------+
```

- **Broker:** One instance runs per signed-in user under a dedicated service account. Ordinary processes have no access to its files.
- **Presenter:** It runs in the user's session and holds no truth. It can crash and rebuild itself from a snapshot.
- **Dispatcher:** It starts applications with the user's rights and never with the broker's rights. Otherwise a click could raise an application's privileges.

**Publish flow:**

1. The gateway finds the application identity and checks the size, the quota and the user's setting.
2. The broker writes the entry, the request log row and an outbox row in one transaction.
3. The broker replies with the ID and revision after the flush.
4. The outbox worker reads the row and skips it if a newer revision exists.
5. Policy decides between a banner, a summary and the center only.
6. The broker records the banner as attempted, and then the presenter draws it.

**Action flow:**

1. The presenter sends the notification ID, the revision that was on the screen, the action ID and any input.
2. The broker checks that the entry is active and that this action still means the same thing.
3. One transaction inserts the invocation, marks the entry read, and adds an outbox row.
4. The dispatcher starts the application, or calls it if it is running, and passes the invocation ID.
5. The application does the work and calls `CompleteAction`. The broker then removes the entry with the reason `acted` if this action closes it. A failed action leaves the entry active, so the user can click again.

**Restart flow:** The broker opens the store, hides expired rows, resumes unfinished outbox rows and serves a snapshot. Applications do nothing.

**Object-oriented version:** The trend table tags this question as OOD, so I can present the same parts as interfaces.

```text
NotificationBroker   publish, update, withdraw, dismiss, invoke
NotificationStore    transaction(fn), active_for(app), changes_after(seq)
PolicyRule           evaluate(notification, context) -> Allow | CenterOnly | Drop
PolicyEngine         holds an ordered list of PolicyRule
Presenter            show(view), replace(view), hide(id)
Activator            activate(app, invocation)
Clock                now()            injected, so expiry can be tested
```

`PolicyRule` is a strategy interface, so a new rule needs a new class and no change to the engine.

## **Deep dives:**

### 1. How I use the assistant in this round

The interviewer grades prompts, refinement and judgment, so I say my reasoning aloud. I split the time in a 60-minute round as follows. The length is an assumption.

| Minutes | Work | Who leads |
|---|---|---|
| 0 to 8 | Requirements, limits and the six invariants | I do, without the assistant |
| 8 to 20 | Data model and API draft | The assistant drafts, and I correct |
| 20 to 35 | Publish and action flows, with failures | I ask for failure traces |
| 35 to 50 | One critical piece of code and its tests | The assistant writes tests from my invariants |
| 50 to 60 | Trade-offs and what I rejected | I do |

**First prompt:** It gives the context, the limits and the output shape, and it asks for one part only.

```text
You are helping me design a desktop notification broker for one machine.
There is no cloud part. About 100 apps publish, and they are not trusted.
Invariants: <the six lines above>.
Propose only the tables and indexes. For each invariant, name the constraint
or transaction that enforces it. If nothing enforces it, say so.
Do not write code yet. List every assumption you made.
```

**Refinement prompts:** Each one names a defect or asks for a specific trace. "Make it better" gives the assistant nothing to work with.

```text
Your lifecycle is one linear enum. Show the row for a notification that was
suppressed by Do Not Disturb, is still in the center and is unread.
If the enum cannot show it, propose separate fields.

Walk through the publish flow and kill the broker after every step. For each
kill, state what is on disk, what the app sees and what the user sees.

Act as a hostile app running as the same user. List the ways to read another
app's notifications in this design. Mark the ones the design does not stop.
```

**How I judge the answers:** I expect these errors from an assistant on this problem, and I check for each one.

| Likely output | Why it is wrong here | My check |
|---|---|---|
| A message queue, a cache cluster and sharded storage | It solved the cloud version of the problem | Compare it with 0.023 notifications per second |
| `app_id` as a field in the publish request | Any application can claim another identity | Ask where the identity comes from |
| WAL mode with `synchronous=NORMAL`, described as durable | Recent commits can vanish in a power loss | Test it against invariant 1 |
| One upsert that treats the key and the tag as the same thing | A late retry overwrites newer content | Run trace 1, step 4 |
| "Exactly-once" action delivery | A crash after the work and before the reply is ambiguous | Ask for the kill trace |
| A policy check at publish time only | The user may turn on Do Not Disturb a moment later | Test it against invariant 6 |

**Verification:** I ask for tests that come from the invariants before I ask for code. I read every line that touches a transaction, and I run the tests. For claims about operating system behavior, I ask for the exact API name and check the documentation. I tell the interviewer when I cannot confirm a claim.

**Closing statement:** I name one suggestion I accepted, one I changed and one I rejected, with the reason for each.

### 2. Retry, replacement and stale updates

The key answers "is this the same request?" The tag answers "is this about the same subject?" Mixing them causes the bug in trace 1, step 4.

```python
def publish(db, app_id, req, now):
    # app_id comes from the operating system's caller identity, never from req.
    body_hash = hashlib.sha256(json.dumps(req, sort_keys=True).encode()).hexdigest()
    db.execute("BEGIN IMMEDIATE")            # one writer at a time
    try:
        old = db.execute("SELECT body_hash, notification_id, revision FROM request_log "
                         "WHERE app_id=? AND idem_key=?", (app_id, req["key"])).fetchone()
        if old:                              # a retry: no new row and no new banner
            if old[0] != body_hash:
                raise Conflict(req["key"])
            db.execute("COMMIT")
            return old[1], old[2]

        # An expired row may still be marked active if the sweeper has not run yet.
        db.execute("UPDATE notification SET state='removed', removed_reason='expired' "
                   "WHERE app_id=? AND grp=? AND tag=? AND state='active' AND expires_at<=?",
                   (app_id, req["group"], req["tag"], now))
        cur = None
        if req["tag"] is not None:           # an empty string is still a tag
            cur = db.execute("SELECT id, revision FROM notification WHERE app_id=? AND grp=? "
                             "AND tag=? AND state='active'",
                             (app_id, req["group"], req["tag"])).fetchone()
        if cur:                              # same tag: replace in place, unread again
            nid, rev = cur[0], cur[1] + 1
            db.execute("UPDATE notification SET revision=?, payload=?, priority=?, "
                       "expires_at=?, read_at=NULL, update_seq=0, banner_state='pending' "
                       "WHERE id=?",
                       (rev, req["payload"], req["priority"], req["expires_at"], nid))
        else:
            nid, rev = str(uuid.uuid4()), 1
            db.execute("INSERT INTO notification VALUES"
                       "(?,?,?,?,?,0,?,?,?,?,'active',NULL,NULL,'pending')",
                       (nid, app_id, req["group"], req["tag"], rev, req["payload"],
                        req["priority"], now, req["expires_at"]))
        db.execute("INSERT INTO request_log VALUES(?,?,?,?,?,?)",
                   (app_id, req["key"], body_hash, nid, rev, now))
        db.execute("INSERT INTO outbox(kind, notification_id, revision, created_at, done) "
                   "VALUES('present',?,?,?,0)", (nid, rev, now))
        db.execute("COMMIT")                 # the caller sees success only after this
        return nid, rev
    except BaseException:
        db.execute("ROLLBACK")
        raise
```

I ran this function on SQLite with the four steps of trace 1, a key conflict, two applications that use the same tag, an empty tag, a missing tag, and an expired entry. All of those checks passed. The code leaves out quotas, actions and commit grouping.

- **Retry window:** The request log keeps keys for 24 hours, so a copy that arrives later looks like a new request. The SDK stops retrying long before that limit.
- **Same bytes on a retry:** The SDK fixes `expires_at` once and resends the identical request. If it recalculated the expiry, the body hash would change and a correct retry would return `KEY_CONFLICT`.
- **Commit grouping:** The broker can place several publishes in one transaction and use a savepoint for each. It replies to all of them after the shared flush.
- **Updates:** Each update carries a sequence number from the application, and a new publish on the tag resets the count. The broker applies it only if the entry is active and the number is higher than the stored one. A slow "60%" can then never replace "100%".
- **After dismissal:** An update returns `NOT_ACTIVE`, so a progress bar cannot reappear. A new publish with the same tag creates a new entry, because a new event may deserve attention.

### 3. Policy, priority and grouping

The rules run in a fixed order immediately before display. The first rule that blocks or replaces the banner decides the result. A rule that only hides private text does not end the check, so the later rules still run.

| Order | Rule | Result |
|---|---|---|
| 1 | The entry is expired, removed or has a newer revision | No banner |
| 2 | The user turned off banners for this application | Center only |
| 3 | Do Not Disturb is on | Center only, unless the priority is urgent and the user allowed this application to break through |
| 4 | The screen is shared or a full-screen application is running | Center only, with the same exception and hidden text |
| 5 | The screen is locked | Banner without private text, if the user allows it |
| 6 | The outbox row is more than 60 seconds old and is not urgent | Center only |
| 7 | More than 3 banners are waiting for this application | One summary banner |

- **Blocked applications:** The gateway returns `DISABLED_BY_USER`, and nothing is stored.
- **Priority is a request:** The application asks for a priority, and the user's settings set its maximum. Otherwise every application would mark its messages urgent.
- **Banner queue:** It is ordered by priority and then by age, with round robin between applications inside one priority. One noisy application cannot hold the screen.
- **Group:** A group affects display only. The center shows one header with a count, and each entry keeps its own state.
- **End of Do Not Disturb:** The user sees one summary with the number of missed items.

### 4. Banner and action guarantees

A crash can fall between showing something and recording that it was shown. No design removes this gap, so I choose which side to fail on.

| Item | Write order | Result after a crash |
|---|---|---|
| Normal banner | Record "attempted", then show | The banner may be missed, and the center still has the entry |
| Urgent banner | Show, then record | The banner may appear twice, which is better than a missed alarm |
| Action | Record the invocation, call the application, wait for `CompleteAction` | The application may receive it twice with the same invocation ID |

- **Retries:** The dispatcher tries an action 3 times within 2 minutes. After that, the center shows that the application did not respond.
- **Deadline:** The deadline stops an application from opening after a reboot because of an old click.
- **Double click:** The unique constraint on notification, revision and action returns the first invocation. It ignores failed invocations, so the user can click again after the application did not respond. Snooze creates a new revision, so it can be used again.
- **Changed content:** The user may click revision 3 while revision 4 is being saved. If the action's arguments changed, the broker refuses the click and the presenter refreshes. This prevents approval of the wrong item.

### 5. Isolation and identity

- **Identity:** The broker reads the caller's token from the IPC connection. A sandboxed application has a package identity that it cannot forge.
- **Process ID trap:** A process ID can be reused after the process exits. The broker takes the identity from the connection and does not look it up later by number.
- **Classic applications:** They have no package identity. The broker uses the signer and the registered path, and it labels them as weaker.
- **Data access:** Every application query contains the caller's `app_id`. An ID that belongs to another application returns the same "not found" as a missing one, so IDs cannot be probed.
- **Honest limit:** A process with the user's full rights can inject code into another such process. The design protects the file and the API, and it does not claim to stop that attack.
- **Uninstall:** The broker deletes the application's rows and images, and it raises `generation`. A late activation for the old installation is then ignored.
- **Private content:** Payloads are encrypted at rest with a key tied to the user. Logs contain IDs and sizes and never text.

### 6. Expiry, sleep and clocks

- **Correctness comes from the read:** Every query filters on `expires_at`, so an expired entry never appears even if the cleanup is late.
- **Cleanup:** A sweeper marks expired rows and deletes them 24 hours later. That delay protects data if the clock was briefly wrong.
- **Wake from sleep:** The broker checks expiry before it shows anything. Old banners become one summary.
- **Entry limit:** When an application exceeds 100 active entries, the broker evicts its oldest one with the reason `evicted`. Other applications are not affected.

## **Trade-offs:**

| Decision | Choice | Alternative | When I would switch |
|---|---|---|---|
| Owner of state | One broker per user | A library in each application | Never here, because policy and isolation need one trusted owner |
| Store | SQLite with an outbox table | An append-only event log | I would switch if audit or multi-device sync became a core need |
| Publish reply | After the flush, about 25 ms | Before the flush, about 2 ms | I would offer it for silent progress updates, where a loss is harmless |
| Presenter | Separate process | Inside the broker | I would merge them on a very small device, at the cost of crash isolation |
| Normal banner | At most once | At least once | I use at least once for urgent items only |
| Policy time | Just before display | At publish | Never, because settings change in between |
| History | Short, with limits | Unlimited | I would extend it if users asked for search, with a clear privacy setting |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The application crashes after publishing | None | The broker owns the entry |
| The reply to a publish is lost | The application retries | The request log returns the first result |
| The broker crashes | Publishes fail for a moment | The service manager restarts it, and the SDK retries with the same key |
| The presenter crashes | The banner disappears | The presenter restarts and loads a snapshot |
| One payload crashes the presenter twice | A crash loop could start | The broker marks the entry as unsafe and shows plain text |
| The presenter misses a change | The center could be stale | Each change also carries the number of the previous change, so a mismatch forces a new snapshot |
| The disk is full | Publish returns `STORE_UNAVAILABLE` | The broker deletes cached images first and never claims false success |
| The database is corrupt | History may be lost | The broker sets the file aside, restores the last hourly copy and re-registers applications from the OS |

**Metrics:** I record publish latency, time from commit to banner, outbox age, presenter restarts, quota rejections by application, action success rate and store size. Fleet telemetry carries counts only, follows the user's consent and never includes text.

**Alerts across the fleet:** I alert when the crash-free rate drops after a release, when p95 banner time passes 200 ms, or when store recovery rises above its baseline. A staged rollout stops automatically on these signals.

**Tests I would write first:**

1. Kill the broker at each step of publish and check invariants 1 and 2.
2. Run random sequences of publish, update, dismiss and expire, and check invariants 3 and 4.
3. Let application B try every call with an ID that belongs to application A.
4. Turn on Do Not Disturb between the commit and the display.
5. Move the injected clock forward and backward.

## **Follow-ups:**

1. **The banner process crashes:** The user sees the banner vanish. The entry stays in the center, and a normal banner is not repeated.
2. **5,000 publishes per second:** The token bucket accepts 20 and then 5 per second. The rest get `QUOTA_EXCEEDED`, and repeated abuse turns the application's banners into one summary.
3. **The application crashes during an action:** The dispatcher sends the same invocation ID again. The application must record finished IDs in the same transaction as its work.
4. **Two days of sleep:** Expired entries stay hidden, and the others are in the center. The user gets one summary banner.
5. **Corrupt database:** Settings survive in their separate file. History returns from the last hourly copy, so up to one hour may be lost.
6. **A second device:** I would sync entries through a cloud account with a stable event ID. Dismissed and read are one-way states, so merging two devices keeps the most advanced state. Text would be encrypted end to end.
7. **Cloud push:** A push client receives the message, maps its channel to a local application and calls the same publish path. The push message ID becomes the key, so a repeated push is harmless.
8. **What I rejected:** A strong example is the single state chain from the usual sketch. I show the suppressed and unread entry that it cannot represent, and then I show the three fields that replaced it.

## **What a strong answer shows at each level:**

The report gives no level. These descriptions are my own coaching guidance.

- **SDE II:** The candidate covers all seven areas and saves before replying. The candidate separates the key from the tag, writes focused prompts and finds at least one real error in the output.
- **Senior:** The candidate also names each guarantee, explains the crash gap, takes identity from the OS and tests the assistant's design against written invariants.
- **Principal:** The candidate also covers trust limits for classic applications, staged rollout, compatibility of the public API over many years, and how a team should review AI-written code.

**Common mistakes:**

- The candidate designs a cloud service with email and SMS.
- The candidate accepts the first answer from the assistant without a visible check.
- The candidate treats the banner as the record and loses notifications that nobody saw.
- The candidate lets the application send its own identity.
