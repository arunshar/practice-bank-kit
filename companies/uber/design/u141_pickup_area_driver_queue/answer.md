# u141 answer: Live driver queue for each pickup area

**Short version:** Put all events of a driver into one log partition. A first stage, split by driver, turns noisy positions into clean "join" and "leave" messages. A second stage, split by area, applies them to one Redis sorted set for each area. The sort value is the server time of the qualified entry, so a late message still gets the right place. Each stay has a number, and this number makes repeated and late messages harmless. Reads go to Redis only.

**Opening point:** The data is small, because 100,000 members need about 20 MB. The work lies in deciding who is in the area and in keeping a fair order when events are noisy.

**Plan for the round:** The source suggests about 5 minutes for requirements, 5 for the data model and 5 for the API. It then gives 15 to 25 minutes to the main design and 15 to 20 to scaling and trade-offs.

## **Clarify:**

| Question | Default |
|---|---|
| What sets the order? | First in, first out, by the time of qualified entry |
| When does a driver qualify? | The driver is available and stays inside for 5 seconds |
| What removes a driver? | Leaving, going offline, accepting a trip, staff action or a silent phone |
| Can areas overlap? | They should not. If they do, a priority number picks one area, and the smaller area wins a tie. |
| Do readers need the whole line? | They need the length and the first drivers. A full export is a separate, slow path. |
| Does a driver who leaves and returns keep the place? | Not after a clear exit. Noise at the boundary does not count as an exit. |
| Who assigns trips? | Dispatch does. This service only offers the next driver. |

**Out of scope:** I leave out the choice of the best driver for a rider, prices and navigation.

## **Scale:**

**Events that can change a queue:**

- The source gives 100,000 drivers x 2 events per minute / 60 = 3,333 per second.
- Ten times that is 33,333. This is above the stated target of 20,000, and slightly above the 20,000 to 30,000 that the source plans for. I size for 35,000.

**Raw positions:** The source removes a driver after 15 to 30 seconds of silence. Two events per minute cannot prove that a phone is alive, because they arrive 30 seconds apart. I therefore assume a position every 4 seconds. That is 100,000 / 4 = 25,000 per second, and I plan for 50,000.

**Log partitions:** The first stage reads at most 50,000 + 35,000 = 85,000 events per second. At 5,000 per partition I need 17 partitions. I create 64, because changing the number later moves drivers between partitions.

**Redis load:** 35,000 changes + 5,000 reads = 40,000 script calls per second. If one shard handles 10,000 of them, six shards run at 67%. A load test must confirm that figure.

**Memory:** 100,000 x 200 bytes = 20 MB. Indexes, records of recent leavers and one replica might raise it to 100 MB.

**Read traffic:** 5,000 reads x 20 drivers x 80 bytes = 8 MB per second.

**Availability:** 99.9% allows about 43 minutes of downtime in a 30-day month.

## **API:**

```
GET  /internal/pickup-areas/{area_id}/queue?limit=20
     200 { area_id, queue_version, generated_at, queue_length, stale,
           drivers: [ { driver_id, position, joined_at } ] }

GET  /internal/drivers/{driver_id}/queue-position
     200 { area_id, position, joined_at, queue_version }       404 not in a queue

POST /internal/pickup-areas/{area_id}/reserve-next-driver      { request_id }
     200 { area_id, queue_version, driver_id, reservation_expires_at }
     204 no driver is waiting
POST /internal/reservations/{request_id}/release

PUT    /admin/pickup-areas/{area_id}            polygon, policy, status, version
DELETE /admin/pickup-areas/{area_id}/drivers/{driver_id}       { reason }
```

- **Formats:** Reads can use REST or gRPC. Phones send events to an ingest gateway, which writes them to the log.
- **`queue_version`:** It rises by one with each change of the area. A reader can tell which of two answers is newer.
- **`stale`:** It is true when the events behind the queue are late. I added this field to the sample response.
- **`limit`:** The service caps it at 50.
- **`request_id`:** A repeated reserve call returns the same driver while the reservation is alive.

## **Data model:**

| Store | Key | Content | Role |
|---|---|---|---|
| Relational database | area_id, version | polygon, city, priority, policy, status | Source of truth for areas, and the audit log of staff actions |
| Event log | driver_id | position, status and trip events | Durable input for 7 days, then an archive |
| Stage 1 state | driver_id | last version for each event type, status, trip state, area, `qualified_at`, stay number, last position time | Source of truth for membership |
| Redis `q:{area}` | sorted set | driver_id, sorted by `qualified_at` in milliseconds | The live line |
| Redis `held:{area}` | sorted set | driver_id, sorted by the end of the reservation | Reserved drivers |
| Redis `m:{area}` | hash | driver_id to stay number, `qualified_at` and state | Check for old messages |
| Redis `meta:{area}` | hash | version, update time, stale flag | Metadata for reads |
| Redis `where:{driver}` | string | area_id | Finds the area for a position lookup |

- **Same shard:** The four keys of one area share a hash tag, so one script can change them in one step.
- **The position key is separate:** `where:{driver}` can live on another shard, so stage 2 writes it after the script. A "leave" deletes it only if it still names the same area. Otherwise a late "leave" from the old area could erase the new one.
- **Raw and derived data stay apart:** Positions are noisy input. Membership is a decision that we made from them.
- **Removal reasons:** They are `left_area`, `offline`, `matched`, `manual` and `expired`. Staff need them to answer complaints.

## **Architecture:**

```
 Driver phones     Driver status service     Dispatch (trip events)
      |                     |                        |
      v                     v                        v
 +--------------------------------------------------------+
 | Ingest gateway: login, server time, rate limit         |
 +--------------------------------------------------------+
                            |
                            v
              [ Event log, key = driver_id ]-----> archive
                            |
                            v
 +--------------------------------------------------------+
 | STAGE 1, one worker for each driver partition          |
 |  drop old events > find area > noise rules > timers    |<-- area polygons
 |  state: one membership for each driver                 |    (versioned)
 +--------------------------------------------------------+
                            | join / leave (area, driver, stay, time)
                            v
              [ Change log, key = area_id ]-----> audit, other readers
                            |
                            v
 +--------------------------------------------------------+
 | STAGE 2, one writer for each area                      |
 |  calls one atomic script for each message              |
 +--------------------------------------------------------+
                            |
                            v
                  +-------------------+        +-----------+
                  | Redis, 6 shards   |<-------| Queue API |<-- dispatch,
                  | by area           |  read, +-----------+    airport tools
                  +-------------------+  reserve
```

**Why each key is needed:**

- **By driver first:** The events of one driver must be read in order. One worker then sees the whole story of the driver, so it can hold the rule "one queue at most".
- **By area second:** A queue belongs to an area. One writer for each area gives one clear order of changes and one place for later rules, such as a limit on the number of drivers.

**Time budget for one change:** I plan 100 ms for the gateway, 100 for the log, 200 for stage 1, 100 for the second log, 100 for stage 2 and 20 for Redis. The sum is 620 ms, which is inside the 1 to 3 second target.

## **Deep dives:**

### 1. Who is inside the area

**Finding the area:** I cover each polygon with H3 cells of about 0.1 square km. A table maps each cell to the areas that touch it. With 40 cells for each area, 10,000 areas give 400,000 entries, or about 20 MB, so every worker keeps a copy. A cell on the boundary also needs an exact point-in-polygon test.

**Rules against noise:**

| Rule | Value | Purpose |
|---|---|---|
| Entry line | The polygon | Starts the 5 second wait |
| Exit line | 30 m outside the polygon | A point between the two lines changes nothing |
| Wait before joining | 5 seconds inside and available | Ignores cars that drive past |
| Exit check | Two points in a row outside the exit line | Ignores one wild point |
| Poor position | Error radius over 50 m | Counts as a sign of life and nothing else |

**The example in the question file:** The points arrive at 0, 4, 8, 12, 16, 20 and 24 seconds. The driver joins at second 8, with a qualified time of 0. The two outside points lie within 30 m, so the driver stays in the line. A simple polygon test would remove the driver twice and send them to the end of the line twice.

**The cost of these rules:** A join becomes visible about 8 seconds after the first inside point, and a real exit takes up to about 8 seconds to confirm. I tell the interviewer that the 1 to 3 second target starts when the change is confirmed. Going offline and accepting a trip need no wait, so they act at once. Phones near a boundary can send positions every second to shorten both waits.

### 2. Repeated, late and reordered events

**In stage 1:** The state keeps the last version for each event type. An event with the same or an older version of its type is dropped.

**A trap in the common rule:** A simple rule drops every event that is older than the last event of the driver. The three event types come from different systems, so this rule can lose an important one:

1. A position from 10:00:05 arrives.
2. The message "offline", created at 10:00:03, arrives later.
3. The simple rule drops it, and an offline driver stays in the line.

With one version for each type, the offline message is the newest status, and it removes the driver. A driver is eligible only when the latest status is "available" and the latest trip state is "none".

**In stage 2:** Each stay in a queue has a number that rises by one for each driver. I call it the stay number, and both messages carry it.

```
join(area, driver, stay, qualified_at):
    if stay <= m[driver].stay: stop              # repeated or old
    m[driver] = (stay, qualified_at, queued)
    remove driver from held; ZADD q qualified_at driver
    version += 1

leave(area, driver, stay, reason):
    if stay < m[driver].stay: stop               # an older stay
    was_member = driver is in q or in held
    m[driver] = (stay, removed, reason)
    ZREM q driver; ZREM held driver
    if was_member: version += 1
```

**Trace of the delayed exit:** Driver d1 joins at 10:00, d2 joins at 10:05, and d1 is away from 10:10 to 10:11.

| Message, in order of arrival | Check | Queue |
|---|---|---|
| join d1, stay 1, 10:00 | New | d1 |
| join d2, stay 1, 10:05 | New | d1, d2 |
| join d1, stay 2, 10:11 | 2 > 1, so the time is replaced | d2, d1 |
| leave d1, stay 1 (delayed) | 1 < 2, so it is ignored | d2, d1 |

If a "leave" arrives before its own "join", the record already holds that stay number as removed. The late "join" is then ignored. Records of removed drivers stay for one hour, which is far longer than a normal delay in the log.

### 3. Which value sorts the line

| Sort value | Strength | Weakness |
|---|---|---|
| A counter of the area, given on arrival | It has no ties, and a place never gets worse | If one partition is 20 seconds late, its drivers stand behind people who came after them. |
| The clock of the phone | It is simple | The clock can be wrong or changed on purpose. |
| Server time of the qualified entry, then driver ID | Late messages get the right place, and a rebuild gives the same order | A late "join" can move another driver back by one place. |

The source recommends the counter, because raw clock times can tie. I choose the third option. The time comes from our gateway, and Redis orders equal values by the member text, so ties have a fixed result. It fits the requirement that order survives late events.

If the interviewer prefers the counter, I would hold joins for 500 ms in stage 2 and sort them before giving out numbers.

### 4. The data structure

| Operation | Redis command | Cost for $n$ drivers in the area |
|---|---|---|
| Join | `ZADD q:{a} 1773310262000 drv_101` | $O(\log n)$ |
| Leave | `ZREM q:{a} drv_101` | $O(\log n)$ |
| First 20 | `ZRANGE q:{a} 0 19 WITHSCORES` | $O(\log n + 20)$ |
| Length | `ZCARD q:{a}` | $O(1)$ |
| Position | `ZRANK q:{a} drv_101`, plus 1 | $O(\log n)$ |

- **Linked list with a hash map:** It removes a known driver in $O(1)$. It cannot give a position without a walk, and we would have to build it.
- **Only a relational database:** A query that sorts all drivers in an area for each read would compete with 35,000 changes per second.
- **Position of one driver:** `where:{driver}` gives the area, and `ZRANK` gives the place. I do not store positions, because one exit at the front changes the place of everyone behind.
- **One consistent read:** A script returns the version, the length and the first drivers together.

### 5. Reserving the first driver

Two systems can ask at the same moment. Redis runs one script at a time on a shard, so each call gets a different driver.

```
reserve(area, request_id, now):
    move each hold that ended by now back to q, with its old sort value
    if request_id is known: return its driver if that hold is alive, else "expired"
    take the first driver of q; if none, return empty
    move the driver to held until now + 8 s; remember request_id
    version += 1
```

- **The trip starts:** Dispatch sends a trip event. Stage 1 then emits a "leave" with the reason `matched`.
- **Nothing happens for 8 seconds:** The driver returns with the old sort value and stands in front of everyone who came later. The next reserve call does this, and a small job does it every second for reads.
- **The driver says no:** The place after a refusal is a business rule, so I ask. My default keeps the place once and then moves the driver to the end.
- **The driver leaves during a hold:** The "leave" removes the hold, so dispatch must not trust the hold alone.

**Final guard:** Redis can lose the last writes during a failover. Dispatch therefore assigns a trip with a conditional update on the driver record, as in u071. Two holds on one driver then cannot both become trips.

### 6. Silent phones and silent pipelines

A driver leaves the line after 30 seconds without a position, which is 7 missed messages.

**The dangerous case:** If the pipeline stops for two minutes, every driver looks silent. A timer that reads the machine clock would empty all queues. My timers read the time inside the partition. The gateway writes a small time mark to each partition every second. A driver expires only when those marks have moved 30 seconds past the last position. If the marks stop, the timers stop too.

**Reads during that time:** The API sets `stale` when the newest mark is more than 5 seconds old. Dispatch can then confirm a driver's state before it assigns a trip.

**A partial failure:** One mobile network can fail in one city. If more than 30% of an area expires within one minute, I pause expiry for the area and alert the operators.

### 7. Recovery and rule changes

- **A stage 1 worker dies:** Another worker loads the last snapshot and reads the log from that point. It sends some messages again, and the stay number makes them harmless. All three event types share one log, so a second reading sees the same order.
- **Redis loses an area:** Stage 1 holds every membership with its qualified time. It sends all current "join" messages again. At 20,000 per second, 100,000 members take 5 seconds. The order is the same as before, which a counter in Redis could not promise. The area is marked as stale until all partitions report that they are done.
- **A failover loses a few writes:** A lost "leave" would keep a driver in the line, and new "join" messages cannot repair that. Stage 1 therefore repeats the recent "leave" messages too.
- **Holds after a loss:** They are gone. The final guard in dispatch covers the few seconds that they would have lasted.
- **New rules:** I run the new rules on archived events in a separate copy and compare the queues before I switch.

## **Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Live queue | Updated with each event | Computed on each read | 5,000 reads per second must not scan positions. |
| Stages | Driver first, then area | Driver workers write to Redis directly | The second stage gives one writer and a change log for each area. |
| Delivery | At least once, with safe repeats | Exactly once through log transactions | Transactions add a commit delay, and the stay number already removes repeats. |
| Noise rules | 5 second wait and 30 m margin | React to each point | A fair line matters more than a few seconds. |
| Move between areas | A very short overlap is allowed in reads | Wait until the old area confirms | The wait adds a round trip. Stage 1 still holds one membership, and dispatch has the final guard. |

**A smaller first version:** With this sort value and the stay number, messages of different drivers can arrive in any order. Stage 1 could therefore call the Redis scripts itself. I would start that way for a few airports, and add stage 2 when area limits or a change log are needed.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Repeated or late event | None | The version check in stage 1 or the stay check in stage 2 drops it. |
| One log partition is slow | Some drivers join late | Their qualified time still gives them the right place. |
| A Redis primary fails | Short errors, and a few lost writes | The replica takes over. Stage 1 then repeats the "join" of each member and the "leave" of each driver who left in the last hour. |
| The ingest gateway stops | No changes arrive | Expiry stops, and reads are marked as stale. |
| A wrong polygon is published | Many drivers leave at once | The change is checked against current positions first, and operators can return to the old version. |
| A very large event ends | Thousands of joins in one area | 2,000 joins in one minute are 33 per second, which is easy for one writer. |

**Signals to watch:**

- Time from the server time of an event to the change in Redis, with an alert at 3 seconds for P95
- P95 of queue reads, with a limit of 100 ms
- Age of the newest time mark in each partition
- Number of drivers who appear in two areas, with a target of zero after one second
- Drivers who join the same area more than twice in 10 minutes, because this shows a bad boundary or bad noise rules
- Removals by reason, and the share of reservations that end without a trip
- Differences from a job that compares Redis with the stage 1 state every minute

## **Follow-ups:**

1. **Repeated, late and reordered events:** Stage 1 keeps a version for each event type, and stage 2 compares stay numbers. Section 2 traces the delayed exit.
2. **Jumping positions at the boundary:** Two lines, a 5 second wait and two points for an exit keep the driver in place. Wider margins make the line calmer, but real exits are seen later.
3. **Data structure:** A sorted set gives ordered reads, removal from the middle and a position, each in $O(\log n)$ or better plus the size of the result.
4. **Split by driver or by area:** I use both, one after the other. The driver key orders the events, and the area key orders the changes of a queue.
5. **Position of a driver:** One key finds the area, and `ZRANK` counts the drivers in front. If a driver app asks often, I cache the answer for 2 seconds.
6. **Two systems and one driver:** The reserve script gives them different drivers, and the conditional update in dispatch is the final guard.
7. **Recovery:** Stage 1 restores its state from a snapshot and the log. Redis is rebuilt from that state in seconds.
8. **A silent phone:** It expires after 30 seconds. If it returns later, the driver joins at the end. A longer limit would be kinder in a garage with bad reception, so I would make it a setting for each area.
9. **A silent pipeline:** Nobody is removed, because the timers follow the time marks in the log. Reads say that they are stale.
10. **A changed boundary:** New joins use the new polygon at once. Waiting drivers stay while they are inside the old or the new polygon, for at most 10 minutes. Staff see a preview with the number of affected drivers.
11. **Fake positions:** I look for impossible speeds, positions that never vary, and many phones at one exact point. I also compare the position with the network address. A suspicious driver can wait for a manual check, and one weak signal alone should not remove anyone.

**Answers to the variants:**

- **Priority levels:** The level goes in front of the time in the sort value. Strict levels can block the lowest level for a long time, so I would limit how many drivers may pass.
- **Limit on an area:** Stage 2 counts the members before a join. Above the limit, it puts the driver on a waiting list, which is a second sorted set.
- **One queue for each product:** The key becomes area and product. A driver who serves two products is then in two queues, so a reservation must remove both entries. Both keys share the hash tag of the area, so one script can do it.

## **What a strong answer shows at each level:**

The report gives no level, so this table is my own coaching guide.

| Level | What the interviewer should hear |
|---|---|
| L4 (SDE II) | You keep a live queue for each area in a sorted set. You remove drivers for reasons other than location, and you ignore repeated events. |
| L5 (Senior) | You explain both keys of the two stages, trace the delayed exit, and raise noise and silent phones without a hint. You protect the first driver from a double assignment. |
| L6 (Staff) | You notice that one clock for all event types loses messages, and that a pipeline failure can empty every queue. You connect the sort value to recovery, and you offer a smaller first version. |

**Common mistakes:**

- The candidate sorts a database table on each read.
- The candidate removes drivers only when they leave the area, and forgets trips and the offline status.
- The candidate puts a driver at the end of the line after one bad position.
- The candidate has no expiry, so dead phones stay in front.
- The candidate spends the round on map indexes, which are the easy part at this size.
