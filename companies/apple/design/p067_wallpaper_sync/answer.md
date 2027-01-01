# p067: Answer

**Short version:** Treat the choice and the image as two separate things. The choice is a tiny record that syncs quickly. The image is a large immutable file that each device fetches when conditions are good. The first device saves the choice locally, shows it, and syncs from a durable outbox. Other devices download in chunks to a temporary place, verify, decode in the background, and swap the image on the main thread. A server revision delivers changes in order, and a hybrid logical clock picks the winner of a collision.

**Clarify:**

Ask these questions first, and state a default for each one.

1. Is the focus the client or the backend? I assume the client, so I keep the server small.
2. Can the image be a personal photo? I assume yes. Those need an upload and strong privacy, while catalog images do not.
3. Do the lock screen and the home screen sync separately? I assume two slots per profile.
4. How soon must other devices change? I assume a p95 under 10 minutes for devices that are awake and on Wi-Fi.
5. May the feature use cellular data? I assume no by default. A direct tap by the person is the exception.
6. Can a device opt out? I assume yes.

Three rules guide everything below:

- A local choice never waits for the network, and a network failure never undoes it.
- The screen always shows a complete, verified image.
- Battery and data limits come before sync speed.

**Scale:**

The reports give no numbers, so all inputs here are my assumptions. The device budget comes first, because it shapes this design most.

| Device quantity | Arithmetic | Result |
|---|---|---|
| Download on 50 Mbps Wi-Fi | 12 MB x 8 / 50 | about 1.9 s |
| Download on a 5 Mbps link | 12 MB x 8 / 5 | about 19 s |
| Chunks per file | 12 MB / 4 MB | 3 |
| Decoded phone image | 1290 x 2796 x 4 bytes | about 14.4 MB |
| Decoded 6K desktop image | 6016 x 3384 x 4 bytes | about 81 MB |
| Full decode of a 48 MP photo | 48M x 4 bytes | about 192 MB |
| Frame budget | 1000 / 60 and 1000 / 120 | 16.7 ms and 8.3 ms |

A 19 second wait explains the need for prefetch. The 192 MB figure explains why a device must downsample to its own screen size during the decode.

| Cache part | Arithmetic | Size |
|---|---|---|
| Active images | 2 slots x 12 MB | 24 MB |
| Recent choices | 10 x 12 MB | 120 MB |
| Prefetched images | 12 x 12 MB | 144 MB |
| Partial files | 4 x 12 MB | 48 MB |
| Total | | 336 MB |

I set the limit to the smaller of 400 MB and 2% of free space. The active images are always kept, even above that limit.

| Fleet quantity | Arithmetic | Result |
|---|---|---|
| Changes per day | 500M users x 2 / 7 | about 143M |
| Average write rate | 143M / 86,400 s | about 1,650 per second |
| Device notices | 143M x 3 other devices / 86,400 s | about 5,000 per second |
| Download traffic | 429M x 12 MB | about 5.1 PB per day, or 60 GB/s |
| Upload traffic if 30% are photos | 43M x 12 MB | about 0.5 PB per day |
| Current records | 500M x 2 slots x 1 KB | about 1 TB |

The metadata load is small. The bytes are large, but they are immutable files that a content network serves well. The hard work is on the device.

**API:**

| Call | Purpose |
|---|---|
| `POST /v1/assets` with hash, chunk hashes, size and kind | Returns "already stored" or a resumable upload session |
| `PUT /v1/uploads/{id}/chunks/{n}` | Uploads one chunk, and a repeat is harmless |
| `POST /v1/uploads/{id}/complete` | Checks the full hash and makes the asset readable |
| `PUT /v1/profiles/{p}/slots/{s}` | Publishes a choice |
| `GET /v1/profiles/{p}/slots?since={revision}` | Returns the slots that changed after a known revision, with the chunk hashes of each image |
| `GET /v1/assets/{id}/versions/{v}` | Returns bytes, with `Range`, `If-Range` and a strong `ETag` |
| `GET /v1/catalog/hints` | Returns catalog images worth prefetching, with their chunk hashes |

The publish call carries this body:

```
change_id          a UUID that works as the idempotency key
asset_id, version, content_hash, byte_size
base_revision      the slot revision that this device last saw
hlc                hybrid logical clock at the moment of selection
display_config     focus point, crop and light or dark style
```

The reply holds an outcome of `applied` or `superseded`, plus the current record for the slot. A retry with the same `change_id` gets its first outcome again, along with the current record.

A push message holds only the slot and the new revision. It is a hint, so a lost push only delays the device. Each device also asks for changes when it wakes, regains a network or signs in.

**Data model:**

Server tables:

```
slot_state    (user_id, profile_id, slot) -> asset_id, version, content_hash,
              byte_size, revision, hlc, display_config, selected_at
change_log    (user_id, change_id) -> outcome, revision, created_at   kept 30 days
assets        (asset_id, version) -> owner, content_hash, chunk_hashes, size, etag, blob_key
```

The server gives each profile one rising revision number. A slot stores the revision of its last change, so a single cursor covers both slots.

Device tables, in a small local database:

```
desired       slot -> asset, version, content_hash, revision, hlc, origin
displayed     slot -> asset, version, file path
outbox        slot -> change_id, base_revision, hlc, state, attempts, next_try_at
downloads     (asset_id, version) -> etag, size, chunk_size, done_bitmap,
              chunk hashes, temp path, reason, attempts, next_try_at
cache         (asset_id, version) -> path, size, class, last_used, pinned
```

`desired` and `displayed` are separate on purpose. The screen keeps the old image until the new one is ready. The key of `downloads` includes the version, so chunks from two versions can never mix.

**Architecture:**

```
 Device A (makes the choice)                     Device B (receives it)
 +---------------------------+                   +-----------------------------+
 | Settings UI               |                   | Screen (main thread commit) |
 |   | 1. save and show      |                   |   ^ 8. swap                 |
 | Wallpaper store (serial)  |                   | Decode queue (width 1)      |
 |   | 2. outbox             |                   |   ^ 7. verify, downsample   |
 | Background transfer       |                   | Wallpaper store (serial)    |
 +---|---------------|-------+                   |   ^ 6. chunks to temp file  |
     | 3. bytes      | 4. record                 | Transfer policy + transfer  |
     v               v                           +---^-----------------^-------+
 +-----------+   +----------------+  5. hint         | record          | bytes
 | Object    |   | Sync + metadata|--> Push -------->|                 |
 | store     |   | service        |------------------+                 |
 +-----|-----+   +----------------+                                    |
       +-------> Content network --------------------------------------+
```

| Part | Role |
|---|---|
| Client | It owns the screen, the saved intent, the transfer policy, the cache, verification and decode. |
| Sync service | It authenticates devices, applies the conflict rule and sends push hints. |
| Metadata service | It stores the slot records, revisions and asset records. |
| Object store and content network | They hold immutable, versioned bytes and know nothing about slots. |

The sync service and the metadata service can be one deployment at this scale. I name both because the question asks for both roles.

**The write path:** Device A follows these steps.

1. It stores the image, `desired` and the outbox entry in durable local storage. The database part is one transaction.
2. It decodes in the background and commits the image to the screen.
3. It uploads the bytes if the server does not have them.
4. It publishes the record only after the upload completes. Other devices therefore never see a record that points to missing bytes.

A failure in step 3 or 4 changes only the outbox. The screen does not depend on the outbox.

**The read path:** Device B follows these steps.

1. A push or a wake-up check makes it read changes after its cursor.
2. It saves the new `desired` value and advances the cursor in one transaction.
3. If the image is cached, it skips to verification and decode.
4. Otherwise it adds a download. A newer choice for the same slot cancels an older download, so three quick changes cost one image.
5. It applies the ready image at a quiet moment, such as when the screen is off. If the screen is in use, it applies the image with a short fade.

**Deep dives:**

**1. When to download:** The reason for a download sets its rules.

| Reason | Network | Power | Priority |
|---|---|---|---|
| The person taps an image that is not cached | Any, with a warning in Low Data Mode | Any | Immediate |
| The person chose it on another device | Wi-Fi | Battery above 20%, or charging | Soon |
| The system guesses that it is useful | Wi-Fi, not metered | Charging and idle | Lowest |

The report says that the interviewer liked the charging condition. The middle row is just as important. A real choice should not wait all day for a charger.

On Apple platforms I map these rules as follows:

- A background `URLSession` keeps a transfer running while the process is suspended. The code must recreate the session with the same identifier after a relaunch, so that it receives the finished events.
- `isDiscretionary` lets the system choose a good time for guesses. A transfer that starts from the background is treated as discretionary in any case.
- `allowsExpensiveNetworkAccess` and `allowsConstrainedNetworkAccess` block metered links and Low Data Mode.
- `BGProcessingTaskRequest` with external power required is a good place to refresh hints, clean the cache and verify files.
- A background session does not run data tasks, so each chunk is a download task with its own `Range` header. The system hands over a finished file, and our code copies it to the chunk's offset.
- All chunk tasks are submitted together. A chain that wakes the app after each chunk makes the system delay later tasks more and more.
- Background push is throttled and is not guaranteed. The wake-up check covers the gaps.

Guesses need a budget too. I cap them at 60 MB per week, which is five images. I measure how many are used, and I cut the budget if few are.

**2. Resumable download and version change:** The progress record holds the version, the ETag, the chunk size and one bit per chunk. The device follows this order for each chunk:

1. Write the bytes at the chunk's offset in a temporary file.
2. Check the chunk hash from the asset record.
3. Flush the file.
4. Set the bit in the database.

A crash between steps 3 and 4 costs one repeated chunk. The reverse order could mark missing bytes as finished.

After the last chunk, the device checks the full hash. It then renames the file into the cache on the same volume and marks it ready. A restart scan removes files that have no database row.

*Trace of an interrupted download with a version change:*

| Step | Event | Device state |
|---|---|---|
| 1 | Download of version 3 starts with ETag `a3`, 12,000,000 bytes and 4,000,000-byte chunks. | Bits are `000`. |
| 2 | Chunks 0 and 1 finish, and Wi-Fi drops. | Bits are `110`. No failure is counted, because the device is offline. |
| 3 | The server publishes version 4 with ETag `b4`. | Nothing changes yet. |
| 4 | Wi-Fi returns, and the device reads the slot record first. | `desired` moves to version 4. |
| 5 | The version 3 row and its temporary file are deleted. | The wasted data is 8,000,000 bytes. |
| 6 | Version 4 starts at chunk 0 under its own key. | Bits are `000`. |
| 7 | Version 4 is verified, decoded and committed. | The old wallpaper stayed on the screen until now. |

There is also a second guard. Each request sends `Range` with `If-Range: "a3"`. If the file still matches, the server replies 206 with that range. If the file changed, the server replies 200 with the whole new file. The device must treat that 200 as a new version and must never append it. Versioned addresses make this rare, and the check in step 4 stops several chunk tasks from each fetching a full file.

**3. Failures and backoff:** The device sorts errors before it retries.

| Failure | Action |
|---|---|
| Offline or wrong network | Wait for the condition, and do not count an attempt |
| Timeout or 5xx | Back off with jitter |
| 429 or 503 with `Retry-After` | Wait at least that long |
| 401, or an expired download link | Get a new token or link, and keep the finished chunks |
| 404 or 410 | Read the slot record again, then stop if nothing changed |
| Hash mismatch | Drop the bad chunk and fetch it once more, then stop and report |
| Disk full | Evict by the cache rules, then wait |

The delay is a random value between 0 and `min(6 hours, 30 s x 2^n)`. The random part stops many devices from returning at once after an outage. The attempt count is saved, so a restart does not reset it. A tap by the person starts a new try at once.

**4. Collisions and convergence:** Device clocks alone are unsafe. A clock that is one day fast would win every collision for a day. A plain server order has a different problem. A choice made offline on Monday and sent on Wednesday would replace a choice made on Tuesday.

A hybrid logical clock holds the wall time, a counter and the device id. A device moves its clock forward when it sees a larger value, so a later choice always gets a later stamp than anything that device has seen. The server handles one profile at a time and applies these rules:

1. If the `change_id` is known, return the saved outcome.
2. If the clock is more than 5 minutes ahead of the server, lower it to the server time.
3. If `base_revision` equals the slot's revision, accept the change. The person had seen the current state. If needed, raise the stamp just above the stored one.
4. Otherwise the changes are concurrent. Accept the larger stamp, and use the device id to break a tie.
5. An accepted change gets the next revision. A losing change is logged as `superseded` and changes nothing.

*Trace of two changes from revision 7:* The iPhone picks Sunset with stamp 10:00:00.120. The iPad picks Ocean with stamp 10:00:00.450.

| Arrival order | First request | Second request | Final state |
|---|---|---|---|
| iPhone, then iPad | Sunset becomes revision 8. | The base is old and .450 is larger, so Ocean becomes revision 9. | Ocean |
| iPad, then iPhone | Ocean becomes revision 8. | The base is old and .120 is smaller, so Sunset is superseded. | Ocean |

Both orders end on Ocean. The iPhone shows Sunset at first and moves to Ocean later. That move is a resolved collision and not a rollback. A failed request never causes it.

A device with an unsent choice does not apply remote changes to that slot until the server answers. If the upload can never succeed, the choice stays on that device as a local one. A remote choice replaces it only when its stamp is larger.

**5. Why eventual sync is enough:** The value is small and cosmetic, and no other data depends on it. An old wallpaper for a few minutes harms nobody. Strong consistency would need the server before each change, so the feature would fail on a plane. The server still orders each profile, and that is all that convergence requires.

**6. Cache and eviction:** The device evicts from the top of this list and stops when it has enough space.

1. It removes old versions and abandoned partial files.
2. It removes prefetched images with the lowest score. The score is `chance of use x recency / size`. Plain LRU is a fine first version.
3. It removes older choices of the person by LRU, but only when storage is short or there are more than 10.
4. It never removes the image on the screen, the image that is about to replace it, or a photo that has not been uploaded. That photo may be the only copy.

A prefetched image moves to the protected class when the person picks it. Prefetched files live in the purgeable caches folder. Active files live in a folder that the system does not purge. The device reserves space before a download starts, so a guess cannot fill the disk.

**7. Threads:**

| Work | Where it runs |
|---|---|
| Network transfer | The system transfer process, outside our process |
| State changes and database writes | One serial owner, such as a Swift actor |
| Hash check and file move | A background queue at utility priority |
| Decode, downsample and color conversion | A background queue of width 1, raised to user-initiated priority after a tap |
| Render preparation | The same background queue, so the image is ready to draw |
| Final commit | The main thread |

The main thread does only two things. It checks that the image is still the desired one, and it assigns the prepared image to the layer inside one animation. A width of 1 keeps two large bitmaps from being decoded at the same time.

Lazy decoding is a common trap. An image object that was created in the background may still decode when it is first drawn, and that happens during the frame. The code must force the decode at the target size in the background. `CGImageSourceCreateThumbnailAtIndex` with a maximum pixel size and immediate caching does this. In UIKit, `prepareThumbnail(of:)` also decodes at a target size. `prepareForDisplay` forces the decode too, but it keeps the full size, so a 48 MP photo would still take about 192 MB.

Stale work is the other trap. Decode for revision 8 may finish after revision 9 has arrived. Each job carries its revision, and the commit drops the job if the number no longer matches. An actor needs the same check after every `await`, because its state may have changed in between.

**8. State machine for one asset:**

```
 WANTED --conditions met--> DOWNLOADING --all chunks--> VERIFYING --ok--> READY
   ^  ^                      |    ^   |                    |                |
   |  |            net lost  v    |   | error              | bad hash       | selected
   |  |                   PARTIAL-+   v                    v                v
   |  +------- timer ------------- BACKOFF <----------------            PREPARING
   |                                  | permanent error                     |
   |                                  v                                     v
   +------ person taps again ----- STOPPED                COMMITTED <-- PREPARED
```

- A new version from any state before `COMMITTED` cancels the job and creates a new `WANTED` entry.
- Prefetch stops at `READY`. Only a selection moves an asset on to `PREPARING`.
- `PREPARING` and `PREPARED` live in memory. After a crash the asset returns to `READY`.
- `COMMITTED` updates `displayed`. A restart reads that row and shows the right image.

**Trade-offs:**

| Decision | Choice | Cost and alternative |
|---|---|---|
| Winner of a collision | Hybrid logical clock with a base revision | It is more complex than server arrival order. Arrival order is acceptable if late offline changes may win. |
| Send the change | Small record first, bytes on demand | Pushing bytes would be faster but would waste data on devices that sleep. |
| Chunk size | 4 MB | Smaller chunks lose less on failure but add tasks and wake-ups. |
| Our own chunks | Bitmap and hashes | `URLSession` resume data is simpler for one file. It is a good first version, but it gives no control per chunk. |
| Image format | One master, and each device downsamples it | It sends extra bytes to small screens. Catalog images can have one file per screen class. |
| Prefetch | Few images with a budget | More prefetch gives faster switches but costs data and storage. |
| Cache decoded images | No, only the compressed file | A decoded copy is faster but takes 14 MB to 81 MB each. |

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Push is lost | The next wake-up check finds the new revision. |
| Reply to a publish is lost | The retry has the same `change_id`, so no extra version appears. |
| Crash after the rename and before the database write | The restart scan removes the orphan file, and the download runs again. |
| The metadata service is down | Local changes work, and outboxes wait with jitter. |
| A bad catalog image crashes the decoder | The device marks that version as bad after one crash and keeps the old image. A server switch withdraws the asset. |
| A very old device cursor | The server returns the full current state, which is only two slots. |

**Metrics:** I track these numbers, split by download reason and device class.

- Time from selection to local display, and time from selection to display on each peer
- Download success rate, resume rate and wasted bytes
- Prefetch use rate, cache hit rate at selection, and evictions by class
- Decode time, peak memory and dropped frames at the commit
- Apply failures, hash mismatches, superseded changes and age of the oldest outbox entry
- Bytes on cellular and energy use

The first alerts are cellular bytes for prefetch, which should be zero, and hash mismatches. A slow rollout with a server switch for prefetch limits the harm of a bad policy.

**Privacy and security:**

- Personal photos are encrypted on the device before upload. The server stores ciphertext, and the keys sync through the account's end-to-end encrypted key store. The transfer hashes cover the ciphertext.
- This choice means that the server cannot resize personal photos. Each device does that work itself.
- Every record and asset request checks the account. Links are short-lived for catalog hints. Links for encrypted files last 7 days, because a discretionary transfer may start late.
- Files are protected at rest on the device. The lock screen image must be readable before the first unlock, so its protection class is weaker. I would say this openly.
- Metrics hold no image, asset id or file name. Location and other photo metadata are removed before the upload.
- Image parsing runs in a sandboxed process with size limits, because an image from the network is untrusted input.
- Sign-out removes synced files and keys that belong to the account. The person can keep the current wallpaper as a local copy.

**Follow-ups:**

**1. When should files download?** The reason decides. A tap downloads now, a choice from another device waits for Wi-Fi, and a guess waits for idle, Wi-Fi and charging.

**2. How are failures handled?** The device keeps finished chunks, sorts errors, and backs off with jitter up to 6 hours. Being offline is a wait and not a failure.

**3. How is the cache managed?** The limit is the smaller of 400 MB and 2% of free space. Old versions leave first, then guesses, then old choices. The active image never leaves.

**4. What happens with concurrent changes?** The larger logical stamp wins, and the server gives it a revision. The trace in deep dive 4 shows that both arrival orders end the same way.

**5. What if the version changes during an interrupted download?** The device reads the record before it resumes. It then drops the old chunks and starts the new version. `If-Range` catches a change that slips through.

**6. Which thread decodes and renders?** A background queue decodes, downsamples and prepares the image. The main thread checks the revision and assigns the prepared image.

**7. Where is the state machine?** Deep dive 8 has it. Point out that prefetch stops at `READY`, and that memory-only states fall back to `READY` after a crash.

**8. Why not strong consistency?** It would block offline changes and would protect no real invariant.

**What a strong answer shows at each level:**

The report has no level tag. This guide is my own judgment, using Apple's ICT levels.

- **ICT3:** The candidate separates the record from the image, updates the local screen first, and keeps download and decode off the main thread. The candidate names Wi-Fi, charging, chunks and LRU.
- **ICT4:** The candidate leads the discussion with a state machine and a saved progress record. Both traces are exact. The candidate explains the clock problem, separates real choices from guesses, and knows the lazy decoding trap.
- **ICT5:** The candidate finds the hard cases first. Examples are stale decode jobs, the only copy of an unsent photo, link expiry in delayed transfers, and growing delays from chained background tasks. The candidate also sets a budget for prefetch, measures its value, and plans a safe rollout.

**Mistakes to avoid:**

- Do not spend the round on shards, queues and databases. The reported interviewer wanted the client side.
- Do not say "last write wins by timestamp" without saying whose clock it is.
- Do not revert the local screen when a request fails.
- Do not publish the record before the bytes are stored.
- Do not append a 200 reply to a partial file.
- Do not promise an exact time for background work.

**A 45-minute plan:** Use 5 minutes for questions and 3 for the device budget. Use 7 for the record, the image and the diagram. Use 22 for download policy, resume, cache, collisions and threads. Use 5 for failures, metrics and privacy, and 3 for your own questions. The report gives no round length, so ask at the start.
