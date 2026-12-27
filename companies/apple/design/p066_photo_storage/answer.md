# p066: Answer

**Short version:** Send media bytes straight from the device to an object store, and keep all descriptive data in a database sharded by library. Upload in fixed parts, and name the content by a hash built from the part hashes. Write the bytes first and the metadata second. One metadata transaction then makes the item visible and gives the change the next sequence number in that library. Devices sync by asking for everything after their last number. Previews and metadata stay hot, and old originals move to denser disks.

**Clarify:**

Ask these questions first, and offer a default for each one.

1. Is this one person's library, or a sharing product? I assume a personal library with basic shared albums.
2. What are the traffic and the file sizes? I propose the numbers in the next section.
3. Can the server read the media? I assume yes, with keys that the service holds. I cover end-to-end encryption at the end.
4. When may a device show an item from another device? I assume only after the original is safe on the server.
5. May an old original take hours to come back? I assume no. A user is looking at the screen, so the cold tier must answer in seconds.
6. Does the team care more about the photo product or the object store below it? The reported round was with a storage team, so I leave extra time for the storage layer.

The main promise is that the service never loses a photo. The second is that scrolling feels instant. When the two conflict with cost, I spend on originals for durability and on thumbnails for speed.

**Scale:**

All inputs are my assumptions, because the report gives no numbers.

| Quantity | Arithmetic | Result |
|---|---|---|
| New items per day | 500M users x 3 | 1.5B |
| Upload rate | 1.5B / 86,400 s | about 17K per second, or 52K at a 3x peak |
| Photo bytes per day | 1.425B x 3 MB | 4.3 PB |
| Video bytes per day | 75M x 60 MB | 4.5 PB |
| Originals per day | 4.3 PB + 4.5 PB | about 8.8 PB |
| Ingest bandwidth | 8.8 PB / 86,400 s | about 102 GB/s, or 0.8 Tbps. The peak is about 2.4 Tbps. |
| Originals per year | 8.8 PB x 365 | about 3.2 EB before copies |
| Grid thumbnails per day | 1.5B x 30 KB | 45 TB |
| Screen-size previews per day | 1.5B x 300 KB | 450 TB |
| Video renditions per day | 75M x 10 MB | 750 TB |
| Metadata per year | 1.5B x 1 KB x 365 | about 550 TB, or 1.6 PB with three copies |
| Thumbnail views | 200M x 200 / 86,400 s | about 460K per second, or 1.4M at peak |
| Origin thumbnail reads | 1.4M x 10% misses | about 140K per second at peak |
| Change deliveries | 1.5B x 2 other devices / 86,400 s | about 35K per second |

These numbers give four conclusions.

- Videos are 5% of the items and about half of the bytes. Photos drive the request count.
- API servers must not carry media bytes, because 2.4 Tbps would dominate their cost.
- Grid thumbnails are only about 0.5% of the bytes, so keeping all of them hot is cheap.
- Metadata is small next to media, but it takes most of the design care.

Raw disk use in the first year follows from the layouts in deep dive 4. It ignores deletions and previews.

| Tier | Arithmetic | Raw disk |
|---|---|---|
| Hot, the latest 90 days | 8.8 PB x 90 x 3.05 | about 2.4 EB |
| Cold, the other 275 days | 8.8 PB x 275 x 2.5 | about 6.0 EB |
| Total with tiers | 2.4 + 6.0 | about 8.4 EB |
| All data kept hot | 8.8 PB x 365 x 3.05 | about 9.8 EB |

The tiers save about 14% of the raw bytes. Most of the real saving must come from cheaper and denser disks, so I would not claim a large saving from the coding alone.

**API:**

Every call carries the user's token. The client creates `item_id` and `mutation_id` as random ids, so a repeated call is safe.

```text
POST /v1/libraries/{lib}/uploads
     {item_id, size, content_type, content_hash, part_hashes[]}
  -> 200 {status: "EXISTS", existing_item_id}
  -> 201 {upload_id, part_size, urls[], expires_at}

GET  /v1/uploads/{upload_id}           -> {received_parts[], new_urls[]}
PUT  <signed part URL>                 (bytes go directly to the object store)
POST /v1/uploads/{upload_id}/complete  {mutation_id, metadata}
  -> 200 {item_id, version, seq}

GET  /v1/libraries/{lib}/timeline?before=<capture_time,item_id>&limit=200
POST /v1/libraries/{lib}/media-urls    {item_ids[], rendition}
  -> [{item_id, url, expires_at}]      (or status RESTORING with retry_after)

PATCH  /v1/libraries/{lib}/items/{id}  {mutation_id, base_version, fields}
DELETE /v1/libraries/{lib}/items/{id}  {mutation_id}
POST   /v1/libraries/{lib}/items/{id}/restore

GET  /v1/libraries/{lib}/changes?cursor=<seq>&limit=500
  -> {changes[], next_cursor, has_more}  or 410 RESYNC_REQUIRED
```

A signed URL covers one object, one method and a short time. Large lists of part URLs are issued in batches of 100. Timeline pages use the last key seen, because offset paging skips or repeats items when new photos arrive.

**Data model:**

Every table starts with `library_id`, and the database is sharded by it. One user's changes therefore fit in one transaction on one shard.

| Table | Key | Main fields |
|---|---|---|
| Library | library_id | owner, home_region, last_seq, quota_used, quota_reserved |
| MediaItem | library_id, item_id | capture_time, timezone, type, size, current_version, state, deleted_at, updated_seq |
| ObjectVersion | library_id, item_id, version | blob_hash, edit_recipe, created_by_device |
| Blob | library_id, blob_hash | object_key, ref_count, tier, region_safe |
| Rendition | library_id, blob_hash, kind | object_key, size, status |
| Album | library_id, album_id | title, updated_seq |
| AlbumMembership | library_id, album_id, item_id | sort_key, updated_seq |
| Permission | library_id, album_id, grantee_id | role |
| Change | library_id, seq | record_type, record_id, op |
| UploadSession | library_id, upload_id | item_id, content_hash, state, expires_at |
| Mutation | library_id, mutation_id | saved reply, expires_at |

- **Timeline index:** The index is `(library_id, capture_time DESC, item_id)` over items that are not deleted. The item id breaks ties between photos of a burst.
- **Change table:** Each record keeps only its latest change row. A new change replaces the old row and takes a higher number, so ten edits to one photo become one row.
- **Shared albums:** A grantee's own shard holds a small pointer to the album. The album's contents stay on the owner's shard, so sharing copies no media.
- **Shard map:** Libraries map to many logical shards, for example 65,536, and logical shards map to machines. A shard can then move without changing any key.

**Architecture:**

```text
 Device: local index, thumbnail cache, upload and download queues
   |                    |                          |
   | metadata calls     | signed PUT parts         | signed GET
   v                    |                          v
 API gateway            |                         CDN
   |                    |                          | miss
   +--> Library service |                          |
   |      |             v                          v
   |      |        +--------------- Object store ---------------+
   |      |        |  hot tier: new originals, all previews     |
   |      |        |  cold tier: old originals on dense disks   |
   |      |        +--------------------------------------------+
   |      v                 ^            ^               ^
   |   Metadata DB          |            |               |
   |   (by library_id)   Rendition    Lifecycle      Scrubber,
   |      |               workers      mover          repair, GC
   |      | outbox          ^
   |      v                 |
   +--> Event queue --------+--> Push service --> other devices
                            |
                            +--> Cross-region copier
```

**Upload path:**

1. The device hashes each 8 MB part and hashes the list of part hashes to get `content_hash`. It also makes a grid thumbnail.
2. The service checks `(library_id, content_hash)`. If the content exists, no bytes are sent, and the existing item is returned. If that item is in the trash, the service restores it.
3. Otherwise the service reserves quota, creates a session and returns signed URLs. A small photo is a single part.
4. The device sends parts in parallel to the object store. The store checks each part against its hash before it accepts the part.
5. After a break, the device asks which parts arrived and sends the rest. Retries use exponential backoff with random jitter.
6. On `complete`, the service checks the part list, the total size and the root hash. It confirms that the object is durable in the region.
7. One transaction adds the blob, version and item rows, raises `last_seq`, writes the change row, turns the quota reservation into use, and closes the session. It also writes an outbox row, which is a message saved in the same transaction. If another device saved the same content in the meantime, the transaction keeps the existing blob and item. The extra object then becomes a cleanup candidate.
8. Workers read the outbox. They check the media format and malware policy, create the larger previews, send pushes and start the cross-region copy. A file that fails a check is hidden by a later change.

**Read path:**

1. The device scrolls from its local index, so it needs no server call to lay out the grid.
2. For previews that it lacks, it asks for URLs in one batch and fetches them through the CDN.
3. When a user opens an item, the device shows the screen-size preview first and loads the original after it.
4. The CDN stores objects by their immutable key, and the edge checks the signed token before it serves a hit.

**Deep dives:**

**1. How is an upload proved intact?**

A plain SHA-256 of a whole file needs the bytes in order, but parts arrive in any order. I define the content hash as the hash of the ordered list of part hashes. The store verifies each part as it arrives, and `complete` needs only a small calculation over the list. The part size of 8 MB becomes part of the hash format, so two devices compute the same name for the same file. A 50 GB video has about 6,250 parts, which is still a small list.

A device could send a hash that it does not have the bytes for. Inside one library this gains nothing, because the user already owns that content.

**2. What happens when bytes and metadata disagree?**

The two stores share no transaction, so the order matters. Bytes go first and metadata goes second. A crash between them leaves bytes that no user sees, which wastes space and loses nothing. The opposite order could show a photo that does not exist.

A cleaner removes the unused bytes after the session expires, for example after 7 days. It must not race with a late `complete`. The cleaner first changes the session from ACTIVE to EXPIRED in the database, and `complete` succeeds only if the session is still ACTIVE. Only one of them can win.

A reconciliation job compares the object inventory with the Blob table each day. An object with no row becomes a cleanup candidate. A row with no object raises an urgent alert, because it means lost data.

**3. How does sync work?**

- **Order:** The transaction locks the library row and takes `last_seq + 1`. Commit order then equals number order, so a reader never skips a slow transaction. One user's write rate is low, so this lock is cheap.
- **Push:** A push says only that the library reached number N. Pushes can be lost, so a device also asks for changes when the app opens and on a slow timer.
- **Pull:** The device asks for changes after its cursor. It applies a page and saves the new cursor in one local transaction. A crash then repeats a page, and applying a page twice has the same result.
- **Offline edits:** The device keeps local mutations in a queue and sends them in order with their ids.
- **Own writes:** The reply to a write holds its number. The device sends that number on later reads, and a lagging replica passes the read to the leader.
- **Conflicts:** Different fields merge, so a caption change and a favorite flag both survive. For the same field, the write that reaches the server last wins. Two pixel edits from the same base both stay as versions, and the later one becomes current. This is safe because the original never changes.
- **Delete against edit:** The delete wins, and the edit is kept on the item in the trash. The user can restore both for 30 days.

**Very old devices:** Delete records stay for 180 days. The service stores the oldest number that is still complete. A cursor below it gets `410 RESYNC_REQUIRED`, and the device downloads a full snapshot of item ids. The device then applies one rule. A local item that once had a server id and is missing from the snapshot was deleted, so it is removed. A local item that never had a server id is new, so it is uploaded. Without this rule, an old tablet would bring deleted photos back.

**Latency estimate:** A 3 MB photo takes about 1.2 seconds on a 20 Mbps uplink. The commit takes about 0.1 seconds and the push about 0.5. The change call and the thumbnail take about 0.3. The total is near 2.1 seconds, which leaves room under the 10-second target for retries. A 60 MB video needs about 24 seconds just to upload, so I report videos as a separate metric.

**4. How are the bytes stored?**

- **Hot layout:** Each container is split into 5 data and 4 parity fragments, with 3 fragments in each of three zones. This costs 1.8x. The loss of a zone and one more disk leaves 5 fragments, which is enough to read.
- **When to confirm a write:** The store replies after 8 of the 9 fragments are saved. With 7, a zone loss could leave only 4, and the data would be unreadable.
- **Writes while a zone is down:** Only 6 fragments of the normal layout can be saved, so the 8 of 9 rule would stop every upload. New containers therefore switch to 5 data and 7 parity fragments, with 6 in each of the two working zones. The store replies after 11 of the 12 are saved, so losing a second zone still leaves 5. This costs 2.4x, and a job rewrites these containers after the zone returns.
- **Second region:** An asynchronous copy uses 12 data and 3 parity fragments, which costs 1.25x. The hot total is 3.05x.
- **Cold layout:** Both regions use 12 + 3, for a total of 2.5x. Each region puts 5 fragments in each zone. A zone failure therefore stops local reads of that container, and the other region serves them.
- **Small files:** One disk object per thumbnail would waste seeks and file entries. The store appends small objects to containers of about 1 GB and keeps an index from object key to container, offset and length. The stripe unit is several MB, so most thumbnail reads touch one fragment. A few cross a boundary and touch two.
- **Compaction:** Deletes leave holes in a container. A job rewrites a container when about 30% of it is dead, and then it switches the index entries.
- **Silent damage:** A scrubber reads every fragment on a schedule and checks its checksum. Repair starts with the containers that have the fewest good fragments left.

**When may a phone drop its local original?** The cross-region copy runs a little behind. The phone may hold the only other copy during that gap. The service sets `region_safe` on the blob only after the second region holds both the bytes and the metadata row. The phone frees local space only after it sees that flag. Checking the bytes alone is not enough. After a failover, an object without a row would look like an orphan, and the cleaner could delete the last copy.

**5. How does tiering work?**

- **Always hot:** Metadata, grid thumbnails and screen-size previews stay hot, because browsing touches them.
- **Moves to cold:** An original moves after 90 days without a read. I would tune the 90 days from access logs.
- **Rule for the cutoff:** Moving is worth it when `size x (hot price - cold price) x months` is greater than `expected reads x read cost + move cost`. Small originals may never pass this test, so a minimum size also applies.
- **Move steps:** The mover copies the object and verifies the hash. It then updates the location with a compare-and-set and deletes the hot copy after a delay longer than the life of a signed URL. A reader always finds one good copy.
- **Reading cold data:** The cold tier uses dense disks that stay online, with a target of about 2 seconds to the first byte. The user sees the preview while the original loads. A read original stays in a hot cache for 7 days.
- **Tape or offline media:** I would not use it for the only quick copy, because hours of waiting break the "view original" function.
- **New phone:** A 200 GB library at 100 Mbps takes about 4.4 hours. The phone gets the index first, then grid thumbnails for recent items, then previews. Originals load on demand, or in the background at low priority. The cold tier limits bulk reads per user and groups them by container, so interactive reads stay fast.

**6. How does deletion work?**

A delete sets `deleted_at`, writes a change row and hides the item at once. After 30 days, a job removes the item and lowers the blob's reference count in the same transaction. When the count reaches zero, the transaction marks the blob as DELETING. An upload that finds this mark sends the bytes again under a new object key, and its commit points the blob row at that key. The worker deletes only the old key named in its own task, in both regions, and it removes the blob row only if the row still holds that key. Previews follow the same rule. Because references stay inside one library, the count needs no cross-shard transaction.

Signed URLs last about 10 minutes, so an old URL can work for that long after a delete. A purge call to the CDN shortens this for permanent deletion.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Direct upload with signed URLs | The API tier carries no media. | The service sees progress only through the store. | A strict inspection rule could require a proxy. |
| Deduplicate inside one library | There is no leak between users, and deletion is simple. | Popular shared files are stored many times. | I would change it only if measurements showed large savings and privacy approved. |
| Shard by library | Commits and sync use one shard. | A very large shared library can heat one shard. | I would move that library to its own shard. |
| Erasure coding | It costs less disk than three full copies per region. | Repair reads several fragments, and small writes need packing. | Very hot small objects can use full copies. |
| Show items only when durable | No device shows a photo that may vanish. | A large video appears late on other devices. | I could show a placeholder that says "uploading from iPhone". |
| Last write wins per field | The rule is easy to explain. | One of two caption edits is lost. | Long shared text would need a merge. |
| Asynchronous second region | Uploads stay fast. | A region loss can hide the newest items. | The `region_safe` flag covers most of this risk. |
| One home region per library | The order of changes is simple. | Users far from home see slower writes. | I would move the library when a user moves. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The network drops during an upload | The upload pauses. | The device resumes from the received parts. |
| `complete` succeeds but the reply is lost | The device calls again. | The mutation id returns the saved reply. |
| Rendition workers fall behind | Larger previews are late. | The device's own grid thumbnail is shown. Failed jobs go to a dead-letter queue after several tries. |
| The push service is down | Sync slows down. | Devices use the slow timer with jitter, so they do not all call at once. |
| A metadata leader fails | Writes to its shards stop briefly. | A synchronous replica takes over, and devices queue their changes. |
| A zone fails | Some reads need decoding. | Hot data stays readable, and cold reads use the other region. New uploads use the two-zone layout. |
| A region fails | The home region is gone. | Metadata fails over to its regional replica. The newest seconds may be missing, so devices compare and resend recent items. |
| A bad release deletes data | Many users lose items. | The 30-day trash and a delayed physical delete allow recovery. A limit on the delete rate stops the job early. |

**Failover and cursors:** The regional replica may be behind when it takes over. A device could then hold a cursor higher than the server's `last_seq`. The service gives each library an epoch that rises at every such failover, and the cursor includes it. A device with an old epoch runs the full comparison and sends anything the server lacks. That comparison uses hashes, and it skips the delete rule for items that the device saw after the failover point.

Watch these signals:

- **Upload:** I track the completion rate, the time from capture to durable, the resume rate and checksum failures. I split them by media type, network and app version.
- **Sync:** I track the p50, p95 and p99 delay from commit to a device that is online, plus the rate of full resyncs.
- **Browse:** I track thumbnail latency, the CDN hit rate and errors.
- **Storage:** I track fragments below target, repair time, scrub errors, orphaned bytes and the age of the oldest object without a second-region copy.
- **Tiering:** I track cold first-byte latency and the share of moved objects that are read again within 30 days.
- **Queues:** I track the age of the oldest message and the size of each dead-letter queue.

An alert that pages someone covers a metadata row with missing bytes, a sudden jump in deletes, or a drop in upload completion. A test account on each continent also uploads, syncs and deletes a known photo every minute.

**Follow-ups:**

1. **How do you prove an upload is intact?** The store checks each part on arrival, and the root hash covers the list of parts. Deep dive 1 gives the details.
2. **What if the service crashes between the two writes?** The bytes stay invisible, and the device can call `complete` again. The cleaner removes them if it never does.
3. **How does a device return after a year?** Its cursor is too old, so it compares itself with a snapshot. The server id tells it whether a missing item was deleted or is new.
4. **Which offline change wins?** Different fields merge. The last write to reach the server wins for one field, and pixel edits stay as separate versions.
5. **When may the phone free space?** It waits for `region_safe`, which means that both regions hold the original and its metadata.
6. **How do you store tiny thumbnails?** The store packs them into large containers and keeps an index of offsets.
7. **When does an original go cold?** It moves after a period without reads, if the storage saving is larger than the read and move costs. The user sees a preview while the original loads.
8. **Should you deduplicate across users?** I would not. A fast "already exists" reply can reveal that another person has a file. It also makes deletion harder, and most personal photos are unique.
9. **What changes with end-to-end encryption?** Devices hold the keys, so the server cannot read photos or make previews. The device must encrypt and upload every rendition itself. The content hash becomes a keyed hash with a library key, so the server can still match duplicates inside the library. Capture times must stay on the devices or be encrypted, so the timeline index lives on the device. Malware checks on content also move to the device, and losing every key means losing the photos.
10. **What does a new phone load first?** It loads the index, then recent grid thumbnails, then previews. Originals come on demand.

**What a strong answer shows at each level:**

The report names ICT4. The other two rows are my own judgment, and so are the details for ICT4.

- **ICT3:** The candidate separates metadata from bytes, uses signed URLs and multipart upload, and names a cursor for sync. The candidate explains hot and cold data in simple terms.
- **ICT4:** The candidate leads the discussion with numbers. The write order, the single metadata transaction, the retry ids and the delete records are all exact. The candidate explains why previews stay hot and why originals can move.
- **ICT5:** The candidate finds the hidden risks without help. Examples are the old device that restores deleted photos, the cleaner that races with a late commit, the 8 of 9 rule, the cursor after a region failover, and the unsafe removal of a local original. The candidate also questions how much money the tiers really save.

**Mistakes to avoid:**

- Do not send media through the API servers.
- Do not publish metadata before the bytes are durable.
- Do not delete rows without a delete record.
- Do not put thumbnails on the cold tier.
- Do not spend the whole round on the product when the team builds storage.

**A 45-minute plan:** Use 5 minutes for questions, 5 for scale and 7 for the API and data model. Use 8 for the upload and read paths, 13 for sync and storage, 4 for failures and 3 for your own questions.
