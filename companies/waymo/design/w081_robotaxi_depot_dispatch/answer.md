# w081 answer: Robotaxi depot with charging, maintenance and rider dispatch

**The short version:** I model the vehicle first, as a state machine with clear guards. One controller per depot owns every vehicle and every spot, so a vehicle can never be promised twice. Dispatch first removes vehicles that are not allowed to go, and then it picks the one with the lowest cost in seconds. Charging and maintenance fill the hours when demand is low, and a target for ready vehicles decides how many may leave the line. I optimize the 95th percentile of the rider's wait, and battery and maintenance limits are hard rules.

**How to use 60 minutes:** Spend 6 minutes on questions, 7 on scale, 12 on the state machine and spots, 12 on dispatch, 10 on charging and maintenance, 8 on metrics and 5 on failures. The source says that many candidates fail because they start with the dispatch algorithm before they have a state model.

All numbers are practice assumptions from `question.md`. They are not Waymo figures.

## **Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| Do riders walk up, or do they book ahead? | They walk up, and the longest wait goes first | It decides whether we can plan for a rider |
| Do we know the length of the trip? | Yes, the rider enters a destination | A long trip needs more battery |
| Does every vehicle come back to this depot? | Yes | It fixes the number of parked vehicles |
| How many spots of each type are there? | 16 charging, 4 maintenance, 120 plain | They are the scarce resources |
| Who plugs the vehicle in? | Depot staff, within the 5 minutes of overhead | Staff can be the real limit |
| May a vehicle leave before its charge is complete? | Yes, after a minimum session | It gives the dispatcher a reserve |

**In scope:** vehicle states, spot choice, dispatch, charging plan, maintenance plan, metrics.

**Out of scope:** driving, route choice, prices and matching riders in the city. Entry w038 covers matching on the road.

## **Scale:**

**Vehicles on the road:** The number in service is the arrival rate times the cycle time (Little's law).

```
peak      120 per hour x 40/60 h  = 80 vehicles in service
average    60 per hour x 40/60 h  = 40
night      10 per hour x 40/60 h  = about 7
```

**Spots:** At night about 130 - 7 = 123 vehicles stand in the depot, so 140 spots are enough. At the peak only 50 stand there. The quiet hours decide how many spots the depot needs, and the peak decides how many vehicles it needs.

**Ready vehicles at the peak:** Exactly 80 vehicles would not be enough, because riders come at random times. I use the standard queue with random arrivals and `c` servers, where a server is a vehicle that may take trips. It assumes random trip times with a mean of 40 minutes.

| Vehicles that may take trips | Chance that a rider waits | Chance that the wait is over 60 s |
|---|---|---|
| 85 | 47% | 42% |
| 90 | 20% | 15% |
| 95 | 6.8% | 4.7% |
| 100 | 2.0% | 1.2% |

The target is 95% within 60 seconds. Ninety-five vehicles just reach it, so I plan for 100. That leaves 130 - 100 = 30 vehicles that may charge or get maintenance at the peak.

**Charging:**

```
energy per trip        12 miles x 0.4 kWh             = 4.8 kWh (5.3% of the battery)
energy at the peak     120 trips/h x 4.8              = 576 kWh per hour
one session            60% of 90 kWh                  = 54 kWh
time on the spot       54 / 100 kW + 5 min            = 32.4 + 5 = 37.4 min
sessions at the peak   576 / 54                       = 10.7 per hour
chargers in use        10.7 x 37.4 / 60               = 6.6
over the whole day     1,440 trips x 4.8 / 54         = 128 sessions = 80 charger hours of 384
```

Sixteen chargers are enough, even when half of them fail. The battery is also a large buffer. If all vehicles start the peak at 80%, they hold 130 x 54 = 7,020 kWh above the floor. Three peak hours use 1,728 kWh. Most charging can therefore wait until the peak is over.

**Maintenance:** The fleet drives 1,440 x 12 = 17,280 miles per day, which gives 3.5 planned checks or 13.8 bay hours. Sudden flags add 2.6 repairs or 7.8 bay hours. The total is 21.6 of 96 bay hours, or 23%.

**Messages:** If 130 vehicles each send one status per second, the controller reads 130 small messages per second. One process can do this. The hard part is correct state and a good policy.

## **API:**

```
POST /v1/depots/{id}/riders        {party_size, destination, request_id}
                                   -> {ticket_id, position, wait_estimate_s}
GET  /v1/riders/{ticket_id}        -> {state, vehicle_id, bay, wait_estimate_s}
POST /v1/riders/{ticket_id}:cancel

vehicle -> depot   Status     {vehicle_id, seq, spot_id, battery_pct, faults[], time}
depot   -> vehicle Move       {command_id, vehicle_id, to_spot, vehicle_version, expires_at}
vehicle -> depot   MoveDone   {command_id, spot_id} or MoveRejected {command_id, reason}
charger -> depot   ChargerStatus {spot_id, state, power_kw}

POST /v1/vehicles/{id}/flags       {severity, code, source}
POST /v1/maintenance/windows       {vehicle_id, earliest, latest, hours}
PUT  /v1/depots/{id}/policy        {ready_target_by_hour, battery_floor, ...}   (versioned, audited)
```

`request_id` and `command_id` make a repeated call harmless. A vehicle may reject a move, because its own software decides whether driving is safe.

## **Data model:**

| Table | Main fields |
|---|---|
| `vehicle` | id, state, state_since, spot, battery_pct, miles_to_check, flags, version |
| `spot` | id, type (charging, maintenance, plain), status (free, held, taken, broken), zone, seconds_to_exit |
| `spot_hold` | spot, vehicle, from, until, purpose |
| `rider_ticket` | id, party_size, trip_energy_pct, arrived_at, state, vehicle |
| `maintenance_job` | vehicle, kind (planned, sudden), severity, earliest, latest, hours, bay, state |
| `transition` | vehicle, from, to, reason, time, actor (append-only) |
| `decision` | ticket, all candidates with cost parts, chosen vehicle, policy version, time (append-only) |

**Rules that the database enforces:** One spot has at most one active hold, and one vehicle has at most one active ticket. Partial unique indexes enforce both. Each change of a vehicle checks the version that the controller read:

```sql
UPDATE vehicle SET state = 'RESERVED', version = version + 1
WHERE id = :vehicle AND version = :seen AND state IN ('READY', 'CHARGING');
```

If the update changes zero rows, the vehicle has moved on, and the controller chooses again.

## **Architecture:**

```
  rider kiosk / app          operations console         vehicles, chargers
        |                          |                          |
        v                          v                          v
  +-----------+            +--------------+           +----------------+
  | Ticket API|            | Policy and   |           | Device gateway |
  +-----+-----+            | job API      |           +-------+--------+
        |                  +------+-------+                   |
        v                         v                           v
  +-------------------------------------------------------------------+
  | Depot controller: one active writer, one ordered event loop       |
  |                                                                   |
  |  state machine -> spot allocator -> dispatcher -> move commands   |
  |        ^                ^               ^                         |
  |        |                |               |                         |
  |  maintenance planner    +-- charging planner <-- demand forecast  |
  +-------------------------------+-----------------------------------+
                                  |
                 +----------------+-----------------+
                 v                                  v
        relational store (state, holds)     event log -> metrics, audit, replay
                 |
           standby controller (takes over with a higher epoch)
```

**Path of one rider:**

1. The rider enters a destination. The ticket gets the energy that the trip needs and joins the line.
2. The dispatcher picks a vehicle and reserves it in one transaction.
3. The vehicle gets a move command to the exit. The rider sees the vehicle number and the time.
4. When the doors close, the vehicle is in service and its old spot becomes free.
5. Another vehicle moves up to the exit area, so the next rider does not wait for the drive inside the depot.

## **Deep dives:**

### 1. The state machine

The source names five states. I split two of them, because "idle" hides the difference between a vehicle that may go and one that is already promised.

| My state | Source state | May be dispatched? |
|---|---|---|
| `READY` | idle, not charging | Yes |
| `RESERVED` | not named | No, it has a rider |
| `IN_SERVICE` | in service | No |
| `ARRIVING` | not named | No, it has no spot yet |
| `CHARGING` | idle, charging | Yes, after the minimum session |
| `MAINTENANCE` | idle, in maintenance | No |
| `OUT_OF_SERVICE` | out of service | No |

| From | To | Guard |
|---|---|---|
| `READY` or `CHARGING` | `RESERVED` | Passes every dispatch rule in deep dive 3 |
| `RESERVED` | `IN_SERVICE` | Rider is on board, and the vehicle left the exit |
| `RESERVED` | `READY` | The rider cancelled, or the reservation ran out after 3 minutes |
| `IN_SERVICE` | `ARRIVING` | The vehicle passes the depot entrance |
| `ARRIVING` | `READY`, `CHARGING` or `MAINTENANCE` | It holds a spot of the right type |
| `READY` | `CHARGING` | A charging spot is held, and the plan allows it |
| `CHARGING` | `READY` | Target level reached, or the charger failed |
| `CHARGING` or `READY` | `MAINTENANCE` | A bay is held, and a job is due |
| `MAINTENANCE` | `READY` | A technician signed the job, and the self-test passed |
| any state in the depot | `OUT_OF_SERVICE` | Urgent flag or lost contact |
| `OUT_OF_SERVICE` | `MAINTENANCE` | A bay is held |

**The reported cycle is a simplification:** It goes from charging to maintenance on every round. With 5.3% of battery per trip, a vehicle can make about 11 trips between charges. Most returns therefore lead straight back to `READY`.

**Dwell limits:** Each state has a maximum time. A `RESERVED` vehicle that does not leave within 3 minutes returns to the pool. A vehicle that stays in `CHARGING` for 90 minutes raises an alarm.

**State and place are separate facts:** The `spot` column says where the vehicle stands. A vehicle may stand on a charging spot with a full battery, and the system must be able to say so.

### 2. Which spot a vehicle gets

The source keeps one queue for each spot type, ordered by how long a vehicle has waited. I add a class in front of the waiting time. A vehicle at 15% should go before one at 70% that came five minutes earlier.

```
on arrival:
  urgent flag                    -> maintenance bay, or out of service on a marked plain spot
  planned job due in this window -> maintenance bay
  battery below 30%              -> charging spot, class 1
  battery below 60%              -> charging spot, class 2, only if the plan allows
  otherwise                      -> plain spot, as near to the exit as its battery deserves

queue order for chargers: class, then time of arrival
aging: after 60 minutes a class 2 vehicle moves to class 1
```

**Hold before you move:** A vehicle leaves its spot only after it holds the next one. Without this rule, moving vehicles block the lanes.

**The full depot trap:** Suppose that vehicle X stands on a charger and needs a plain spot, while Y stands on a plain spot and needs that charger. Each waits for the other. I keep at least 3 plain spots empty as a buffer, so one of them can move first. At night 123 vehicles need spots, and 140 - 123 = 17 are free in total. Only 120 spots are plain, so the buffer leaves 117 for parking. At least 6 vehicles must therefore stand on chargers or in bays at night, and that is when most charging happens.

**Order on the lot:** Vehicles with a high battery stand near the exit. Vehicles for tomorrow's maintenance stand at the back.

### 3. Dispatch

**Step 1, hard rules:** A vehicle is a candidate only if all of these hold.

- It is `READY`, or it is `CHARGING` and the minimum session of 10 minutes is over.
- Its battery after the trip and the way back is at least 20%.
- It has no urgent flag, and it is not overdue for a check.
- It has enough seats, and its last status is less than 5 seconds old.

**Step 2, cost:** The source uses wait plus a battery penalty plus a penalty for disturbing a charge. I give each part a value in seconds, so that the sum has a meaning.

```
cost(vehicle, rider) = seconds until the vehicle is at the exit
                     + 3 s for each battery point below 50% after the trip
                     + 60 s if it must leave a charger, and 0 s if its session is done
```

**The example from the question, first rider (5 points):**

| Vehicle | Allowed? | Cost |
|---|---|---|
| A | Yes, it returns with 30% | 0 + 3 x 20 = 60 s |
| B | No, it has an urgent flag | none |
| C | Yes, it returns with 80% | 90 s |
| D | No, its session has run for only 4 minutes | none |

Vehicle A goes. The rider does not wait, and the penalty of A is lower than the real delay of C.

**The next rider (18 points):** Vehicle A would return with 17%, so the hard rule removes it. Vehicle C returns with 67% and costs 90 s, so C goes. This rider waits 90 seconds because no charged vehicle stood at the exit. The lesson is to keep a mix of battery levels there.

**The line at the exit:** The drive from a spot to the exit takes about 90 seconds. At the peak, 3 riders arrive in 90 seconds on average. If 8 vehicles stand ready at the exit, the chance that more than 8 riders arrive in that time is 0.4% (Poisson with mean 3). I keep 8 there at the peak and 2 at night.

**Several riders at once:** I serve riders in the order of arrival. If 5 riders and 5 vehicles are available together, I can match them as a group and give the long trip to the full battery. I allow this only among riders who arrived within the same 30 seconds, so nobody is overtaken for long.

**No fitting vehicle:** The ticket stays in line, and the rider sees a wait estimate with a cancel button. Later riders with short trips may pass if they use a vehicle that the first rider could not use anyway.

### 4. Charging plan

| Plan | Strength | Weakness |
|---|---|---|
| Charge whenever a spot is free | No forecast needed | Vehicles sit on chargers at the peak, and the site draws power at the most expensive time |
| Charge only in quiet hours | Protects the peak | It depends on a forecast, and a wrong one hurts |
| Mixed | It handles both cases | It has more rules |

I choose the mixed plan, as the source also suggests, and I make the limit explicit.

1. **Below 30%:** The vehicle charges at once, whatever the hour.
2. **Between 30% and 60%:** It charges if the number of vehicles that may take trips stays above the target for the next hour. The target at the peak is 100.
3. **Stop at 80%:** Charging slows down near the top, so the last part blocks a spot for little energy. Before the peak I allow 90%.
4. **Two levels:** A vehicle starts below 30% and stops at 80%. The gap prevents vehicles from moving in and out of chargers all the time.

**Forecast:** I start with the average of the same hour on the same weekday over four weeks. The scale section shows that the battery buffer covers the peak about four times, so the plan survives even when demand is twice the forecast, as long as the fleet starts the peak near 80%.

**Power limit:** Sixteen chargers at 150 kW can draw 2.4 MW. If the site limit is lower, the planner shares the power and gives class 1 vehicles more.

### 5. Maintenance plan

- **Planned checks:** The planner looks at the miles left until each check and books a bay in a quiet window. It starts a week ahead, so a busy day does not make a vehicle overdue.
- **Predicted work:** Diagnostic data can show that a part is wearing out. The planner then moves the check forward.
- **Sudden flags:** One of the 4 bays stays free of planned work. An urgent flag takes the vehicle out of dispatch in the same second, even when no bay is free.
- **Severity:** An urgent flag blocks dispatch. A medium flag lets the current trip finish and then blocks dispatch. A small flag joins the next planned check.

Planned jobs use at most 70% of the bay hours, so a job that runs late does not push the next one out of its window.

### 6. Metrics and their order

| Rank | Metric | Why it stands here |
|---|---|---|
| 1 | Trips started with an unsafe vehicle, returns below the battery floor | These are limits, and the target is zero |
| 2 | 95th percentile of the rider's wait | It shows the bad cases that riders remember |
| 3 | Share of riders who give up | It catches the riders who never appear in the wait numbers |
| 4 | Maintenance done on time | If it falls, the fleet fails next month |
| 5 | Use of the fleet | It shows cost, and it follows from the policy |
| 6 | Queue length and time per spot type, turnover of spots | They explain why the others moved |

**Rider measures:** median wait, 95th percentile wait, share who give up, error of the wait estimate.

**Fleet measures:** in-service hours divided by available hours, returns below the floor, checks done on time, trips per vehicle per day.

**Depot measures:** share of time that each spot type is taken, queue per spot type, minutes that a full vehicle blocks a charger, vehicles ready against the target.

**A trap in the use of the fleet:** The usual formula divides by available hours. A manager can raise it by sending vehicles to maintenance. I therefore report a second value that divides by all vehicle hours. At the peak it is 80 / 130 = 62%.

**The central trade-off:** If every vehicle takes trips, riders wait less now. The batteries run down together, and the wait is much worse a few hours later. The target for ready vehicles and the 30% rule keep this in balance.

### 7. One writer per depot

All events of a depot go through one ordered loop, so two riders never get the same vehicle. The controller writes the state change and the outgoing command in one transaction, and a sender delivers the command until the vehicle confirms it.

A standby controller follows the log. When it takes over, it uses a higher epoch number, and vehicles ignore commands with a lower one. Depots are independent, so more depots mean more controllers and no shared lock.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Hard rules before the cost | A safety limit can never be outvoted | Sometimes a rider waits while vehicles stand there | Never for safety limits |
| Cost in seconds | The weights can be explained to an operator | The penalties need tuning by replay | Learn them from data when enough trips exist |
| First rider first | It is fair and easy to explain | It can waste a full battery on a short trip | Match in small groups, as above |
| 8 vehicles at the exit | The short drive is hidden from riders | The exit area needs space | Scale it with the arrival rate |
| One bay kept free | Sudden flags get help fast | The bay is often empty | Use it for short jobs that can be stopped |
| One controller per depot | No double booking | It can fail | A standby takes over in seconds |

## **Failure modes and monitoring:**

| Failure | How it is seen | Response |
|---|---|---|
| Vehicle stays in maintenance too long | Time in state passes the planned hours by 50% | Move later jobs to other bays, warn the planner, and reduce the count of vehicles that may take trips |
| Charging spot breaks | Charger status or no rise in battery for 3 minutes | Mark the spot broken, move the vehicle to the front of the charger queue, and check the chargers left against demand |
| No fitting vehicle for a rider | The candidate list is empty | Show an honest wait with a cancel button, release a charging vehicle early, or send a vehicle from the next depot |
| Vehicle loses contact | No status for 5 seconds | Remove it from dispatch, and send staff if it stands in a lane |
| Lane blocked | Several moves run late at once | Stop new moves in that zone and use other spots |
| Controller fails | Missing heartbeat | The standby takes over, and parked vehicles just stay where they are |
| Demand far above the forecast | Ready vehicles fall below the target | Stop class 2 charging and planned maintenance that has not started |
| Power cut | Chargers report zero | Keep vehicles above 50% for trips, and limit long trips |

**What I record:** I keep the state of each spot, a histogram of time in each state, and a log of each dispatch decision with all candidates and costs. The log answers the question "why did this rider wait?" and it feeds the replay tests.

**Alerts:** I page a person when an unsafe vehicle was dispatched, when the 95th percentile of the wait stays over 60 seconds for 10 minutes, or when working chargers fall below 8.

## **Follow-ups:**

1. **Which metric first?** "I optimize the 95th percentile of the wait. Battery floor and maintenance are hard limits, so they are not traded at all. I watch the share of riders who give up next to it, because a short wait can also mean that people left. Use of the fleet comes later, since it is a result of the policy."
2. **Stuck in maintenance:** "The job passes its planned time and raises an alarm. The planner moves the next jobs and counts one vehicle less. With 30 vehicles of slack at the peak, riders do not notice one stuck vehicle. If three bays are stuck, planned checks run late, and overdue vehicles then leave the line."
3. **Charger down:** "The vehicle goes to the front of the queue and keeps its class. We use 6.6 chargers at the peak, so the depot can lose 8 of 16 and still keep up."
4. **No suitable vehicle:** "The rider sees an estimate and can cancel. In the background I try three things in order: a charging vehicle that passes the hard rules, a vehicle that returns soon, and the next depot."
5. **How many ready vehicles?** "The mean is 80 on the road. Random arrivals need a margin, so I plan 100 that may take trips. The queue formula gives a 1.2% chance of more than 60 seconds."
6. **Almost full depot:** "Vehicles can block each other when each needs the spot of the other. I keep 3 plain spots empty and hold the next spot before any move."
7. **Testing a policy:** "I replay logged arrivals and trips in a simulator, and both policies see the same arrivals. Then the new policy runs in shadow mode and logs its choices. After that it runs at one depot with a limit that switches back when the wait gets worse."
8. **Who plugs in?** "If people plug in, staff is another resource with a queue. I would batch the work and start sessions in waves. If a robot arm or a pad does it, the 5 minutes shrink, and short sessions become useful."

**Variant, two depots:** Each depot keeps its own controller. A small service compares ready vehicles with the target of both depots and moves empty vehicles when the gap lasts. A move costs 10 minutes of vehicle time and energy, so I use a clear margin.

**Variant, riders who book ahead:** A booking is a ticket with a ready time. The dispatcher reserves the kind of vehicle that is needed 3 minutes before, and it stages it at the exit. The margin for random arrivals shrinks, because half of the demand is known.

## **What a strong answer shows at each level:**

The report does not state a level. This guide is the bank's judgment.

- **Mid level:** The candidate draws the states with guards, gives each spot type a queue, and picks a vehicle with a filter and a cost. They name rider metrics and fleet metrics.
- **Senior:** The candidate also computes the vehicles on the road, the chargers and the margin for random arrivals. They prevent double booking, handle a full depot, and rank the metrics with reasons.
- **Staff:** The candidate also shows that the battery buffer lets charging move away from the peak, and ties the ready target to the forecast. They question how the use of the fleet is measured, and plan how a new policy is tested and released.

**Common mistakes:**

- The candidate writes a dispatch formula before the states exist.
- Battery is only a penalty, so a desperate moment can send out an empty vehicle.
- Vehicles are counted only at the peak, and nobody checks where they all park at night.
- The charger queue uses waiting time only, so a nearly empty vehicle waits behind fuller ones.
- The metrics are a list without an order.
