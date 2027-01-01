# a142: Restaurant run by a robot fleet (answer)

The core idea is to separate three decisions. The scheduler decides who does a task, the traffic manager decides who may occupy a piece of floor, and the robot itself decides when to stop. Task claims may expire on a timer. Floor claims may not, because a silent robot still takes up space.

**How to spend the time:** This was one of three technical questions in a phone screen, so plan for about 15 minutes. Spend 3 on questions, 5 on the flow and the claim transaction, 5 on collisions and lost robots, and 2 on trade-offs.

**Clarify:**

| Question to ask | Assumed answer |
|---|---|
| What do robots do, and what do people do? | Robots take orders, deliver, clear, clean and charge. Staff handle exceptions. |
| Is this one restaurant or a chain? | Design one site first, then grow to 1,000. |
| How big is a site? | It has 100 tables, 400 seats and 80 robots. |
| Do robots avoid obstacles on their own? | Yes. We coordinate above that safety layer. |
| Must service continue without internet? | Yes, for everything except card payment through the cloud. |
| What matters most? | Safety is first, then no lost or duplicate orders, then speed. |

The targets are:

- A ready dish reaches the table within 3 minutes at p95.
- A ready task gets a robot within 2 seconds at p95 when a suitable robot is free.
- The software never grants one floor segment to two robots.

**Scale:** These figures follow from the assumptions.

- **Demand:** 100 tables that turn once per hour give 100 parties per hour. Each party creates about 8 tasks: 1 order, 1 drinks, 3 food deliveries, 2 dish pickups and 1 cleaning. That is 100 x 8 = 800 tasks per hour, or 0.22 per second.
- **Task time:** A round trip is about 60 m. At 0.8 m/s it takes 75 s. Loading takes 30 s, the handoff takes 60 s, and slack is 15 s, so one task takes 180 s.
- **Busy robots:** 800 x 180 / 3,600 = 40 robots.
- **Fleet size:** At 70% utilization we need 40 / 0.7 = 57 available robots. A robot that runs 4 hours and charges for 1 is available 80% of the time, so 57 / 0.8 = 72. We buy 80 to cover repairs.
- **Chargers:** 80 x 1/5 = 16 robots charge on average. At 80% charger use we need 16 / 0.8 = 20 chargers.
- **Floor traffic:** 800 x 75 / 3,600 = 17 robots move at once on average. A 60 m one-way loop, which is one round trip, has 30 segments of 2 m. A moving robot holds its own segment and 2 ahead, so the hard limit is 30 / 3 = 10 robots. We cap a loop at 8, so two loops are too few. Four loops allow 32, which also covers a burst of 1.5 x 17 = 26.
- **Database writes:** With about 6 changes per task, 0.22 x 6 = 1.3 writes per second. Floor grants add about 17 robots / 2.5 s per segment = 7 per second.
- **Telemetry:** 80 robots x 5 messages per second x 200 bytes = 80 KB per second, or about 3.5 GB in a 12-hour day.
- **Chain of 1,000 sites:** The total is 222 tasks per second. Raw telemetry would be 400,000 messages per second and 80 MB per second. We keep raw data on site and send one summary per robot every 10 s, which is 8,000 messages per second.

The compute load at one site is tiny. Floor space, chargers and kitchen capacity are the real limits, so adding robots past the traffic cap makes service slower.

**API:**

```
POST /orders                  {table_id, items[], idempotency_key} -> {order_id, quoted_ready_at}
GET  /orders/{id}             -> {state, items[], eta}
POST /orders/{id}/cancel

Kitchen -> bus:   item_started, eta_changed, meal_ready {order_id, course, shelf_slot}

Robot link (one long-lived, authenticated connection):
  gateway -> robot   assign  {task_id, fence, lease_ms, steps[], command_id}
                     grant   {segments[], route_version}
                     cancel  {task_id, fence, command_id}
  robot -> gateway   heartbeat {robot_id, position, battery, seq}
                     ack       {command_id}
                     milestone {event_id, task_id, fence, type, robot_time}
                     request_segments / left_segment

Staff:  POST /robots/{id}/stop    POST /zones/{id}/close
        POST /segments/{id}/confirm-clear    POST /tasks/{id}/resolve
```

Commands and events can arrive more than once. The robot remembers each `command_id`, and the server stores each `event_id` once.

**Data model:** One transactional database per site is the source of truth.

| Table | Main fields |
|---|---|
| orders | order_id, table_id, state, quoted_ready_at, idempotency_key (unique) |
| order_items | item_id, order_id, course, state, station, predicted_ready_at |
| task | task_id, order_id, type, priority, state, robot_id, fence, lease_expiry, attempt, not_before, deadline, pickup, dropoff, custody, idempotency_key (unique) |
| robot | robot_id, capabilities, link_state, activity, safety_state, battery, current_task_id, home_spot |
| segment | segment_id, zone_id, holder_robot_id, route_version, status (OPEN, CLOSED) |
| spot | spot_id, kind (table, shelf, charger, home), holder_robot_id |
| task_event | event_id (unique), task_id, fence, type, accepted, time |
| outbox | seq, topic, key, payload, published_at |

Telemetry goes to a time-series store, and an in-memory copy holds the latest position. Telemetry may be lost. Task state may not.

**Task states:**

```
PENDING -> ASSIGNED -> ACKED -> IN_PROGRESS -> COMPLETED
   ^           |         |           |
   |           +---------+-----------+--> FAILED --> NEEDS_STAFF
   |                                        |
   +------------ RETRY_PENDING <------------+        CANCELLED (before pickup)
```

**Robot states:** A single list of states mixes unrelated facts. A robot can be both delivering and disconnected, so I keep three small machines.

```
activity:  IDLE -> MOVING -> WAITING_FOR_PICKUP -> DELIVERING -> IDLE
           IDLE -> MOVING -> CHARGING -> IDLE
link:      ONLINE -> SUSPECT (3 s silent) -> OFFLINE (10 s silent) -> ONLINE after reconcile
safety:    NORMAL -> EMERGENCY_STOP -> NORMAL only after a person clears it
```

A robot is eligible only if it is IDLE, ONLINE and NORMAL.

**Architecture:**

```
 Guest app / kiosk / order robot        Kitchen display and machines
              |                                    |
              v                                    v
        Order Service                       Kitchen Service
              |                                    |
              +-----------> Event Bus <------------+
                               |   ^
                               v   | outbox
                       Task Orchestrator  <---->  Site DB (replicated)
                               |                   ^   ^   ^
                               v                   |   |   |
                           Scheduler --------------+   |   |
                               |                       |   |
                               v                       |   |
   Fleet Manager <----> Robot Gateway <--> Traffic Manager |
        |                      |                           |
        v                      v                           |
   Telemetry store          Robots (local safety stop)     |
        |                                                  |
        +------> Staff console and alerts -----------------+

   Everything above runs on site. The cloud link carries menus, reports,
   robot software releases and telemetry summaries.
```

- **Order Service:** It accepts orders and shows progress to guests.
- **Kitchen Service:** It tracks each cooking station and publishes ready times.
- **Task Orchestrator:** It turns events into tasks and runs their timers. It is a durable workflow, so a restart continues from saved state.
- **Scheduler:** It matches tasks to robots.
- **Fleet Manager:** It tracks battery, position, health and link state.
- **Traffic Manager:** It grants floor segments and spots.
- **Robot Gateway:** It holds connections and delivers commands.

The normal delivery runs in this order:

1. The order is saved with an outbox row in one transaction, and the kitchen receives it.
2. The kitchen publishes a predicted ready time. The orchestrator creates one task with the key `order:course:DELIVER`, and `not_before` holds it until a robot should leave. A later `eta_changed` or `meal_ready` event updates that same task, so a repeated event creates nothing.
3. When the task is due, the scheduler claims a robot and the task together.
4. The robot acknowledges, reserves a route and the table spot, and drives to the shelf.
5. The shelf opens for the robot's current fence number. The task records that the robot now has custody of the food.
6. The robot delivers, and the task moves to COMPLETED once.

**Deep dives:**

### 1. Assignment without duplicates

Hard filters come first. They check capability, load, link, safety and battery. The remaining robots get a cost, and the lowest cost wins:

```
cost = travel_eta + congestion + battery_penalty + zone_penalty - priority_weight - waiting_age
```

Waiting age stops low-priority tasks such as cleaning from waiting forever. Several scheduler workers can run because the database decides each claim:

```sql
BEGIN;
UPDATE robot SET current_task_id = :t
 WHERE robot_id = :r AND current_task_id IS NULL
   AND activity = 'IDLE' AND link_state = 'ONLINE' AND safety_state = 'NORMAL';
UPDATE task SET state = 'ASSIGNED', robot_id = :r, fence = fence + 1,
       attempt = attempt + 1, lease_expiry = now() + interval '15 seconds'
 WHERE task_id = :t AND state = 'PENDING'
RETURNING fence;
INSERT INTO outbox (topic, key, payload) VALUES ('assign', :r, :command);
COMMIT;   -- roll back unless both updates changed exactly one row
```

The task check alone is not enough. Without the robot check, two workers could give one robot two different tasks.

The robot renews the 15 s lease every 5 s. It counts its own lease from the moment it sent the renewal, and it stops work 3 s early. It therefore gives up before the server gives the task away.

The first lease needs the same care, because an `assign` command can arrive late. The robot does not start work when the command arrives. It sends an ack, and the server accepts it only if the fence is current and the lease has not expired. An accepted ack also renews the lease. The robot waits for that answer before it starts, and it counts its first lease from the moment it sent the ack.

### 2. Physical actions and fencing

The fence number rises with each assignment. The database rejects a state change that carries an old number. This protects the record, but it cannot stop an old robot from lifting a plate. The shelf must therefore check the fence too, and it opens a slot only for the current number.

Custody decides how recovery works:

- **Before pickup:** The task can go to another robot after the lease expires.
- **After pickup:** The food is on the first robot, so reassignment alone is useless. The task goes to NEEDS_STAFF. Staff carry the plate if it is still good, or the kitchen makes it again.

An old robot may report a delivery that really happened. The server saves that report as an observation with `accepted = false`. The orchestrator then cancels the second attempt if it can. Dropping the report would hide a true fact.

### 3. Collisions

Control has three layers:

1. The scheduler prefers robots and zones with little congestion.
2. The traffic manager grants segments a few metres ahead. One conditional update claims all requested segments or none.
3. The robot's own safety controller stops for people and obstacles. It works without the network and overrides every command.

A robot moves only inside segments that it holds, and it releases a segment after it has left. **A segment never frees itself on a timeout.** If a robot goes silent, its last granted segments stay blocked until the robot reports in, or a camera or staff member confirms that they are clear. The robot may finish its granted segments and then must stop, so its possible positions are known.

### 4. Deadlock

I prevent deadlock by design with five rules:

1. Main aisles are one-way loops. Each loop passes the shelf and the chargers, and one trip uses one loop.
2. Each loop admits fewer robots than it has segments. The cap is 8 for 30 segments.
3. A robot enters a loop only after it has reserved its destination spot off the loop. Entry permits are first come, first served.
4. Every robot owns a permanent home spot, so it always has somewhere to go.
5. A delivery robot reserves the table spot before it takes the food. A robot that cannot get its next spot goes home and frees the one it holds.

The argument is short. Stopped robots at the cap hold 8 of the 30 segments, and the other 22 are free. At least one robot therefore has 3 free segments ahead of it and can move forward. Each robot on the loop has a spot to exit to, so it leaves in time and frees a permit. A robot off the loop never holds a spot while it waits for another, because it can always reserve its home.

The argument assumes that every robot can move. A dead robot breaks that, so a wait-for check still looks for robots stuck longer than 20 s. It then closes the segment, reroutes others and calls staff.

### 5. Low battery

A robot may take a task only if its charge covers the task, the trip to a charger and a 20% reserve. Charging is a normal task that claims a charger spot. The scheduler sends robots to charge in quiet periods and staggers them before dinner. If a battery drops unexpectedly before pickup, the task is released. After pickup, the robot finishes only if the reserve allows it.

### 6. Slow kitchen

A late dish should not hold a robot. The scheduler dispatches when the predicted ready time is close to the robot's travel time. At the shelf, a robot waits up to 60 s, then releases the task and frees the spot. The task gets a new `not_before` time and the same key, and this release does not count as a failed attempt.

The kitchen publishes a new ready time, and the guest sees it. When the backlog grows, the Order Service quotes longer times and may pause slow dishes. Pacing at the entrance is better than a full shelf of cold food.

### 7. Peak load

- Raise the priority of hot food, and delay floor cleaning.
- Combine all dishes of one course into one trip, which cuts floor traffic directly.
- Stage idle robots near the shelf in home spots.
- Stop admitting robots to a loop at its cap, even if tasks are waiting.
- On a much larger floor, give each zone to one traffic manager shard. A robot that crosses a border gets its grant from the next shard before it releases its last segment. If no route is free, it waits at a safe point off the aisle or takes another route.
- Partition the event bus by site and order. Partition robot commands by robot, which keeps each robot's commands in order.

**Trade-offs:**

| Choice | Alternative | Reason |
|---|---|---|
| Control on site | Control in the cloud | Service and safety must survive an internet cut. The cost is hardware in each site. |
| Batch matching every 500 ms | Greedy choice per task | At most about 64 robots and a few dozen tasks make the matching cheap. Greedy is a fine first version and the fallback. |
| Assigned tasks stay put | Constant reassignment | Rebalancing only unacknowledged tasks avoids robots that turn back and forth. |
| Short segment grants | Full route reserved ahead | Short grants use space well. A full route is simpler but blocks aisles for longer. |
| Grants in the database | Grants in memory with one leader | About 7 writes per second is easy, and conditional updates need no leader. Memory would suit a much larger site. |
| At-least-once with idempotency | Exactly-once delivery | No message system can make a physical action happen exactly once. |
| Floor claims never expire | Floor claims with a lease | We lose some capacity after a failure and avoid a crash. |

**Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| Robot disconnects | 3 s silence marks SUSPECT, 10 s marks OFFLINE | Stop new work. Keep its floor blocked. Release the task when the lease ends, if there is no custody. |
| Robot reconnects | A new session starts | It uploads its saved events and position. The server confirms or cancels its task before it moves. |
| Assignment not acknowledged | No ack in 3 s | Resend with the same command_id, then let the lease expire. |
| Task runs too long | Deadline timer | Check progress first. Extend, retry, or call staff. After 3 attempts the task goes to NEEDS_STAFF. |
| Scheduler crashes | Health check | Another worker continues, because all state is in the database. |
| Traffic manager crashes | Health check | Robots finish their grants and stop. The restarted service loads existing grants and does not assume any segment is free. |
| Database fails over | Replica monitor | A synchronous replica takes over, so no committed grant is lost. No new grants are issued meanwhile. |
| Event bus is down | Publish lag | Outbox rows wait and are published later. |
| Emergency stop or fire alarm | Local signal | Robots stop at once, or clear exits under a rule agreed with safety staff. |

The main metrics are:

- **Guest outcome:** Time from ready to delivered, orders late against the quote, and dishes made again.
- **Tasks:** Assignment delay, oldest pending task, retries, expired leases and rejected stale fences.
- **Fleet:** Available robots, stale heartbeats, battery spread and charger queue.
- **Floor:** Robots per loop against the cap, wait time per segment, blocked segments and safety stops.
- **Safety:** Any contact, and any double grant found by an independent checker. Both page someone at once.

Every message carries the order and task ids, so one trace shows the whole life of a dish. A regular job compares orders, tasks, custody and robot reports, and it opens a staff item for each mismatch.

**Follow-ups:**

1. **Lost confirmation:** The robot saves the delivery event locally and resends it until it gets an answer. If the lease has not expired, the task completes normally. If the robot stays silent, the task has custody, so no second robot is sent. Staff check the table before anyone cooks again.
2. **Dead robot in the only aisle:** Its segments stay blocked and the zone closes. Other robots go home or use another loop. Staff push the robot out and confirm that the segments are clear. A site with one aisle has a single point of failure, so I would ask for a second route.
3. **Internet loss:** Ordering, cooking, dispatch and movement continue on site. Card payment uses its offline policy or a staff member. Events queue and upload later.
4. **1,000 restaurants:** Each site is its own cell with its own database, so one failure stays local. The cloud handles releases, configuration and reports. Robot software goes to a few sites first and rolls back if safety stops or late dishes rise.
5. **Best assignment or quick rule:** I start with the cost rule, because it is easy to explain. I then replay recorded evenings in a simulator to see if batch matching lowers p95 delivery time. I keep the rule as the fallback if the matcher misses its time limit.
6. **Testing:** Run the real services against simulated robots. Drop, delay, repeat and reorder messages, and crash each service at each step. Check that no segment has two holders, no robot has two tasks, and every order ends. Then test empty rooms, staff only, and a small area with guests.

**What a strong answer shows at each level:** The report does not state a level, so this scale is coaching judgment.

- **SDE I (L4):** The candidate asks about scope, draws the order-to-delivery flow, defines task and robot states, and retries a failed task.
- **SDE II (L5):** The candidate also writes the conditional claim, uses leases, fences and idempotency keys correctly, sizes the fleet, and handles all four failures in the prompt.
- **SDE III (L6):** The candidate also separates task leases from floor claims, argues why deadlock cannot occur, recovers by custody, and finds that floor space limits throughput. The candidate explains the rollout and what staff do.

Common mistakes are drawing many services without a claim protocol, trusting a database fence to stop a moving robot, freeing floor space on a timeout, and planning for internet-scale traffic at one restaurant.
