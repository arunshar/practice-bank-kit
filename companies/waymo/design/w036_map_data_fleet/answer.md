# w036 answer: Fleet that collects map data

**The short version:** I split the system into a small control plane and a large data plane. The control plane plans work, sends assignments and tracks vehicles in a strongly consistent database. The data plane moves about 900 TB per day straight from depots to object storage, and it never passes through my services. Three ideas hold the design together:

1. Coverage is counted on directed lane segments, and only accepted data completes a task.
2. Every step can be repeated safely, because each assignment, command and chunk has a stable identity.
3. Raw data is immutable, and a map release is a small versioned list that can be switched back.

All numbers below are practice assumptions. They are not Waymo figures.

**Suggested pace for 45 minutes:**

| Minutes | Topic |
|---|---|
| 0 to 6 | Clarify and set the scope |
| 6 to 10 | Scale |
| 10 to 20 | API, data model and architecture |
| 20 to 38 | Two or three deep dives, chosen with the interviewer |
| 38 to 45 | Failure modes, metrics and trade-offs |

## **Clarify:**

I would ask six questions and state a default for each one.

| Question | Default | Why it matters |
|---|---|---|
| Are these dedicated survey vehicles or robotaxis on trips? | Dedicated vehicles with trained drivers | Dedicated vehicles can be sent to a road. Robotaxis see only the roads on their trips. |
| Is this a first map of a city or upkeep of an existing one? | Both, with first maps as the main load | A first map needs full coverage. Upkeep needs fast detection of changes. |
| How much raw data must be kept? | All data for 30 days, then about 10 percent | Retention sets the storage bill. |
| How fresh must the map be? | 48 hours for a survey, 15 minutes for a closure alert | The two goals need different upload paths. |
| Does the system control the vehicle? | No, it only assigns work | This keeps the cloud outside the driving safety path. |
| Which consistency is needed? | Strong for tasks and releases, eventual for dashboards | This decides the storage choices. |

**In scope:** planning, dispatch, vehicle state, upload, pipeline orchestration, release and rollback.

**Out of scope:** the internal math of fusion, onboard driving software and vehicle purchasing.

**Service goals:**

- The loss of sealed data after a durable receipt is zero.
- A connected vehicle acknowledges 99 percent of commands within 5 seconds.
- A vehicle can work for a full shift with no network.
- 95 percent of surveyed slices are uploaded within 24 hours and processed within 48 hours.

## **Scale:**

**Data per vehicle:** Eight cameras at about 5 MB/s give 40 MB/s, and compressed LiDAR gives about 10 MB/s. GNSS/IMU and vehicle data are small beside them. The total is about 50 MB/s.

```
per vehicle per day   50 MB/s x 3,600 s x 5 h        = 900 GB
whole fleet per day   900 GB x 1,000                 = 900 TB
average fleet rate    900 TB x 8 / 86,400 s          = 83 Gbps
```

**Cellular cannot carry this:** At 20 Mbps, one day of data needs 900 GB x 8 / 20 Mbps = 360,000 s, which is 100 hours. Raw data must therefore move at the depot. Cellular carries only commands, telemetry, manifests and small urgent clips.

**Depot upload:**

```
one vehicle over 8 h       900 GB x 8 / 28,800 s     = 250 Mbps
50 vehicles over 8 h       50 x 250 Mbps             = 12.5 Gbps per depot
the same data over 24 h    45 TB x 8 / 86,400 s      = 4.2 Gbps per depot
copy to a depot cache      900 GB x 8 / 10 Gbps      = 720 s = 12 min
```

A local depot cache frees a vehicle in about 12 minutes on a 10 Gbps port. It also lets the wide-area link work all day. The 4.2 Gbps figure leaves no headroom, so I would buy a 10 Gbps link for each depot. The cache should hold at least two days of data, which is 90 TB per depot.

**Vehicle disk:** An 8 TB disk holds 8 TB / 900 GB = 8.9 days. That gives more than a week of protection against a depot outage.

**Chunks:** I use chunks of up to 64 MB, one sensor stream per chunk.

```
chunks per vehicle per day   900 GB / 64 MB          = 14,063
chunks for the fleet         14,063 x 1,000          = 14.1 million per day
rate in an 8 h window        14.1 million / 28,800   = 488 per second
metadata at 500 bytes each   14.1 million x 500 B    = 7 GB per day
```

**Storage:** Thirty days of raw data is 900 TB x 30 = 27 PB. Keeping 10 percent after that adds 90 TB per day, or about 33 PB per year. Keeping everything would add 329 PB per year, so retention is a real design decision.

**Telemetry:** One 500 byte message per second from 1,000 vehicles is 0.5 MB/s, or about 43 GB per day. One thousand open connections is also small. Ten thousand vehicles would still be easy for this plane.

**Coverage:** At 30 km/h for 5 hours, a vehicle drives 150 km per day. If 60 percent of that is useful, it gives 90 km. A city with 5,000 km of road needs both directions and three passes, which is 30,000 km. This assumes that one pass sees every lane in its direction, so wide roads need more. Fifty vehicles cover 4,500 km per day, so the city takes about 6.7 days.

**Processing:** The fleet records 5,000 drive hours per day. At an assumed 4 GPU hours per drive hour, the pipeline needs 20,000 GPU hours per day. That is 833 GPUs at full use, or about 1,190 at 70 percent use.

**What the numbers say:** The control plane is a correctness problem with small traffic. The data plane is a bandwidth, storage and compute problem.

## **API:**

**Operator API (HTTPS):**

```
POST /v1/campaigns
     {region_id, base_map_release, passes_required, sensor_profile,
      time_windows, priority, deadline}            -> campaign_id
GET  /v1/campaigns/{id}/coverage                   -> driven, uploaded, accepted
POST /v1/campaigns/{id}:pause | :cancel
GET  /v1/vehicles?region=&status=&sensor_profile=
POST /v1/releases/{id}:promote                     (needs a second approver)
POST /v1/releases/{id}:rollback
```

**Vehicle channel (one two-way gRPC stream, opened by the vehicle, with mutual TLS):**

```
cloud -> vehicle  Assignment {task_id, attempt, version, lease_until, bundle_ref}
cloud -> vehicle  Command    {command_id, vehicle_seq, type, payload, expires_at}
vehicle -> cloud  Ack        {command_id, RECEIVED | APPLIED | REJECTED, reason}
vehicle -> cloud  Telemetry  {event_id, event_time, position, health, disk, progress}
vehicle -> cloud  Hello      {last_vehicle_seq, active_task, attempt, version}
```

**Upload API:**

```
POST /v1/slices
     {slice_id, task_id, attempt, drive_id, calibration_id, chunks[]}  -> missing chunk ids
POST /v1/slices/{id}/grants  {chunk_ids[]}         -> short-lived upload URLs
POST /v1/slices/{id}:seal    {manifest_sha256}     -> durable receipt or missing chunks
```

Every write carries an idempotency key. The slice call returns the chunks that are still missing, so the same call starts an upload and resumes one.

## **Data model:**

**Terms:** A *road segment* is one directed piece of lane, about 100 m long. A *work unit* is a connected group of segments that takes one or two hours. A *drive* is one recording session. A *slice* is ten minutes of a drive, or about 30 GB. A *chunk* is one uploaded file from one sensor stream.

| Table | Main fields | Store |
|---|---|---|
| campaign | id, region, base release, passes, sensor profile, priority, deadline | relational |
| region | id, polygon, version | relational with a spatial index |
| coverage_goal | campaign, segment, passes needed, conditions | relational |
| task | id, campaign, segment list, state, version, current attempt | relational |
| assignment | task, attempt, vehicle, lease end, state, last segment done | relational |
| route | task, attempt, ordered segments, map release used | relational, body in object storage |
| vehicle | id, depot, sensor profile, software version, calibration id, status | relational |
| vehicle_live | id, position, disk free, battery or fuel, last seen | in-memory cache, history in a time-series store |
| command | id, vehicle, vehicle_seq, type, expiry, state | relational |
| drive, slice, chunk | ids, stream, start and end time, size, sha256, object key, state | relational, partitioned by day |
| calibration | id, vehicle, valid from and to, parameters, status | relational, never edited |
| artifact | id, input ids, code version, config hash, output key | catalog |
| tile_version, release | tile id, version, artifact id, boundary hash, release list | relational, tiles in object storage |
| audit_event | actor, action, target, reason, time | append-only store |

**Keys that make retries safe:**

- An assignment is unique on (task_id, attempt).
- A chunk is unique on (drive_id, stream_id, chunk_index), and its hash is a stored value.
- An artifact is unique on (stage, input hashes, code version, config hash).

**Store choices:**

- **Relational or strongly consistent SQL store:** It holds tasks, leases, releases and permissions, because these need transactions.
- **Time-series store:** It holds telemetry. I keep one-second data for 7 days and one-minute data for a year.
- **Object storage:** It holds raw chunks, artifacts and tiles.
- **Event bus:** It carries telemetry and state changes, keyed by vehicle or task so that order holds within one key.
- **Analytics store:** It answers coverage and lineage questions without loading the control database.

## **Architecture:**

```
 CONTROL PLANE (small, strongly consistent)
 +----------+   +-----------+   +-----------+   +------------------+
 | Operator |-->| Campaign  |-->| Planner / |-->| Task DB + outbox |
 | console  |   | service   |   | scheduler |   +--------+---------+
 +----------+   +-----------+   +-----^-----+            |
                                      |                  v
                               +------+------+   +------------------+
                               | Fleet       |   | Command service  |
                               | registry    |   +--------+---------+
                               +------^------+            |
                                      |                   v
 +-----------+   telemetry     +------+------+   +------------------+
 | Dashboard |<----------------| Event bus   |<--| Vehicle gateway  |
 | + alerts  |                 +-------------+   +--------^---------+
 +-----------+                                            | cellular
 ---------------------------------------------------------|---------------
 VEHICLE                                                  v
   sensors -> recorder -> encrypted disk -> manifest -> agent
                               |                          |
                               | depot network            | small urgent clips
 ------------------------------|--------------------------|---------------
 DATA PLANE (large, immutable) v                          |
   +-------------+      +----------------+                |
   | Depot cache |----->| Object storage |<---------------+
   +------+------+      +-------+--------+
          | manifests           ^ verify
          v                     |
   +--------------------------------+   SLICE_READY   +-----------------+
   | Upload coordinator + catalog   |---------------->| Orchestrator    |
   +--------------------------------+                 +--------+--------+
                                                               v
   ingest QA -> time sync -> pose -> fusion -> labels -> change -> review
                                                               |
                    vehicles <- release service <- tile store <+
```

**Main path:**

1. An operator creates a campaign for a region. The planner turns the region into directed segments and subtracts data that is already good enough.
2. The planner groups segments into work units, and the scheduler matches units to vehicles.
3. The command service sends an assignment. The vehicle downloads an offline bundle with the route, the base map and the collection rules.
4. The vehicle records to an encrypted disk and checks quality as it drives.
5. At the depot, the vehicle uploads the missing chunks and seals each slice.
6. The coordinator verifies the slice and publishes SLICE_READY through the outbox. The pipeline starts.
7. Accepted artifacts become tile versions. A release collects tile versions, passes its gates and goes to vehicles in stages.

## **Deep dives:**

### 1. Coverage on directed segments

A polygon with a "percent covered" value is too weak for an HD map. A vehicle in the northbound lanes may not see the southbound signs. A truck may hide a curb on one pass. I therefore count passes on directed lane segments.

Each segment moves through three counts:

- **Driven:** The vehicle reports that it passed the segment.
- **Uploaded:** The slices for that pass are durable.
- **Accepted:** Quality checks confirm pose accuracy, sensor health, visibility and required conditions.

Only accepted passes complete a task. The planner subtracts the accepted passes and the pending passes from the goal, and it makes new work from what remains. A pending pass is one that is assigned, driven or uploaded and still waits for a quality result. It counts only until a time limit, so lost data returns to the plan, and data that is still on its way does not cause a second trip. A failed vehicle, a blocked road and a bad sensor all repair themselves through this one loop.

The vehicle runs light checks during the drive. It looks for dropped frames, a dirty lens, saturated images, poor pose and missing LiDAR returns. A failed segment is added to the end of the same shift, which is much cheaper than a second trip.

### 2. Dividing areas and choosing vehicles

**Dividing:** Covering a set of streets is an arc routing problem, close to the rural postman problem. It is NP-hard in general, so I use a heuristic. I cluster segments into connected units, order each unit with a greedy route plus local search, and respect turn rules. I balance units by expected time, because equal area does not mean equal work.

**Choosing:** I first filter vehicles by sensor profile, valid calibration, free disk, range, maintenance state and driver hours. I then score the pairs:

```
cost = travel time to the first segment
     + lateness penalty x priority
     + load imbalance penalty
     - benefit of staying near the vehicle's depot
```

A min-cost matching runs every few minutes for idle vehicles and at the start of each shift. For 1,000 vehicles, solving each depot or metro separately keeps the problem small. A greedy choice is an acceptable first version.

**Stability:** A plan that changes every minute confuses drivers. An accepted unit stays fixed unless a road closes, a vehicle breaks or an urgent task arrives.

### 3. Offline vehicles, leases and reassignment

Being offline is normal here, so silence is weak evidence of failure. I separate two timers:

- **Presence:** The dashboard marks a vehicle as stale after 60 seconds without a heartbeat.
- **Lease:** The assignment lasts for the shift plus a margin, and each contact renews it. A stale vehicle keeps its work until the lease ends.

An operator can end a lease early after a phone call or a breakdown report. The scheduler can also end it early for urgent work.

Reassignment raises the attempt number in one transaction. The old attempt can no longer change the task state, because each update must match the current attempt:

```sql
UPDATE task SET state = :new, version = version + 1
WHERE id = :task AND current_attempt = :attempt AND version = :seen_version;
```

A returning vehicle sends Hello with its attempt and version. If the attempt is old, the cloud tells it to stop the unit and still accepts its recordings. The coverage calculation uses any good pass, whoever made it. **State changes are fenced, and good data is always accepted.** Two vehicles on one road cost fuel, and they cannot corrupt the map.

**States:** A task moves through ASSIGNED, ACCEPTED, IN_PROGRESS, PAUSED, COMPLETED and FAILED. I add EXPIRED and CANCELLED to the assignment so that the reason for a reassignment stays visible. Finished segments survive a pause, and only the remainder is reassigned.

**Vehicle reach:** When a vehicle is silent, its last position, the elapsed time and a speed limit bound where it can be. The dashboard can show that area, which is more honest than an old dot.

### 4. Command delivery

Delivery is at least once. Exactly-once delivery over a broken network is not available, so I make the effect happen once.

1. The command row and its outbox row are written in one transaction.
2. A relay sends the command and retries with backoff and jitter until the expiry time.
3. The vehicle saves the command to disk and replies RECEIVED.
4. The vehicle checks the command and its local state, then replies APPLIED or REJECTED.
5. A repeated command_id returns the stored reply.

The console shows RECEIVED and APPLIED as different states. Commands that replace each other, such as a new route, carry a version, and the vehicle ignores older versions. An expired command is dropped, so a vehicle that reconnects after six hours does not follow an old route.

**Safety boundary:** Allowed commands change assignments, recording settings and upload order. No command can steer, brake or disable a safety function. The onboard software validates each command and may refuse it. Software updates use a separate signed path and apply only when the vehicle is parked.

### 5. Upload protocol

**On the vehicle:** The recorder writes each stream to an append-only file and flushes every second. When a chunk closes, the agent computes its sha256 and writes a manifest row to a local journal. After a power cut, the agent scans the last open chunk and truncates it at the last valid record.

**Transfer:**

1. The agent registers the slice and its chunk list. The coordinator returns the missing chunks.
2. The agent asks for grants in batches. Each URL allows one object key for a short time.
3. Chunks go straight to object storage, or to the depot cache first. The storage service checks the checksum on write.
4. The agent seals the slice. The coordinator compares the manifest with stored sizes and checksums.
5. One transaction marks the slice READY and writes the outbox event.
6. The agent receives a signed durable receipt. Only then may it delete the local copy.

**Depot cache rule:** A cached copy is not a durable copy. The vehicle may leave the depot after the cache confirms a chunk, but it keeps its own copy until the receipt arrives. The disk has room for more than a week of data.

**Duplicates:**

| Case | Action |
|---|---|
| Same key and same hash | Return success and write nothing. |
| Same key and a different hash | Quarantine both and raise an alert, because this means corruption or an agent bug. |
| Same road from another vehicle | Keep both, because it is a separate observation. |

Content hashes catch retries and copied files. They do not find similar scenes, because two real recordings never match byte for byte.

**Order of upload:** Small, valuable data goes first. The order is manifests and pose data, then clips that show a map change, then slices for late campaigns, then the rest. A slice becomes ready alone, so the pipeline does not wait for a full 900 GB drive.

### 6. From slices to map tiles

| Stage | Work | Gate |
|---|---|---|
| Ingest QA | Check gaps, dropped frames and file health | Missing data below a limit |
| Time sync | Put all sensors on one clock | Residual offset below a limit |
| Calibration check | Compare camera and LiDAR alignment | Alignment error below a limit |
| Pose | Combine GNSS, IMU, wheel data and scan matching, then close loops across passes | Pose uncertainty below a limit |
| Fusion | Align many passes and remove moving objects | Passes agree within a limit |
| Labels | Models propose lanes, signs and curbs, and people review uncertain cases | Sampled review accuracy |
| Change detection | Compare with the base release | Evidence from enough passes |
| Tile QA | Check lane links, borders and traffic rules | All hard rules pass |

**Time matters:** At 15 m/s, a clock error of 10 ms moves a point by 15 cm. Sensors therefore need a shared hardware clock and capture times. The arrival time at the computer is too noisy.

**Position matters:** GNSS is weak between tall buildings. A pose must carry an uncertainty value, and a segment with poor pose is sent back for another pass or joined through loop closure.

**Running the stages:** Each stage reads immutable inputs and writes a new artifact. A retry finds the existing artifact by its key and stops. Priority queues keep an urgent change ahead of a city backlog. The jobs can run on low-cost machines that may be interrupted, because each stage saves its progress.

### 7. Release and rollback

A tile version never changes. A release is an ordered list of (tile_id, version) pairs plus a schema version. Promotion changes one pointer in a transaction, and rollback points back to the earlier release.

Neighboring tiles must agree at their borders. Each tile stores a hash of its border lanes, and the release build fails if two neighbors disagree.

A release goes through automatic checks, replay in simulation, a small group of vehicles and then each region. A vehicle downloads the changed tiles, checks the signature and switches only at a safe point such as the start of a trip. It uses one release for the whole trip, so it never mixes versions.

**Bad calibration found late:** Lineage gives a direct answer. I mark the calibration as bad, find each slice that used it, and find every artifact and tile that used those slices. I roll back the affected tiles by building a new release with their last good versions. I then reprocess with a corrected calibration or collect the road again. A new release is safer than reverting the whole city, because other good changes stay live.

### 8. Security and privacy

- Each vehicle has its own key in secure hardware and a short-lived certificate. A stolen vehicle is revoked alone.
- Stored data is encrypted on the vehicle, in the depot cache and in object storage, and the keys are rotated on a schedule.
- Upload grants cover one key, one method and a few minutes. A vehicle cannot list or read stored data.
- Roles are separate for dispatch, map editing, release approval and raw data access. Policies also limit access by region or project.
- Faces and license plates are blurred early in the pipeline. Original images sit in a restricted area with short retention.
- Every command, assignment change, raw data read and promotion writes an audit record in append-only storage.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Depot upload for raw data | It is the only path with enough bandwidth | Data is hours old | Use cellular for more clips if links become much faster |
| Long leases | Few false reassignments in dead zones | A broken vehicle may hold work for hours | Shorten leases for urgent tasks |
| Accept duplicate collection | Simple and always available | Some wasted driving | Add tighter coordination if overlap passes about 5 percent |
| At-least-once with idempotency | It works on weak networks | Each consumer needs a dedupe key | I would keep it |
| Strong consistency for tasks | One clear owner per task | A regional database outage stops new assignments | Vehicles keep working offline, so this is acceptable |
| 64 MB chunks | A retry costs about 2 s at 250 Mbps | About 14 million rows per day | Use larger chunks on stable depot links |
| Ten-minute slices | Early processing and small retries | Stages must join slices of one drive | Use longer slices if joins become costly |
| Keep 10 percent after 30 days | Far lower storage cost | Some old raw data cannot be reprocessed | Keep all data for rare roads and disputed tiles |
| Tile versions in a release | Fast release and exact rollback | Border checks are needed | I would keep it |

**Build or buy:** I would use a managed object store, event bus and workflow engine. I would build the planner, the vehicle agent and the release gates, because they hold the domain logic.

## **Failure modes and monitoring:**

| Failure | How it is seen | Response |
|---|---|---|
| Vehicle loses network | No heartbeat for 60 s | It continues from its offline bundle, and telemetry is stored and sent later |
| Vehicle breaks down | Health event, driver call or lease end | Reassign the remaining segments and collect the disk by hand |
| Disk nearly full | Free space below one shift | Stop new assignments and send the vehicle to a depot |
| Disk is lost | Slices never seal | Segments stay unaccepted, so the planner schedules them again |
| Chunk damaged in transfer | Checksum mismatch | Send that chunk again |
| Coordinator fails during a seal | Slice stays in the sealing state | Repeat the seal, which is idempotent |
| Depot link fails | Backlog age rises | Send vehicles to another depot, or ship disks |
| Many vehicles reconnect together | Connection spike | Use random delays, admission limits and batched telemetry |
| Bad agent release | Error rate rises for one software version | Stop the staged rollout and restore the old version |
| Calibration drift | Alignment error rises for one vehicle | Block the vehicle from new tasks and hold its slices |
| Pipeline backlog | Queue age rises | Add workers and process by priority |
| Bad map release | Canary vehicles report mismatches | Roll back the release pointer |
| Control region is down | Health checks fail | Fail over to a synchronous replica while vehicles keep recording |

**Key metrics:**

- **Outcome:** Accepted segment passes per vehicle hour is the main number. It drops when planning, sensors, upload or processing goes wrong.
- **Freshness:** I track the time from capture to durable, to accepted and to released, at the 50th and 95th percentiles.
- **Coverage:** I track the gap between driven and accepted passes, split by reason.
- **Control:** I track acknowledgement delay, share of vehicles online, task completion rate, lease expiries and duplicate work.
- **Upload:** I track upload success rate, backlog in bytes and age, checksum failures, resumed uploads and days of free disk.
- **Pipeline:** I track queue age, failures by stage, compute cost per accepted km and review rejections.
- **Map:** I track vehicle-reported mismatches per 1,000 km and rollbacks.

**Alerts:** I page someone for a threat to durability, a stalled release rollback or a fleet-wide loss of contact. A single offline vehicle goes to the operations queue and does not page.

**Reconciliation:** A daily job compares the vehicle manifests, the catalog and object storage. It finds missing chunks, orphan objects and slices that are stuck.

## **Follow-ups:**

These are practice questions. The source reports none.

1. **A vehicle has been silent for three hours. What do you do?** I mark it stale after one minute and keep its lease until the shift margin ends. I call the driver if health data was already poor. For urgent work, I raise the attempt number and send another vehicle. If the first one returns, its data still counts.
2. **How do you know that an area is covered?** I compare the accepted passes on each directed segment with the goal. A pass counts only if pose, sensors and visibility pass their checks. I also sample accepted segments for human review, because the checks can be wrong.
3. **A calibration error appears after two weeks. What now?** I follow lineage from the calibration to slices, artifacts and tiles. I publish a release with the last good versions of those tiles. The raw data is still in the 30-day window, so I can reprocess it.
4. **A road closes today. How fast can the map show it?** The vehicle sends a small clip and a structured observation over cellular. A second observation or a person confirms it. The result goes into a separate alert layer with an expiry time in about 15 minutes. The base map changes later through the normal gates.
5. **How do you publish while vehicles drive?** Tiles are immutable, and each vehicle stays on one release for a trip. It downloads the next release in the background and switches at a safe point. Old releases stay available until no vehicle uses them.
6. **What changes if robotaxis collect the data?** Rider trips come first, so collection becomes opportunistic. The vehicle compares the world with its map and uploads only differences and missing coverage. The planner may suggest routes for empty vehicles. Dedicated vehicles then serve new areas and gaps. Sampling also becomes biased toward popular roads, so I track freshness on each segment.
7. **The fleet grows ten times. What breaks first?** Raw data becomes 9 PB per day and 833 Gbps on average. Depot links, storage cost and compute break before the control plane does. I would add onboard selection, regional storage and processing near the data. Telemetry would still be only 5 MB/s.
8. **How do you treat faces and plates?** I blur them early, keep originals in a restricted area for a short time, and log each access. Map outputs hold road features and no images of people.

## **What a strong answer shows at each level:**

The reports do not state a level. This guide is written for practice.

- **L4:** The candidate separates control traffic from bulk data and computes that cellular is too slow. They design resumable uploads with checksums and idempotent commands. They draw a clear data model and handle an offline vehicle.
- **L5:** The candidate also drives the scope and picks the deep dives. They fence stale assignments, define completion by accepted coverage and explain the durable receipt. They design lineage, immutable versions and rollback, and they defend each trade-off with numbers.
- **L6:** The candidate also connects the design to the business and the map. They compare dedicated vehicles with robotaxis, set retention from cost, and choose accepted passes per vehicle hour as the main metric. They plan a staged delivery, name the riskiest assumption and set clear lines between teams.

**Common mistakes:**

- The candidate gives a ride-dispatch design with moving dots and never discusses map quality.
- Raw sensor bytes pass through an application server or the event bus.
- A short heartbeat timeout reassigns work whenever a vehicle enters a tunnel.
- A task is marked complete when the driver finishes, before anyone checks the data.
- The candidate waits for a reaction from a quiet interviewer. A better move is to offer a choice, such as "I can go deeper on coverage or on upload recovery."
