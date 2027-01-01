# k025 answer: Design blob storage on the Moon

**Short version:** I treat Earth and the Moon as two separate systems joined by a slow link that sometimes fails. Each bucket has one home side, and only that side orders its writes. No commit ever waits for the link unless the client asks for it. Earth keeps an upload spool, a cache and a full copy of the metadata. The Moon keeps the bytes in erasure-coded extents across three sites. A custody protocol moves bundles over the link, and Earth keeps its copy until the Moon confirms that the bytes are safe.

**Plan for 45 minutes:** Spend 5 minutes on questions, 7 on scale and the link, 5 on the API and data model and 10 on the diagram with the three request paths. Spend 13 on deep dives and 5 on failures. If the interviewer gives no direction, go deep on ownership, the link protocol and repair without technicians.

## **Clarify:**

| Question | Answer that I assume | Why it matters |
|---|---|---|
| Where are the clients? | Mostly on Earth, with some on the Moon | It decides where the metadata lives. This is the most important question. |
| Why the Moon? | It holds the main copy of the bytes | An archive could accept slow reads, and a local store would not need the link. |
| Must an upload reach the Moon before we reply? | No by default, and yes on request | A reply from the Moon costs at least 2.56 s. |
| What consistency do we need? | Read after write on the home side | Strong reads on both sides would cost a round trip and would fail in an outage. |
| How fast is the link? | 10 Gbps down and 2 Gbps up, with 70% usable | The link may be a tighter limit than the disks. |
| Can anyone repair the hardware? | Only about every 6 months | It forces spare capacity and software repair. |
| Is the power continuous? | Yes, from the base | A solar site must survive 354 hours of darkness. |

**First sentence to say aloud:** "The delay is a law of physics, so I will hide it with caching and placement, and I will never put it inside a commit."

## **Scale:**

All workload inputs are assumptions from the question file, and one year means 365 days.

**Delay:**

| Quantity | Arithmetic | Result |
|---|---|---|
| One way | 384,400 km / 299,792 km/s | 1.28 s |
| Round trip | 2 x 1.28 s | 2.56 s |
| Bytes in flight on the downlink | 10 Gbps x 2.56 s / 8 | 3.2 GB |
| Normal HTTPS over TCP, first byte | (TCP + TLS 1.3 + request) x 2.56 s | 7.7 s |
| Normal HTTPS over TCP, a full 1 MB | 9 round trips with slow start from 10 packets | about 23 s |
| Link protocol, cold 1 MB read | 2.56 s + about 0.1 s on Earth + 0.05 s on the Moon | about 2.7 s |

**Link:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Uplink capacity | 2 Gbps x 0.7 x 86,400 s / 8 | 15.1 TB per day |
| Downlink capacity | 10 Gbps x 0.7 x 86,400 s / 8 | 75.6 TB per day |
| Upload demand from Earth | 10M x 1 MB | 10 TB per day, or 0.93 Gbps on average |
| Upload peak | 3 x 0.93 Gbps | 2.8 Gbps, which is above the usable 1.4 Gbps |
| Queue after a 4 hour peak | (2.78 - 1.4) Gbps x 14,400 s / 8 | 2.5 TB |
| Time to drain that queue | 2.5 TB at (1.4 - 0.56) Gbps | about 6.5 hours |
| Read demand from Earth | 100M x 1 MB | 100 TB per day, which is above 75.6 TB |
| Reads that cross at a 90% cache hit rate | 100 TB x 0.1 | 10 TB per day, or 2.8 Gbps at peak |

**Storage:**

| Quantity | Arithmetic | Result |
|---|---|---|
| New data | 15M x 1 MB x 365 | 5.5 PB per year |
| Raw disk with 9 + 6 erasure coding | 5.475 PB x 15/9 | 9.1 PB |
| SSDs of 60 TB at 70% full | 9.125 PB / 0.7 / 60 TB | about 218 |
| Nodes with 10% spare drives | 218 x 1.1 / 12 drives | 20, rounded to 21 so that each site has 7 |
| Nodes with three copies instead | 391 x 1.1 / 12 drives | 36 |
| Object rows | 15M x 365 x 500 bytes | 2.7 TB per year |

**Conclusions:**

- Uploads cannot be synchronous at peak, because the uplink is too narrow. Earth needs a durable queue.
- Reads cannot all go to the Moon. The Earth cache is required, and a hit rate below about 25% would not even fit the link on average.
- Metadata for Earth uploads is about 5 GB per day, or 0.05% of the bytes. Copying all metadata to both sides is cheap.
- Mass drives the hardware cost. If a node weighs 25 kg, erasure coding saves 15 nodes, or 375 kg. At an assumed $1M per kg landed, that is about $375M per year of data.

## **API:**

```
PUT /{bucket}/{key}
  x-checksum-crc32c: <client checksum>
  x-wait: home | moon              (default home)
  If-None-Match: * | If-Match: <etag>   (optional)
  -> 200 { etag, version, placement: IN_TRANSIT | MOON }
     202 { etag, version, status_url }  if x-wait: moon passes its time limit
     412 if the condition fails

GET /{bucket}/{key}
  Range: bytes=0-65535             (optional)
  x-max-staleness: 5s | strict     (optional, for reads away from home)
  -> 200 or 206, with ETag, x-source: cache | spool | moon, x-as-of: <time>
     404 if absent or deleted
     503 with Retry-After if the bytes need a link that is down

HEAD   /{bucket}/{key}   -> metadata and placement, answered locally
DELETE /{bucket}/{key}   -> 204, also when it is already gone

POST /restore            { bucket, keys[] or prefix, deadline }
  -> 202 { job_id }      copies objects to the Earth cache in the background

POST /{bucket}/{key}?uploads, then parts, then complete   (multipart)
```

**What a 200 means:** The default reply means that the object is durable at its home. For an Earth bucket, three copies then exist on Earth. The `placement` field tells the client whether the Moon has it yet. I would state this in the documentation, because an unclear promise here would be a real defect.

**Batch reads:** A client that reads 1,000 cold objects one after another waits about 45 minutes. `POST /restore` sends all the names in one message, so the client pays the round trip once.

## **Data model:**

**Bucket row:** It holds the owner, the policy, the quota and `home`, which is EARTH or MOON. It also holds a copy rule, such as "keep a full copy on Earth".

**Object row (both sides, written only by the home):**

| Field | Note |
|---|---|
| bucket, key, version | Primary key. The home leader assigns the version, so no clock is compared across the link. |
| state | LIVE or DELETED |
| size, etag, checksum | Used by HEAD and by every integrity check |
| object_id | A unique ID that never changes for these bytes |
| placement | IN_TRANSIT, MOON or BOTH |
| wrapped data key | It decrypts this object's bytes. |
| purge_after | Set by a delete or an overwrite |

**Location row (Moon only):** It maps an object_id to a list of (extent, offset, length). Earth never sees disk positions. Repair and compaction can then move bytes on the Moon without sending any update over the link.

**Extent row (Moon only):** An extent is an append-only unit of about 1 GB. The row lists the nodes that hold its fragments.

**Bundle row (sender side):** It holds the bundle ID, the object IDs inside it, a SHA-256 hash and the state QUEUED, SENT or CONFIRMED.

**Change log:** Each home writes its row changes to an ordered log. The other side applies the log in order and remembers the last position.

## **Architecture:**

```
  EARTH                                            MOON
  -----                                            ----
  Earth clients                                    Lunar clients
       |                                                |
       v                                                v
  +------------------+                          +------------------+
  | Frontends        |                          | Frontends        |
  | auth, throttle   |                          | auth, throttle   |
  +--+------+-----+--+                          +--+------------+--+
     |      |     |                                |            |
     v      |     v                                v            |
 +-------+  |  +---------------+               +-------+        |
 | Index |  |  | Cache, 450 TB |               | Index |        |
 | Raft  |  |  +---------------+               | Raft  |        |
 | home: |  v                                  | home: |        v
 | EARTH |  +----------------+                 | MOON  |  +-----------+
 |  +    |  | Spool, 3 copies|                 |  +    |  | 3 sites,  |
 | copy  |  | in 3 regions   |                 | copy  |  | 7 nodes   |
 | of    |  +-------+--------+                 | of    |  | each,     |
 | MOON  |          |                          | EARTH |  | 9+6 coded |
 +---+---+          |                          +---+---+  +-----+-----+
     |              |                              |            |
     v              v                              v            v
 +----------------------+   2.56 s round trip  +----------------------+
 | Link gateway         |======================| Link gateway         |
 | bundles, priorities, |  laser, with radio   | bundles, priorities, |
 | custody, coding      |  as a slow backup    | custody, coding      |
 +----------+-----------+                      +----------------------+
            |                                  Background jobs: repair,
   3+ ground stations                          scrub, purge, compact
```

**Upload from Earth to an Earth bucket:**

1. The frontend checks access and quota, then writes the bytes to three spool copies in three regions.
2. The Earth index commits the object row with `placement: IN_TRANSIT`. The object is now visible on Earth, and the client gets 200.
3. The gateway packs objects into bundles of about 64 MB. At the average rate a bundle fills in 0.55 s, and a 1 s timer sends a partial one. An upload with `x-wait: moon` closes its bundle at once.
4. The Moon checks the hash, codes the bundle into 15 fragments and flushes them on three sites. It then writes the location rows.
5. The Moon sends a signed receipt. Earth sets the placement to MOON and keeps the spool copy for 24 more hours.

**Download on Earth:**

1. The Earth frontend reads the newest row from the Earth index. A deleted object gives 404 with no trip to the Moon.
2. It looks in the cache and then in the spool. Both are normal, fast reads.
3. On a miss, it sends (object_id, byte range) over an open link session. The Moon finds the location, reads the fragment and streams the bytes back.
4. Earth verifies the checksum, starts streaming to the client and fills the cache.

**Delete in an Earth bucket:** The Earth index commits a DELETED row and returns 204. The change log carries it to the Moon, and the Moon purges the bytes later.

**Lunar traffic:** A `rover` bucket has its home on the Moon, so uploads, reads and deletes finish there in milliseconds. The rows go to Earth through the change log. The bytes follow at low priority if the copy rule asks for them.

## **Deep dives:**

### 1. Ownership and consistency

One Raft group across both bodies would be the obvious mistake. Commits that need votes from both sides would take at least 2.56 s, and the side without a majority would stop during every outage.

I give each bucket one home instead. The home runs its own Raft group over three local zones, and it orders all writes to the bucket.

| Request | Link up | Link down |
|---|---|---|
| Write at home | Local commit | Local commit |
| Default read away from home | Local copy, at least 1.28 s old | Local copy, older, with its age in `x-as-of` |
| Strict read away from home | One round trip to the home | 503 |
| Write away from home | Forwarded, one round trip | 503, or the client writes to a local bucket |

**Rows arrive before bytes:** Metadata has a higher priority than uploads, so the Moon can hold a row whose bytes are still in Earth's spool. The Moon frontend sees `IN_TRANSIT` and fetches the bytes from Earth as an interactive read. During an outage it returns 503. It never reports a 404 for an object that exists.

With these rules, each request chooses between fresh data and an answer during an outage. Teams that write on both sides should use two buckets. That removes the conflict and needs no merge rule.

**Moving a home:** An operator can move a home in a planned step. The old home stops writes, sends its last log position and hands over. During an outage nobody may force this step without accepting that the old side could still be writing.

### 2. The link protocol

TCP fails here for two reasons. Its handshakes cost whole round trips, and one lost packet cuts its sending rate for many round trips. I end every client connection on its own side and run a separate protocol between the gateways. Delay-tolerant networking standards, such as the Bundle Protocol and the Licklider Transmission Protocol, already follow this idea.

- **Session:** It stays open, so a request needs no handshake.
- **Rate:** The sender uses the scheduled link rate. The path is planned and not shared with strangers, so it needs no slow start.
- **Loss:** Each bundle carries some extra repair packets. The receiver rebuilds small losses at once and requests only what is still missing. A failed bundle costs one more round trip.
- **Buffer:** The Moon must keep at least 3.2 GB of sent downlink data until it is confirmed.
- **Custody:** The sender owns a bundle until it gets a receipt. If the receipt is lost, the sender repeats the bundle, and the receiver sees the known bundle ID and only repeats the receipt.

**Priorities, highest first:**

1. Receipts, deletes, metadata and health data, with 5% of the link reserved
2. Interactive reads that must cross the link, in either direction
3. Uploads and lunar data for Earth
4. Restore jobs and full second copies

Within one class, a fair queue per tenant stops one large restore from blocking everyone else. A long transfer yields at packet boundaries, because a 64 MB bundle needs about 0.37 s of the usable uplink.

### 3. Hiding the delay on reads

- **Cache:** It holds about 30 days of new data, or 450 TB. The bytes under an object_id never change, so a cached object cannot be wrong. The 90% hit rate is a guess, and I would measure it from access logs before fixing the link size.
- **New uploads:** They stay in the cache on Earth, because recent objects are often read soon.
- **Prefetch:** Restore jobs and simple rules, such as fetching the next parts of a file, use spare downlink time.
- **Merged misses:** Many requests for one cold object become one transfer.
- **Honest limit:** A cold read has a floor of 2.56 s. My target is a p99 of 6 s to the first byte, which leaves room for one repeat (2.7 + 2.56 = 5.3 s).

### 4. Storage on the Moon

**Layout:** Three sites stand a few kilometers apart with separate power feeds. Each site has 7 nodes, and each extent puts 5 of its 15 fragments on 5 different nodes at every site. The data survives the loss of one site plus one more fragment.

**Coding at write time:** A bundle is already 64 MB, so I code it directly into fragments of about 7 MB. Earth data therefore never needs three full copies on the Moon. Small lunar uploads first go to a three-copy journal, one copy per site, and are coded when a bundle is full.

**Small reads:** The fragments are contiguous slices, so a 1 MB object usually sits on one drive.

**Repair without technicians:** A failed drive stays in place. A drive at 70% holds 42 TB, and rebuilding it reads 9 x 42 = 378 TB. If 21 nodes each give 500 MB/s, this takes about 10 hours. The rebuilt fragments go into spare space. I assume a 5% yearly failure rate, so about 13 of 252 drives fail each year. The spare drives cover that between missions.

**Durability estimate:** Assume a 24 hour repair. One fragment is lost in that window with probability 0.05 / 365, or 1.37 x 10^-4. Data loss needs 7 of 15 losses, so the chance for one extent is about 6,435 x (1.37 x 10^-4)^7, or 6 x 10^-24 in one window. A year has 365 windows, which gives about 2 x 10^-21. That passes 11 nines easily, and it is also misleading. A solar storm, a bad firmware update or a faulty cleaner would hit many fragments together. Only a second copy on Earth protects against those, so important buckets should ask for one.

**Radiation:** Nodes use memory with error correction, two firmware images and a watchdog that restarts a stuck machine. A scrubber reads every drive each week, which needs about 69 MB/s per drive. It fixes flipped bits before they add up.

### 5. Deletes over a slow link

The home hides the object at once. The other side can serve it until the change log arrives, which takes at least 1.28 s.

The purger removes the object row and its wrapped key after 7 days, which leaves time to undo a mistake. Logs and backups live for 21 days, so the last key copy is gone by day 28. The bytes are then unreadable, and compaction frees the space later. Each side runs its own purge from the `purge_after` value.

A late log entry could threaten this promise. The `purge_after` value is therefore an absolute time set by the home, and the Moon does not start its own 7 day count. If the Moon learns of a delete 3 days late, it still purges on day 7. The promise is at risk only when an outage lasts more than about 9 days, and that case needs an alert.

**Compaction:** When 25% of an extent is dead, the Moon copies the live objects to a new extent and updates the location rows. This work never uses the link.

### 6. Outages

Clouds can block a laser, a ground station can fail, and maintenance needs time. Three or more stations in different climates cover most cases. Radio is a slow backup that carries only class 1 traffic.

**One day without an uplink:** Uploads still succeed on Earth, and 10 TB waits in the spool. After the link returns, the spare rate is 1.4 - 0.93 = 0.47 Gbps, so the queue needs about 2 days to drain. I size the spool for 7 days, which is 70 TB, or 210 TB with three copies. At 80% full, the service slows low-priority tenants. When it is full, it returns 503 and does not drop accepted data.

**What users notice:** Cached reads and all home writes keep working. Cold reads from Earth fail with a clear error or wait as restore jobs.

## **Trade-offs:**

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Write order | One home per bucket | One Raft group on both bodies | Commits stay fast and survive outages. Writes from the other side are slow. |
| Upload reply | After the home commit | After the Moon receipt | It saves at least 2.56 s. An object may exist only on Earth for a while. |
| Metadata | Full copy on both sides | Only on the Moon | It costs 0.05% of the traffic and answers HEAD and 404 locally. |
| Disk positions | Moon only | In the shared row | Repair and compaction create no link traffic. |
| Redundancy | 9 + 6 across three sites | Three copies | It saves 15 nodes of landed mass. Repair reads 9 times the lost data. |
| Link | Custody protocol | TCP from end to end | A cold 1 MB read takes about 2.7 s and not 23 s. We must build and test a gateway. |
| Drives | SSD | Hard disk | SSDs have no moving parts and need less power. They cost more per TB. |
| Failed parts | Leave in place | Swap | Nobody is there to swap them. We must launch spares. |

**What I would cut first:** The first version can serve Earth buckets only, with one site on the Moon and a full second copy on Earth. The home field and the location split must exist from the start, because they are hard to add later.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Link down | No cold reads, and views on the other side get older | Serve the cache, queue uploads and report the age of the data |
| Lost receipt | Earth does not know that a bundle is safe | Repeat the bundle. The ID makes this harmless. |
| Bundle damaged | The hash does not match | Ask for repair packets, then for the whole bundle |
| Drive or node loss | Extents have fewer fragments | Rebuild into spare space, worst extents first |
| Site loss | 10 of 15 fragments remain | Reads continue. Follow-up 7 gives the plan. |
| Spool region loss on Earth | Two copies remain | Rebuild the third copy, and send those bundles first |
| Bad software release | Many nodes fail together | Update one site at a time, keep the old image and roll back without a command from Earth |
| Faulty cleaner | Live data could be erased | Dry run, a rate limit, a 24 hour hold and a stop switch that works on the Moon alone |
| Too much heat or too little power | Nodes must slow down | Stop compaction and scrubbing first, then restores |

**Local control:** An operator on Earth sees an event late and cannot help during an outage. Every safety action must therefore run on the Moon without a command.

**What I would watch:**

- The oldest unconfirmed bundle, and the spool size in hours of link time
- Usable link rate against the plan, for each ground station
- Change log delay in each direction
- Cache hit rate, and p50 and p99 time to first byte for hits and for cold reads
- Extents with missing fragments, and spare capacity left until the next mission
- Corrected memory errors and checksum failures, compared with solar activity
- A test client that uploads, waits for the receipt, reads past the cache and deletes every few minutes

## **Follow-ups:**

**1. Why not one consensus group on both bodies?** Deep dive 1 covers it. Commits would wait for the link, and one side would stop in every outage.

**2. How do you make a cold read feel faster?** Nothing can go below 2.56 s. I raise the hit rate, prefetch, and batch the names so that many objects share one round trip.

**3. What happens in a one day outage?** Home writes and cached reads continue. Earth queues 10 TB, and the queue drains in about 2 days.

**4. Who wins when both sides write one key?** The home decides, because the other side must forward its write. `If-Match` protects a client that worked from an old version.

**5. How do you handle a 100 GB upload?** The client sends parts to the Earth spool and repeats only the failed ones. The parts cross the link as bundles. At the usable 1.4 Gbps this takes about 570 s with nothing else on the link, so the job runs at low priority.

**6. What if the site has only solar power?** I assume 300 W per node, so 21 nodes draw 6.3 kW. A 354 hour night needs about 2,230 kWh. At 200 Wh per kg, the batteries weigh about 11 tonnes, which is far more than the 525 kg store. I would add a night mode. One node per site stays awake for the index and the journal, at about 1 kW in total. The other nodes wake for a short window each day to serve queued cold reads. That needs about 354 kWh, or 1.8 tonnes, plus about 80 kWh if the other 18 nodes wake for one hour in every 24.

**7. What if a site is destroyed?** Every extent still has 10 fragments and can lose only one more. First I send the important buckets to Earth. All 5.5 PB would need about 90 days at the 60 TB per day that is free. Rebuilding on 14 nodes helps against drive loss, but it cannot protect against a second site loss, so the next mission must bring a new site. Earth also keeps new spool copies until then.

**8. How do you load the first petabytes?** I ship them on the drives. The uplink would need about 362 days for 5.5 PB. A 5 day flight with the same data equals about 101 Gbps. The drives are encrypted, and the keys travel over the link.

**9. How do you know that the bytes are correct?** The client checksum follows the object through every step. The receipt contains the hash that the Moon computed after reading the fragments back. Each day the Moon also hashes a random sample chosen by Earth, and Earth compares the results with its own records.

**10. What changes for Mars?** The one-way delay is about 3 to 22 minutes, and the Sun blocks the path for about two weeks every 26 months. Interactive cold reads no longer make sense, so every cold read becomes a restore job. The home rule, custody and local metadata still work, which is a good sign for the design.

**11. How would you test this before launch?** I would run both sides on Earth with a link simulator that adds 1.28 s each way, loss and long outages. I would then lose receipts, cut power during writes and flip stored bits. A full copy of the lunar hardware stays on Earth and gets every release first.

## **What a strong answer shows at each level:**

The source has no level tag. This guide is this bank's own judgment.

- **Mid-level:** The candidate asks where the clients are and computes the round trip. The candidate separates metadata from bytes, adds a cache on Earth and makes uploads asynchronous.
- **Senior:** The candidate shows that the link is too small at peak and sizes the spool and the cache from that. The candidate defines exactly what a 200 means, explains why TCP is slow here and keeps consensus on one body.
- **Staff:** The candidate chooses consistency per request and states the outage behavior. The candidate keeps disk positions off the link, plans repair without people and connects redundancy to landed mass. The candidate also names what the durability formula hides.

**Mistakes to avoid:**

- Do not recite a normal blob store and mention the Moon at the end. The delay must change the design.
- Do not spend ten minutes on rockets or radiation. Name each limit once and connect it to a design decision.
- Do not promise strong consistency on both sides and full availability during an outage.
- Do not delete the Earth copy before the receipt arrives.
- Do not treat the numbers as given. Say that they are assumptions and ask the interviewer to correct them.
