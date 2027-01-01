# o046 answer: Grid demand response: monitor and control device power use

**Short version:** Keep two separate paths. The control path stores policies and turns them into one versioned desired state per device. A device pulls the latest state when it reconnects, so it never replays old commands. The telemetry path assumes that every message can be late or repeated, so every write is an overwrite by key. A device keeps itself safe without the cloud, and the service says "unknown" when it does not know.

**Plan for 60 minutes:** Spend 7 minutes on scope, 5 on arithmetic, 6 on the API and data, 12 on the diagram, 22 on deep dives, and 8 on failures and questions. Do not draw before the scope is agreed. One candidate in the reports was interrupted and asked to start again for jumping into a design too early. Some interviewers say very little, so after each part I name two possible next topics, ask which one matters more, and continue with my own choice if no answer comes.

**First decision:** I ask whether an outside request starts a reduction (Form A) or whether the system detects the overload itself (Form B). Form B adds a control loop on top, and the delivery to devices stays the same. The sections below follow Form A, and deep dive 7 adds the loop.

## **Clarify:**

| Question | Answer that I assume |
|---|---|
| Who starts a reduction, a team or the system? | A team does, through an API. Automatic shedding later becomes another client of that API. |
| Is usage power or energy? | I store both. Power is in watts, and energy is in watt-hours. |
| What does "reduce" mean? | It means a percentage below the device's baseline for that hour. |
| Must the reduction happen? | No. It is a request, and local safety wins. |
| How many devices are there, and how often do they report? | There are 10 million devices, and each one reports once a minute. |
| How fast must control be? | Online devices get a policy within 60 seconds at the 99th percentile. In Form B, measured demand falls within 2 minutes after it crosses the warning level. |
| Which limits does each device have? | A charger has a deadline and an amount of energy still needed. A refrigerator has a safe temperature range. |
| How long do outages last? | Most last minutes. The device buffer covers 7 days. |
| Does this replace grid protection? | No. Local equipment that reacts in milliseconds does that. |

**In scope:** Policies, delivery, status, usage collection and charts are in scope.

**Out of scope:** Billing, customer enrollment, device firmware updates and electricity market bids are out.

**The sentence to say aloud:** "No cloud design can reach a device that is disconnected. So I will send policies early, make them expire on the device, and report honestly what I do not know."

## **Scale:**

**Telemetry:**

- 10M devices / 60 s = about 167,000 readings per second.
- 167,000 x 100 B = 16.7 MB/s of input.
- 10M x 1,440 minutes = 14.4 billion readings per day, which is 1.44 TB per day before compression.
- If columnar storage compresses this 10 times, 30 days take about 4.3 TB, or 13 TB with three copies.

**Charts:**

- There are 20 regions x 50 types = 1,000 series.
- Final one-minute rollups add 1,000 x 1,440 = 1.44 million rows per day.
- A chart therefore reads a tiny table. A one-day chart at one-minute steps has 1,440 points. The raw data is never scanned for a normal chart.

**Connections:**

- At 100,000 open connections per gateway, 10M devices need 100 gateways. I run 150 across three zones. If one zone fails, the other 100 gateways still carry every device.

**Policy fan-out:**

- Suppose that Seattle has 500,000 refrigerators. Delivery in 60 s needs about 8,300 messages per second.
- At 500 B per message, that is about 4.2 MB/s. Fan-out is easy, and correctness is the hard part.

**Desired state:** 10M rows x 300 B = 3 GB, so it fits in a small sharded database with a cache.

**A six-hour regional outage:**

- 500,000 devices x 360 readings = 180 million buffered readings, or 18 GB.
- If they drain over 30 minutes, the extra load is 100,000 readings per second, or 10 MB/s. This is 60% above the normal global rate, so the drain must be paced.

**Device buffer:** 1,440 readings x 100 B = 144 KB per day, so 7 days take about 1 MB of flash.

## **API:**

**For internal teams:**

```text
POST /v1/policies
  Idempotency-Key: <uuid>
  {
    "selector": {"region": "seattle", "device_type": "refrigerator"},
    "reduction": {"kind": "percent_of_baseline", "value": 20},
    "start": "2026-10-20T17:00:00Z",
    "end":   "2026-10-20T19:00:00Z",
    "priority": 50,
    "max_unconfirmed_run_s": 3600
  }
  -> 201 {"policy_id": "p1", "revision": 1, "matched_devices": 500000}

PATCH /v1/policies/{id}        If-Match: <revision>   (change or cancel)
GET   /v1/policies/{id}/status -> counts per state, coverage, estimated MW
GET   /v1/policies/{id}/devices?state=UNKNOWN&cursor=...
GET   /v1/usage?region=&device_type=&start=&end=&resolution=1m&metric=power|energy
GET   /v1/usage/stream?region=&device_type=           (server-sent events)
GET   /v1/devices/{id}/usage?start=&end=              (one device)
POST  /v1/policies:dryRun      -> matched devices and expected MW
```

- The idempotency key is unique per team. A repeat with the same body returns the first result, and a repeat with a different body returns 409.
- `If-Match` stops two editors from overwriting each other.
- `dryRun` lets a team see the size of an action before it happens.

**For devices, over MQTT with TLS:**

```text
device -> hello      {device_id, session_id, applied_version, clock, buffer_depth}
server -> desired    {epoch, version, issued_at, segments: [{from, to, mode, cap_w, policy_ids}], signature}
device -> report     {epoch, version, state: RECEIVED|APPLIED|REJECTED, reason, at}
device -> limits     {energy_needed_wh, ready_by, max_w}   charger, when a car connects or the plan changes
                     {temp_c, safe_max_c}                  refrigerator, with its readings
device -> telemetry  [{session_id, seq, interval_start, avg_w, energy_counter_wh}]
server -> telemetry_ack {session_id, up_to_seq}
```

## **Data model:**

| Record | Key | Main fields | Store |
|---|---|---|---|
| Device | device_id | region, type, capabilities, critical flag, certificate, metadata version | Relational, cached |
| Policy | policy_id | team, selector, reduction, window, priority, revision, status | Relational |
| Outbox | event_id | policy_id, revision, sent flag | Same database as Policy |
| Desired state | device_id | epoch, version, segments | Relational, sharded by device |
| Device limits | device_id | energy still needed, ready_by, temperature, safe range, updated_at | Key-value store |
| Execution | (policy_id, device_id) | state, reason, version, updated_at | Wide-column store |
| Reading | (device_id, session_id, seq) | interval_start, avg_w, energy counter, region, type | Columnar time-series store sorted by device and time, then object storage |
| Partial rollup | (region, type, minute, partition) | sum_w, energy_wh, devices_seen, revision | Columnar store, short retention |
| Final rollup | (region, type, minute) | sum_w, energy_wh, devices_seen, devices_expected, provisional | Columnar store, read by charts |
| Audit | append only | actor, action, before, after, time | Object storage with write-once retention |

**Why these stores:** Policies need transactions and are few. Readings are many, arrive in time order and never change. One database would serve one of the two badly.

**Region at event time:** Each reading is stored with the region and type that the device had at that moment. If a device moves later, old charts stay correct.

## **Architecture:**

```text
CONTROL PATH
 teams --> Policy API --> Policy DB + outbox --> Evaluator --> Desired-state DB
 auto-shed --^  (auth, limits, audit)            (selector, conflicts,   |
                                                  baseline to cap)       v
                                                                   Delivery service
                                                                         |
                                                              +----------v---------+
                        device agent  <==== MQTT over TLS ===>|  Regional gateways |
                        - safety limits                       +----------+---------+
                        - saved desired state                            |
                        - 7-day buffer                   reports         |  telemetry
                                             +-----------<---------------+
                                             v                           v
                                     Execution store              Durable log (by device_id)
                                             |                           |
TELEMETRY PATH                               v                    Stream processor
                                       Status counts              (validate, dedupe, roll up)
                                                                   |        |         |
                                                                   v        v         v
                                                             Raw store   Rollups    Alerts
                                                                 |          |
                                                          Object storage  Usage API --> charts
```

**One control request, end to end:**

1. The API checks that the team may act on this region and type. It writes the policy and an outbox row in one transaction.
2. The evaluator reads the outbox. A scheduler also wakes it 24 hours before the start of any policy that was created earlier than that. It finds matching devices, joins all the policies that apply to each one, and writes a new desired state with the next version.
3. The delivery service pushes the state to online devices. It does nothing for offline devices, because their row is waiting.
4. The device checks the signature, version and safety limits. It saves the state to flash and then reports RECEIVED.
5. At the start time the device acts by its own clock and reports APPLIED.
6. Readings show whether the group really used less.

**Regions:** Each region runs its own gateways, log, evaluator and databases. The global layer only routes API calls. A failure in one region cannot stop control in another.

## **Deep dives:**

### 1. Desired state in place of a queue of commands

A command queue breaks when a device returns after an outage. It would replay "reduce", "cancel" and "reduce more" in order, and some of them are expired.

I store one complete snapshot per device. It lists what the device should do over the next 24 hours, as time segments that do not overlap. Three rules make it safe:

- **Absolute values:** A segment says "cap at 40 W". It never says "reduce by another 10%", because running that twice changes the result.
- **Rising versions:** The device saves the last version that it accepted and rejects anything older. Repeated delivery is harmless.
- **Expiry on the device:** Every segment has an end time. A newer version does not give permission to run an expired segment.

A cancellation is just a new snapshot without that policy.

### 2. Offline behavior

| Situation | What happens |
|---|---|
| Policy received, then the device goes offline | It starts on time by its own clock. |
| Policy created while the device is offline | It waits in the desired state. The device gets it on return if the window is still open. |
| The window closed before the return | The snapshot no longer contains it. The status is EXPIRED, because the service never sent the policy. |
| Policy cancelled while the device is offline | The device may still run it. The limit on unconfirmed running stops it after 60 minutes. |
| The clock cannot be trusted | The device does not start new segments. It returns to normal operation and reports the reason. |

**Early delivery:** I send a policy up to 24 hours before its start. This is the best protection against a fragile network, because the device only needs one good connection in that period.

**The 60-minute limit:** The clock starts at the policy start or at the last server contact, whichever is later. Any message from the server renews it. A device that went offline at 16:00 can therefore run a 17:00 policy until 18:00. A short limit makes missed cancellations less harmful. A long limit keeps more devices in the program during an outage. The team can set the limit per policy.

**Reconnect order:** The device authenticates, sends `hello` with its applied version, receives the latest snapshot, and only then uploads old readings. Control messages have their own queue, so a backlog of readings cannot delay them.

### 3. What the status really means

```text
QUEUED --> DELIVERED --> APPLIED --> COMPLETED
   |           |            |
   |           +--> REJECTED (safety, not capable)
   |           +--> UNKNOWN  (start time passed, no report for 3 minutes)
   |                    |--> APPLIED, COMPLETED or REJECTED after a late report
   +--> UNKNOWN (sent, but no RECEIVED report came back)
   +--> EXPIRED (window closed, and the policy was never sent)

An APPLIED device that goes silent during the window also moves to UNKNOWN.

A replaced or cancelled policy moves to SUPERSEDED once the device accepts the new version.
```

Interviewers often ask for the life of a command as a simple chain: issued, delivered, acknowledged or expired. My QUEUED is "issued", DELIVERED is "delivered", and APPLIED is the acknowledgment that matters. This is what happens when the device is offline at each step:

| Offline when | What the service does | What the device does | Final status |
|---|---|---|---|
| The command is issued | It keeps the desired state and sends nothing | It continues normally | DELIVERED on return, or EXPIRED if the window has closed |
| After delivery, before the start | It waits | It starts on time by its own clock | UNKNOWN after the start, until a report arrives |
| During the window | It sees silence after APPLIED | It continues until the segment ends or the 60-minute limit | UNKNOWN, and COMPLETED after a late report |
| At the end, and it returns later | It sends the newest snapshot, which has no old segment | It has already stopped by its own clock | COMPLETED after its late report |

- **DELIVERED:** This state comes from the device's RECEIVED report. A broker acknowledgment proves only that a message moved.
- **APPLIED:** The device says that it changed its settings.
- **UNKNOWN:** This is a real state. The service never turns it into success or failure by guessing. A policy that was sent without a reply is UNKNOWN and not EXPIRED, because the device may have run it.
- **Measured effect:** This belongs to the group. One refrigerator turns its compressor on and off, so a low reading for one device proves little.

### 4. Overlapping policies

The evaluator is a pure function of the device and its active policies, so running it twice gives the same answer. The order is fixed:

1. The device's safety limits always win.
2. The policy with the higher priority wins.
3. At equal priority, the stricter cap wins.
4. If caps are equal too, the lower policy ID is recorded as the owner.

Reductions do not add up. Two policies of 20% give 20%, unless a team asks for 40% directly.

Membership is evaluated again when a device is added or moved, so a new refrigerator in Seattle joins an active policy.

### 5. Turning a request into watts

A percentage needs a baseline. The first version uses the median use of the same hour and weekday over the last four weeks, per device. It skips hours that had a policy, because those readings are already reduced. New devices use the median of their type and region.

**Worked example:** Seattle has 500,000 refrigerators at an average of 50 W, so the group uses 25 MW. A team wants to remove 5 MW.

- A 20% cut would give 25 x 0.20 = 5 MW if every device took part.
- Suppose that 94% are online and 90% of those comply. The expected result is 5 x 0.94 x 0.90 = 4.23 MW.
- To reach 5 MW, the request must be 5 / (25 x 0.94 x 0.90) = 23.6%.

The API returns this estimate in `dryRun`. During the policy, the service compares measured use with the baseline every few minutes and reports the gap.

**Device capability:** A refrigerator cannot hold an exact wattage. An adapter for each type turns the cap into something that the device can do, such as a slightly higher temperature or a delayed defrost. The device refuses when its temperature reaches the food safety limit.

### 6. Telemetry that survives retries and long delays

**On the device:** The device writes each reading to flash before it sends it. It deletes a reading only after the server confirms durable storage. If the buffer fills, the device merges old minutes into 15-minute readings and reports the lost detail. A merged reading lists the sequence numbers that it replaces. The server can then skip it for minutes that it already stored, which happens when only the acknowledgment was lost.

**On the server:** Delivery is at least once. The key (device_id, session_id, seq) removes repeats. The session ID changes when the device loses its counter, for example after a reset.

**Rollups without double counting:** A processor that adds each message to a total is wrong after a retry. My processor works in two steps:

1. The log is partitioned by device. Each partition keeps the latest value per device and minute for the last 2 hours. With 16 B per entry, that is 10M x 120 x 16 B = 19.2 GB over 256 partitions, or 75 MB each.
2. Each partition writes its own partial sum for (region, type, minute) and overwrites its earlier value. The 256 partitions are spread over 20 regional logs, so an average region has about 13. A merge job adds a region's partials into one final row per minute, and it overwrites that row when a partial changes. Charts read only the final rows.

After a restart, a worker rebuilds its 2-hour state from the log and writes the same value again, so the chart does not change. This also avoids a hot partition for a popular group such as Seattle refrigerators.

**Readings older than 2 hours:** They go straight to the raw store, and their minute is marked dirty. A batch job recomputes dirty minutes from deduplicated raw data every 10 minutes, and its result replaces the final row. The stream no longer writes to minutes that old.

**Power and energy:** Average watts for a minute can be summed across devices. Watt samples summed over time are not energy. For energy, I subtract readings of the cumulative counter. If ten minutes are missing, the counter still gives the right total for the gap, although the shape inside the gap is lost.

**Honest charts:** Each point carries `devices_seen`, `devices_expected` and `provisional`. A drop in reporting must not look like a drop in use. The chart shows a gap or a shaded estimate, and it never shows zero for missing data.

### 7. Automatic shedding (Form B)

This is the form of the written prompt. The loop has five steps: measure, compare, choose, send and check.

- **Signal:** Total demand comes from trusted meters at the substation, every 5 seconds. The sum over our devices misses every load that is not connected to us.
- **Trigger:** Start at 95% of the current capacity. Stop only after demand has stayed below 90% for 10 minutes. The gap prevents rapid switching. Capacity is an input that can change, for example when a power line fails.
- **Size:** Capacity is 1,000 MW and demand is 960 MW. To reach 920 MW, the system must shed 40 MW. At 7 kW per active charger and 84.6% effective response, it needs 40,000 / (7 x 0.846) = about 6,755 chargers.

**Response time:** The prompt asks me to define it, so I set a goal of 2 minutes from the warning level to lower measured demand.

| Step | Time |
|---|---|
| Three readings in a row above 95%, so that one bad reading does not trigger | 15 s |
| Choose the devices and write the policies | 15 s |
| Deliver to online devices, at the 99th percentile | 60 s |
| Devices react, and the meter shows it | 20 s |
| **Total** | **110 s** |

The distance from 95% to 100% is 50 MW. If demand climbs by 10 MW per minute, there are 5 minutes, so the loop is fast enough. It is not fast enough for a sudden failure within seconds. Local protection does that job.

**Which devices go first:** Critical equipment is never eligible. Flexible loads are ranked by how little the reduction hurts.

1. **EV chargers with time to spare:** The spare time is the time until the deadline minus the charging time that is still needed. A car that needs 14 kWh at 7 kW needs 2 hours. At 23:00 with a deadline of 07:00, it has 8 - 2 = 6 hours to spare. At 04:30 it has 2.5 - 2 = 0.5 hours. I choose the chargers with the most spare time, and I skip every charger whose spare time is shorter than the planned window plus a margin of 15 minutes.
2. **Air conditioners:** They move by a small number of degrees inside a comfort range.
3. **Refrigerators:** They can wait only while the temperature is safely below the limit. The device checks this itself and refuses when it gets close.

A device that sent no limits, or sent them long ago, counts as not available. I also rotate groups, so the same homes are not chosen every day.

**Missing readings, offline devices and no acknowledgment:**

- **Missing device readings:** I assume that the device still uses its normal power. I never count silence as savings.
- **Substation meter is silent:** With input older than 2 minutes, the controller stops making new decisions, keeps the current policies until they expire, and alerts an operator.
- **Offline device:** It gets no command, and it does not count toward the 40 MW. That is why the calculation uses the effective response of 84.6%.
- **No acknowledgment:** The policy status is UNKNOWN. I do not wait for each device. I check the substation meter after 2 minutes, and if demand fell by less than planned, I add the next group from the list.

**Recovery in steps:** When a policy ends, delayed devices all want power at once. This rebound can create a new peak.

- I return the 40 MW in four waves of 10 MW, at least 5 minutes apart. A wave starts only if the meter shows that demand plus the wave stays below 93% of capacity.
- Chargers with the least spare time return first, so nobody misses a deadline.
- Inside a wave, each device adds a random delay of up to 5 minutes.
- If demand rises again, the remaining waves wait. A charger that reaches zero spare time leaves the program and charges, and the controller chooses another device.
- A device that lost contact returns by itself when its segment ends. Its random delay is part of the segment, so offline devices do not all return in the same second.

The controller creates normal policies through the same API, so limits, audit and status all apply.

### 8. Operators, alerts and safety (Form D)

- **Anomalies:** Start with rules: a group that is far from its baseline, a device above its rated power, or a sudden loss of reports in one area. Add a learned model only when labeled incidents show that the rules miss real cases.
- **Live screens:** The usage API pushes changed rollups with server-sent events. Each value shows its age.
- **Large actions:** A policy above 50 MW from a person needs a second person to approve it. The automatic controller cannot wait for that, so operators approve its maximum in advance. A limit on megawatts changed per minute applies to everyone, including the automatic controller.
- **Critical loads:** The rule is checked in three places: the API, the evaluator and the device.
- **Trust:** Each device has its own certificate. Snapshots are signed by a key that the gateways do not hold, so a stolen gateway cannot invent commands.
- **Actions that are not safe to repeat:** Opening a breaker is one example. These need a command ID, an expected current state and a short expiry. After a timeout, read the state before any retry. Nobody can promise that a physical action happens exactly once.

### 9. Failover without old commands

If a region promotes a database copy that is behind, versions could go backward. A device at version 12 would reject the new version 11, or accept an old plan with a reused number.

I use synchronous replication inside a region, so normal failover loses nothing. For a disaster copy in another region, which is behind by seconds, promotion raises an `epoch`. Devices compare (epoch, version), and the store rejects writers with an old epoch. This also stops two evaluators from both acting as the leader.

After promotion, the evaluator rebuilds every desired state from the policies. Teams see any recent policy that was lost, because a check compares the policies with the audit log, which is copied to a second region before the API confirms a write.

### 10. The real-time usage dashboard

This is the reported follow-up. The path is device, ingestion, time-series store, aggregation, and push to the browser. Most parts exist already.

1. **Ingestion and aggregation:** The stream processor of deep dive 6 writes one row per region, type and minute. That is only 1,000 series, so the dashboard never scans raw readings for a group.
2. **First load:** The browser asks for the last hour and gets 60 points per series from the final rollups.
3. **Live updates:** It then opens a server-sent event stream from the last point that it has. The usage API reads each changed row once and sends it to all viewers of that series, so 2,000 viewers cost no extra database reads.
4. **Reconnect:** The browser sends the ID of its last event and receives the rows that changed since then. A changed point replaces the old one, because each row has a revision.
5. **Long ranges:** Thirty days at one-minute steps have 43,200 points. I keep 15-minute rollups as well, which gives 2,880 points.
6. **One device:** The raw store is sorted by device and time, so one day of one device is a short read of 1,440 rows. For a live view, the API subscribes to the readings of that device only while somebody watches it.

**What the chart must say:** Each point shows how many devices reported out of how many were expected. New points are provisional. A gap stays a gap. The screen also shows the age of the newest data, because a frozen chart looks like a calm grid.

**How fresh it is:** Devices report once a minute, so a faster screen needs faster reports. During a policy, a sample of 1% of the chosen devices can report every 5 seconds. For 500,000 refrigerators that is 5,000 / 5 = 1,000 extra readings per second.

## **Trade-offs:**

| Decision | Choice | Cost |
|---|---|---|
| Commands or desired state | Desired state | It needs a row per device and an evaluator. It loses intermediate steps, which this task does not need. |
| Resolve conflicts in the cloud or on the device | In the cloud | A device offline has the last resolved plan only. In return, device code stays simple. |
| One message per device or one per group | One per device | It sends 500,000 messages, but it gives exact status and personal caps. A group topic is a useful fast path for emergencies. |
| Limit on unconfirmed running | 60 minutes | Some willing devices leave the policy during a long outage. |
| Report every minute or every second | Every minute | Fast changes are invisible. A sample of devices can report faster during a policy. |
| Fresh or complete charts | Fresh and marked provisional | Users see recent points change. |
| Consistency | Strong for policies, eventual for devices and charts | The status page can lag behind the real world. |
| Start shedding at 95% or later | At 95% | Some reductions turn out to be unnecessary. In return, the 2-minute loop has time to work. |

**The main trade-off:** During a network split, local safety and expiry still hold. New central decisions and complete charts cannot be guaranteed.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Regional network outage and return | A reconnect storm hits TLS and the gateways | Devices wait a random time over 5 minutes, which gives 500,000 / 300 = about 1,700 connections per second. Gateways also limit new connections. |
| Telemetry backlog | Fresh data waits behind old data | The device sends new readings first and drains the buffer at a rate that the server sets. |
| Evaluator crash | New policies are not expanded | The outbox still holds the work, and another worker repeats it safely. |
| Gateway crash | 100,000 devices disconnect | They reconnect elsewhere. Gateways hold no state that is needed later. |
| Bad policy | Too many devices react | Dry run, approval, rate limit, and one action that cancels all policies from a team. |
| Stream processor falls behind | Charts are old | The log holds 7 days. The chart shows its age, and autoscaling adds workers. |
| Wrong device clock | Policies start at the wrong time, and readings land in the wrong minute | `hello` compares clocks. Readings with a large offset are marked and kept out of rollups until corrected. |

**Metrics for the control path:** Track time from policy creation to RECEIVED and to APPLIED, the share of UNKNOWN devices, stale versions, safety rejections by type, and the measured reduction against the expected one.

**Metrics for the telemetry path:** Track log lag, duplicate rate, late readings by age, dirty minutes waiting, buffer depth and chart coverage.

**Pages for a human:** Page when fewer than 95% of online devices report APPLIED or REJECTED within 3 minutes of the start, when coverage in a region falls quickly, or when any policy matches a critical device.

**Testing:** Run a device simulator that drops, repeats and reorders messages. Check three facts after every run: no expired segment ran, no version went backward, and rollups equal a recount of the raw readings.

## **Follow-ups:**

1. **A policy is cancelled while devices are offline:** They cannot know. A device that already has the policy may run it for up to 60 minutes after the start or the last contact. The status shows how many devices are in this position.
2. **Two teams overlap:** Safety wins, then priority, then the stricter cap. Both teams can see which policy owns each device.
3. **A region returns after six hours:** Connections break first, then ingestion. Random delays protect the first, and paced uploads protect the second. Control state is sent before any backlog.
4. **The system asked for 5 MW and got 4 MW:** Compare the group with its baseline and check coverage first, since missing reports can look like savings. Then raise the percentage or add another device type. A random holdout group that gets no policy gives a better estimate than history alone.
5. **All devices finish together:** The rebound can create a new peak, so release them in waves with random delays.
6. **A sample is three days late:** It goes to the raw store, its minute becomes dirty, and the batch job rewrites that rollup.
7. **A clock is wrong by 20 minutes:** The server sees it in `hello` and sends the correct time. The device does not start new segments until its clock is fixed.
8. **Stolen team credentials:** The team can act only on its own regions and types. The megawatt limit, the approval rule and the audit log bound the damage, and critical loads stay out of reach.
9. **Failover loses writes:** The epoch rises, the evaluator rebuilds desired states from policies, and devices never treat an old plan as a new one.
10. **Ten times more devices:** Readings reach 1.67 million per second. I add regions as independent cells, let home hubs combine readings, and report only on change for steady devices. Rollup size stays the same, because the number of regions and types did not grow.
11. **Which chargers wait:** I sort by spare time, which is the time until the deadline minus the charging time still needed. I take the chargers with the most, and I skip any charger that cannot finish after the window. The charger checks its own deadline again and refuses if needed.
12. **Demand did not move:** I trust the substation meter and not the count of acknowledgments. I check whether the meter data is fresh and how many devices are UNKNOWN. Then I send the next group and alert an operator when two groups in a row have no effect.

**Neighbor questions in this bank:** o057 (IoT log platform) goes deeper on buffered uploads. o058 (metrics monitoring) goes deeper on rollups and alerts.

## **What a strong answer shows at each level:**

| Level | Signals |
|---|---|
| Mid-level | Asks for scale, defines usage, and asks whether the system or an outside request starts a reduction. Separates control from telemetry. Uses a buffer, retries and keys for duplicates. Has a working chart path. |
| Senior | Sets a detection-to-action time and shows that the steps fit in it. Uses device limits such as a charging deadline. Chooses desired state with versions and expiry, and explains why replaying commands fails. Separates received, applied and unknown. Shows how late data corrects a rollup without double counting. Plans for the reconnect storm. |
| Staff | Sets the contract first: a request is not a guarantee. Covers limits on unconfirmed running, the rebound, measured effect against a baseline, limits on harm, epochs during failover, and the line between the cloud and local protection. Says which guarantees are impossible. |

**Common mistakes:**

- The candidate starts to draw before agreeing on the scope.
- The design treats a broker acknowledgment as proof that power use fell.
- The design replays a queue of old commands after a reconnect.
- The chart shows zero for devices that did not report.
- The design restores all delayed devices at once.
- The whole answer covers dashboards and gives control two minutes.
