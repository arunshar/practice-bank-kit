# p068 answer: Bulk transfer of images and video to a GPU cluster

**Short answer:** Do the arithmetic first. A dedicated 10 Gbps link at 70% efficiency moves 200 TB in about 2.6 days, so it fits a 4-day deadline with modest slack. Upload in parallel parts to a private object storage bucket, and track every part in a durable ledger. At 1 Gbps the copy takes about 26 days, so ship encrypted appliances. Both paths end in the same bucket and pass the same verification. GPU jobs read packed shards that are built from the verified data.

**Forty-five-minute plan:** Spend 5 minutes on questions, 5 on arithmetic and 5 on the choice of path. Spend 12 on the transfer design, 10 on the GPU input pipeline, 5 on failures and 3 on the recurring version.

**Clarify:**

I would ask these questions and state a default for each.

- Does the move happen once, or will new data keep arriving? I assume one move first and a recurring version later.
- Where is the data, and how fast can that storage be read? I assume an on-premises file store with a read-only snapshot.
- Does one machine or a whole cluster consume the data? I assume a cluster of 256 GPUs, so the data must land in shared storage.
- Which links exist, and does production traffic share them? I assume a dedicated 10 Gbps private link.
- When does the clock stop? I assume 96 hours until every byte is landed and verified.
- What do the files look like? I assume 70,000 videos of 2 GB and 20 million images of 3 MB.
- Does the media show people, or do rules restrict where it may be stored? I assume that it is sensitive and must stay in one approved region.

The question about the clock matters most, because it decides between the network and the appliance.

**Scale:**

The transfer time is the size in bits divided by the effective rate.

```text
200 TB = 200 x 10^12 bytes x 8 = 1.6 x 10^15 bits
time   = 1.6 x 10^15 / (line rate x efficiency)
```

| Link | Line rate | At 70% | Data moved per day at 70% | Fits in 96 hours? |
|---|---|---|---|---|
| 1 Gbps | 18.5 days | 26.5 days | 7.56 TB | No |
| 10 Gbps | 1.85 days | 2.65 days, or 63.5 hours | 75.6 TB | Yes, with modest slack |
| 100 Gbps | 4.4 hours | 6.3 hours | 756 TB | Yes, if the disks keep up |

The report rounds the 70% figures to 26 and 2.6 days. The rate that I need is more useful than the time. I reserve 24 of the 96 hours for the rehearsal, retries and the final check. The copy then has 72 hours, so it needs 1.6 x 10^15 / 259,200 s = 6.2 Gbps of real throughput. That is 62% of a 10 Gbps link.

| Quantity | Arithmetic | Result |
|---|---|---|
| Copy rate at 7 Gbps | 7 / 8 | 875 MB/s |
| Upload parts | 200 TB / 64 MB | about 3.1 million |
| Image bundles | 60 TB / 1 GB | 60,000, with about 333 images each |
| Landed objects | 60,000 bundles + 70,000 videos | 130,000 |
| Small-file overhead, one at a time | 20M x 50 ms | 11.6 days before any payload time |
| The same overhead with 256 requests in flight | 11.6 days / 256 | about 1.1 hours |
| Data in flight on the link | 10 Gbps x 50 ms / 8 | 62.5 MB |
| Rate of one stream with a 4 MB window | 4 MB / 50 ms | 80 MB/s |
| Streams needed to reach 875 MB/s | 875 / 80 | at least 11 |
| Upload memory with 64 parts in flight | 64 x 64 MB | about 4 GB |
| Ledger size | 20 million rows x 500 bytes | about 10 GB |
| Full read-back check | 200 TB / (100 workers x 250 MB/s) | about 2.2 hours |

**API:**

The control plane is small, and every call is safe to repeat.

```text
POST /migrations                      {source_snapshot, dest_bucket, deadline}  -> migration_id
POST /migrations/{id}/plan            builds the manifest and a fixed list of parts
POST /migrations/{id}/leases          {worker_id, max_items} -> work items with an expiry time
POST /migrations/{id}/parts           {object_key, part_no, checksum, upload_id}
POST /migrations/{id}/objects/commit  {object_key, root_checksum}
GET  /migrations/{id}/status          bytes verified, rate, forecast finish, failures
PUT  /migrations/{id}/rate-limit      {gbps, schedule}
POST /datasets/{name}/versions        publishes an immutable manifest of verified objects
```

The data plane is the object store's own multipart upload. Bytes never pass through the control service.

**Data model:**

```text
source_file(file_id, path, size, mtime, sha256, media_type, bundle_key, offset, state)
object(object_key, kind[video|bundle], size, part_size, upload_id, root_checksum, state)
part(object_key, part_no, byte_start, byte_end, checksum, state, lease_until, attempts)
dataset_version(name, version, manifest_key, manifest_sha256, created_at)

object state: PLANNED -> UPLOADING -> UPLOADED -> VERIFIED
                             \-> FAILED (goes back to PLANNED after a review)

raw/{migration_id}/video/{hash_prefix}/{file_id}
raw/{migration_id}/images/{bundle_id}.tar  and  {bundle_id}.idx
shards/{dataset}/{version}/{split}/shard-000123.tar
manifests/{dataset}/{version}.json
```

- The ledger sits in a replicated database outside the upload workers. Any worker can die without losing progress.
- The key of an object comes from the plan, so a retry always writes to the same place.
- Bundle membership is also fixed in the plan. A rebuilt bundle must be byte-identical, so member order and tar header fields are fixed too.
- The index file maps each image to its offset, so one image can be read with a range request.

**Architecture:**

```text
 ON PREMISES                                      CLOUD (one region, private network)
 +------------+   +------------------+
 | media store|-->| scan + plan      |--> ledger (replicated DB)
 | (snapshot) |   +------------------+        ^
 +-----+------+                               | leases, part states
       |        +-------------------------+   |
       +------->| upload workers          |---+
       |        | read, bundle, hash,     |  Path A: private 10 Gbps link, TLS
       |        | encrypt, rate limit     |=====================+
       |        +-------------------------+                     v
       |        +-------------------------+            +------------------+
       +------->| appliance loader        |==ship=====>| landing bucket   |
                | encrypted, same manifest|  Path B    | raw/, immutable  |
                +-------------------------+            +--------+---------+
                                                                |
                                                 verify workers (read back, hash)
                                                                |
                                                        VERIFIED manifest
                                                                |
                                  +-----------------------------+------------+
                                  v                             v            v
                           preprocess fleet               inference jobs   audit
                           decode, resize, clip, shard
                                  |
                                  v
                           shards/ + dataset manifest
                                  |
                                  v
        GPU nodes: stream shards -> NVMe cache -> decode -> shuffle -> batch -> GPU
```

**Deep dives:**

*1. Network or appliance*

An appliance has an effective bandwidth, and it covers the whole cycle. My planning values are 2 to 4 days for delivery, 1.2 days to load, 1 to 2 days to ship back and 1 to 2 days to import. The total is about 5 to 9 days. At 7 days, 200 TB is worth about 2.6 Gbps.

| Point | Dedicated 10 Gbps link | Physical appliances |
|---|---|---|
| Elapsed time | About 2.65 days at 70% | About 5 to 9 days, including delivery |
| Meets 96 hours? | Yes | Only if the units are already on site and the import is quick |
| Money | Link and port fees, if they are not already paid | A fee per unit, extra days and shipping |
| Production network | None if dedicated, otherwise it needs a cap | Almost none outside the building |
| Main risk | Lower throughput than planned | A lost unit, a customs delay or a slow import |
| Resume unit | One 64 MB part | One file locally, or one whole unit in transit |

- With 10 Gbps dedicated, I use the network. With 1 Gbps, I ship appliances, because 26 days is far longer than the shipping cycle.
- I must say the uncomfortable part aloud. If only 1 Gbps exists and no appliance is on site, a 4-day deadline is probably not possible. I would offer three options: move the deadline, rent temporary bandwidth, or send the most useful subset first. A 1 Gbps link at 70% moves about 30 TB in 4 days.
- A new dedicated circuit can take weeks to install, so it only counts if it already exists.
- Three units of 80 TB hold 240 TB, so they would be 83% full. Loading at 2 GB/s in total takes about 28 hours.
- Vendors change which appliances they sell, so I would confirm availability before I depend on one.

*2. File shape*

Large videos are limited by bandwidth. I cut each 2 GB video into about 32 parts of 64 MB, so a failure costs one part. A common limit is 10,000 parts per object, and 64 MB parts then allow objects up to 640 GB. I choose a larger part size for any bigger file.

Small images are limited by per-file work. Each one needs a directory lookup, an open, a read, a request and a ledger row. I bundle the images into 1 GB tar files with an index. This cuts 20 million image uploads to 60,000 bundle uploads, and it cuts later listing work as well. The cost is that one changed image makes its bundle stale. This is acceptable because the corpus is a snapshot.

I also give videos and images separate queues. A scheduler mixes them, so the link stays full while the image readers wait on disk seeks.

*3. Restart and idempotent chunks*

1. The planner writes every object and byte range to the ledger before the copy begins.
2. A worker leases a part. If the worker dies, the lease expires and another worker takes the part.
3. The worker reads the range, computes its checksum and uploads it under a fixed upload id and part number.
4. The store rejects a part whose checksum does not match. Sending the same part again replaces it with the same bytes.
5. The worker records success only after the store confirms. A crash between those steps causes one harmless repeat.
6. On restart, the coordinator lists the parts that the store holds and compares them with the ledger.
7. When all parts exist, the coordinator completes the upload. The object becomes visible all at once.

Delivery is therefore at least once, and the final state is the same as if each part had been sent once. Retries use exponential backoff with jitter. A cleanup rule removes unfinished uploads, and its age limit must be longer than the whole migration.

*4. Integrity*

- **In transit:** Each part carries a checksum that the store checks on arrival.
- **End to end:** The worker computes a SHA-256 for each source file as it reads it. Verify workers later read the object back, unpack each bundle and compare every file hash.
- **Completeness:** File count and total bytes must match the snapshot manifest. I list missing, extra and mismatched files separately.
- **At the source:** The hash describes the bytes that were read. A file that was already damaged would pass, so I compare against older checksums if they exist and also try to decode each file.
- **A common trap:** The tag that a store returns for a multipart object is often not a plain hash of the whole object. I keep my own hashes.

*5. Security*

- The bucket blocks all public access and accepts traffic only through a private endpoint.
- TLS protects the data in transit. A private circuit is not encrypted by default, so I do not rely on the circuit alone.
- Objects are encrypted at rest with keys from a managed key service. Key use is logged.
- Upload workers get short-lived credentials that can write under one prefix. They cannot delete or read other data.
- Appliances hold only encrypted data, and the keys travel separately. I record serial numbers, seals and handovers, and I ask for proof that the units were erased.
- Training jobs have read-only access to published versions.

*6. Effect on production*

A token bucket limits the total rate across all workers, and the limit follows a daily schedule. The migration traffic is marked as low priority on the routers. The controller also slows down when the source store's latency rises, because the disks may serve live users too.

A shared link can break the plan. Suppose 8 Gbps is free for 12 night hours and 3 Gbps for 12 day hours. The average is 5.5 Gbps, or 3.85 Gbps at 70%. The copy would then take 4.8 days and miss the deadline.

*7. Time plan for the 10 Gbps path*

| Hours | Step |
|---|---|
| Before the clock starts | Take the snapshot, scan, build the manifest, test permissions |
| 0 to 6 | Rehearse with about 2 TB of both file shapes and measure the real rate |
| 6 to 70 | Run the full copy at about 7 Gbps, and verify objects as they land |
| 70 to 80 | Retry failures, compare the manifests and publish the version |
| 80 to 96 | Keep as slack |

The gate comes at hour 6. If the measured rate is below about 6.2 Gbps, I act then and do not wait until day 3.

*8. GPU input pipeline*

Training on the raw files would fail badly. Assume that 256 GPUs each use 500 images per second.

| Quantity | Raw 3 MB images | Resized 100 KB images in shards |
|---|---|---|
| Images per second | 256 x 500 = 128,000 | 128,000 |
| Read rate for the cluster | 384 GB/s | 12.8 GB/s |
| Read rate per machine (8 GPUs) | 12 GB/s | 400 MB/s |
| CPU cores for decoding per machine | 4,000 / 20 per core = 200 | 4,000 / 250 per core = 16 |

The table covers a job that trains on images. A 1 MB video clip needs 10 times the read rate per sample, so I would size a video job separately. The decode rates per core are planning guesses, and I would benchmark them. The pipeline then has these stages:

1. **Prepare offline:** Decode once, drop broken files, resize images and cut videos into 4-second clips. At about 8 Mbps, 140 TB of video is about 38,900 hours, or 35 million clips. I also re-encode each clip at a lower resolution and about 2 Mbps, so a 4-second clip is about 1 MB. Clips of 1 MB and images of 100 KB give about 37 TB. At twice real time per core, the video work needs about 19,400 core-hours, or 10 hours on 2,000 cores.
2. **Pack into shards:** Write about 37,000 shards of 1 GB. Place samples at random when packing, so that no shard holds a single class or source.
3. **Stream:** Each worker reads whole shards in order with a few large requests. This replaces millions of small reads.
4. **Cache and prefetch:** Each machine keeps its shards on local NVMe. It downloads the next shards while the current ones are being used.
5. **Decode in parallel:** Use a pool of CPU workers, or hardware decoders on the GPU for video. Then use pinned memory and an asynchronous copy to the GPU, with two or more batches ready.
6. **Shuffle at two levels:** Shuffle the shard order in each epoch from a seed, and split it by machine and by loader worker. Then draw samples from a buffer that is filled from several open shards. A buffer of 10,000 images uses about 1 GB. This is close to a full random shuffle but not equal to one.
7. **Resume:** Save the epoch, seed, shard position and sample count in the training checkpoint. All ranks must run the same number of steps, or a distributed job can hang at the end of an epoch.

*9. Finding the bottleneck*

First measure how long each step waits for its next batch. Then change one stage at a time.

| Test | Result | Meaning |
|---|---|---|
| Train on random tensors already on the GPU | Speed does not change | The GPU work is the limit |
| Train on random tensors already on the GPU | Speed jumps | The input path is the limit, so go on to the next tests |
| Read the same shards from local NVMe | Speed jumps | The network or the object store is the limit |
| Read local shards, but skip decoding and augmentation | Speed jumps | The CPU is the limit |
| Read decoded data from memory | Still slower than random tensors | The copy to the GPU or batch assembly is the limit |

I confirm each result with resource metrics. A network limit shows a flat receive rate and idle CPUs. A CPU limit shows full loader cores and an empty batch queue. A GPU limit shows a full batch queue. The utilization number alone can mislead, because it can read high while the kernels do little work. I also check time spent waiting on other GPUs, which can look like a data problem.

*10. The machine learning side of the data*

This question is about data movement, so it has no model to choose. The data still affects the model in four ways.

- **Splits:** Divide by source video or by person before cutting clips. Otherwise near-identical clips land in both training and test sets.
- **Labels:** Store labels in a separate versioned table that is joined by `file_id`. New labels then do not force a new 200 TB copy.
- **Baseline and metrics:** The baseline is a loader that reads raw files. The offline metrics are samples per second and data wait per step. The live metric is GPU time spent on useful steps. A fixed small model should reach the same accuracy on raw data and on shards, which shows that resizing did no harm.
- **Safety and feedback:** Check consent and licenses before publishing a version. Send files that fail in training back to a review list, and fix them in the next version.

*11. Recurring ingestion*

At 2 TB per day the average rate is only 185 Mbps, so the design changes from speed to steady operation.

```text
new media -> uploader -> landing bucket -> object-created event -> queue -> workers
                                                                     |        |
                                                          dead-letter queue   +-> verified store
                                                                                  -> shard builder
                                                                                  -> dataset version N+1
```

- The event fires only after a multipart upload completes, so workers never see half a file.
- Queues can deliver a message twice. Workers use `(object_key, version, pipeline_version)` as the idempotency key and write to a fixed output path.
- The fleet scales on the age of the oldest message. A message that fails five times moves to the dead-letter queue.
- Events can be lost, so a daily job compares the bucket inventory with the processed table and queues any gaps.
- New data gets new shards. A training run pins one dataset version, so its data never changes while it runs.

**Trade-offs:**

- **Network against appliance:** The network resumes in small steps and starts at once. Appliances protect the production network, but one lost unit costs days.
- **Bundles against single images:** Bundles save requests and metadata work. Single images are easier to update and delete. I bundle for transport and keep an index.
- **Part size:** Small parts waste less on a retry, but they add requests and ledger rows. Large parts need more memory. I start at 64 MB and tune it in the rehearsal.
- **Object storage against a shared file system:** Object storage is durable and cheap, and any number of jobs can read it. Its latency per request is higher. I add a cache or a fast file system only as a copy that can be rebuilt.
- **Keeping both raw data and shards:** This costs about 37 TB more. It allows new crops or codecs without a second migration.
- **Lossy preparation:** Resizing cuts the read rate by about 30 times. It also fixes the maximum resolution, so the raw data must stay.
- **Money:** At an example price of $0.023 per GB per month, 200 TB costs about $4,600 per month. I would check the current price. Idle GPUs can cost more than storage, so the input pipeline deserves the engineering time.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| An upload worker crashes | Its parts stop | The leases expire and other workers take over |
| The link drops for hours | The forecast slips | The copy resumes from the ledger, and an alert fires if the forecast passes the deadline |
| The rate stays too low | The deadline is at risk | Check disks, CPU, window size, stream count and the path, in that order |
| A checksum does not match | One part or object is bad | Send it again, then quarantine it after three failures |
| The source disk returns errors | Some files cannot be read | Record them, try a replica and report the exact list |
| The store throttles requests | Retries grow | Back off, spread the key prefixes and lower the concurrency |
| The ledger is lost | Progress is unknown | Restore a backup, then rebuild the state from the bucket listing |
| An appliance is lost | A third of the data is missing | The data is encrypted, and the source still holds it, so load another unit |
| Preprocessing has a bug | The shards are wrong | Raw data is immutable, so build a new version and leave the old one in place |

The main dashboard shows verified bytes, the current rate and the forecast finish time. It also shows the age of the oldest unverified object, retry rates, source disk latency and production traffic. The most useful alert compares the forecast with the deadline. For training, I track data wait per step, batch queue depth, cache hit rate and decode errors.

**Follow-ups:**

1. **How do you keep the GPUs busy?** Prepare the data offline, pack it into 1 GB shards, stream and prefetch them, decode in parallel and shuffle at two levels. Deep dive 8 gives the numbers.
2. **How do you find the bottleneck?** Replace one stage at a time with a free version, and watch when the speed jumps. Start with random tensors on the GPU. Deep dive 9 lists the tests.
3. **What if the rate is only 4 Gbps after six hours?** The full copy would take 4.6 days, so the deadline fails. I raise the stream count and look for a limit in the disks, the CPU or the path. If the rate stays low, I send a useful subset first and tell the owner that day.
4. **What if production shares the link?** Cap the rate, follow a day and night schedule and mark the traffic as low priority. In the example above the copy takes 4.8 days, so the deadline needs a different link or a longer window.
5. **What if a source file changes during the copy?** The copy reads from a snapshot, so it is not affected. If snapshots are not available, compare the size and modified time before and after the read, and copy the file again if they differ. A small second pass then picks up later changes.
6. **How do you prove that all of it arrived?** Give the auditor the source manifest, the read-back hashes, matching counts and bytes, and the list of exceptions. Store the signed manifest where it cannot be changed.
7. **Why is a 100 Gbps link still slow?** At 70% it needs 8.75 GB/s from the source disks. At 0.5 GB/s per core, hashing alone needs about 18 cores. The likely limits are disk reads, small-file lookups, hashing, or too few streams.
8. **How do you delete one person's images?** Find the files through an index from person to `file_id`. Delete the raw copies, rebuild the affected bundles and shards, and publish a new version. Then expire the old versions and caches within the promised time. A model that was already trained on them needs a separate policy decision.

**What a strong answer shows at each level:**

The source does not tag a level, so these are this bank's expectations.

- **Mid level:** The candidate converts bytes to bits correctly and applies an efficiency factor. They pick a path, use multipart upload into object storage, and mention checksums and encryption.
- **Senior:** The candidate works back from the deadline to a required rate. They design the ledger and the idempotent parts, treat the two file shapes differently, and size the GPU input path.
- **Staff:** The candidate says when the deadline is not possible and offers choices. They count appliance delivery time, set an early go or no-go gate, and separate landed data from verified data. They also plan for dataset versions, deletion and the cost of idle GPUs.
