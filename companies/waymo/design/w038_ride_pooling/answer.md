# w038 answer: Shared-ride system in real time

**One-line answer:** Run one matching planner per city that collects requests for 2 seconds, finds reachable vehicles in an in-memory spatial index, tries every legal pair of insertion positions, and solves an assignment problem. Commit each match with a database transaction that checks the request state and the vehicle's plan version. Trying all positions costs O(K · m³) per request for K candidate vehicles with m remaining stops, and both numbers are small.

All sizes, limits and thresholds below are our assumptions. The source gives none.

**Suggested pace for 45 minutes:** Spend 5 minutes on scope, 4 on scale, 6 on APIs and states, 8 on the architecture, 15 on matching and consistency, and 7 on failures and follow-ups. The source does not state the length of this round.

## **Clarify:**

I would ask these questions first, and I would state the default if the interviewer leaves it open.

| Question | Default |
|---|---|
| May a match change after the rider sees it? | Yes, but the promised limits stay fixed. |
| Does a driver approve each new rider? | A free driver does. A pooled driver has agreed in advance. |
| What do we optimize? | We serve the most requests within the limits, then use the least extra driving, then add the least delay for riders. |
| What are the detour limits? | The extra time on board is at most min(10 min, 50% of the direct time). |
| What happens when no vehicle fits? | We keep trying until the wait limit makes a pickup impossible, then we tell the rider. |

**Functional scope:** The system covers request, match, insertion, live status, cancellation, no-show and re-planning.

**Quality goals:**
- A request receives a proposed match within 5 seconds at the 95th percentile, if a feasible vehicle exists.
- A request has at most one active assignment. This rule is strict, and we give up availability of new matches to keep it.
- A position on a rider's map is normally less than 10 seconds old. This data may be stale or lost.
- Trips in progress continue when the matcher is down.

The main insight is that the two kinds of data need different treatment. Assignments are few and must be exact. Positions are many and can be lost, because a new one arrives 4 seconds later.

## **Scale:**

**Riders in the system:**
- 20 requests/s × 3,600 = 72,000 requests per hour at peak.
- With an average ride of 20 minutes, Little's law gives 72,000 × 20/60 = 24,000 parties on board.
- With an average wait of 5 minutes, 72,000 × 5/60 = 6,000 parties are waiting.
- If an occupied vehicle carries 1.5 parties, 24,000 / 1.5 = 16,000 vehicles are occupied. The other 9,000 of the 25,000 are free or driving to a pickup.

**Positions:**
- 25,000 vehicles / 4 s = 6,250 updates/s.
- At 200 bytes each, that is 1.25 MB/s, or at most 108 GB per day at the peak rate.

**Live updates:** About 30,000 parties and 25,000 drivers hold 55,000 connections. If 30,000 rider screens refresh every 5 seconds, we send 6,000 messages/s.

**Matching work per request:**
- Fleet density is 25,000 / 1,500 = 16.7 vehicles per km².
- With an 8 minute wait and an optimistic speed of 15 m/s, a vehicle can be 7.2 km away. That circle covers 163 km², so it holds about 2,700 vehicles.
- Cheap checks reduce these to K = 30 candidates.
- A vehicle with m = 6 remaining stops has (m+1)(m+2)/2 = 28 insertion pairs. That gives 30 × 28 = 840 plans.
- Each candidate needs travel times from 7 points to the pickup and drop-off, and from those two points to 6 stops. That is 14 + 12 = 26 values. The total is 30 × 26 + 1 = 781 values per request.
- At 20 requests/s, we need about 15,600 travel times/s. If a request stays for three rounds on average, we need about 47,000/s.

**Durable writes:** About 10 state changes per request × 20/s = 200 transactions/s. One replicated relational database per city can handle this.

These numbers show that the travel-time service is the bottleneck. The database and the assignment step are small. A city therefore fits in one planner process, and I do not need to split the city into zones.

## **API:**

```
POST /v1/ride-requests              header: Idempotency-Key
  {pickup, dropoff, party_size, max_wait_s}
  -> 201 {request_id, state, version}
GET  /v1/ride-requests/{id}         -> state, vehicle, stop order, ETAs, version
POST /v1/ride-requests/{id}/cancel  {expected_version}

POST /v1/offers/{offer_id}/accept   | /decline
POST /v1/vehicles/{id}/stops/{stop_id}/events
  {type: ARRIVED | BOARDED | DROPPED | NO_SHOW, event_id, plan_version}
GET  /v1/vehicles/{id}/plan         -> {plan_version, stops[]}

STREAM vehicle -> server: {vehicle_id, seq, lat, lon, heading, speed, measured_at}
STREAM server  -> client: {topic, version, type, payload}
```

- **Idempotency key:** A retried create call returns the first request. The key is unique per rider.
- **Event id:** A repeated BOARDED event has no second effect.
- **Version:** A client drops any pushed message that is older than the version it shows. If it detects a gap, it calls GET for a full copy.
- **Identity:** The server takes the rider or driver identity from the login token. It never trusts an identity in the request body.

## **Data model:**

```
ride_request(id PK, rider_id, idem_key, pickup, dropoff, party_size,
             created_at, latest_pickup_at, max_onboard_s, state, version,
             vehicle_id NULL, UNIQUE(rider_id, idem_key))
vehicle(id PK, city_id, seats, status, plan_version, pending_offer_id NULL)
plan_stop(vehicle_id, seq, stop_id, request_id, kind, location,
          planned_at, state, PK(vehicle_id, seq))
offer(id PK, request_id, vehicle_id, base_plan_version, expires_at, state)
assignment(id PK, request_id, vehicle_id, started_at, ended_at NULL, end_reason)
   UNIQUE INDEX ON assignment(request_id) WHERE ended_at IS NULL
outbox(id PK, aggregate_id, version, type, payload, created_at)
```

The partial unique index is the last guard against a duplicate assignment. It works even if the planner code has a bug.

**Request states:**

```
SEARCHING --propose to free driver--> OFFERED --accept--> ASSIGNED
    |  ^                                |                    |
    |  +--------- decline/timeout ------+                    |
    |  +--------- vehicle fails or cancels ------------------+
    |                                                        |
    +--insert into pooled trip-----------------> ASSIGNED ---+
    |
    +--wait limit passed--> EXPIRED

ASSIGNED -> VEHICLE_ARRIVED -> ONBOARD -> COMPLETED
                 |
                 +--> NO_SHOW
SEARCHING, OFFERED, ASSIGNED, VEHICLE_ARRIVED -> CANCELLED
```

**Vehicle states:** A vehicle is OFFLINE, FREE, OFFER_PENDING, ON_TRIP or OUT_OF_SERVICE. A vehicle with a pending offer takes part in no other match. An offer therefore reserves the seats, and it expires in 10 seconds.

**Where data lives:**

| Data | Store | Reason |
|---|---|---|
| Requests, plans, assignments | Relational database per city with a synchronous replica | It needs transactions and unique constraints. |
| Latest positions | Memory of the planner, plus a small key-value cache | It changes constantly and can be rebuilt. |
| Position history | Partitioned log, then object storage | It supports replay, ETA training and audits. |
| Change events | Outbox table, then the log | An event exists only if its transaction committed. |

## **Architecture:**

```
 rider app            driver app / vehicle
    |                   |            |
    | requests          | events     | positions (6,250/s)
    v                   v            v
 +-----------------------------+  +------------------+
 |  API gateway + trip service |  | location gateway |
 +--------------+--------------+  +--------+---------+
                | transactions             |
                v                          v
        +---------------+          [ position log, keyed by vehicle ]
        |  city DB      |                |             |
        |  + outbox     |                v             v
        +--+---------^--+     +----------------+   +-------------+
           |         |        | city planner   |   | ETA service |
           | open    | commit | spatial index  |   +------+------+
           | requests| (CAS)  | insert + assign|          |
           +---------|------->| leader+standby |          |
                     +--------+-------+--------+          |
                                      | travel times      |
                                      v                   |
                              +----------------+          |
                              | routing matrix |<---------+
                              +----------------+
        outbox --> [ event log ] --> push gateway --> riders, drivers
                                          ^
                                          +---- ETA updates
```

**The path of one request:**
1. The trip service checks the input, computes the limits and stores the request as SEARCHING.
2. The planner picks it up in the next 2 second round.
3. The planner selects a vehicle and commits the match, or an offer if the driver is free.
4. The same transaction writes an outbox row. The push gateway then tells the driver and every rider in that vehicle.

## **Deep dives:**

### 1. Finding candidate vehicles

The planner keeps vehicles in a grid of map cells in memory. S2 or H3 cells both work. A vehicle can reach the pickup in time only if its straight-line distance is at most the top speed times the remaining wait. This filter never removes a reachable vehicle if the speed is a true upper bound, because no road route is shorter than the straight line. The 15 m/s in the scale section suits city streets, and an area with freeways needs a higher value. The filter holds for busy vehicles too, because they also start from their current position.

The filter leaves about 2,700 vehicles. I then remove vehicles that never have enough free seats, and I score the rest with straight-line distances. The score estimates the smallest detour over the vehicle's remaining stops. I keep the best 30, with a fixed share for free vehicles so that pooled ones cannot crowd them out.

The cut to 30 can lose the best match. I would measure that loss offline by comparing K = 30 with K = 300 on replayed demand.

### 2. Inserting a rider into a route

I keep the order of the existing stops and add the pickup at position i and the drop-off at position j, with i ≤ j. Each new plan is simulated once from the vehicle's position:

```
best = none
for i in 0..m:
  for j in i..m:
    plan = stops with pickup inserted at i and drop-off at j
    walk the plan, adding travel time and stop time:
      at a pickup:   load += party;  reject if load > seats
                     reject if arrival > latest_pickup of that rider
      at a drop-off: load -= party
                     reject if arrival - boarded_at > max_onboard of that rider
    cost = extra vehicle time + w * total extra rider delay
    best = cheaper of best and plan
```

The walk checks every rider, including the people already on board. One request costs O(K · m³) time, because there are O(m²) pairs and each walk visits O(m) stops. For m = 6, one vehicle needs 28 walks over 8 stops, which is 224 steps. Thirty vehicles need 6,720 steps. If plans were much longer, stored slack values could reject many pairs early.

**Worked example (ours):** Travel time is Manhattan distance, with one minute per unit and no stop time. A vehicle with 4 seats is at (0,0).

- Party A has 2 people. They boarded 4 minutes ago at (-4,0) and leave at (10,0). Their direct time is 14, so the limit on board is 14 + min(10, 7) = 21.
- Party B has 1 person. The pickup is (4,0) by minute 8, and the drop-off is (12,0). The direct time is 8, so the limit is 12.
- The current plan is B pickup at 4, A drop-off at 10 and B drop-off at 12.
- Party C has 1 person. The trip runs from (6,2) to (10,2) with a wait limit of 10. The direct time is 4, so the limit is 6.

There are 3 remaining stops, so there are 10 pairs. Three of them show the pattern:

| Plan with arrival minutes | Result |
|---|---|
| C pickup 8, C drop 12, B pickup 20, A drop 26, B drop 28 | It fails. B waits 20 against 8, and A rides 30 against 21. |
| B pickup 4, C pickup 8, C drop 12, A drop 14, B drop 16 | It works. A rides 18, B rides 12 and C rides 4. It adds 4 minutes. |
| B pickup 4, C pickup 8, A drop 14, C drop 16, B drop 20 | It fails. C rides 8 against 6, and B rides 16 against 12. |

I ran all 10 pairs through a short script, and only the second row in the table is legal. If C had 2 people, that plan would put 5 people in the vehicle at C's pickup. The other nine pairs still fail, so no pair would be legal.

**Travel times:** A feasibility check should use a cautious estimate, such as the 80th percentile. The screen should show the median. If we planned with the median, a large share of tight promises would break.

### 3. Greedy or batched matching

A greedy matcher gives each request its best vehicle at once. It is simple and fast, but an early request can take the only vehicle that a later request could use.

I would collect requests for 2 seconds. A round then has about 40 new requests plus the ones still waiting. Each request has at most 30 edges to vehicles, and each edge carries the best insertion cost. A minimum-cost assignment gives each vehicle at most one new request per round. An unserved request has a high penalty that grows as its wait limit approaches.

One new request per vehicle per round keeps the insertion costs valid. Two insertions into the same vehicle would change each other's cost. The second rider can join in the next round, 2 seconds later.

The latency budget is up to 2 s for the round, 0.5 s for travel times, 0.2 s for insertion and assignment, and 0.1 s for the commit. That is 2.8 s at worst. A request that fails one round needs about 4.8 s, which still fits the 5 s goal.

### 4. Never assigning a request twice

The planner works on a snapshot, and the world can change while it computes. Each match is therefore a compare-and-set in one transaction. This is the case of an insertion into a pooled trip:

```sql
BEGIN;
UPDATE ride_request
   SET state='ASSIGNED', vehicle_id=:v, version=version+1
 WHERE id=:r AND state='SEARCHING' AND version=:rv;      -- must change 1 row
UPDATE vehicle
   SET plan_version=plan_version+1
 WHERE id=:v AND plan_version=:pv
   AND status='ON_TRIP' AND pending_offer_id IS NULL;    -- must change 1 row
-- replace the open stops, insert the assignment, insert the outbox row
COMMIT;                                                  -- otherwise ROLLBACK
```

- **Rider cancels first:** The first update changes no row, so the match is dropped.
- **Vehicle's plan changed:** The second update changes no row. The request returns to the next round.
- **A stop was just completed:** Each stop event also raises `plan_version`. The planner therefore cannot insert a rider before a stop that is already done.
- **Two planners run by mistake:** Both may compute, but only one commit can succeed. The leader lease prevents wasted work, and the database provides the safety.
- **Commit result unknown:** The planner reads the request again before it does anything else. It never assumes a failure.
- **Lock order:** Every transaction locks requests first and vehicles second. If it needs several rows of one kind, as a swap between two vehicles does, it locks them in id order. This avoids deadlocks between these paths.

For a free driver, the first transaction moves the request to OFFERED and sets `pending_offer_id`. The accept call checks that the offer is open and not expired, then moves the request to ASSIGNED. An accept and a timeout can race, and the state check lets only one win.

The event log delivers messages at least once. Consumers drop repeats by using the entity id and version.

### 5. Live positions, ETAs and notifications

- Positions are partitioned by vehicle, so the updates of one vehicle stay in order. A lower sequence number is ignored.
- The planner uses a position up to 15 seconds old as it is. It adds a time margin from 15 to 60 seconds. After 60 seconds the vehicle gets no new riders, but it keeps its trip.
- The ETA service recomputes the remaining stops when a vehicle moves off its plan, and otherwise every 15 seconds.
- Riders receive a push when an ETA changes by more than a minute, or when the stop order changes. The map position uses a separate, lossy stream.
- A rider sees the number of stops before their own. The app never shows another rider's name or address.

### 6. Changes during a trip

| Event | Action |
|---|---|
| Rider cancels before boarding | End the assignment, remove both stops and raise the plan version in one transaction. Then notify the others. |
| Rider is late | Start a timer at arrival. The timer length is the smaller of a policy value, such as 2 minutes, and the slack of the other riders. Every plan reserves a short minimum wait at each pickup, so the slack is never zero at the start. Record NO_SHOW when the timer ends. |
| Driver is late | Predict the breach early. Search for a better vehicle, and swap in one transaction only if it helps the rider. |
| Traffic breaks a promise | Keep the plan, tell the riders, and accept no insertion that delays a rider who is already late. |
| Vehicle breaks down | Return waiting riders to SEARCHING with high priority. Create a rescue request from the current location for riders on board. |

The original limits never reset after a swap. Otherwise a rider could wait forever while each new match looked legal.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| A 2 s batch over greedy matching | Better pairing across requests | Up to 2 s more delay | Use greedy at night, when few requests overlap. |
| One planner per city over zones | No matches lost at borders and simple code | A failure stops new matches for the whole city | Split into overlapping zones if a round takes more than 1 s. |
| Fixed order of old stops | Few plans and stable screens | It misses some better routes | Allow a full re-order for plans with at most 4 stops. |
| One new rider per vehicle per round | Simple and correct costs | Two riders at one airport door need two rounds | Add bundles of two requests as single options. |
| Relational database over a key-value store | Transactions across request and vehicle | A write limit per city | 200 writes/s is far from that limit. |
| Rejecting matches when the database is down | No duplicate assignment | No new rides for a short time | I would not change this. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The planner crashes | New matches stop for some seconds | The standby takes the lease, reads open requests from the database and rebuilds positions from the log. |
| The planner is paused and wakes up | It holds old plans | Its commits fail on the version checks. |
| The database leader fails | No new matches | The synchronous replica takes over. Vehicles follow the last plan they received. |
| The travel-time service is slow | Rounds run late | Use cached times between cells with a safety margin, lower K, and offer free vehicles only as the last step. |
| The position stream lags | Matches use old positions | Widen the time margins, then exclude vehicles with stale positions. |
| The push gateway fails | Screens are stale | Clients poll the GET call. Critical changes also go through mobile push. |
| A demand spike | The queue grows | Serve requests in order of remaining wait, and tell new riders early that no vehicle is likely. |

**Correctness alerts:** These counts must be zero.
- requests with two open assignments
- plans above the seat count
- a drop-off placed before its pickup
- requests still SEARCHING after their wait limit

**Service metrics:** I would track the time from request to match, the duration of each round, the share of commits that lose a version check, the age of positions, and the error rate of the travel-time service.

**Product metrics:** I would track the share of requests served, the share of rides that are actually shared, passenger-km per vehicle-km, empty driving, broken wait and detour promises, ETA error, and cancellations after a match. Each metric is split by area and time of day, because a good city average can hide a badly served district.

Each decision is logged with its inputs, the candidates and the reason for each rejection. Support staff can then explain a match, and engineers can replay it.

## **Follow-ups:**

1. **Which goals matter most?** Correct assignment comes first. The promised limits come second, and matching speed comes third. Vehicle efficiency is optimized only inside those limits.
2. **What are the APIs and states?** The key point is that each change names the version it is based on. The state machine then rejects late or repeated messages.
3. **Where does data live?** Exact data is in the city database. Positions are in memory and in a log that can rebuild them.
4. **How do matching and insertion work?** The steps are the reach filter, the cheap score, the walk over all insertion pairs, and the assignment for the round.
5. **How do the views stay consistent?** The database is the truth. Pushed messages carry versions, and a client with a gap reads the full state. Two riders may see a change a second apart, and that is acceptable.
6. **How does it scale and survive faults?** Each city has its own planner, database and log partitions, so a fault stays in one city. Read traffic and pushes scale out separately.
7. **What changes with no human driver?** There is no offer step, but the vehicle must confirm that it can carry out the new plan. It may refuse a stop because of its operating area, its remaining charge or an unsafe curb. The backend only suggests stops, and the vehicle alone decides how and where it is safe to drive and stop. A stop change must reach the vehicle early enough for a safe lane change. Nobody can phone a late rider from the driver's seat, so the app, the timer and remote support cover that case. Checks for seat use and forgotten items need vehicle sensors or support staff.
8. **How would you match two new requests to one vehicle?** First find pairs of requests that could share a ride. Then test each pair against each vehicle, and add the legal pairs as extra options. The choice becomes an integer program in which each request and each vehicle is used at most once. I would give the solver a time limit and start it from the single-request solution.
9. **How do you show that a new policy is better?** First replay recorded demand in a simulator with the old and new policies. Then run a switchback test, in which a whole city changes policy by time block. A split by rider would be biased, because both groups compete for the same vehicles.

## **What a strong answer shows at each level:**

The source does not state a level, so these are our practice targets.

- **Mid level:** The candidate gives clear APIs, a state machine and a spatial index. The insertion check covers seats, wait and detour for all riders. A transaction or a conditional update stops duplicate assignment.
- **Senior level:** The candidate uses the arithmetic to find that travel times are the bottleneck. They separate exact data from lossy data, explain what a stale planner can do, and handle cancel, accept and timeout races. They compare greedy and batched matching with a reason.
- **Above senior:** The candidate also defines the objective and the promise to riders, plans degraded modes, and measures the loss from each shortcut by replay. They choose a valid experiment design and explain what changes for a vehicle with no driver.

**Common mistakes:**
- The candidate spends the time on a login service and generic boxes, and never reaches insertion.
- Only the new rider's limits are checked.
- A distributed lock is the only protection against duplicates.
- Every position is written to the main database.
- The nearest vehicle is chosen by distance, with no check of its route.
