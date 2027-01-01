# t034 answer: Ride-hailing app for self-driving cars

**The idea in four sentences:** The fleet is small, so the hard part is the trip lifecycle and not the traffic. One durable state machine owns each trip, and a database transaction binds one trip to one car. The backend sends the car a numbered goal, and the car reports what physically happened. The app shows every state in plain words and always offers the rider a next action.

**Plan for the round:** Spend 5 minutes on scope, 4 on arithmetic, 7 on the rider flow and states, 6 on the API and data, 8 on the diagram and matching, and at least 20 on edge cases. The summary asks for lifecycle and edge cases by name, so do not let the location index use up the time.

**Clarify:**

| Question | Choice if the interviewer leaves it open |
|---|---|
| Is this a product round or a backend round? | I cover both, and I start from what the rider sees. |
| How large is the fleet? | It has 5,000 cars in 10 metro areas. |
| Is every car driverless? | Yes. No safety driver sits in the car. |
| Can strangers share a car? | No. One party rides at a time. |
| Who controls the car? | The car controls its own driving. The backend sends goals and never steers. |
| Is there human help? | Yes. Remote support staff can talk to riders and advise the car. |
| Are price and payment in scope? | The price is fixed in the quote. An existing provider handles cards. |
| What must never happen? | A car must never serve two trips, and a door must never open for the wrong person. |

A driver does many small jobs that nobody lists. Naming the replacement for each one is the best early move in this round:

| Job of a human driver | Replacement here |
|---|---|
| Accepts or declines the ride | The car checks the goal and answers `ACCEPTED` or `REFUSED` with a reason. |
| Finds a place to stop | The map holds legal curb spots, and the car can pick another one nearby. |
| Recognizes the rider | The phone proves itself to the car, and the car unlocks. |
| Starts the trip | The rider presses Start, and the car checks doors and seat belts. |
| Waits, or gives up | A durable timer on the server decides. |
| Notices a bag, a mess or a sleeping rider | Cabin sensors check the car after the trip, and support reviews unclear cases. |
| Handles an emergency | The car stops safely by itself, and support joins the call. |

**Scale:**

All inputs are assumptions from `question.md`.

*Trips and capacity*

- The average is 125,000 / 86,400 = about 1.4 trips per second.
- At the peak, 5,000 x 0.9 = 4,500 cars are usable. Each trip takes 25 minutes, or 1,500 seconds. The fleet can start at most 4,500 / 1,500 = 3 trips per second.
- Peak demand is 6 requests per second, which is twice the capacity. A company with human drivers can raise prices to bring out more drivers. This fleet is fixed in the short term, so the app must say no early and honestly.

*Position messages*

- 5,000 cars x 1 message per second = 5,000 messages per second. At 300 bytes each, this is 1.5 MB per second.
- The largest area sends 1,000 messages per second. One process can hold all of its cars in memory.
- Raw storage is 5,000 x 86,400 x 300 bytes = about 130 GB per day. Keeping one point in five for trip history cuts this to about 26 GB.

*Reads*

- Active trips number at most 4,500. With 1.5 viewers per trip (the rider plus some shared links) and one update every 2 seconds, the push load is 4,500 x 1.5 / 2 = about 3,400 messages per second.
- Assume 100,000 people have the home screen open and refresh the pickup estimate every 15 seconds. This is about 6,700 reads per second. I cache one estimate per map cell. With cells of about 0.74 square km, 300 square km needs about 405 cells. Ten areas of that size need 4,050 cells, so the system computes only 4,050 / 15 = 270 estimates per second.
- Quotes are 6 x 5 = 30 per second. If each one checks 20 cars, the routing engine sees 600 origin and destination pairs per second.

*Trip records*

- About 20 events per trip at 1 KB each give 125,000 x 20 x 1 KB = 2.5 GB per day.

*Conclusion:* One PostgreSQL primary per metro area carries the durable writes with a large margin. The numbers do not justify a sharded location index. They support spending the round on correctness and on the rider.

**API:**

*Rider app, over HTTPS*

| Call | Purpose | Notes |
|---|---|---|
| `GET /pickup-spots?lat&lng` | Lists legal curb spots nearby | It returns walking distance and step-free access. |
| `POST /quotes` | Returns price and pickup estimate | It checks the service zone for the whole route. A quote lasts 5 minutes. |
| `POST /trips` | Requests a ride from a quote | It needs an `Idempotency-Key`. |
| `GET /trips/{id}` | Returns the full current state | The app calls it at start and after each reconnect. |
| `GET /trips/{id}/stream` | Streams state and position | Server-sent events carry a trip version. |
| `POST /trips/{id}/cancel` | Cancels before boarding | The response shows any fee. |
| `PATCH /trips/{id}/destination` | Changes the destination | It returns a new price that the rider must confirm. |
| `POST /trips/{id}/unlock` | Opens the car at the pickup | It works only at the car, as deep dive 4 explains. |
| `POST /trips/{id}/start` | Tells the car to leave | The car still checks doors and belts. |
| `POST /trips/{id}/stop-request` | Asks the car to pull over | The car picks a safe place. |
| `POST /trips/{id}/support` | Opens a call or a chat | It attaches the trip and car state. |

*Car, over one secure two-way connection with a device certificate*

| Message | Direction | Main fields |
|---|---|---|
| `Mission` | to the car | `mission_no`, `trip_id`, `kind`, stop, expiry |
| `MissionReply` | from the car | `mission_no`, `ACCEPTED` or `REFUSED`, reason |
| `VehicleEvent` | from the car | `boot_id`, `seq`, `mission_no`, type, such as `STOPPED_AT_PICKUP` or `DOOR_OPENED` |
| `Telemetry` | from the car | Position, heading, battery, health, seat use, time |

`Mission` and `VehicleEvent` are delivered at least once and are safe to repeat. `Telemetry` may be lost, because the next message replaces it.

**Data model:**

Each metro area has one PostgreSQL database with a standby. A trip never crosses areas, so one transaction can cover the trip and the car.

| Table | Key | Main fields |
|---|---|---|
| `trips` | `trip_id` | rider, state, version, pickup spot, destination, price, quote, attention flag, timestamps |
| `vehicles` | `vehicle_id` | service state, `mission_no`, area, seats, wheelchair access |
| `assignments` | `assignment_id` | trip, car, `mission_no`, active flag, end reason |
| `trip_events` | `trip_id`, `event_no` | type, source, payload, time |
| `vehicle_event_ids` | `vehicle_id`, `boot_id`, `seq` | Repeated car events are dropped here. |
| `timers` | `timer_id` | trip, kind, due time, expected state, assignment |
| `idempotency` | `rider_id`, `key` | request hash, trip |
| `outbox` | `event_id` | Commands and events that wait to be sent |

Two partial unique indexes protect the hard rules even if the code has a bug:

```sql
CREATE UNIQUE INDEX one_trip_per_car ON assignments (vehicle_id) WHERE active;
CREATE UNIQUE INDEX one_car_per_trip ON assignments (trip_id)    WHERE active;
```

Live positions stay in the memory of the fleet state service, with a copy in Redis for fast restarts. They are soft data. The history goes through a stream to object storage.

*Trip states*

```text
 REQUESTED --match--> ASSIGNED --car stopped--> WAITING --door + seat--> BOARDED
   |    ^                |                         |                        |
   |    +--car dropped---+                         |                      Start
   |                     |                         |                        v
   |                     |                         |                     RIDING
   |                     |                         |                      /    \
   v                     v                         v                     v      v
 NO_VEHICLE           CANCELED            NO_SHOW or CANCELED     COMPLETED  ENDED_EARLY
```

`CANCELED` is also possible from `REQUESTED`. A car that fails in `WAITING` also sends the trip back to `REQUESTED`. A rider who leaves after boarding but before Start produces `CANCELED` with no fee.

*Car states:* `AVAILABLE`, `RESERVED`, `TURNAROUND`, `CHARGING` and `OUT_OF_SERVICE`. The trip and the car have separate state machines, because a trip can be over while the car is still not ready for anyone.

"Needs help" is a flag on the trip and not a state. A car can need help while it is approaching, waiting or riding, and the trip must return to the same stage afterward.

**Architecture:**

```text
  Rider app                                              Self-driving car
   | HTTPS       ^ stream, push                           ^ missions    | events,
   v             |                                        |             v telemetry
 +-----------+ +----------------+                      +----------------------+
 | API       | | Rider stream   |<-----positions-------| Vehicle gateway      |
 | gateway   | | gateway        |                      +----------------------+
 +-----------+ +----------------+                        ^        |         |
   |      |          ^                                   |        |         |
   |      v          | state changes                     |        v         v
   |  +---------+    |                                   |  +-----------+  Stream
   |  | Quote   |    |                                   |  | Fleet     |  to object
   |  | service |----|-----------------------------------|->| state     |  storage
   |  +---------+    |                                   |  | (memory)  |
   v                 |                                   |  +-----------+
 +-------------------------------+   missions (outbox)   |     ^
 | Trip service                  |-----------------------+     | cars, battery
 | states, timers, transactions  |<---- plan ----+---------------------+
 +-------------------------------+               | Matcher, per area   |---> Routing
   |                 |                           +---------------------+
   v                 v outbox
 +------------+   Payments, receipts, notifications, support console
 | PostgreSQL |
 | per area   |
 +------------+
```

*One normal trip*

1. The quote service checks the zone, asks the matcher's view for nearby cars and returns a price with a pickup estimate.
2. The trip service writes the trip as `REQUESTED`, together with the idempotency key. Card authorization happens before this write, and a failure stops the request. The authorization uses the same idempotency key, so a repeated tap cannot hold the money twice. A cleanup job releases a hold that has no trip.
3. The matcher runs every 2 seconds for each area and proposes pairs of trips and cars.
4. The trip service commits each pair in one transaction. The outbox then sends the mission.
5. The car replies `ACCEPTED`, and the app shows the car. If no reply comes within 10 seconds, the service ends the assignment and matches again.
6. Car events move the trip to `WAITING`, `BOARDED`, `RIDING` and `COMPLETED`.
7. The outbox sends the charge with the trip ID as its idempotency key.
8. The car checks its cabin and then becomes `AVAILABLE`.

**Deep dives:**

*1. What the rider sees*

Each state has one message and one main action. This table is the core of the product answer:

| State | What the app shows | Main action |
|---|---|---|
| `REQUESTED` | It shows "Finding your car" with an honest range. | Cancel for free |
| `ASSIGNED` | It shows the car on the map, its label, the arrival time and the walking route to the spot. | Cancel, or change the pickup spot |
| `WAITING` | It shows a countdown, the car label and a control to flash the lights. | Unlock |
| `BOARDED` | It reminds the rider about belts and doors. | Start |
| `RIDING` | It shows the route and the arrival time. | Pull over, change destination, get help |
| `COMPLETED` | It shows the receipt and a reminder to take belongings. | Report a lost item |
| Any state with the help flag | It says that the car needs a moment and that support is looking. | Call support |

The server owns the state, and the app only draws it. Every update carries the trip version. The app ignores a lower version, and it fetches the full trip when it sees a gap.

The app smooths the car's movement between updates. If the last position is more than 10 seconds old, the map dims the car and shows the age. An arrow that keeps moving on guesses would mislead the rider.

Push notifications cover a phone in a pocket. "Your car is here" also goes out by text message if the push is not confirmed within 20 seconds.

*2. Matching a car*

An area has at most 1,000 cars, so a scan over all of them takes little time. I start with the scan and keep a grid index as a later step.

The matcher first removes cars that cannot do the trip:

- The car must be `AVAILABLE`, healthy and seen within the last 10 seconds.
- It must have enough seats and the access features that the rider asked for.
- Its route must stay inside the current service zone.
- Its battery must cover the drive to the pickup, the trip and the drive to a charger, with 15% left.

For the battery rule, take a car at 30% that uses 0.3% per km. Its budget is (30 - 15) / 0.3 = 50 km. A plan of 4 km to the pickup, 20 km of trip and 10 km to a charger uses 34 km, so the car qualifies.

The matcher then takes the 20 closest cars for each trip and gets real travel times. Each round solves a small assignment problem that lowers the total cost:

```text
cost = pickup_seconds - wait_credit * seconds_waited + battery_penalty + zone_penalty
```

The wait credit protects a rider in an awkward place from losing every round. The zone penalty avoids taking the last car out of a busy area. The simple baseline gives each trip, in order of age, its closest legal car. The fallback is the same baseline when the solver or the routing engine is slow.

The matcher only proposes. Its view may be a few seconds old, so the commit checks everything that matters:

```sql
BEGIN;
UPDATE trips SET state = 'ASSIGNED', version = version + 1
 WHERE trip_id = :t AND state = 'REQUESTED';                 -- must change 1 row
UPDATE vehicles SET state = 'RESERVED', mission_no = mission_no + 1
 WHERE vehicle_id = :v AND state = 'AVAILABLE'
 RETURNING mission_no;                                        -- must change 1 row
INSERT INTO assignments (trip_id, vehicle_id, mission_no, active)
 VALUES (:t, :v, :m, true);
INSERT INTO outbox (kind, payload) VALUES ('MISSION', :payload);
COMMIT;   -- roll back if either update changed 0 rows
```

Every transaction locks the trip row before the car row, so two of them cannot deadlock on this pair. If two trips want one car, the second update changes no row. That trip returns to the next round.

*3. Commands to a car that may be offline*

The backend and the car can disagree for a while, so each mission has a number that only grows for that car. The car stores the highest number that it has seen and ignores smaller ones. Each mission also has an expiry, so an old "go to this pickup" cannot run an hour later.

A cancel or a new destination is also a mission with a higher number, and the active assignment row stores the newest one. A car event names the mission that it belongs to. The trip service moves the trip only if the event belongs to the active assignment, with one exception below. A repeated event is dropped by its `(boot_id, seq)`. A late event is stored in the history but does not move the trip backward.

The answer to a lost link depends on where the rider is:

- **Before boarding:** After 60 seconds without contact, the trip gets a new car. The old car is marked `OUT_OF_SERVICE` until it reports again. If its mission expires while it is offline, it parks in a safe place.
- **With a rider inside:** The trip is never moved to another car. The car already has the route and finishes it alone. The app shows the last known position, and support tries to reach the rider by phone.

One rare case needs a rule. Suppose the rider's phone and the old car are both offline, and the rider boards the old car after the server chose a new one. The database must accept the physical fact. When the old car reports the boarding, one transaction ends the new assignment, restores the old one and marks the old car `RESERVED` again. The new car is released. If the rider has already boarded the new car, the claim is refused and support checks who is in the old one.

*4. The right rider in the right car*

At assignment, the server signs a short pass for the phone. It names the trip, the car, the mission number and an expiry 10 minutes ahead. The app renews it while it is online.

- **Normal path:** The rider taps Unlock. The server checks that the trip is `WAITING` and that the phone is near the car. It then sends an unlock command that expires after 10 seconds. A delayed command therefore cannot open the door on an empty street.
- **Offline path:** The phone gives the signed pass to the car over Bluetooth, and the car checks the signature and the mission number by itself. Being in Bluetooth range is only a hint of closeness, so the rider must still tap Unlock.
- **Wrong car:** A pass for one car does nothing on another. The app shows the correct label and direction.

After the door closes, seat sensors confirm that someone is inside. The rider then presses Start in the app or on the screen in the car. The car leaves only when its own checks pass.

*5. Pickup, waiting and no-show*

A pin on a map is often a bad place to stop. The app offers curb spots that are legal at that hour, and it shows the walk to each one.

If the spot is blocked, the car tries the next approved spot nearby and reports the change. The app shows the new spot and a new walking route. If the walk grows by more than 100 m, the rider may cancel for free.

The 5-minute wait starts only after the car has stopped and the message has been sent. Circling the block does not count against the rider. The timer is a database row that names the trip and the assignment, and a worker acts on due rows only if the trip is still `WAITING` with that assignment. If the rider boards first, the state has changed and the timer does nothing. The timer does not check the trip version, because an unrelated update such as the help flag also raises it.

Before the car leaves, the app warns the rider at 2 minutes and at 30 seconds. If the phone is close and still moving toward the car, the wait is extended once.

*6. Changes and races*

- **Cancel against boarding:** Both are conditional updates on the trip row, so the first commit wins. If the cancel wins but the car reports an open door or a used seat, the car stays still and support joins.
- **Cancel against assignment:** If the cancel commits first, the assignment changes no trip row and rolls back. If the assignment commits first, the cancel releases the car and sends an `ABORT` mission.
- **New destination:** The service checks the zone, the battery and the next price. It sends a new mission number only after the rider confirms. The car keeps its old goal until it accepts the new one, so it always has a valid goal.
- **Pull over:** The button in the car works without the network. The app button is a request through the backend. In both cases the car picks the safe place.

*7. Ending the trip and freeing the car*

The trip is `COMPLETED` when the car has stopped at the destination and the seats are empty. An open door does not keep the rider's trip open. The charge uses the quoted price.

The car then enters `TURNAROUND`. It becomes `AVAILABLE` only when the seats are empty, the doors are closed, no item was seen and the car is healthy. A lost item sends the car to a depot or opens a return request. If the rider does not get out, the car gives a sound, then support speaks, and then local help is sent. Each step has a timer.

A door left open is a common small problem. Nobody can close it from outside, so the app asks the rider to come back, and support sends a field worker if needed.

*8. Safety and support*

Emergency help must not depend on this backend. The app places a normal phone call to emergency services and opens a support line at the same time. It shows the car label and location for the rider to read out.

Support staff see a queue that is ordered by risk. A stopped car with a rider in traffic comes before a lost phone. If 5% of trips need help for 6 minutes each, the peak load is 3 x 0.05 x 360 = 54 calls at once. That number sets the staffing.

An operator can pause new trips for one zone, one software version or the whole fleet. The pause stops new missions. Cars with riders finish, or they stop at a safe place that they choose.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| One relational database per area | One transaction covers the trip and the car. | New trips in that area stop during a failover. |
| Matching in 2-second rounds | Total pickup time falls, and conflicts are rare. | Each rider waits up to 2 more seconds. |
| Plain scan over cars | There is no index to keep correct. | It must change if one area grows to tens of thousands of cars. |
| Fixed price in the quote | The rider trusts the price. | The company pays for a long detour. |
| Refusing requests when the wait is too long | Riders can choose another option early. | Some of them might have waited. |
| Curb spots in place of any pin | The stop is legal and safe. | Some riders walk farther. |
| Offline pass on the phone | A dead network does not strand the rider at the door. | A server decision can be overtaken by a real boarding, so a repair rule is needed. |
| Separate car and trip states | A dirty or occupied car is never sent out. | There are two state machines to test together. |

I would not begin with full event sourcing. The state row plus an event table gives the audit history, and it is simpler to query and to fix.

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| The matcher crashes | Another instance takes the area. All state is in the database, so it continues from the waiting trips. |
| Two matchers run for one area | The conditional updates and unique indexes stop a double booking. |
| The fleet state service restarts | It loads the Redis copy and is fresh again within about 1 second of telemetry. |
| PostgreSQL fails over | The app says that new rides are paused. Cars finish their trips and send stored events later. The standby is synchronous, so no committed assignment is lost. |
| The routing engine is slow | The matcher uses straight-line distance with a correction factor, and the app shows a wider time range. |
| The payment provider is down | Current trips finish, and the outbox retries the charge. New trips follow a risk rule for known riders. |
| The push service is down | The app stream and text messages carry the key updates. |
| The mobile network fails in a district | Cars continue their current missions, the zone is closed to new trips, and support gets one grouped alert. |

I would watch these signals for each area:

- **Rider result:** the share of requests that end in a completed trip, the pickup time against the estimate, cancels by stage, and wrong-car unlock attempts
- **Lifecycle health:** trips that stay in one state longer than its limit, reassignments per 100 trips, and refused missions by reason
- **Data health:** the p95 age of positions, the mission reply time, and the outbox delay
- **Fleet use:** the share of cars with a rider, empty kilometers, `TURNAROUND` time, and cars below the battery limit
- **Safety:** support wait time, unplanned stops with a rider inside, and emergency calls
- **Must be zero:** cars with two active trips, unlocks without a valid pass, and `AVAILABLE` cars with a used seat

The last group pages someone at the first case. A stuck trip also pages, because a rider may be sitting in the car. A new version of the app or backend goes to one area first.

I would test the lifecycle with a simulator that sends repeated, late and missing car events. The check after every step is that the hard rules still hold and that each trip can still reach an end state.

**Follow-ups:**

1. **What changes with no human driver?** The offer step disappears, but the car can still refuse a mission. Every small job of the driver needs an owner, which may be the app, the car, a timer or support. Supply is also fixed, so a higher price cannot bring more cars today.
2. **How does a car never serve two trips?** One transaction changes the trip and the car, and each update checks the old state. A partial unique index backs it up. The mission number makes the car ignore an older command.
3. **What if the car loses its connection?** Before boarding, the trip gets another car after 60 seconds. With a rider inside, the car finishes alone, the app shows the age of the position, and support calls the rider.
4. **How does the rider open the right car?** The app shows the label, can flash the lights and sends an unlock that expires in 10 seconds. A signed pass over Bluetooth works without the network.
5. **What if the car cannot stop at the spot?** The car picks another approved spot, and the app updates the walking route. The wait timer starts only when the car has stopped. A much longer walk allows a free cancel.
6. **Who wins when a cancel meets an arrival?** Arrival does not block a cancel, although a fee may apply. The real race is with boarding, and the first commit wins. If someone is already inside, the car stays still until support clears it.
7. **What do you check for a new destination?** I check the zone, the battery and the price, and the rider confirms. The old goal stays valid until the car accepts the new one.
8. **When can a car take its next rider?** It must pass the cabin check in `TURNAROUND`. To save time, the matcher can plan a next trip for a car that is about 5 minutes from its drop-off. That plan is only a hint until the cabin check passes, so the rider is not promised that car yet.
9. **What if demand is twice the capacity?** The quote shows the true wait. When the wait passes 30 minutes, the app stops taking requests for that zone and offers an alert. Price can shift some demand to a later time, and empty cars move early to places where demand is expected.
10. **What if an area floods?** An operator or a weather feed closes the zone, and the zone gets a new version. New quotes and matches there stop at once. Trips on the way to that zone get a new route or a safe stop, and the rider chooses among the options. Cars also detect water by themselves and do not wait for the backend.
11. **How would you add scheduled rides?** A scheduled ride is a stored promise and does not reserve a car hours ahead. The matcher starts to look for a car at the pickup time minus the expected drive and a margin. The number of bookings per zone and time slot is capped by expected supply.
12. **How would you grow to 100,000 cars?** That is 20 times larger, or 100,000 position messages per second and at most 60 trip starts per second. Trips are still split by area, so I add area databases. A very large area gets an H3 grid for the search and several matcher zones, with cars near a border visible to both. The commit rule does not change.

**What a strong answer shows at each level:**

The source gives no level, so these are practice targets.

- **L4:** The candidate draws a complete request, match, track and finish flow. The API and tables are clear, retries are safe, and two riders cannot get one car.
- **L5:** The candidate also asks early what replaces the driver. They write explicit trip and car states, handle lost connections and late events, and use the arithmetic to show that location traffic is small. They settle the cancel and boarding races with conditional updates.
- **L6:** The candidate also treats the car as a separate authority and plans for the server and the street to disagree. They connect fixed supply to the product, set safe rules for degraded service, size the support team, and choose metrics that protect riders.

Common weak points are a copy of the usual human-driver design, a long talk about spatial indexes, a single "error" state for every problem, and a car that becomes free at the moment the trip ends.
