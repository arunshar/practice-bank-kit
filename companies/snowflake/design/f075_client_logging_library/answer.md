# f075 answer: Cross-platform logging library

**Short answer:** A log call copies a small event into a bounded memory buffer and returns. A background task seals batches, writes them to a bounded disk queue, and uploads them. Batching raises the send rate, but only up to the limit of the network. Past that limit the library must admit fewer events, so it samples, merges repeats and drops the least important events first. It never blocks the app, and it reports every loss that it knows about.

**Clarify:**

I would ask these questions first, and I would use the stated default if the interviewer has no preference.

| Question | Default |
|---|---|
| Are these diagnostic logs, or billing and audit records? | They are diagnostic logs, so some loss is acceptable. Billing records need a different path. |
| Which matters more under pressure, the app or the logs? | The app always wins. |
| Must events survive a crash or an offline period? | Errors should survive. Other events are best effort. |
| How fresh must the data be? | Errors arrive within one minute and other events within five minutes, when online. |
| Which platforms are in scope? | Browsers, iOS and Android are in scope. |
| Who owns the backend? | We own the ingestion API. Search and dashboards are only sketched. |

**Scale:**

All inputs are assumptions from question.md.

- **Events:** 50 million devices x 300 events = 15 billion events per day. That is about 174,000 per second on average and 521,000 per second at a 3x peak.
- **Raw bytes:** 15 billion x 500 bytes = 7.5 TB per day. The peak is about 260 MB per second.
- **Compressed bytes:** I assume 4x compression, so an event takes about 125 bytes on the wire. This gives 1.9 TB per day and 65 MB per second at peak.
- **Rate on one device:** 300 events in 1,800 seconds is one event every 6 seconds.
- **Batch size in normal use:** A 60-second timer collects about 10 events. A 10-second timer would collect fewer than 2, so it would save very little. At low volume the timer decides the batch size.
- **Requests at peak:** 521,000 / 10 is about 52,000 per second, compared with 521,000 without batching.
- **Disk:** 5 MB holds about 40,000 compressed events. At 300 per day that is more than 130 days, so the 7-day age limit applies first in normal use. The size limit matters only in a storm.
- **CPU:** At 50 microseconds per call, 300 calls cost 15 ms per day. A storm of 1,000 calls per second would cost 50 ms per second, which is 5% of the main thread. The cheap rejection must therefore happen at the start of the call.

**Backpressure arithmetic:** A bug logs 1,000 events per second, which is 500 KB per second of raw data. One upload runs at a time, and the round trip is 200 ms. This calculation assumes that no limit per event name is active yet. The send rate is the batch size divided by the round trip plus the transfer time.

| Raw batch | Uplink | Time per batch | Events sent per second | Keeps up with 1,000? |
|---|---|---|---|---|
| 64 KB (128 events) | 10 Mbps | 213 ms | 602 | No |
| 256 KB (512 events) | 10 Mbps | 251 ms | 2,038 | Yes |
| 64 KB (128 events) | 1 Mbps | 328 ms | 390 | No |
| 256 KB (512 events) | 1 Mbps | 712 ms | 719 | No |

This table is the center of the answer. A bigger batch spreads the round trip over more events, so it helps on the fast link. On the slow link the wire itself carries at most 1,000 events per second. No batch size can beat that limit, so the library must reduce its input. A buffer only delays the problem. In the first row, the backlog grows by about 400 events per second. The background task moves events from memory to disk, so the backlog collects in the disk queue. The 5 MB queue on mobile holds about 40,000 compressed events, so it is full in about 100 seconds if the library drops nothing.

**API:**

The client API looks the same on each platform.

```text
Logger.init(config)            // app_id, write_key, consent, limits, sinks
log.debug|info|warn|error(name, attrs?)
log.child(context)             // adds fields such as screen or feature
log.setUser(opaque_id | null)
log.setConsent(granted | denied)
log.flush(timeout_ms)          // asynchronous and best effort
log.addSink(sink, options)
```

- `log.info` returns nothing and never throws. It copies its fields at call time, because the caller may change the object later.
- `name` is a stable string such as `checkout.submit_failed`. Values go in `attrs`, so the library can group, sample and limit by name.
- `attrs` holds flat scalar values. One event is limited to 8 KB, and longer strings are cut and marked.
- `debug` also accepts a function for costly fields. The library calls it only when that level is on.

The ingestion API is a single batch endpoint.

```text
POST /v1/logs:batch
{ batch_id, schema_version, sent_at, write_key,
  resource: { app_id, app_version, platform, os_version, install_id },
  events: [...], drop_report: [...] }
```

| Response | Client action |
|---|---|
| 200 with a list of rejected event IDs | Delete the batch and count the rejected events. |
| 400 | Delete the batch and count it, because a retry cannot succeed. |
| 401 or 403 | Pause uploads, refresh the configuration, and keep the disk limits. |
| 413 | Split the batch in half and send both parts. Event IDs stay the same. |
| 429 or 503 with `Retry-After` | Wait at least that long and raise the pressure level. |
| Timeout or other 5xx | Retry later with growing random delays. |

The server sends 200 only after the batch is stored in the durable log. A write key inside a client is public. It identifies the app and carries a quota, but it does not prove who sent the data.

`GET /v1/logs/config` returns the minimum level, sample rates, blocked event names, batch limits and a full stop switch. The client caches the last valid copy and ships with safe defaults.

**Data model:**

```text
Event
  install_id, session_id, seq     -- together these form the event ID
  level, name, attrs
  client_ts, monotonic_ms
  sample_rate                     -- 0.1 means one event in ten was kept
  repeat_count                    -- 1 by default, higher when repeats were merged

DropReport
  session_id, level, name, reason, count, first_ts, last_ts

Client disk queue
  batch_id, priority, created_at, attempts, compressed bytes

Warehouse table log_events
  event_date, app_id, received_at, event_ts, event ID fields,
  level, name, platform, app_version, attrs (semi-structured)
```

- `install_id` is random and can be reset. It is not a hardware ID.
- `seq` grows by one inside a session. A gap on the server shows a possible loss, and the drop report explains the losses that the client knows about.
- `sample_rate` lets a query correct its counts. Each kept row counts as `repeat_count / sample_rate`.
- Device clocks can be wrong. The server estimates the event time as `received_at - (sent_at - client_ts)`. This works when the clock did not change between the two readings, and `monotonic_ms` helps to detect a change within one boot.

**Architecture:**

```text
 CLIENT
 app threads
    | log(): level check, limit per name, copy, append   (no I/O)
    v
 +---------------------+  seal   +-------------------+  peek  +----------+
 | memory buffer, 1 MB |-------->| disk queue, 5 MB  |------->| uploader |
 | one queue per level | encode, | errors first      | delete | one      |
 +---------------------+ gzip    +-------------------+ on 200 | in flight|
    ^                                                         +----+-----+
    |      pressure level 0 to 3 (queue sizes, 429, latency)       |
    +--------------------------------------------------------------+
                                                                   | HTTPS
 BACKEND                                                           v
 config service <---- CDN ---- clients        gateway (quota, size, schema)
                                                                   |
                                                    durable partitioned log
                                                       |              |
                                              stream processor   raw archive
                                            (dedup, redact, time)
                                                |             |
                                         search, 3 days   warehouse, 90 days
```

1. The app thread runs only the cheap part. It checks the level, applies the limit for that name, copies the event and appends it.
2. A background task seals a batch at 64 KB or 60 seconds, whichever comes first. An error lowers the wait to 2 seconds, so that a group of errors still shares one request.
3. The task encodes and compresses the batch, and then it writes the batch to disk.
4. The uploader reads the disk queue. It deletes a batch only after a final response.
5. The gateway writes to a log partitioned by a hash of `install_id`. At 65 MB per second and 5 MB per second per partition, 13 partitions carry the peak. I would start with 64 to leave room for recovery and growth.
6. The stream processor removes duplicates, checks sensitive fields again, fixes times and writes to both stores.

At Snowflake, the warehouse is the natural home for this data. Snowpipe Streaming can load the rows, and the `attrs` field can be a `VARIANT` column. I would cluster the table by date and app, because most queries filter on both.

**Platform differences:**

| Concern | Web | iOS and Android |
|---|---|---|
| Background work | A Web Worker encodes and sends. The main thread collects small groups before it posts them, because copying a message to a worker also costs main-thread time. | A serial low-priority queue does the work. |
| Disk queue | IndexedDB holds the batches. | An append-only file or SQLite holds the batches. |
| Many writers | Each tab has its own `session_id`. The Web Locks API picks one tab to upload. | One process owns the queue. Extensions use their own files. |
| End of life | On `visibilitychange` to hidden, send a small final batch with `sendBeacon` or a `fetch` with `keepalive`. | On background, save to disk first. Use a background `URLSession` or WorkManager for the upload. |
| Crash | Unsaved memory is lost. | A crash handler writes a tiny record that was allocated in advance. The next launch sends it. |

`sendBeacon` and `keepalive` requests have a limit of about 64 KB for data in flight. A true result from `sendBeacon` means that the browser accepted the request, and it does not mean that the server stored it. I would keep the disk copy and let the server remove the duplicate.

I would share the wire schema, the policy rules and a set of test cases across platforms. Each platform gets its own thin implementation, because storage and lifecycle are the hard parts and they differ. One shared native core would reduce drift, but it adds binary size and does not remove the platform code.

**Deep dives:**

### 1. Backpressure against batching

These two tools solve different problems. Batching lowers the cost per event. Backpressure limits the number of events. A server can push back by slowing its caller, but this caller is a user interface, so slowing it is not allowed. The only choices left are to store, to reduce or to drop.

The library computes one pressure level from the memory use, the disk use and the upload results.

| Level | Enter when | Batch policy | Admission policy |
|---|---|---|---|
| 0 | Both queues are under 50% | 64 KB or 60 seconds | Keep all enabled events. |
| 1 | A queue passes 50% | Grow to 256 KB | Stop debug events. |
| 2 | A queue passes 80%, or the server sends 429 | 256 KB, and respect `Retry-After` | Keep 10% of info events. Merge repeated warnings. |
| 3 | A queue is full | 256 KB | Keep errors only. Drop the oldest low-priority events to make room. |

- The level goes down only when use falls 20 points below the entry point and stays there for 30 seconds. This stops fast switching between levels.
- The batch grows only while uploads succeed. After a timeout, the size is cut in half, because a large batch on a weak link may never finish.
- A larger batch has costs. It delays the data, uses more memory, and puts more events at risk in one failed request.
- A second upload in parallel can hide the round-trip time on a fast link. I keep one by default, because the app's own requests should not compete with logs.

**Limit per event name:** Each name has a token bucket, for example 20 events per second with a burst of 50. The log storm from the example is rejected at the start of the call, before the copy and the lock. The library then writes one summary event with the count. This protects other events from one bad loop, which a single global limit would not do. The table of names is also bounded, and extra names share one bucket.

### 2. The lock on the hot path

Many threads may log on mobile. The critical section only moves references and updates counters. Encoding, compression, disk and network work all happen outside the lock.

```text
log(level, name, attrs):
    if level < min_level: return                 # atomic read
    if not bucket(name).try_take():              # small striped lock
        count_drop(level, name, "rate")          # atomic counters
        return
    event = copy_and_limit(level, name, attrs)   # at most 8 KB
    wake = false

    lock.acquire()
    try:
        while bytes_used + event.size > CAP:
            victim = lowest_nonempty_level()
            if victim is none or victim > level:
                count_drop(level, name, "full")
                return                           # finally releases the lock
            old = queue[victim].pop_oldest()
            bytes_used -= old.size
            count_drop(old.level, old.name, "evicted")
        event.seq = next_seq++
        queue[level].append(event)
        bytes_used += event.size
        if bytes_used >= batch_target and not wake_pending:
            wake_pending = true
            wake = true
    finally:
        lock.release()
    if wake: signal(flusher)                     # one wake-up per batch

flusher:
    loop:
        wait(signal or timer)
        repeat:
            lock.acquire()
            try:
                events = take_up_to(batch_target)   # highest level first
                bytes_used -= size(events)
                wake_pending = false
                more = bytes_used >= batch_target
            finally:
                lock.release()
            if events is not empty:
                disk.append(compress(encode(events)))   # no lock held
        until not more
```

- `signal` must be sticky, like an event flag or a semaphore. If it could be lost while the flusher is busy, `wake_pending` would stay true and nothing would be sealed until the timer fires.
- The loop ends because each pass removes one event. The cap is far larger than the 8 KB event limit.
- `seq` is assigned under the lock, so it matches the order in the buffer. An evicted event leaves a gap, and the drop count explains it.
- If this lock shows up in profiles, I would give each thread a small buffer and merge the buffers in the flusher. The cost is more memory and a weaker order between threads. I would measure first, because client apps rarely have many threads that log at once.
- JavaScript runs the page on one thread, so the web version needs no lock. Its concern is long tasks. It seals batches in small steps.

### 3. Delivery and duplicates

A response can be lost after the server stores a batch, so the client must send again. The result is at-least-once delivery from the disk queue. The server makes repeated delivery harmless.

- The event ID is `(install_id, session_id, seq)`. It does not depend on the batch, so a split batch is still safe.
- The stream processor remembers which `seq` ranges it has seen in each session. Ranges are small because the numbers are nearly continuous. With 50 million devices, 3 sessions each and 40 bytes per range, one day takes about 6 GB. A 16-byte key for each of 15 billion events would take 240 GB.
- The live state covers one day. Later copies can arrive for up to 7 days, so a scheduled warehouse job keeps one row per event ID over the last 8 days of arrivals.
- Events that are still in memory when the process dies are lost. An error event triggers an early write to disk to shorten this window.

### 4. Retry and recovery after an outage

- The delay is random between zero and a limit. The limit doubles from 1 second to 5 minutes, and `Retry-After` sets the minimum.
- After several failures the uploader stops. One small test request decides when it may start again.
- During a one-hour outage, a device in constant use creates about 600 events, or 75 KB compressed. The disk queue holds this easily.
- Clients must not all send their backlog at once when the service returns. The gateway admits a limited rate and answers 429 with random `Retry-After` values.
- If the backend has twice the peak capacity, a one-hour outage at peak takes about one more hour to clear. New traffic uses half of the capacity, and the backlog uses the other half.
- The client sends errors first. Old debug events expire.

### 5. Pluggable sinks

A sink is a destination with a small interface. Each sink gets its own queue, level filter, worker and drop count, so a slow or broken sink cannot hurt the app or another sink. This sketch suits the phone-screen version.

```python
import collections, threading

class SinkRunner:
    """Gives one sink its own bounded queue and its own worker thread."""

    def __init__(self, sink, min_level=0, max_events=1000, batch=50, interval=1.0):
        self.sink, self.min_level = sink, min_level
        self.max_events, self.batch, self.interval = max_events, batch, interval
        self.queue, self.dropped, self.failed = collections.deque(), 0, 0
        self.closed = False
        self.cond = threading.Condition()
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()

    def offer(self, event):                  # The caller runs this, so it never waits for I/O.
        if event["level"] < self.min_level:
            return
        with self.cond:
            if self.closed:
                self.dropped += 1
                return
            if len(self.queue) >= self.max_events:
                self.queue.popleft()         # Drop the oldest event and count it.
                self.dropped += 1
            self.queue.append(event)
            if len(self.queue) >= self.batch:
                self.cond.notify()

    def _run(self):
        while True:
            with self.cond:
                self.cond.wait_for(
                    lambda: self.closed or len(self.queue) >= self.batch, self.interval)
                n = min(self.batch, len(self.queue))
                events = [self.queue.popleft() for _ in range(n)]
                done = self.closed and not events
            if done:
                return
            if events:
                try:
                    self.sink.write(events)  # The lock is not held during I/O.
                except Exception:
                    self.failed += len(events)   # A broken sink never reaches the app.

    def close(self, timeout=2.0):
        with self.cond:
            self.closed = True
            self.cond.notify()
        self.worker.join(timeout)

class Logger:
    def __init__(self, runners):
        self.runners = tuple(runners)

    def log(self, level, name, /, **attrs):  # "/" lets attrs contain a key called "name".
        event = {"level": level, "name": name, "attrs": dict(attrs)}
        for runner in self.runners:
            runner.offer(event)
```

- A call costs O(S) for S sinks. Each queue is bounded, so memory is also bounded.
- Every sink gets the same event object, so sinks must treat it as read-only.
- `close` waits for a limited time. Events that remain after the timeout may be lost, and this is safer than an app that hangs at exit.
- The remote sink replaces this simple queue with the disk queue and uploader described above. The console sink stays simple.
- The sketch logs no failure through the logger itself, because that could create an endless loop.

### 6. Privacy and security

- The library does nothing before it knows the consent state. When consent is withdrawn, it clears the memory and the disk queue.
- Known sensitive keys such as tokens and passwords are removed on the device. The server checks again, because old app versions stay in use for years.
- User identity is attached when the event is created. A later logout cannot assign old events to the next user.
- Data is encrypted in transit. The disk queue lives in the app's private storage and uses the platform's file protection.
- Client data is untrusted. The gateway checks size, schema and quota, and any viewer must escape log text before it shows it.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Drop under pressure, never block | The app stays smooth | Some logs are missing | Audit records need a confirmed write in a separate path. |
| 60-second timer | Few requests and less radio use | Data is less fresh | Use a shorter timer during a live debugging session. |
| Disk queue | Events survive offline periods and restarts | It adds disk writes and privacy work | A short-lived web page can use memory and a beacon only. |
| At least once with event IDs | Retries are simple and safe | The server stores dedup state | Best-effort delivery is enough for debug events. |
| Evict oldest events first | The newest context is kept | The start of a problem may be lost | Keep the first few events per name when the root cause appears first. |
| One implementation per platform | It fits each lifecycle | The versions can drift apart | Use a shared core if the shared tests keep failing. |
| JSON with gzip | It is easy to debug and every platform has it | It uses more CPU and bytes than a binary format | Move to Protocol Buffers if bytes or CPU become the limit. |

I would also compare this design with OpenTelemetry before building it. Its log data model and exporter interface cover part of the job. The mobile disk queue, the lifecycle rules and the pressure policy would still need work.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A loop logs without stopping | It could fill the queue | The limit per name stops it and one summary event reports it. |
| The network is slow or absent | The disk queue grows | Pressure rises, low levels are dropped, and errors are kept. |
| The backend is overloaded | It answers 429 | Clients wait, sample more and send in random order over time. |
| The disk is full or not writable | Batches cannot be saved | The library uses memory only and reports the state. |
| One bad batch always fails | It could block the queue | A 400 deletes it. A batch that fails 10 times while others succeed is dropped and counted. |
| A bad config is published | It could turn off all logs | Configs are validated, released in stages and easy to roll back. |
| The library itself has a bug | It could crash every app | Every entry point catches its own errors. A remote switch turns the library off. |

**Client health metrics:** I would track p50 and p99 time per log call, queue use, events dropped by reason, upload success, bytes sent and time spent at each pressure level. These numbers travel as fields on a normal batch. They must not go through the logging call.

**Backend metrics:** I would track accepted events, 429 rate, delay from arrival to search, duplicate rate, sequence gaps that no drop report explains, and events by app version. A sudden fall in volume from one version needs an alert, because a broken logger is silent.

**Proof of no slowdown:** I would run a benchmark on a slow phone and a slow laptop for each release. Then I would release the library to 1% of users with a control group that has it turned off. I would compare startup time, slow frames, long tasks, crash rate, battery use and data use before a wider release.

**Follow-ups:**

1. **Volume grows by 100 times on one device:** The normal rate becomes about 17 events per second, or 8 KB per second raw. The size limit now seals a batch about every 8 seconds, and any normal link keeps up. If all devices grow this way, the backend would receive 52 million events per second at peak. The server must then lower the sample rates through the config, because each client looks healthy on its own.
2. **The backend is down for an hour:** Clients store events, wait with random delays, and send errors first after recovery. The gateway controls the rate of return.
3. **Many threads log at once:** One short lock protects the queues. No I/O happens under it, and one wake-up is sent per batch.
4. **The tab closes or the app is killed:** Batches on disk survive. The last events in memory may be lost, although the hidden-page event and the background event let us save most of them.
5. **A response is lost:** The client sends the same event IDs again, and the server ignores the copies.
6. **Proof of performance:** Use the device benchmark, the staged release and the control group described above.
7. **A noisy event must stop today:** Add its name to the blocked list in the remote config. Clients read the config at startup and with upload responses, so offline devices apply it later. The gateway can drop the name at once.
8. **Consent is withdrawn:** The client clears its queues and stops. The backend deletes stored rows by `install_id` or user ID through a tracked job.
9. **A developer needs full logs from one user:** Turn on a short debug window for that `install_id`, with an end time and an access record. A small ring of recent debug events can also be attached to an error.
10. **Errors should not be sampled, but there is an error storm:** Keep the first events for each name and stack, and then merge the repeats into a count. This keeps the evidence and limits the volume.

**What a strong answer shows at each level:**

- **Mid level:** The candidate designs an asynchronous buffer, a size and time trigger, retries with random delays, and a disk queue. The buffer has a limit, and the candidate says what happens when it is full.
- **Senior:** The candidate shows with numbers why batching stops helping. The design has priorities, limits per event name, a clear lock boundary, event IDs, and correct web and mobile lifecycle handling. It also reports its own losses.
- **Staff:** The candidate treats many client versions as one large system. The answer covers remote control, recovery after an outage, quotas for each app, privacy, staged releases, a control group, and the choice between building and adopting OpenTelemetry.

**60-minute plan:** Spend 6 minutes on questions, 6 on scale, 8 on the API and data model, 10 on the architecture, 20 on backpressure and the lock, and 10 on failures and follow-ups.
