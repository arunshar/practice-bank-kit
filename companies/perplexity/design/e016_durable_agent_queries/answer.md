# e016 answer: Durable execution for agent queries that run for hours

**Short version:** I split the old request into a saved run, a worker that advances the run, and a stream that only reads it. PostgreSQL holds the run, its steps and its progress events. Each finished step commits its result and its progress event in one transaction, so a new worker can continue from the last commit. A lease with a rising epoch number stops two workers from advancing the same run. The client reads events over SSE and resumes from the last sequence number it applied.

**Suggested pace, if the round is 60 minutes:** Spend 7 minutes on meanings and scope, 5 on numbers and 8 on the API and tables. Spend 10 on the main flow, 22 on SSE, recovery and the outbox, and 8 on failures and trade-offs.

**Clarify:**

I would ask these questions first, and I would state my default for each.

- How long can one query run, and how many run at once? I assume 20 minutes on average, a 4-hour limit and about 8,300 at peak.
- May a crash repeat an LLM or search call? I assume yes, because both APIs are black boxes without idempotency keys.
- Does the client need every token again after a reconnect? I assume it needs every progress step and the final text. Lost typing effects are acceptable.
- Does a closed tab ever mean cancel? I assume it never does.
- Can the agent change anything outside, such as sending an email? I assume not in version one.

Next I fix the meaning of four words, because they decide the storage.

| Word | Meaning in this design |
|---|---|
| Completion | The final answer, the final state, the last event and the "send a notification" record commit together. A run has exactly one final state. |
| Retry | A step may be attempted several times, and only one attempt is saved as its result. |
| Cancellation | The user asks, and the worker stops soon. The first final state to commit wins a race with completion. |
| Progress delivery | Saved events arrive in order and at least once. The client applies each one once. |

**Scale:**

All inputs are assumptions. I would replace the capacity numbers with load-test results.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average start rate | 200,000 / 86,400 s | 2.3 per s |
| Average running queries | 200,000 x 1,200 s / 86,400 s | about 2,800 |
| Peak running queries | 2,778 x 3 | about 8,300 |
| Peak step rate | 8,333 runs / 20 s per step | about 420 per s |
| Saved events at peak | 420 x 3 events per step | about 1,250 per s |
| Row writes for steps | 420 x (2 run updates + 2 step writes + 3 events) | about 2,900 per s |
| Row writes for heartbeats | 8,333 / 10 s | about 830 per s |
| Total row writes at peak | 2,900 + 830 | about 3,750 per s |
| Live text fragments | 10% of runs writing x 10 per s | about 8,300 per s |
| Open streams | 30% of runs are being watched | about 2,500 |
| Worker processes | 8,333 / 200 runs each / 70% load | about 60 |
| Event storage | 12M steps x 3 x 0.5 KB x 7 days | about 126 GB |
| Step storage | 12M x 2 KB x 30 days | about 720 GB |
| Large results | 12M x 30 KB x 30 days | 360 GB per day, or about 10.8 TB kept in object storage |

Four facts follow:

1. The start rate is tiny, so queue throughput is not a problem. The queue choice is about correctness.
2. A worker mostly waits on the network. One process can hold 200 runs as asynchronous tasks.
3. One PostgreSQL primary fits, at a planning value of 10,000 small row writes per second. Live text fragments would triple the load, so they stay out of the database.
4. Lost work costs real money. Suppose a run makes 30 LLM calls with 12,000 input and 500 output tokens each. At placeholder prices of $0.50 and $2 per million, that is $0.18 + $0.03 = $0.21 per run, or $42,000 per day. A restart from zero can waste most of $0.21. A resume from a checkpoint repeats about one call, which costs $0.007.

**API:**

| Call | Purpose |
|---|---|
| `POST /v1/runs` with `Idempotency-Key` | Save the query and return `202` with the run ID |
| `GET /v1/runs/{id}` | Read a snapshot: state, steps so far, answer if finished, and `last_seq` |
| `GET /v1/runs/{id}/events?after=N` | Stream events after number N. The `Last-Event-ID` header does the same job. |
| `POST /v1/runs/{id}/cancel` | Ask the run to stop. Repeating the call is safe. |
| `POST /v1/runs/{id}/resume` with `Idempotency-Key` | Create a new run that reuses the saved steps of a failed run. The failed run keeps its one final state. |
| `GET /v1/runs?state=running` | List the user's runs, so a new tab or device can find them |

The old `ask` endpoint stays for short questions. For an agent question it creates a run and returns the run ID.

```text
id: 40
event: step.started
data: {"seq":40,"step":20,"attempt":1,"kind":"search","label":"Checking 2025 filings"}

event: text.delta
data: {"step":60,"attempt":1,"offset":120,"text":"The revenue grew"}

id: 122
event: run.succeeded
data: {"seq":122,"answer_url":"/v1/runs/r1"}

: keep-alive
```

- **Saved events have an ID:** The ID is the run's own sequence number. It starts at 1 and has no gaps.
- **Text fragments have no ID:** An SSE event without an `id` field leaves the browser's last event ID unchanged. A fragment can therefore never move the resume point.
- **Ownership:** Every call checks that the user owns the run. A run ID alone gives no access.

**Data model:**

```text
runs(id PK, user_id, idempotency_key, request_hash, question, agent_version,
     state,                    -- queued, running, waiting, succeeded, failed, cancelled
     runnable_at,              -- when any worker may claim this run
     lease_owner, lease_epoch, claims_without_progress,
     cancel_requested_at,
     last_seq,                 -- last event number given out
     tokens_used, active_ms, step_count,
     answer_ref, error_code, created_at, ended_at)
   unique (user_id, idempotency_key)
   index (runnable_at) where state in ('queued','running','waiting')

steps(run_id, step_no, kind, status, attempt, input_ref, output_ref,
      summary, tokens, error_code, started_at, ended_at)
   PK (run_id, step_no)        -- status: pending, started, done, failed

run_events(run_id, seq, type, payload, created_at)
   PK (run_id, seq)

outbox(id PK, topic, dedupe_key, payload, created_at, published_at)
   index (id) where published_at is null
```

- **`runnable_at` has one meaning in three states:** A queued run may be claimed now. A running run may be claimed when its lease expires. A waiting run may be claimed when its retry delay ends. One index serves all three.
- **`steps` is the checkpoint:** The agent's context is rebuilt from finished steps only. I do not save a copy of process memory.
- **Large values live in object storage:** The worker uploads the blob first and commits the reference second. A crash between the two leaves an unused blob, which a cleanup job deletes.
- **`run_events` is for the client:** It holds short, safe summaries. It never holds raw prompts or hidden reasoning.
- **`request_hash` protects the key:** A repeated call with the same key and the same question returns the first run. The same key with a different question returns an error.
- **Growth:** All four tables can split by a hash of the user, stored inside the run ID. A run, its events and the user's idempotency key then stay on one shard.

**Architecture:**

```text
                 REQUEST PATH (milliseconds)
 Browser --POST /runs, cancel--> API --one transaction--> PostgreSQL
    ^                                                     (runs, steps,
    |                                                      run_events, outbox)
    |            EXECUTION PATH (minutes to hours)          ^    |      |
    |                                       claim, lease,   |    |      |
    |            Workers (async agent loop)-- save step ----+    |      |
    |               |        |        |                          |      |
    |               v        v        +--> Object storage        |      |
    |            LLM API  Search API       (large results)       |      |
    |               |                                            |      |
    |               | text fragments, "new event" hints          |      |
    |               v                                            |      |
    |             Redis (may lose data)                          |      |
    |               |                                            |      |
    |            PROGRESS PATH (one connection)                  |      |
    +---SSE---- Stream gateway <--- read events after N ---------+      |
                                                                        |
 Email or push <-- Notifier <-- Queue <-- Outbox relay <----------------+
```

The three paths have different lifetimes, and this split solves the problem.

| Path | Starts | Ends | What a failure does |
|---|---|---|---|
| Request | The user presses Ask | The run row commits | The client repeats the call with the same key |
| Execution | A worker claims the run | A final state commits | Another worker claims the run |
| Progress | A client connects | The client leaves or the run ends | The client reconnects, and the run never notices |

**The agent loop:**

```text
claim a run, and remember its epoch
loop:
    load finished steps, and rebuild the context from them
    if cancel was requested: commit "cancelled" and stop
    if a budget is used up: write the best answer so far, or fail clearly
    take the unfinished steps: the pending ones, and any that a dead worker left as started
    (this is one LLM call, or several searches in parallel)
    commit "started" for each one with the next attempt number, and its event
    call the outside API, with a deadline
    commit the result, the next pending steps and the progress event
until the LLM step returns a final answer
commit the answer, the final state, the last event and the outbox row
```

The LLM decides what comes next, and its choice is saved with the step. The new search steps are inserted as `pending` in that same commit. A new worker therefore follows the saved plan and does not ask the model again.

**Deep dives:**

**1. Saving a step:** This one transaction carries most of the design.

```sql
BEGIN;
UPDATE runs
   SET last_seq = last_seq + 1, claims_without_progress = 0,
       tokens_used = tokens_used + :t
 WHERE id = :run AND lease_epoch = :my_epoch AND state = 'running'
RETURNING last_seq, cancel_requested_at;
-- zero rows: another worker owns the run, so roll back and stop

UPDATE steps SET status = 'done', output_ref = :blob, summary = :s
 WHERE run_id = :run AND step_no = :n
   AND attempt = :a AND status = 'started';
-- zero rows: a newer attempt replaced this one, so roll back and drop the result

INSERT INTO steps ...       -- the next pending steps, if any
INSERT INTO run_events (run_id, seq, type, payload) VALUES (:run, :last_seq, ...);
COMMIT;
```

- **The checkpoint and the event cannot disagree:** They are in one transaction. The client never sees progress that a crash can undo, and no saved step lacks its event.
- **Order is safe:** The update locks the run row until the commit. Event 42 therefore always becomes visible before event 43. A global auto-increment ID does not promise this. A reader could see 43 first, move past 42 and lose it.
- **One attempt wins:** The epoch stops an old worker, and the attempt number stops a late reply inside the same worker. A timed-out call can answer after its retry has started, and that answer is dropped.
- **Parallel searches join safely:** The commit that finishes the last search of a group also inserts the next LLM step. The lock on the run row puts these commits in order, so exactly one of them is last.
- **No outside call happens inside the transaction:** An LLM call may take a minute, and a lock must not wait for it.

**2. Crash recovery:**

```sql
WITH due AS MATERIALIZED (
  SELECT id FROM runs
   WHERE state IN ('queued','running','waiting') AND runnable_at <= now()
   ORDER BY runnable_at LIMIT 10 FOR UPDATE SKIP LOCKED)
UPDATE runs r
   SET state = 'running', lease_owner = :me,
       lease_epoch = lease_epoch + 1, runnable_at = now() + interval '30 seconds',
       claims_without_progress = claims_without_progress + 1
  FROM due
 WHERE r.id = due.id
RETURNING r.*;
```

- **Claim query:** `MATERIALIZED` makes the inner query run once. With a plain `IN (SELECT ... LIMIT 10)`, PostgreSQL may run the inner query again and claim more than 10 runs.
- **Lease:** The worker pushes `runnable_at` forward every 10 seconds, and each update checks the epoch. A dead worker stops doing this, so its runs become claimable within 30 seconds. Workers poll every 2 seconds, which keeps recovery inside the 60-second target.
- **Fencing:** A frozen worker may wake up after its lease is gone. Its epoch is now too low, so its commit changes zero rows. It wasted one call, but it could not damage the run.
- **Hung call:** A heartbeat proves only that the process is alive. Each outside call also has a deadline, and the worker cancels and retries a call that passes it.
- **Poison run:** Some input may crash every worker that touches it. Five claims in a row without a saved step mark the run as failed. A clean release or a planned wait resets this counter.
- **Deploys:** On a shutdown signal, a worker stops claiming and gives its calls 60 seconds to finish. It then sets `runnable_at` to now for the rest. Each run keeps its `agent_version`, and new code must be able to read older steps.

**3. What happens to the call in flight:** A worker can die after the LLM answered and before the commit. Nobody can tell this apart from a call that never happened. The new worker therefore calls again.

- A repeated search only reads, so it is harmless.
- A repeated LLM call costs money and may return different text. This is safe because no saved step used the first text.
- The user may have seen fragments of the first text. Each fragment carries an attempt number, so the client clears the draft when a higher attempt appears.
- I would state the guarantee honestly: a call runs at least once, and its saved result takes effect once.
- A tool with side effects would need more. I would send `run_id:step_no` as the idempotency key. If the tool has no such key, I would check its state first or ask the user.

**4. SSE reconnect, end to end:** This part may take most of the round.

The gateway does this for each connection:

```text
check that the user owns the run
cursor = Last-Event-ID header if present, else ?after, else 0
if the run is over and cursor is at its last event: answer 204
if cursor is older than the kept events: send "resync" and close
subscribe to hints for this run
loop:
    rows = events with seq > cursor, in order, at most 500
    send each row, and set cursor = its seq
    if a final event was sent: close
    if a full page came back: read the next page at once
    wait for a hint, or for 5 seconds
```

- **Subscribe first, read second:** An event that commits between the two steps still produces a hint. The opposite order would leave a gap.
- **The hint is not the data:** The database is the only source of saved events. A lost hint costs up to 5 seconds of delay and never costs an event. This also avoids merging a live feed with a replay.
- **Header before query:** The browser's `EventSource` reconnects to the original URL, so `?after` is stale by then. The header holds the newer number, so the header wins.
- **Client rule:** Ignore an event with `seq <= last_applied`. Apply it when `seq = last_applied + 1`. Any larger number means a gap, so load the snapshot.
- **Fresh tab:** It has no cursor. It calls `GET /runs/{id}`, draws the snapshot, and opens the stream after the snapshot's `last_seq`. The snapshot reads the run and its steps from one consistent database view, so no event falls between the two calls.
- **Silent death:** A phone that changes networks may never see the connection close. The gateway sends a comment line every 15 seconds. `EventSource` hides these comments from the page, so I read the stream with `fetch` and reconnect after 40 silent seconds.
- **Backoff:** The client waits 1, 2, 4 and up to 30 seconds, with random variation. It tries at once when the browser reports that it is online again.
- **The end:** The client closes the stream after a final event. A plain `EventSource` would otherwise reconnect forever. The server answers `204` when the run is over and nothing is left to send, because that status tells `EventSource` to stop.
- **Proxies:** Response buffering must be off, and idle timeouts must be longer than 15 seconds. HTTP/2 avoids the limit of about six connections per site in HTTP/1.1.
- **Slow reader:** Each connection has a small send buffer. When it fills, the gateway closes the connection, and the client resumes later.

**Live text:** The worker sends fragments to Redis with a step, an attempt and an offset. Redis also keeps the current draft for a few minutes. A reconnecting client gets the draft and then new fragments. If Redis loses them, the client waits for the saved text in the snapshot.

**5. Transactional outbox:** It solves the double-write problem. A service must change its database and also send a message, but no transaction covers both.

| Order without an outbox | Crash between the two | Result |
|---|---|---|
| Commit the run, then send to the queue | The message is never sent | The run stays queued forever |
| Send to the queue, then commit the run | The run does not exist | A worker gets a message for nothing |

**When I use it:** I use it when a database commit must cause a message in another system, and losing that message is a bug. The finish email is my example.

**When I skip it:**

- **Starting runs:** Workers claim from the `runs` table. The job record is the queue entry, so the two cannot disagree. At about 7 starts per second at peak, the table is fast enough.
- **Progress hints:** A lost hint is repaired by the 5-second read, so an outbox adds cost for no gain.
- **Saved events:** They live in the same database as the checkpoint, so one transaction is enough.

If the team requires a broker for starting runs, I add an outbox row with topic `run.ready` to the create transaction. The message holds only the run ID. The worker still claims the run in the database, so a repeated message finds nothing to claim. The broker removes polling, but expired leases still need a sweep that re-sends them.

**How I design it:**

1. The business transaction inserts the outbox row, with a stable `dedupe_key` such as `r1:finished`.
2. A relay reads unpublished rows with `FOR UPDATE SKIP LOCKED`, sends them, waits for the broker's confirmation, and then sets `published_at`. It holds the row locks while it sends, so each batch is small and each send has a short deadline. No run is locked during that time.
3. The relay may crash after sending and before marking. The message is then sent twice, so delivery is at least once.
4. The consumer keeps `dedupe_key` in a table with a unique constraint and skips a key it already has. It marks a key as done only after the work succeeds, because marking it first could lose the message in a crash. An email provider may still receive a repeat after a crash, so I pass the same key to the provider if it accepts one.
5. Several relays can break the order. If order matters, I assign each run to one relay and publish its rows in turn.
6. Published rows are deleted after a day. I alert on the age of the oldest unpublished row.

A relay that polls is simple and adds up to a second of delay. Change data capture reads the database log, so it has less delay and no polling. It also adds a connector to operate. I would start with polling.

**6. Cancel, wait and budgets:**

- **Cancel:** The API sets `cancel_requested_at`. A queued or waiting run becomes `cancelled` in that same transaction, together with its final event. For a running one, the worker sees the flag at its next heartbeat or commit, aborts its calls and commits `cancelled`. If that worker is dead, the next one does it.
- **Race with completion:** Both changes lock the run row and require a state that is not final. The first commit wins. For a running run, the API returns `202` with the current state, and the final event tells the client which side won.
- **Waiting:** On a `429` or a server error, the worker first retries after a short random delay. A longer outage moves the run to `waiting` with a later `runnable_at`, and the worker slot is freed. A client sees this as "waiting for a provider".
- **Budgets:** Each run has limits on steps, tokens and active time. The counters are in the `runs` row, so a crash does not reset them. Waiting time has its own limit of 24 hours.
- **Fairness:** A user may have three active runs. A shared limiter caps calls to each API and reserves part of the capacity for short `ask` questions.

**7. Context that outgrows the model:** A run of several hours collects more text than fits in one prompt. When the context passes a limit, the agent runs a summary step. That step is saved like any other. The context is then the latest summary plus the later steps, so a new worker rebuilds the same context. Search results are untrusted text. The prompt marks them as data, and they cannot add tools or raise a budget.

**8. One run with saved state at each point:** Each step writes one `started` event and one `done` event here.

| Moment | Saved state | What the client sees |
|---|---|---|
| The user asks | Run `queued`, `last_seq` 1 | A run ID |
| Worker A claims the run | `running`, epoch 1 | "Working" |
| Steps 1 to 6 finish | `last_seq` 13, six steps `done` | Events up to 9, and then the laptop loses its network |
| Step 7 starts | Step 7 `started`, attempt 1, `last_seq` 14 | Nothing, because the client is offline |
| Worker A dies in step 7 | No change, and the lease runs out | Nothing |
| Worker B claims the run | Epoch 2, steps 1 to 6 are reused | Nothing |
| B starts step 7 again | Attempt 2, `last_seq` 15 | Nothing |
| Step 7 finishes | Step 7 `done`, `last_seq` 16 | Nothing |
| Worker A wakes and tries to save | Its epoch is 1, so zero rows change | Nothing |
| The client reconnects with 9 | No change | Events 10 to 16, in order |
| The tab closes, and the run finishes | Answer, `succeeded`, last event and outbox row in one commit | An email with a link |

**Trade-offs:**

| Decision | Benefit | Cost |
|---|---|---|
| PostgreSQL for state, events and claims | One transaction covers all three | Polling, and one database to protect |
| Save after every step | A crash repeats only the calls in flight | About 7 row writes per step |
| Text fragments only in Redis | The database load stays small | A reconnect may miss the typing effect |
| SSE with separate POST calls | Plain HTTP, and resume by event ID is built in | One direction only. I would choose WebSocket if the user steers the agent all the time. |
| Hint plus database read | No merge logic, and no lost events | About 750 small reads per second at 2,500 streams |
| 30-second lease | Fast recovery | A long pause causes a false takeover, and fencing makes that safe |
| Heartbeats update an indexed column | One simple claim query | Extra index and vacuum work. I would move leases to a small separate table if this hurts. |

**Build it or use a workflow engine:** Temporal or a similar engine already gives saved history, retries, timers and failure detection. I would use it if the team already runs one, or if the agent will grow approvals and child tasks. LLM and search calls become activities, and their results are replayed from history. Workflow code must then be deterministic, large results must stay outside the history, and very long runs must continue in a new history. An engine does not replace the event table, the SSE replay or the snapshot. In the interview, I would draw the PostgreSQL version because it shows the mechanism, and then name the engine as an option.

**Failure modes and monitoring:**

| Failure | What the system does | What the user sees |
|---|---|---|
| Worker crash | The lease expires, and another worker continues. About 8,333 / 60 = 140 runs are affected. | A pause under a minute |
| Gateway crash or deploy | Clients reconnect to another gateway with their cursor | A short "reconnecting" note |
| Redis down | Gateways read the database every 5 seconds | Slower progress and no typing effect |
| LLM API down | Runs move to `waiting`, and a circuit breaker stops the retry storm | "Waiting for a provider" |
| Search API down | The agent retries, then goes on and states the gap in its answer | An answer with a clear note |
| Database failover | Workers pause. Calls that cannot be saved are repeated. | A pause |
| Outbox relay stopped | Rows wait safely in the table | A late email, but the run is correct |
| Agent loops without progress | Step and token budgets end the run | The best answer so far, or a clear error |

**One subtle failure:** An asynchronous standby may miss the last commits when it takes over. The client may have applied event 120 while the new primary knows only 118. New events 119 and 120 would then look like duplicates, and the client would drop them. I use a synchronous standby to prevent this. For a forced failover with data loss, I add a generation number to the event ID, and a mismatch makes the client load the snapshot.

**Metrics:**

- **Execution:** Runs by state, the age of the oldest claimable run, lease takeovers, step retries, and time since the last saved step.
- **Progress:** Delay from commit to send, reconnect rate, events replayed per reconnect, and `resync` count.
- **Outbox:** The age of the oldest unpublished row, and duplicate messages skipped.
- **Cost:** Tokens per run, and tokens wasted on repeated calls.
- **Alerts:** Page when the oldest claimable run is older than 60 seconds, when finished runs fall while started runs do not, or when the outbox age passes 5 minutes.
- **Invariant checks:** A regular job looks for runs with a final state and no final event, and for gaps in event numbers. Both counts should be zero.

**How I would test it:** A fake LLM and a fake search API return scripted answers, delays and errors. The test kills the worker before and after every commit and then checks that the run finishes with each step saved once. A second test cuts the stream after every event and checks that the client ends with the same state as an unbroken stream. A third test freezes a worker past its lease and checks that its commit is refused.

**How I would roll it out:** I would first send new agent queries from staff to the new path, and then 1%, 10% and all users. The old `ask` path stays as it is. Old in-memory queries simply finish, so no state needs to move.

**Follow-ups:**

**1. The SSE connection drops in the middle of a query. How does the client recover?** The run does not notice, because the worker never talks to the connection. The client notices the loss from a closed stream or from 40 silent seconds. It reconnects with a random delay and sends the last sequence number it applied. Any gateway can serve it, because the events are in the database. The gateway sends every later event in order and then continues live. The client ignores numbers it already has. If the events are too old, it loads the snapshot and streams from there.

**2. When is an outbox right, and how would you design it?** It is right when one commit must reliably cause a message in a system outside that database. The row goes in with the business change, a relay sends it and marks it, and the consumer removes duplicates. It is unnecessary when both writes fit in one database, or when losing the message is harmless.

**3. How do you replay and remove duplicates?** Each run has its own gapless numbers, given out under the lock on the run row. The server reads everything above the client's number. The client keeps one integer, so duplicate removal needs no set of seen IDs.

**4. What if the job record and the message disagree?** Either a run waits forever or a worker chases a run that does not exist. Claiming from the table removes the second write. With a broker, the outbox closes the gap. If a checkpoint and its event disagree, the client may show work that must be redone, or it may miss work that is done.

**5. How long does each path live?** The request lives for milliseconds, the execution for hours and the stream for as long as one connection lasts. A run may have no streams or five.

**6. Why not keep the stream open to the worker?** The stream would then need the one process that owns the run. A worker crash would break the client, and each reconnect would need routing to the right machine.

**7. Can you promise exactly once?** I can promise it for saved results and for applied events. I cannot promise it for calls to a black box, because a crash can hide whether the call happened.

**8. What changes at 10x?** Peak runs reach about 83,000, and row writes reach about 37,500 per second. I would split the database by user into 8 shards, which gives about 4,700 writes per second each. Workers grow to about 600. The LLM provider's limits would bind first, so admission control and a visible queue matter more than the database.

**What a strong answer shows at each level:**

The report gives no level, so these are coaching targets.

- **Mid level:** The candidate returns a run ID at once, runs the work in a background worker and saves state in a database. The client reconnects with a last event number, and only an explicit call cancels.
- **Senior:** The candidate saves each step with its event in one transaction and uses leases with fencing. The candidate explains the repeated call honestly, orders subscribe before read, and knows when an outbox is not needed.
- **Staff:** The candidate separates the three lifetimes first and derives the design from exact meanings. The answer covers commit order against sequence order, failover that reuses numbers, version changes during long runs, cost of lost work, and the choice between building and adopting an engine.
