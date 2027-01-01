# p152: Design answer

**Short version:** The service checks the batch, creates one row per image and returns at once. A small group of threads per batch then stores the images in parallel. Each change goes to the database first and to the client second, over one WebSocket. When a client connects, it first gets the current state and then the later events, so it never depends on being connected at the right moment. The load is about 1,000 images per second at peak, so a few ordinary servers are enough.

**How to spend the time:** The round had two halves. Use about 5 minutes for questions, 3 for scale, 12 for the design and the status channel, 20 for the code and 5 for follow-ups. Move to the code early, because the report says that the interviewer wanted it finished.

**Clarify:**

| Question | Assumption |
|---|---|
| Does status mean bytes sent, or safely stored? | Safely stored. The browser already reports bytes sent. |
| How many images, and how large? | 1 to 20 per batch, 500 KB on average, 10 MB at most |
| How soon must the user hear about each image? | About 1 second after it is stored |
| May one bad file reject the whole batch? | Yes for an invalid file. A storage failure affects only that image. |
| Can the client send the same request again? | Yes, so each request carries a key |
| In the code, may I use an executor? | No. I create the threads, and the bytes stay in memory. |

**Scale:**

The first five rows use the source's figures. The source rounds 93 up to 100 images per second, and I do the same.

| Quantity | Arithmetic | Result |
|---|---|---|
| Images per day | 2M listings x 4 | 8 million |
| Average rate | 8M / 86,400 s | about 93 per second |
| Peak rate | 100 x 10 | about 1,000 per second |
| Peak incoming data | 1,000 x 500 KB | 500 MB/s, or 4 Gbps |
| New storage | 8M x 500 KB | 4 TB per day, or about 1.5 PB per year before copies |
| Batches at peak | 1,000 / 4 | 250 per second |
| Images being stored at one moment | 1,000 per second x 0.2 s | 200 |
| Open status connections | 250 per second x 30 s | 7,500 |
| Row writes at peak | 1,000 x (1 insert + 2 changes) + 250 sessions | about 3,250 per second |

- **Servers:** Six servers in three zones leave four after a zone fails. Each of the four then handles 250 images per second, which is 125 MB/s or 1 Gbps in and the same out.
- **Connections:** The source expects one server to hold 50,000 to 100,000 connections, so 7,500 are far below the limit.
- **Database:** One Postgres primary with a synchronous replica can usually carry a few thousand small writes per second. I would load test that before I trust it.
- **Conclusion:** Nothing here needs a large distributed system. I say this early, because naming a message bus at this size is a sign of over-design.

**API:**

```text
POST /api/uploads
  Authorization: Bearer <token>
  Idempotency-Key: <random id made by the client>
  Content-Type: multipart/form-data          one part per image

  202 {"session_id": "sess-abc123",
       "image_ids": ["img-001", "img-002", "img-003"],
       "ws_url": "<status address for this session>"}
  400 invalid file or too many images        409 same key, different files
  413 too large                              429 user is over the limit

GET  /api/uploads/{session_id}               current state of every image
POST /api/uploads/{session_id}/images/{image_id}/retry
  202 accepted      409 the image is not FAILED      422 please send the bytes again

Status connection (server to client only)
  {"type": "SNAPSHOT", "version": 4, "images": {...}, "stored": 1, "failed": 1, "complete": false}
  {"type": "IMAGE", "version": 5, "image_id": "img-001", "status": "STORED", "storage_key": "..."}
  {"type": "IMAGE", "version": 6, "image_id": "img-002", "status": "FAILED", "error": "storage_unavailable"}
  {"type": "COMPLETE", "version": 7, "stored": 2, "failed": 1}
```

- `202` means that the service has the bytes and has written the rows. It does not promise that the images are stored.
- One connection carries the events of all images in the batch.
- Every event has a version number, so a client can ignore an old event that arrives late through another path.
- The status address must be checked like any other request. Only the owner of the session may listen.

**Data model:**

```text
upload_session   session_id PK, user_id, idempotency_key, request_hash,
                 total_images, version, created_at
                 UNIQUE (user_id, idempotency_key)
image            image_id PK, session_id FK, position, filename, size_bytes, sha256,
                 status, storage_key, error, attempt, worker_id, updated_at

status:  PENDING -> STORING -> STORED
                       |
                       +-----> FAILED -> PENDING (retry)
```

- The `status` column is the truth. Every message to the client is only a faster way to learn it.
- The storage key uses the image ID that the server made. The user's file name is stored as text and never becomes a path.
- A batch has no failed state of its own. It is complete when every image is `STORED` or `FAILED`.

**Architecture:**

```text
 Browser or phone
   |  (1) POST batch                     ^  (5) SNAPSHOT, IMAGE..., COMPLETE
   v                                     |
 [Load balancer: routes by session id]---+
   |
   v
 [Upload server]
   |  (2) check files, write rows
   |  (3) answer 202
   |  (4) up to 4 threads per batch ----> [Object store: 3 zones]
   |            |
   |            +--> status row first, then the client's connection
   v
 [Postgres primary + replica]           [Sweeper: finds stuck images]
                                        [Later jobs: resize, content check]
```

**Upload flow:**

1. The client sends the batch with a key that it made once for this listing.
2. The server reads the parts and checks the count, the sizes and the first bytes of each file. One bad file returns 400, and nothing is stored.
3. The server writes the session row and the image rows in one transaction. The unique key turns a repeated request into a lookup of the first answer.
4. The server returns 202 and starts the threads. Each thread takes the next image, marks it `STORING`, writes the bytes, and then marks it `STORED` or `FAILED`.
5. After each database change, the thread adds an event to the client's connection.
6. The thread that finishes the last image sends `COMPLETE`.

**Deep dives:**

**1. How does the client learn about progress?**

| Method | Extra delay | Load here | Notes |
|---|---|---|---|
| WebSocket | One trip, about 20 to 100 ms | 7,500 quiet connections | The server sends at once. It needs reconnect logic. |
| Server-sent events | About the same | The same | It is plain HTTP, and the browser reconnects by itself. Data flows only to the client, and that is all we need. |
| Long polling | Close to WebSocket, plus one trip when an event falls between two requests | One held request per client, renewed after each event | It works through strict proxies. |
| Short polling each second | 0.5 s on average, 1 s at worst, plus one trip | A batch that takes 3 s makes 250 x 3 = 750 requests per second | It is the simplest, and most replies say "nothing new". |

I choose WebSocket because the prompt asks for status as soon as possible. I would say openly that all three reported options work at this size when an image takes 1 to 3 seconds. Short polling sits right at the edge of the 1 second target. Server-sent events are a good answer too, because the client never needs to send anything on this channel.

**2. What if the image finishes before the client listens?**

This is the most likely trap in the question. A server that only pushes would lose the early events.

- The handler writes the status first and pushes second.
- On connect, the client gets a `SNAPSHOT` of all images with the counts and a `complete` flag. Live events follow.
- The snapshot and the switch to live events happen under the same lock as each status change. Otherwise a client could see `STORED` and then an older `STORING`.
- The same path serves a dropped connection, a page reload and a second tab.

A short buffer of recent events in Redis can replace the snapshot read. I prefer the database, because it has no expiry to think about.

**3. How does the connection reach the right server?**

The thread and the connection must meet in one process if the thread sends events directly. The load balancer can route by session ID, but there is a gap in that plan. The first request has no session ID yet, so it may land on a server that the hash would not pick.

- **Fix:** The client makes the ID and sends it with both requests, or the server puts its own route name into `ws_url`. I use the second option, because then the client cannot choose a server.
- **Fallback:** A connection can still land elsewhere after a restart. That server sends a snapshot and then reads the session's rows every 500 ms. The user still hears within the 1 second target, and no bus is needed.
- **When to add a bus:** I add Redis Pub/Sub or a similar bus when connection servers and upload servers must scale apart. Millions of idle connections, or a bus that the company already runs, are also good reasons. The events then carry the version number, and the snapshot rule stays the same.

**4. How many threads?**

- One thread per image is fine for 4 images. A limit per batch is still needed, because 20 images in many batches would create thousands of threads.
- I use up to 4 threads per batch. A batch of 20 then takes about 20 / 4 x 0.2 s = 1 s, while a serial loop takes 4 s.
- A server also has a total limit. At 250 images per second it has about 250 x 0.2 = 50 writes in progress, so a limit of 200 leaves room. When the limit is reached, new requests get 503 with a retry time.
- In production I would use a bounded pool, or Java virtual threads with a limit on writes in progress. I say this aloud and then follow the rule of the round.

**5. Retries and partial failure**

| Repeat | Protection |
|---|---|
| The same POST arrives twice | The unique pair of user and key returns the first session |
| The same key comes with other files | The request hash differs, so the service returns 409 |
| The same image is written twice to the object store | The key is the image ID, so the second write replaces equal bytes |
| The user retries a failed image | Only a row in `FAILED` can go back to `PENDING`, through a conditional update |

A failed image does not stop the others. Before I tell the user, the thread itself tries again up to 2 times after short random waits, because most storage errors are brief. The server keeps the bytes of a failed image for 10 minutes, so a retry in that time needs no second upload.

**6. What if the server dies with the bytes in memory?**

Between 202 and `STORED`, the only copy of the bytes is in this server. The source's design has this gap too.

- Each upload server renews a heartbeat row every 5 seconds. A sweeper looks for unfinished images whose server has been silent for 60 seconds, and it marks them `FAILED` with the code `bytes_lost`.
- The age of an image row alone is not a safe test. With a slow store, one image can take 3 tries x 5 s = 15 s. The last images of a batch of 20 may then wait 4 x 15 s = 60 s on a healthy server.
- The retry call then returns 422, and the client sends that one file again. The app keeps the file selected until it sees `STORED`.
- If users find this annoying, the client can upload each image straight to the object store, as in the next section. The bytes then never depend on one server.

**7. A larger scale: uploads that skip our servers**

1. The client asks for a batch and gets one signed address per image. The address allows one key, one size and a few minutes.
2. The client sends the images to the object store in parallel.
3. The store sends an event for each finished object. A worker checks the real size and the first bytes, updates the row and notifies the client.

This removes 4 Gbps and all storage threads from our servers. It costs an extra round trip, a more complex client and a check that happens after the bytes arrive. I would switch when bandwidth becomes the main cost, or when images grow to tens of megabytes. The coding half of the reported round needs the first design, so I keep it as the main one.

**8. Checking files**

- The server reads the first bytes. JPEG starts with `FF D8 FF`, and PNG starts with `89 50 4E 47`. HEIC has the letters `ftyp` at byte 4. The type that the client sends is only a claim.
- A later job decodes the image in a sandbox with a pixel limit, because a small file can expand to a huge picture.
- The job also removes location data. A photo for a listing is often taken at home, so its GPS position would reveal the seller's address.
- Until the content check passes, other users cannot see the image.

**The coding half:**

`upload_handler.py` in this folder is a Python model of the handler, and `test_upload_handler.py` holds 13 tests that pass. One test lets four writes wait for each other, so it fails if the handler is serial. Another runs 60 random schedules and checks that no client ever sees a status move backward.

This is the same logic in Java. I did not compile or run it, because no Java runtime was available.

```java
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

public class ImageUploadHandler {
    enum Status { PENDING, STORING, STORED, FAILED }

    record Upload(String imageId, byte[] bytes) {}

    /** One client connection. send() must only add to a queue that one writer thread empties. */
    interface Client { void send(String json); }

    private static final class Session {            // every field is guarded by the session object
        final Map<String, Status> status = new LinkedHashMap<>();
        int unfinished;
        Client client;
    }

    private final Map<String, byte[]> storage = new ConcurrentHashMap<>();
    private final Map<String, Session> sessions = new ConcurrentHashMap<>();
    private final int threadsPerBatch;

    public ImageUploadHandler(int threadsPerBatch) {
        if (threadsPerBatch < 1) throw new IllegalArgumentException("need at least one thread");
        this.threadsPerBatch = threadsPerBatch;
    }

    /** Starts storing the batch and returns at once. A repeated session id does nothing. */
    public void uploadBatch(String sessionId, List<Upload> uploads) {
        if (uploads.isEmpty()) throw new IllegalArgumentException("empty batch");
        Session s = new Session();
        for (Upload u : uploads) s.status.put(u.imageId(), Status.PENDING);
        s.unfinished = uploads.size();
        if (sessions.putIfAbsent(sessionId, s) != null) return;

        AtomicInteger next = new AtomicInteger();
        int count = Math.min(threadsPerBatch, uploads.size());
        for (int i = 0; i < count; i++) {
            Thread t = new Thread(() -> {
                int k;
                while ((k = next.getAndIncrement()) < uploads.size()) save(s, uploads.get(k));
            }, "upload-" + sessionId + "-" + i);
            t.start();
        }
    }

    private void save(Session s, Upload u) {
        change(s, u.imageId(), Status.STORING, null);
        String error = null;
        try {
            storage.put(u.imageId(), u.bytes());        // the slow call, made without any lock
        } catch (Exception | OutOfMemoryError e) {
            error = "storage_unavailable";
        }
        change(s, u.imageId(), error == null ? Status.STORED : Status.FAILED, error);
    }

    /** Records the status first and then tells the client, under one lock. */
    private void change(Session s, String imageId, Status status, String error) {
        synchronized (s) {
            s.status.put(imageId, status);
            push(s, imageEvent(imageId, status, error));
            if (status == Status.STORED || status == Status.FAILED) {
                s.unfinished--;
                if (s.unfinished == 0) {
                    push(s, completeEvent(s));
                    s.notifyAll();
                }
            }
        }
    }

    /** Sends the current state and then every later event. */
    public void connect(String sessionId, Client client) {
        Session s = find(sessionId);
        synchronized (s) {
            s.client = client;
            s.status.forEach((id, status) -> push(s, imageEvent(id, status, null)));
            if (s.unfinished == 0) push(s, completeEvent(s));
        }
    }

    /** Waits for the whole batch. An interrupt is remembered and restored before the return. */
    public void awaitBatch(String sessionId) {
        Session s = find(sessionId);
        boolean interrupted = false;
        synchronized (s) {
            while (s.unfinished > 0) {
                try {
                    s.wait();
                } catch (InterruptedException e) {
                    interrupted = true;
                }
            }
        }
        if (interrupted) Thread.currentThread().interrupt();
    }

    private void push(Session s, String json) {
        if (s.client == null) return;
        try {
            s.client.send(json);
        } catch (RuntimeException e) {
            s.client = null;                            // a broken client never stops the storage work
        }
    }

    private static String imageEvent(String id, Status status, String error) {
        String tail = error == null ? "" : ",\"error\":\"" + error + "\"";
        return "{\"type\":\"IMAGE\",\"image_id\":\"" + id + "\",\"status\":\"" + status + "\"" + tail + "}";
    }

    private static String completeEvent(Session s) {
        long stored = s.status.values().stream().filter(x -> x == Status.STORED).count();
        return "{\"type\":\"COMPLETE\",\"stored\":" + stored
                + ",\"failed\":" + (s.status.size() - stored) + "}";
    }

    private Session find(String sessionId) {
        return Objects.requireNonNull(sessions.get(sessionId), "unknown session");
    }
}
```

**Points to say while you type:**

- **No lock during the slow call:** The bytes are written outside the lock. Only the status change and the event share it.
- **The lock order of events:** The same lock covers the snapshot in `connect`. Without it, two threads could also call `send` on one socket at the same moment, and many WebSocket libraries do not allow that.
- **A slow client:** `send` only fills a queue. If it wrote to the network under the lock, one slow phone would stop its own batch. A full queue throws, the client is dropped, and it gets a snapshot when it returns.
- **The simplest version:** One thread per image and a `join` loop also solve the base task. An interrupted `join` must continue with the remaining threads, and the method restores the interrupt flag before it returns. If the loop stops early, the workers keep running and the final event is never sent.
- **Joining or not:** A `join` in the request handler holds the request thread for the whole batch. That is fine for a few small images. Here the last worker sends `COMPLETE`, so the handler can return 202 first.
- **Error text:** The event carries a fixed code. The text of an exception may contain quotes that break the JSON, or internal details that users should not see.
- **Memory:** The map grows forever, which the round allows. The Python model drops the bytes of a stored image from its own record and keeps those of a failed image for a retry.
- **What the Java version leaves out:** It has no retry call and no request key, and the Python model has both. It also assumes that threads can start. If the first `t.start()` fails, nobody stores the batch, so production code must mark those images as failed. The Python model does this.
- **Cost:** For n images and p threads, the storage time is about n / p writes. Each event is O(1), except that the final event counts n statuses.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Bytes pass through our servers | Simple client, early checks | 4 Gbps and a loss window before `STORED` | Large files or much higher traffic |
| WebSocket | Lowest delay | Connection care and reconnects | Strict proxies or a very small team |
| Direct send from the thread | No bus to run | The connection must reach the same server | Separate scaling of connections |
| Database as the truth | Safe after any reconnect | About 3,250 row writes per second | I would keep it and shard by user later |
| One bad file rejects the batch | Nothing half-accepted | The user must fix and resend everything | A product that prefers to accept the good files |
| Limited threads per batch | Bounded memory and threads | A batch of 20 takes about 1 s | Virtual threads with a limit on writes |

I would not group status writes to save database work. A client that reconnects during the delay would read an old status, and the event would already be gone.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The object store is slow | Images stay in `STORING` | A timeout of 5 s, two more tries, then `FAILED` |
| The object store is down | Every image fails | Stop accepting batches with 503 after a short time, so users do not upload in vain |
| The database is down | No new batch and no status change | Return 503. Stored objects without a row are removed by a daily cleanup. |
| An upload server dies | Its batches lose their bytes | The sweeper marks them `FAILED`, and the client resends |
| The client connection drops | No live events | Reconnect with a random delay, and start from the snapshot |
| One user sends far too much | Threads and bandwidth run out | A limit such as 20 images per minute for each free user, checked before the body is read |

**Signals to watch:**

- **Status delay:** I track the time from `STORED` in the database to the event on the client at p95, with an alert at 1 second.
- **Storage:** I track write time, failures by code and retries.
- **Capacity:** I track active threads, bytes in memory and 503 replies.
- **Stuck work:** I track the age of the oldest `STORING` row. It should stay near zero.
- **Correctness:** A daily job compares rows in `STORED` with the objects that exist. A missing object raises an urgent alert.

**Follow-ups:**

1. **The channel is not open yet:** The status is already in the database, and the snapshot on connect contains it.
2. **Why WebSocket?** It has the lowest delay and no empty requests. Polling each second is acceptable for small images on a good network, and long polling sits between them.
3. **The same request arrives twice:** The key finds the first session and returns the same answer.
4. **Three succeed and two fail:** The user sees five separate results and a final count of 3 and 2. A retry button sends only the two failed images.
5. **Many threads, one connection:** Two sends can mix or fail, so one lock or one queue with a single writer puts them in order.
6. **The waiting thread is interrupted:** It keeps waiting, because the workers own the result. It then restores the flag so that its caller can react.
7. **How many threads?** Up to 4 per batch and 200 per server. The numbers come from the storage time and the peak rate.
8. **Dozens of large images:** The handler must not wait. Accept the batch, let the last worker finish it, or send the client straight to the object store.
9. **Is it really an image?** Check the first bytes, and decode it later in a sandbox.
10. **When is a bus needed?** It is needed when connections and uploads live on different servers as a rule. At this size, direct sending plus the 500 ms fallback is enough.
11. **The server crashes after 202:** The user sees those images fail after about a minute and sends them again. Direct upload to the store removes this window.
12. **The wrong server gets the connection:** It sends a snapshot and then reads the rows every 500 ms.
13. **One heavy user:** A limit per user at the gateway stops the request before the body is read.

**What a strong answer shows at each level:**

The report names no level, so these bars are this bank's own judgment.

- **ICT3:** The candidate stores images in parallel, sends one event per image, handles one failed image and writes working code with threads.
- **ICT4:** The candidate finds the early-finish race alone, writes the status before the event, protects the shared connection and limits the threads. The comparison of the three channels has numbers.
- **ICT5:** The candidate also notices that the first request has no session ID to route by, and that bytes can be lost after 202. A lock held during a network write is named as a risk. The candidate says what not to build at 1,000 images per second.

**Mistakes to avoid:**

- Do not store the images one after another in a single background thread.
- Do not open one connection per image.
- Do not mark the whole batch as failed when one image fails.
- Do not start with Kafka.
- Do not trust the file name or the declared type.
