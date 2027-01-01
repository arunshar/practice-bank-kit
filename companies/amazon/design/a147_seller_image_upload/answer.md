# a147: Seller product image upload, answer

**Short version:** The API issues an upload session, and the client sends bytes straight to object storage. A completion call records the state change and queues the work. Workers check the file, moderate it and write resized copies to a separate bucket. Shoppers read only those copies, through a CDN with versioned addresses.

All volumes below are my assumptions from `question.md`. The source gives none.

## **Clarify:**

I would ask these questions first and state a default for each one.

1. How large can a file be, and which formats do we accept? I assume 100 MB and JPEG, PNG, WebP or HEIC.
2. How many images arrive and how many are read each day? I assume 50 million uploads and 20 billion reads.
3. Must moderation finish before shoppers see an image? I assume yes, because a bad image in public is worse than a short delay.
4. How soon must an image go live? I assume 30 seconds at the 95th percentile when no person is involved.
5. Who may edit a product's images? I assume the catalog service answers this question.
6. Do sellers import in bulk? I assume yes, and I keep bulk work apart from interactive uploads.

The two paths have different needs. The shopper path needs low latency and 99.99% availability. The seller path needs durability and clear status, and it can tolerate seconds of delay.

## **Scale:**

**Uploads:**

- The average rate is 50,000,000 / 86,400, which is about 579 images per second. The peak is five times that, or about 2,900 per second.
- Average incoming data is 579 x 4 MB, or about 2.3 GB/s. The peak is 11.6 GB/s, or about 93 Gbps. This traffic should not pass through API servers.

**Storage:**

- Originals add 50M x 4 MB = 200 TB per day.
- I assume a resized copy averages 100 KB. Fifteen copies take 1.5 MB, so copies add 75 TB per day.
- The total is 275 TB per day, or about 100 PB per year before replication. Old originals should move to colder storage.
- A metadata record of 3 KB gives 150 GB per day. Ten billion records take about 30 TB.

**Reads:**

- The average rate is 20B / 86,400, which is about 231,000 per second. The peak is about 1.16 million per second.
- At 50 KB per response, the peak is about 58 GB/s, or 463 Gbps.
- If the CDN edge serves 95%, about 58,000 requests per second miss at peak. If a shared regional cache serves 80% of those, about 11,600 per second reach storage.

**Processing:**

- I assume JPEG and WebP copies cost 1.5 core-seconds per image, and AVIF copies cost 2.5 more. I would measure both.
- If everything runs at peak, we need 2,900 x 4.0 / 0.6 = about 19,300 cores at 60% use.
- AVIF can wait. The urgent work then needs 2,900 x 1.5 / 0.6 = 7,250 cores. AVIF at the average rate needs 579 x 2.5 / 0.6 = about 2,400 cores. The total is about 9,650 cores, which is half.

**Human review:**

- If 1% of images need a person for 30 seconds each, that is 500,000 x 30 s = about 4,170 hours per day. At six working hours per person, we need about 700 reviewers.
- At 0.1%, we need about 70 reviewers. The review rate is therefore a main cost of this system.

## **API:**

| Call | Purpose |
|---|---|
| `POST /products/{productId}/images/upload-sessions` | Creates the image record and returns upload addresses |
| `POST /images/{imageId}/part-urls` | Returns new addresses for named parts after the old ones expire |
| `GET /images/{imageId}/upload-session` | Lists the parts already received, so a client can resume |
| `POST /images/{imageId}/complete` | Finishes the upload and queues processing |
| `GET /images/{imageId}` | Gives the seller the status and any rejection reason |
| `GET /products/{productId}/images` | Gives shoppers the ready images, in order |
| `PUT /products/{productId}/images/order` | Sets the order and the main image, with an expected gallery version |
| `DELETE /images/{imageId}` | Hides the image now and removes its files later |

A session request and response look like this:

```text
POST /products/p9/images/upload-sessions
Idempotency-Key: 6f1c...
{ "fileName": "front.jpg", "sizeBytes": 100000000,
  "contentType": "image/jpeg", "role": "MAIN", "replaces": "i3" }

201 Created
{ "imageId": "i7", "status": "UPLOADING", "mode": "multipart",
  "partSize": 8000000, "partCount": 13,
  "parts": [ { "number": 1, "url": "..." } ],
  "urlExpiresAt": "+15 min", "sessionExpiresAt": "+24 h" }
```

**Upload flow:**

1. The API authenticates the seller and asks the catalog service whether the seller may edit `p9`.
2. The API checks the declared size, the type and the seller's rate limit. It then writes an `UPLOADING` record.
3. The client sends the bytes directly to storage. A file up to 8 MB uses one request. A larger file uses 8 MB parts, so 100 MB needs 13 parts.
4. The client calls `complete` with the part numbers and checksums.
5. The API answers `202 Accepted`, and the client polls for the status. Integrators with many images can receive an event instead.

**Errors:** The API returns 403 for a product that the seller cannot edit, 409 for a reused key with a different body, 413 for a file that is too large and 429 when the seller is over the limit.

## **Data model:**

I would use a partitioned key-value store with conditional writes and small transactions, such as DynamoDB. A sharded relational database would also work.

```text
images            key: imageId
  sellerId, productId, status, stage, rejectReason
  originalKey, originalObjectVersion, sizeBytes, sha256
  uploadId, sessionExpiresAt
  attempt, leaseUntil, variantVersion, variants[{width, format, bytes}]
  moderation{decision, modelVersion, score, reviewer}
  createdAt, updatedAt, deletedAt

product_gallery   key: productId, sort: imageId
  position, role, visible, variantVersion

gallery_head      key: productId
  galleryVersion, imageCount, mainImageId

idempotency       key: sellerId + operation + clientKey
  requestHash, response, expiresAt (24 h)
```

A secondary index on `sellerId` and `createdAt` supports the seller's image list. That index may lag, so status checks read the main table.

**States:**

```text
UPLOADING -> UPLOADED -> PROCESSING -> READY
     |                       |-------> REJECTED
     |                       |-------> FAILED -> PROCESSING (retry)
     '-> FAILED (session expired)
```

Every move is a conditional write on the current state. Human review is a `stage` inside `PROCESSING`, so sellers see one simple list of states. Deletion sets `deletedAt`, and no later step may make a deleted image visible.

**Storage keys:** The original uses `sellerId/productId/imageId/original` in a private bucket. A resized copy uses `{hash prefix}/{imageId}/v{version}/800.webp` in a delivery bucket. The CDN maps the public path to that key, so seller IDs never appear in public. At peak, workers write 2,900 x 10 = 29,000 JPEG and WebP copies per second. The delayed AVIF work adds 579 x 5 = about 2,900, so the total is about 31,900 objects per second. The hash prefix spreads that load.

## **Architecture:**

```text
SELLER PATH
 Seller client --(1) create session--> Image API --> Catalog (ownership)
      |                                   |--------> Metadata DB
      |--(2) send parts--> Originals bucket (private, versioned)
      '--(3) complete----> Image API --> Metadata DB (UPLOADED + outbox row)
                                               |
                                         outbox relay
                                               v
                               Queues: interactive | bulk | AVIF
                                               |
                                               v
                      Workers (sandboxed, no internet access)
                       verify -> scan -> decode -> moderate -> resize
                          |                          |
                          |                          '-> human review queue
                          v
                 Delivery bucket  +  Metadata DB (READY, visible)

SHOPPER PATH
 Product page --> Gallery API --> cache --> Metadata DB
 Browser --> CDN edge --> regional cache --> Delivery bucket (2+ regions)

 Dead-letter queue <-- repeated failures       Sweeper --> stuck records
```

Only the delivery bucket is an origin for the CDN. An unchecked original therefore has no public address, even if a status bug occurs.

## **Deep dives:**

### 1. Large files, retries and resume

- **Direct upload:** Presigned addresses keep 93 Gbps of peak traffic off the API servers. Each address allows one key, one part and a few minutes.
- **Part size:** On a 10 Mbps link, 100 MB takes about 80 seconds. An 8 MB part takes 6.4 seconds, so a drop costs little repeated work.
- **Resume:** The client asks which parts exist and sends the rest. Storage is the source of truth for received parts, because the client's memory may be lost.
- **Retries:** The client retries a part with exponential backoff and jitter. Sending the same part number again replaces that part, so the retry is safe.
- **Integrity:** Each part carries a checksum that storage verifies. A worker then computes the SHA-256 of the whole file.
- **Limits:** The declared size cannot be trusted. We sign the length of each part and check the real size at completion.
- **Cleanup:** A storage lifecycle rule removes unfinished parts after two days. The sweeper marks expired sessions as `FAILED`.

### 2. Completion without a lost event

Suppose the API updates the database and then crashes before it sends the queue message. The image would wait forever.

I write the `UPLOADED` state and an outbox row in one transaction. A relay reads the outbox and sends the message, and it may send it twice. A change stream from the database can play the same role.

Two more cases need care:

- **Storage finished but the database did not:** On the retry, storage may say that the upload ID no longer exists. The API checks whether the object exists with the expected size. If it does, the API continues with the state change.
- **The client never calls complete:** The sweeper looks for sessions whose object already exists and completes them. Other old sessions expire.

### 3. Idempotency at each layer

| Repeat | Protection |
|---|---|
| Session created twice | The idempotency key returns the first `imageId`. A different body gives 409. |
| Part sent twice | The part number is the same, so storage keeps the latest copy. |
| Completion sent twice | The conditional write succeeds once. The second call returns the current state. |
| Message delivered twice | The worker claims the job with a conditional write that raises `attempt`. The write fails while another worker holds a live lease. |
| Slow worker finishes late | Its final write requires its own `attempt` number, so an old attempt is refused. |
| Copies written twice | The key contains the image and version, and a fixed encoder produces an equivalent copy. |

The queue gives at-least-once delivery, and these guards make the visible effect happen once.

### 4. The processing pipeline

The worker follows this order, so cheap checks run before expensive ones:

1. It claims the job and reads the exact object version that was recorded at completion.
2. It checks the size and the first bytes of the file. The file name and the declared type are only hints.
3. It scans for malware.
4. It reads the header and refuses more than 100 megapixels before it decodes. At 4 bytes per pixel, that limit still needs 400 MB of memory.
5. It decodes the image in a sandbox with no network access, because image decoders are a common attack target.
6. It fixes rotation, converts the colors to sRGB and removes metadata. Metadata can contain the GPS position of the seller's home.
7. It runs moderation on a medium-size copy.
8. It writes the JPEG and WebP copies, and it never enlarges a small original.
9. One transaction sets the image to `READY` and sets the gallery row to `visible`.
10. It queues the AVIF work at low priority. The gallery API lists AVIF only after those copies exist.

**Failures:** A timeout or storage error is retried with backoff up to five times and then goes to the dead-letter queue. A corrupt file is permanent, so it goes straight to `FAILED` with a clear message. A policy breach goes to `REJECTED`. A worker extends both the message lease and `leaseUntil` while it is still making progress.

### 5. Moderation

This is one component here, so I would spend only a few minutes on it.

- **Task:** The model gives a score for each policy category, such as nudity, weapons or text overlays. A list of hashes catches known banned images first.
- **Labels:** Reviewer decisions and seller appeals supply the labels. A random sample of approved images also goes to reviewers, because otherwise we never see the misses.
- **Thresholds:** Low scores are approved, high scores are rejected, and the middle goes to people. We choose thresholds per category from the cost of a miss and the review capacity.
- **Baseline:** Hash matching plus an existing image classifier is the baseline that a new model must beat.
- **Metrics:** Offline, I track recall at a fixed precision for each category. Online, I track the appeal reversal rate, confirmed bad images per million views and the review share.
- **Rollout:** A new model runs in shadow mode first. Each decision stores the model version for audit.
- **Failure:** If the model is down, images wait. The system must not approve them by default.

### 6. Global delivery and caching

- **Fixed addresses:** The bytes at `/images/i7/v2/800.webp` never change. A regenerated copy gets `v3`, so an edit needs no cache purge.
- **Format choice:** The page lists AVIF, WebP and JPEG, and the browser picks one. The address names the format, so the CDN does not need a cache key based on request headers.
- **Allowed sizes:** Only the five widths exist. An attacker cannot fill the cache with thousands of odd sizes.
- **Regional cache:** It merges simultaneous misses for the same file, which protects storage when a new product becomes popular.
- **Cache time:** The CDN keeps a file for a year. The browser keeps it for one day and then asks whether it is still valid. This lets a removed picture disappear from browsers within a day.
- **Second origin:** Copies are replicated to another region. If a copy has not arrived there, the CDN tries the home region.
- **Gallery reads:** The gallery response is cached for up to one minute, which matches the consistency assumption.

### 7. Link between images and products

The gallery table lets one read return a whole product. A transaction updates `gallery_head` whenever an image is added, removed or moved. The transaction checks `galleryVersion`, so two browser tabs cannot overwrite each other, and `imageCount` enforces the limit of 20. A replacement swaps one image for another, so it is allowed even when the product already has 20.

For a replacement, the final transaction shows `i7`, hides `i3` and changes `mainImageId` together. Shoppers never see an empty main picture.

### 8. Security

- The API checks ownership when it creates the session and again at completion, because product rights can change.
- Each presigned address is limited to one key and expires in 15 minutes.
- Data is encrypted in transit and at rest. Both buckets block public access, and only the CDN may read the delivery bucket.
- Upload, moderation, deletion and reviewer actions go to an audit log that cannot be edited.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Direct upload to storage | API servers carry no image bytes | The client is more complex, and checks run after the bytes arrive | Files are tiny and volume is low |
| Copies made in advance | The first shopper gets a fast response | We store copies that nobody views | Most images are rarely viewed, or sizes change often |
| Moderation before publishing | Shoppers do not see unchecked images | Sellers wait, and review needs staff | Trusted sellers could publish first and be checked later |
| Key-value store | It scales by key and supports conditional writes | New query patterns need new indexes | One region with modest volume suits a relational database |
| Queue with workers | It is simple and scales well | The step order lives in worker code | Many long steps or human waits suit a workflow engine |
| One worker for all fast steps | The image is downloaded and decoded once | CPU and model work scale together | Moderation needs GPUs, so it becomes a separate service |

I would pay for advance copies of JPEG and WebP because shopper latency matters most. I would delay AVIF because the page works without it.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Workers stop for one hour at peak | About 10.4 million images wait | The queue keeps them, and shoppers see no change |
| Metadata database is unavailable | New sessions and completions fail | The CDN still serves images, and cached galleries last a short time |
| Catalog service is down | Ownership is unknown | Refuse new sessions and completions, because guessing is unsafe. Uploaded parts are kept, and the client retries `complete` |
| Bad encoder release | New copies look wrong | Release to 1% first, then roll back and raise the version |
| Poison file crashes workers | The same message fails repeatedly | The dead-letter queue removes it after five attempts |
| CDN hit rate falls | Storage load rises | The regional cache absorbs misses, and an alert fires |
| Delivery region fails | Origin reads fail | The CDN switches to the second region |

**Recovery time after the one-hour stop:** The fast worker pool handles 2,900 images per second at 60% use, so its limit is about 4,830. If new work arrives at the average of 579 per second, 4,250 per second is spare. The backlog clears in 10.4M / 4,250, or about 41 minutes. If the peak continues, only 1,930 is spare and it takes about 90 minutes. Extra workers shorten both.

**Seller metrics:** I would track session-to-complete success by client version and country, time from completion to `READY`, and rejection rate by category.

**Pipeline metrics:** I would track the age of the oldest message in each queue, retries, dead-letter count, core-seconds per image and records stuck in one state. Message age is a better alarm than queue length because it shows the wait directly.

**Shopper metrics:** I would track image load time at the 50th and 99th percentiles, CDN hit rate, origin errors and the broken-image rate reported by browsers. The broken-image rate matters most, because servers can look healthy while shoppers see gaps.

**Pages for the on-call engineer:** An alert fires when the shopper error budget burns quickly, when the oldest interactive message passes two minutes, or when any image becomes visible without an approval. The last alert has a threshold of one.

A trace ID starts at the session call and follows the image through the queue and the workers.

## **Follow-ups:**

1. **One million images from one seller:** Bulk sessions go to their own queue with separate capacity. A cap of 200 images per second for this seller spreads the import over 5,000 seconds, or about 83 minutes. That is slower than the seller's one hour, which needs 278 per second, so I would raise the cap only when bulk capacity is free. Extra work waits in a per-seller backlog, so it does not fill the shared queue.
2. **Urgent removal:** We hide the gallery rows, delete the delivery copies and then purge the CDN paths. That order matters, because a purge before the deletion lets the CDN fetch the file again. The replica copies need deletion too. I would aim for a few minutes at the edge. Browsers may keep a copy for one day. The hash joins the banned list so that the image cannot return.
3. **A new format for ten billion images:** Workers make the format for new and popular images first. At 2,000 images per second, all ten billion take 5 million seconds, or about 58 days. The job stores its position, uses the low-priority queue and stops when live work needs the machines. Images that nobody views can wait for a first request.
4. **Changed bytes after approval:** This is a real risk, because a presigned address may still be valid after completion. The upload request forbids overwriting an existing object. The database also records the exact object version, and workers read only that version. Shoppers read the delivery bucket, which sellers cannot write to.
5. **The same photo from many sellers:** I would start without sharing. Shared files need reference counts, and deletion for one seller must not affect another. The SHA-256 can still reuse a moderation result when the policy and model versions match. I would measure the duplicate share before I add shared storage.
6. **A region fails:** The Gallery API must also run in the second region and read the metadata replica there, so that shoppers still get image addresses. They then keep loading images from the CDN and the second region. Uploads for products in the failed region pause at first. We then promote the metadata replica, and the sweeper repairs records that were in progress. Replication is asynchronous, so the last few seconds of updates may be missing. Clients retry with the same idempotency key.
7. **Resizing on demand:** This saves storage, but the first shopper waits and a sudden rush can overload the resizers. I would use a mix. Common sizes are made in advance, and rare sizes are made on the first request with merged misses and a fixed list of sizes.

## **What a strong answer shows at each level:**

- **SDE II (L5):** The candidate sends bytes straight to storage, uses a queue for processing and a CDN for reads. They can explain multipart upload, the state machine and duplicate messages.
- **Senior (L6, the reported level):** The candidate leads the discussion and shows the arithmetic. They find the lost-event gap, the overwrite risk after approval and the noisy bulk seller without prompting. They pick targets, name alerts and give a reason for each trade-off.
- **Principal (L7):** The candidate questions the largest costs, such as review staff and unviewed copies. They plan the migration of existing images, multi-region ownership and a shared media platform that other teams can use.

**Signs of a weak answer:** The candidate streams files through the API servers, says "exactly once" with no mechanism, trusts the file extension, or purges the CDN on every edit.

**Plan for the time:** The reported phone screen also had two behavioral questions, so about 35 to 40 minutes may remain. I would spend 5 minutes on questions, 5 on scale, 5 on the API and data model, 8 on the architecture and 12 on two deep dives. The last few minutes go to failures and metrics.
